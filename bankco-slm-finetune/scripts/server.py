"""Interactive dataset viewer + on-demand synthetic generation.

Same browsing UI as build_viewer.py, but backed by a real server so you can
pick a provider (OpenAI / Anthropic / Gemini), paste an API key, pick models,
and click "Generate" for a specific function — it actually calls that
provider right then (via the same generate -> schema-validate -> dedupe ->
judge pipeline as expand_dataset.py's bulk run), appends the results to
data/{split}_full.jsonl / data/{split}_rejected.jsonl, and refreshes the view.

The API key is sent from the browser with each request and used only for
that request — the server never persists it to disk or logs it.

Every click on "Generate" is a real, billed API call — nothing happens
automatically just from having this server running.

Usage:
    python scripts/server.py
    # then open http://127.0.0.1:8010 and enter your API key in the page
"""

import asyncio
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from generate_dataset import TOOLS  # noqa: E402
from expand_dataset import (  # noqa: E402
    FUNCTION_SCHEMAS,
    FUNCTION_PROMPT_TEMPLATE,
    STRUCTURE_RULES,
    ConversationBatch,
    JudgeResponse,
    build_judge_prompt,
    build_messages_from_manual_steps,
    dedup_variants,
    examples_for_function,
    generate_and_validate,
    load_jsonl_messages,
    progressive_fill_examples,
    schema_validate,
    steps_to_messages,
    validate_structure,
)
from build_viewer import load_jsonl, build_records, build_rejected_records  # noqa: E402
from llm_provider import LLMClient, PROVIDERS, MODELS_BY_PROVIDER, DEFAULT_MODELS  # noqa: E402

DATA_DIR = ROOT / "data"

CHUNK_SIZE = 25  # variants per LLM generation call — keeps output under token limit

app = FastAPI(title="BankCo Dataset Viewer")


class GenerateRequest(BaseModel):
    split: Literal["train", "test"]
    function_name: str
    count: int = 10
    provider: Literal["openai", "anthropic", "gemini"]
    api_key: str
    gen_model: str
    judge_model: str


class ItemRef(BaseModel):
    split: Literal["train", "test"]
    index: int


class DeleteRequest(ItemRef):
    kind: Literal["kept", "rejected"]


class RejectRequest(ItemRef):
    reason: str | None = None


class AddRequest(BaseModel):
    split: Literal["train", "test"]
    steps: list[dict]


class BatchGenerateRequest(BaseModel):
    split: Literal["train", "test"]
    count: int = 100
    provider: Literal["openai", "anthropic", "gemini"]
    api_key: str
    gen_model: str
    judge_model: str


def write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def full_path_bootstrapped(split: str) -> Path:
    """Returns data/{split}_full.jsonl, creating it (seeded from the plain
    seed file) the first time anything needs to write to it."""
    full_path = DATA_DIR / f"{split}_full.jsonl"
    if not full_path.exists():
        seed_messages_list = load_jsonl_messages(DATA_DIR / f"{split}.jsonl")
        write_rows(
            full_path,
            [{"messages": m, "tools": TOOLS, "source": "seed"} for m in seed_messages_list],
        )
    return full_path


def state_for_split(split: str) -> dict:
    full_path = DATA_DIR / f"{split}_full.jsonl"
    if full_path.exists():
        records = build_records(load_jsonl(full_path), split, "synthetic")
    else:
        seed_path = DATA_DIR / f"{split}.jsonl"
        records = build_records(load_jsonl(seed_path), split, "seed")
    rejected_path = DATA_DIR / f"{split}_rejected.jsonl"
    rejected = build_rejected_records(load_jsonl(rejected_path), split)
    return {"records": records, "rejected": rejected}


@app.get("/api/state")
def get_state(split: Literal["train", "test"]):
    return state_for_split(split)


@app.get("/api/functions")
def get_functions():
    return {"functions": sorted(FUNCTION_SCHEMAS.keys())}


@app.get("/api/providers")
def get_providers():
    return {"providers": list(PROVIDERS), "models": MODELS_BY_PROVIDER, "defaults": DEFAULT_MODELS}


@app.post("/api/generate")
async def generate(req: GenerateRequest):
    if req.function_name not in FUNCTION_SCHEMAS:
        raise HTTPException(400, f"Unknown function: {req.function_name}")
    if req.count < 1 or req.count > 200:
        raise HTTPException(400, "count must be between 1 and 200")
    if not req.api_key:
        raise HTTPException(400, "API key is required")

    seed_path = DATA_DIR / f"{req.split}.jsonl"
    seed_messages_list = load_jsonl_messages(seed_path)
    examples = examples_for_function(req.function_name, seed_messages_list)
    tool_schema_str = json.dumps(TOOLS, indent=2)

    try:
        client = LLMClient(req.provider, req.api_key)
        all_kept: list[list[dict]] = []
        all_rejected: list[dict] = []
        remaining = req.count
        while remaining > 0:
            chunk_n = min(remaining, CHUNK_SIZE)
            prompt = FUNCTION_PROMPT_TEMPLATE.format(
                n=chunk_n,
                function_name=req.function_name,
                examples=examples,
                structure_rules=STRUCTURE_RULES,
                tool_schema=tool_schema_str,
            )
            kept, rejected = await generate_and_validate(
                client, req.gen_model, req.judge_model, prompt, judge_examples=examples
            )
            all_kept.extend(kept)
            all_rejected.extend(rejected)
            remaining -= chunk_n
        all_kept = dedup_variants(all_kept)
        kept = all_kept
        rejected = all_rejected
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, f"Generation failed: {exc}") from exc

    full_path = full_path_bootstrapped(req.split)
    rejected_path = DATA_DIR / f"{req.split}_rejected.jsonl"

    batch_id = str(uuid.uuid4())
    generated_at = datetime.now(timezone.utc).isoformat()
    batch_meta = {
        "batch_id": batch_id,
        "generated_at": generated_at,
        "function_name": req.function_name,
        "provider": req.provider,
        "gen_model": req.gen_model,
        "judge_model": req.judge_model,
    }

    full_rows = load_jsonl(full_path)
    full_rows.extend(
        {"messages": m, "tools": TOOLS, "source": "synthetic", **batch_meta} for m in kept
    )
    write_rows(full_path, full_rows)

    rejected_rows = load_jsonl(rejected_path)
    rejected_rows.extend({**r, **batch_meta} for r in rejected)
    write_rows(rejected_path, rejected_rows)

    return JSONResponse(
        {"kept_count": len(kept), "rejected_count": len(rejected), "batch_id": batch_id}
    )


@app.post("/api/accept")
def accept_item(req: ItemRef):
    """Moves a rejected item into the kept dataset (source becomes "manual" —
    a human approved it despite the automated judge rejecting it)."""
    rejected_path = DATA_DIR / f"{req.split}_rejected.jsonl"
    rejected_rows = load_jsonl(rejected_path)
    if not (0 <= req.index < len(rejected_rows)):
        raise HTTPException(404, "Item not found")
    item = rejected_rows.pop(req.index)
    write_rows(rejected_path, rejected_rows)

    full_path = full_path_bootstrapped(req.split)
    full_rows = load_jsonl(full_path)
    full_rows.append({"messages": item["messages"], "tools": TOOLS, "source": "manual"})
    write_rows(full_path, full_rows)
    return {"ok": True}


@app.post("/api/reject")
def reject_item(req: RejectRequest):
    """Moves a kept item (seed or synthetic) out of the dataset and into the
    rejected list. Never touches the original hand-written data/{split}.jsonl
    seed file — only the derived _full.jsonl."""
    full_path = full_path_bootstrapped(req.split)
    full_rows = load_jsonl(full_path)
    if not (0 <= req.index < len(full_rows)):
        raise HTTPException(404, "Item not found")
    item = full_rows.pop(req.index)
    write_rows(full_path, full_rows)

    rejected_path = DATA_DIR / f"{req.split}_rejected.jsonl"
    rejected_rows = load_jsonl(rejected_path)
    rejected_rows.append(
        {"messages": item["messages"], "stage": "manual", "reason": req.reason or "Manually rejected"}
    )
    write_rows(rejected_path, rejected_rows)
    return {"ok": True}


@app.post("/api/delete")
def delete_item(req: DeleteRequest):
    """Permanently removes an item — no trace kept, unlike reject."""
    if req.kind == "kept":
        path = full_path_bootstrapped(req.split)
    else:
        path = DATA_DIR / f"{req.split}_rejected.jsonl"
    rows = load_jsonl(path)
    if not (0 <= req.index < len(rows)):
        raise HTTPException(404, "Item not found")
    rows.pop(req.index)
    write_rows(path, rows)
    return {"ok": True}


@app.post("/api/add")
def add_item(req: AddRequest):
    if not req.steps:
        raise HTTPException(400, "At least one step is required")
    messages = build_messages_from_manual_steps(req.steps)

    ok, reason = validate_structure(messages)
    if not ok:
        raise HTTPException(400, f"Invalid conversation: {reason}")
    ok, reason = schema_validate(messages)
    if not ok:
        raise HTTPException(400, f"Invalid conversation: {reason}")

    full_path = full_path_bootstrapped(req.split)
    full_rows = load_jsonl(full_path)
    full_rows.append({"messages": messages, "tools": TOOLS, "source": "manual"})
    write_rows(full_path, full_rows)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Batch API generation (OpenAI / Anthropic): one background job that runs the
# same generate -> schema-validate -> dedupe -> judge pipeline as the sync
# path, but every LLM call rides the provider's ~50%-cheaper Batch API.
# Jobs live only in memory (lost if the server restarts); the UI polls
# /api/batch-status/{id} until the job finishes.
# ---------------------------------------------------------------------------

BATCH_JOBS: dict[str, dict] = {}


def _append_kept(full_path: Path, fn: str, batch_id: str, generated_at: str, req: BatchGenerateRequest, messages_list: list[list[dict]]) -> None:
    """Atomically appends kept conversations to the full dataset file."""
    rows = load_jsonl(full_path)
    rows.extend(
        {
            "messages": m,
            "tools": TOOLS,
            "source": "synthetic",
            "batch_id": batch_id,
            "generated_at": generated_at,
            "function_name": fn,
            "provider": req.provider,
            "gen_model": req.gen_model,
            "judge_model": req.judge_model,
        }
        for m in messages_list
    )
    write_rows(full_path, rows)


def _append_rejected(rejected_path: Path, messages: list[dict], stage: str, reason: str) -> None:
    """Atomically appends one rejected record to the rejected file."""
    rows = load_jsonl(rejected_path)
    rows.append({"messages": messages, "stage": stage, "reason": reason})
    write_rows(rejected_path, rows)


async def run_batch_job(job_id: str, req: BatchGenerateRequest) -> None:
    job = BATCH_JOBS[job_id]
    write_lock = asyncio.Lock()
    try:
        if req.count < 1 or req.count > 200:
            raise ValueError("count must be between 1 and 200")
        client = LLMClient(req.provider, req.api_key)
        seed_messages_list = load_jsonl_messages(DATA_DIR / f"{req.split}.jsonl")
        tool_schema_str = json.dumps(TOOLS, indent=2)
        functions = sorted(FUNCTION_SCHEMAS.keys())
        use_batch = req.provider != "gemini"
        generated_at = datetime.now(timezone.utc).isoformat()

        gen_prompts: dict[str, str] = {}
        gen_fn_for_chunk: dict[str, str] = {}
        for fn in functions:
            remaining = req.count
            chunk_idx = 0
            while remaining > 0:
                chunk_n = min(remaining, CHUNK_SIZE)
                key = f"{fn}_chunk{chunk_idx}"
                gen_fn_for_chunk[key] = fn
                gen_prompts[key] = FUNCTION_PROMPT_TEMPLATE.format(
                    n=chunk_n,
                    function_name=fn,
                    examples=examples_for_function(fn, seed_messages_list),
                    structure_rules=STRUCTURE_RULES,
                    tool_schema=tool_schema_str,
                )
                remaining -= chunk_n
                chunk_idx += 1

        full_path = full_path_bootstrapped(req.split)
        rejected_path = DATA_DIR / f"{req.split}_rejected.jsonl"
        total_kept = 0
        total_rejected = 0
        batch_ids: list[str] = []
        job["functions_errors"] = {}

        if use_batch:
            # ── Phase 1: submit ALL gen calls as one batch ──
            job["stage"] = "generating"
            gen_batch_id = await client.submit_batch(req.gen_model, ConversationBatch, gen_prompts)
            job["batch_id"] = gen_batch_id
            terminal = await client.poll_batch(gen_batch_id)
            if terminal != "completed":
                raise RuntimeError(f"generation batch ended: {terminal}")
            gen_results = await client.read_batch(req.gen_model, ConversationBatch, gen_batch_id)

            # ── Phase 2: per-function validate + prepare judge chunks ──
            job["stage"] = "validating"
            all_chunks: list[list[tuple[str, list[dict]]]] = []
            judge_examples = progressive_fill_examples(seed_messages_list)
            for fn in functions:
                fn_variants: list[list[dict]] = []
                for key, instance in gen_results.items():
                    if gen_fn_for_chunk.get(key) != fn or not instance:
                        continue
                    fn_variants.extend(steps_to_messages(v.steps) for v in instance.variants)
                fn_valid: list[list[dict]] = []
                for messages in fn_variants:
                    ok, reason = validate_structure(messages)
                    if not ok:
                        async with write_lock:
                            _append_rejected(rejected_path, messages, "schema", reason)
                        total_rejected += 1
                        continue
                    ok, reason = schema_validate(messages)
                    if not ok:
                        async with write_lock:
                            _append_rejected(rejected_path, messages, "schema", reason)
                        total_rejected += 1
                        continue
                    fn_valid.append(messages)
                deduped = dedup_variants(fn_valid)
                for m in deduped:
                    all_chunks.append((fn, m))
            job["valid_count"] = len(all_chunks)

            # ── Phase 3: submit ALL judge calls as one batch ──
            if all_chunks:
                job["stage"] = "judging"
                batch_size = 15
                chunks = [all_chunks[i : i + batch_size] for i in range(0, len(all_chunks), batch_size)]
                judge_prompts = {
                    str(i): build_judge_prompt([m for _, m in ch], examples=judge_examples)
                    for i, ch in enumerate(chunks)
                }
                judge_batch_id = await client.submit_batch(req.judge_model, JudgeResponse, judge_prompts)
                job["judge_batch_id"] = judge_batch_id
                terminal = await client.poll_batch(judge_batch_id)
                if terminal != "completed":
                    raise RuntimeError(f"judge batch ended: {terminal}")
                judge_results = await client.read_batch(req.judge_model, JudgeResponse, judge_batch_id)

                # ── Phase 4: per-function apply verdicts + write ──
                fn_kept: dict[str, list[list[dict]]] = {fn: [] for fn in functions}
                fn_rejected: dict[str, list[tuple[list[dict], str]]] = {fn: [] for fn in functions}
                for i, chunk in enumerate(chunks):
                    verdicts = judge_results.get(str(i))
                    verdict_map = {v.index: (v.valid, v.reason) for v in verdicts.verdicts} if verdicts else {}
                    for idx, (fn, messages) in enumerate(chunk):
                        valid_flag, reason = verdict_map.get(idx, (False, "missing verdict"))
                        if valid_flag:
                            fn_kept[fn].append(messages)
                        else:
                            fn_rejected[fn].append((messages, reason))

                for fn in functions:
                    try:
                        fn_batch_id = str(uuid.uuid4())
                        batch_ids.append(fn_batch_id)
                        async with write_lock:
                            _append_kept(full_path, fn, fn_batch_id, generated_at, req, fn_kept[fn])
                            for messages, reason in fn_rejected[fn]:
                                _append_rejected(rejected_path, messages, "judge", reason)
                        total_kept += len(fn_kept[fn])
                        total_rejected += len(fn_rejected[fn])
                        job.update(kept_count=total_kept, rejected_count=total_rejected, batch_ids=list(batch_ids))
                    except Exception as fn_exc:  # noqa: BLE001
                        job["functions_errors"][fn] = str(fn_exc)
                        continue
        else:
            # ── Sync path (Gemini): process each function fully, write immediately ──
            job["functions_done"] = []
            quota_exhausted = False
            for fn_idx, fn in enumerate(functions):
                if quota_exhausted:
                    job["functions_errors"][fn] = "skipped: quota exhausted"
                    continue
                try:
                    job["stage"] = f"generating {fn} ({fn_idx+1}/{len(functions)})"
                    fn_keys = [k for k in gen_prompts if gen_fn_for_chunk[k] == fn]
                    fn_raw: dict[str, ConversationBatch | None] = {}
                    for i, key in enumerate(fn_keys):
                        fn_raw[key] = await client.parse(req.gen_model, prompt=gen_prompts[key], schema=ConversationBatch)

                    job["stage"] = f"validating {fn} ({fn_idx+1}/{len(functions)})"
                    fn_variants: list[list[dict]] = []
                    fn_rejected: list[dict] = []
                    for key, instance in fn_raw.items():
                        if not instance:
                            continue
                        for v in instance.variants:
                            messages = steps_to_messages(v.steps)
                            ok, reason = validate_structure(messages)
                            if not ok:
                                fn_rejected.append({"messages": messages, "stage": "schema", "reason": reason})
                                continue
                            ok, reason = schema_validate(messages)
                            if not ok:
                                fn_rejected.append({"messages": messages, "stage": "schema", "reason": reason})
                                continue
                            fn_variants.append(messages)
                    fn_deduped = dedup_variants(fn_variants)

                    if fn_deduped:
                        job["stage"] = f"judging {fn} ({fn_idx+1}/{len(functions)})"
                        judge_examples = progressive_fill_examples(seed_messages_list)
                        fn_kept: list[list[dict]] = []
                        batch_size = 15
                        for i in range(0, len(fn_deduped), batch_size):
                            chunk = fn_deduped[i : i + batch_size]
                            jp = build_judge_prompt(chunk, examples=judge_examples)
                            verdicts = await client.parse(req.judge_model, jp, JudgeResponse)
                            verdict_map = {v.index: (v.valid, v.reason) for v in verdicts.verdicts} if verdicts else {}
                            for idx, messages in enumerate(chunk):
                                valid_flag, reason = verdict_map.get(idx, (False, "missing verdict"))
                                if valid_flag:
                                    fn_kept.append(messages)
                                else:
                                    fn_rejected.append({"messages": messages, "stage": "judge", "reason": reason})
                    else:
                        fn_kept = []

                    fn_batch_id = str(uuid.uuid4())
                    batch_ids.append(fn_batch_id)
                    async with write_lock:
                        _append_kept(full_path, fn, fn_batch_id, generated_at, req, fn_kept)
                        for r in fn_rejected:
                            _append_rejected(rejected_path, r["messages"], r["stage"], r["reason"])
                    total_kept += len(fn_kept)
                    total_rejected += len(fn_rejected)
                    job.setdefault("functions_done", []).append(fn)
                    job.update(kept_count=total_kept, rejected_count=total_rejected, batch_ids=list(set(batch_ids)))
                except Exception as fn_exc:  # noqa: BLE001
                    job["functions_errors"][fn] = str(fn_exc)
                    err = str(fn_exc).lower()
                    if any(k in err for k in ("quota", "exhausted", "has been exhausted")):
                        quota_exhausted = True
                    continue

        errors = job.get("functions_errors", {})
        job.update(
            status="done" if not errors else "partial",
            stage="done",
            kept_count=total_kept,
            rejected_count=total_rejected,
        )
    except Exception as exc:  # noqa: BLE001
        job.update(status="failed", error=str(exc))



@app.post("/api/batch-generate")
async def batch_generate(req: BatchGenerateRequest):
    if req.count < 1 or req.count > 200:
        raise HTTPException(400, "count must be between 1 and 200")
    if not req.api_key:
        raise HTTPException(400, "API key is required")

    job_id = str(uuid.uuid4())
    BATCH_JOBS[job_id] = {
        "status": "running",
        "stage": "queued",
        "split": req.split,
        "count": req.count,
        "provider": req.provider,
        "gen_model": req.gen_model,
        "judge_model": req.judge_model,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    asyncio.create_task(run_batch_job(job_id, req))
    return {"job_id": job_id}


@app.get("/api/batch-jobs")
def batch_jobs_list():
    return [{"job_id": k, **v} for k, v in BATCH_JOBS.items()]


@app.get("/api/batch-status/{job_id}")
def batch_status(job_id: str):
    job = BATCH_JOBS.get(job_id)
    if job is None:
        raise HTTPException(404, "Unknown batch job")
    return job


@app.get("/api/export")
def export_data(
    split: str = "train",
    source: str | None = None,
    fn: str | None = None,
    provider: str | None = None,
    batch: str | None = None,
    q: str | None = None,
):
    full_path = DATA_DIR / f"{split}_full.jsonl"
    if not full_path.exists():
        seed_path = DATA_DIR / f"{split}.jsonl"
        if not seed_path.exists():
            raise HTTPException(404, "No data for this split")
        rows = load_jsonl(seed_path)
    else:
        rows = load_jsonl(full_path)

    kept = []
    for row in rows:
        src = row.get("source", "seed")
        if source:
            if source == "rejected":
                continue
            if source == "synthetic" and src not in ("synthetic", "manual"):
                continue
            if source not in ("synthetic", "rejected") and src != source:
                continue
        if fn and row.get("function_name") != fn:
            continue
        if provider:
            p = row.get("provider", "seed")
            if provider != "seed" and p != provider:
                continue
            if provider == "seed" and p != "seed":
                continue
        if batch and row.get("batch_id") != batch:
            continue
        if q:
            msgs = row.get("messages", [])
            text = " ".join(m.get("content", "") for m in msgs if m.get("role") == "user").lower()
            if q.lower() not in text:
                continue
        kept.append(row)

    lines = "\n".join(
        json.dumps({"messages": r["messages"], "tools": r.get("tools", TOOLS)})
        for r in kept
    )
    if not lines:
        lines = ""
    filename = f"{split}"
    if fn:
        filename += f"_{fn}"
    filename += "_export.jsonl"
    return Response(
        content=lines + "\n",
        media_type="application/x-jsonlines",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(
        content=HTML_PAGE,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache", "Expires": "0"},
    )


HTML_PAGE = """<!doctype html>
<head>
<meta charset="UTF-8">
<title>BankCo Dataset Viewer</title>
<style>
  :root {
    --bg: #f5f6f8; --panel: #ffffff; --panel-2: #fafbfd; --border: #e5e8ee;
    --border-strong: #d2d7e0; --text: #1b1f27; --muted: #6b7280; --faint: #9aa3af;
    --accent: #3563e9; --accent-strong: #2a51c4; --accent-soft: rgba(53, 99, 233, 0.09);
    --seed: #0284c7; --synthetic: #7c3aed; --manual: #b45309; --rejected: #dc2626;
    --success: #059669; --code-bg: #eef1f5;
    --shadow-sm: 0 1px 2px rgba(16, 24, 40, 0.06);
    --shadow-md: 0 10px 28px rgba(16, 24, 40, 0.10);
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #0c0f16; --panel: #151a24; --panel-2: #121722; --border: #262d3c;
      --border-strong: #374055; --text: #e7eaf1; --muted: #9aa3b4; --faint: #68718a;
      --accent: #6d8dff; --accent-strong: #8aa6ff; --accent-soft: rgba(109, 141, 255, 0.14);
      --seed: #38bdf8; --synthetic: #c084fc; --manual: #fbbf24; --rejected: #f87171;
      --success: #34d399; --code-bg: #1a202d;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
      --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.45);
    }
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  button { font-family: inherit; }
  body {
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
    background: var(--bg); color: var(--text); font-size: 13.5px; line-height: 1.5;
    -webkit-font-smoothing: antialiased;
    display: flex; flex-direction: column; height: 100vh; overflow: hidden;
  }
  ::selection { background: color-mix(in srgb, var(--accent) 25%, transparent); }

  /* ---------- Navbar ---------- */
  #navbar {
    height: 60px; flex-shrink: 0; display: flex; align-items: center; justify-content: space-between;
    padding: 0 20px; background: var(--panel); border-bottom: 1px solid var(--border); z-index: 10;
  }
  .nav-left { display: flex; align-items: center; gap: 20px; }
  .brand { display: flex; gap: 10px; align-items: center; }
  .nav-tabs {
    display: flex; gap: 3px; padding: 3px; background: var(--code-bg);
    border: 1px solid var(--border); border-radius: 10px;
  }
  .nav-tab {
    padding: 6px 16px; border: none; background: transparent; color: var(--muted);
    font-size: 12.5px; font-weight: 600; border-radius: 8px; cursor: pointer; transition: all 0.15s;
  }
  .nav-tab:hover { color: var(--text); }
  .nav-tab.active { background: var(--panel); color: var(--text); box-shadow: var(--shadow-sm); }

  /* ---------- Views ---------- */
  #app { flex: 1; display: flex; min-height: 0; }
  #view-browse { flex: 1; display: flex; min-width: 0; }
  #view-generate, #view-batch-jobs { display: none; flex: 1; overflow-y: auto; }
  #sidebar {
    width: 340px; flex-shrink: 0; border-right: 1px solid var(--border);
    display: flex; flex-direction: column; background: var(--panel);
  }
  .brand-mark {
    width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
    background: linear-gradient(135deg, var(--accent), #8b5cf6); color: #fff;
    font-size: 15px; font-weight: 800; letter-spacing: -0.02em;
    box-shadow: 0 2px 8px color-mix(in srgb, var(--accent) 40%, transparent);
  }
  .brand-text h1 { font-size: 14.5px; font-weight: 700; letter-spacing: -0.01em; margin: 0; }
  .brand-text p { font-size: 11px; color: var(--muted); margin: 1px 0 0; }
  #stats { display: flex; gap: 6px; flex-wrap: wrap; }
  .stat-pill {
    font-size: 10.5px; font-weight: 600; color: var(--muted); background: var(--code-bg);
    border: 1px solid var(--border); border-radius: 999px; padding: 2.5px 9px;
    display: inline-flex; align-items: center; gap: 5px;
  }
  .stat-pill::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: var(--faint); }
  .stat-pill:nth-child(1)::before { background: var(--seed); }
  .stat-pill:nth-child(2)::before { background: var(--synthetic); }
  .stat-pill:nth-child(3)::before { background: var(--rejected); }

  /* ---------- Browse controls ---------- */
  #controls { padding: 14px 18px; border-bottom: 1px solid var(--border); display: flex; flex-direction: column; gap: 10px; }
  .control-label {
    font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--faint);
  }
  .search-wrap { position: relative; }
  .search-icon { position: absolute; left: 10px; top: 50%; transform: translateY(-50%); width: 14px; height: 14px; color: var(--faint); pointer-events: none; }
  #search {
    width: 100%; padding: 7px 10px 7px 31px; border: 1px solid var(--border); border-radius: 8px;
    background: var(--bg); color: var(--text); font-size: 13px; outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  #search::placeholder { color: var(--faint); }
  #search:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
  .filter-row { display: flex; gap: 6px; flex-wrap: wrap; }
  .filter-btn {
    font-size: 11.5px; padding: 3.5px 10px; border-radius: 999px; border: 1px solid var(--border);
    background: var(--panel); color: var(--muted); cursor: pointer; user-select: none; font-weight: 500;
    transition: color 0.15s, border-color 0.15s, background 0.15s;
  }
  .filter-btn:hover { border-color: var(--border-strong); color: var(--text); }
  .filter-btn.active { background: var(--text); color: var(--bg); border-color: var(--text); }
  #fn-select {
    width: 100%; padding: 6.5px 9px; border: 1px solid var(--border); border-radius: 8px;
    background: var(--bg); color: var(--text); font-size: 12.5px; outline: none; cursor: pointer;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  #fn-select:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
  .quick-row { display: flex; gap: 8px; }
  #add-btn, #review-queue-btn, #export-btn {
    flex: 1; padding: 6.5px 10px; border-radius: 8px; font-size: 11.5px; font-weight: 600; cursor: pointer;
    border: 1px dashed var(--border-strong); background: transparent; color: var(--muted);
    transition: color 0.15s, border-color 0.15s, background 0.15s;
  }
  #add-btn:hover, #review-queue-btn:hover, #export-btn:hover { color: var(--accent); border-color: var(--accent); background: var(--accent-soft); }
  #export-btn { color: var(--muted); }
  #export-btn:hover { color: var(--success); border-color: var(--success); background: color-mix(in srgb, var(--success) 12%, transparent); }

  /* ---------- Generate view ---------- */
  .gen-page { max-width: 780px; margin: 0 auto; }
  .gen-page-head { margin-bottom: 20px; }
  .gen-page-head h2 { font-size: 20px; font-weight: 700; letter-spacing: -0.01em; margin: 0 0 4px; }
  .gen-page-head p { margin: 0; font-size: 13px; color: var(--muted); line-height: 1.6; }
  .gen-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px 22px; box-shadow: var(--shadow-sm); margin-bottom: 16px;
  }
  .gen-card-title {
    font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em;
    color: var(--faint); margin-bottom: 16px;
  }
  .gen-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
  .gen-grid label, .api-key-label {
    display: flex; flex-direction: column; gap: 5px;
    font-size: 11.5px; font-weight: 600; color: var(--muted);
  }
  .gen-grid select, .api-key-label input {
    padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; background: var(--bg);
    color: var(--text); font-size: 12.5px; width: 100%; outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .gen-grid select:focus, .api-key-label input:focus {
    border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft);
  }
  .api-key-label { margin-top: 16px; }
  .hint { font-weight: 400; font-size: 10.5px; color: var(--faint); }
  .gen-target-row { display: flex; align-items: flex-end; gap: 16px; flex-wrap: wrap; }
  .gen-field { display: flex; flex-direction: column; gap: 6px; }
  .gen-field > span { font-size: 11.5px; font-weight: 600; color: var(--muted); }
  #fn-select-gen {
    padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; background: var(--bg);
    color: var(--text); font-size: 12.5px; min-width: 240px; outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  #fn-select-gen:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
  #gen-count {
    width: 72px !important; padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px;
    background: var(--bg); color: var(--text); font-size: 12.5px; font-weight: 600; text-align: center; outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  #gen-count:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
  .gen-btn-wrap { margin-left: auto; }
  #gen-btn {
    display: flex; align-items: center; gap: 7px;
    padding: 9px 22px; border: none; border-radius: 9px; background: var(--accent); color: #fff;
    font-size: 13px; font-weight: 700; cursor: pointer; box-shadow: var(--shadow-sm);
    transition: background 0.15s, transform 0.05s;
  }
  #gen-btn:hover { background: var(--accent-strong); }
  #gen-btn:active { transform: translateY(1px); }
  #gen-btn:disabled { opacity: 0.5; cursor: default; }
  .gen-note { font-size: 12.5px; color: var(--muted); margin: 14px 0 0; }
  .gen-all-btn {
    margin-top: 14px; width: 100%; display: flex; align-items: center; justify-content: center; gap: 7px;
    padding: 10px 14px; border-radius: 9px; cursor: pointer;
    border: 1px dashed color-mix(in srgb, var(--accent) 55%, var(--border));
    background: var(--accent-soft); color: var(--accent);
    font-size: 12.5px; font-weight: 700; transition: background 0.15s, border-color 0.15s;
  }
  .gen-all-btn:hover { background: color-mix(in srgb, var(--accent) 14%, transparent); border-color: var(--accent); }
  .gen-all-btn:disabled { opacity: 0.5; cursor: default; }
  .gen-all-btn .count { font-weight: 800; }
  .gen-all-btn.batch {
    border-color: color-mix(in srgb, var(--synthetic) 55%, var(--border));
    background: color-mix(in srgb, var(--synthetic) 9%, transparent);
    color: var(--synthetic);
  }
  .gen-all-btn.batch:hover {
    border-color: var(--synthetic);
    background: color-mix(in srgb, var(--synthetic) 16%, transparent);
  }
  #batch-status { font-size: 12.5px; color: var(--muted); min-height: 18px; line-height: 1.5; margin-top: 2px; }
  #gen-status { font-size: 12.5px; color: var(--muted); min-height: 18px; line-height: 1.5; margin-top: 2px; }
  #review-cta {
    display: none; padding: 12px 14px; border-radius: 10px;
    background: var(--accent-soft); border: 1px solid color-mix(in srgb, var(--accent) 45%, transparent);
    font-size: 12.5px; color: var(--text); line-height: 1.5;
  }
  #review-cta button {
    margin-top: 10px; width: 100%; padding: 8px; border: none; border-radius: 8px;
    background: var(--accent); color: #fff; font-size: 12.5px; font-weight: 700; cursor: pointer;
  }
  #review-cta button:hover { background: var(--accent-strong); }

  /* ---------- Batch Jobs view ---------- */
  .batch-jobs-page { max-width: 900px; margin: 0 auto; padding: 40px 20px 80px; }
  .batch-jobs-page h2 { font-size: 20px; font-weight: 700; letter-spacing: -0.01em; margin: 0 0 4px; }
  .batch-jobs-page .page-sub { font-size: 13px; color: var(--muted); margin: 0 0 28px; line-height: 1.6; }
  .job-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 18px; box-shadow: var(--shadow-sm); margin-bottom: 12px;
    display: flex; gap: 14px; align-items: flex-start;
  }
  .job-status-icon {
    width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0; display: grid; place-items: center;
    font-size: 16px;
  }
  .job-status-icon.running { background: color-mix(in srgb, var(--accent) 14%, transparent); color: var(--accent); }
  .job-status-icon.done { background: color-mix(in srgb, var(--success) 14%, transparent); color: var(--success); }
  .job-status-icon.failed { background: color-mix(in srgb, var(--rejected) 14%, transparent); color: var(--rejected); }
  .job-body { flex: 1; min-width: 0; }
  .job-head { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-bottom: 6px; }
  .job-title { font-size: 13.5px; font-weight: 700; }
  .job-badge {
    font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
    padding: 2px 8px; border-radius: 999px;
  }
  .job-badge.running { background: var(--accent-soft); color: var(--accent); }
  .job-badge.done { background: color-mix(in srgb, var(--success) 12%, transparent); color: var(--success); }
  .job-badge.failed { background: color-mix(in srgb, var(--rejected) 12%, transparent); color: var(--rejected); }
  .job-meta { font-size: 11.5px; color: var(--muted); display: flex; gap: 16px; flex-wrap: wrap; align-items: center; }
  .job-meta span { display: inline-flex; align-items: center; gap: 3px; }
  .job-result { font-size: 12px; margin-top: 6px; }
  .job-error { font-size: 11.5px; color: var(--rejected); margin-top: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .job-actions { display: flex; gap: 6px; margin-top: 8px; }
  .job-actions button {
    font-size: 11.5px; padding: 4px 10px; border-radius: 7px; border: 1px solid var(--border);
    background: var(--panel); color: var(--text); cursor: pointer; font-weight: 600;
    transition: border-color 0.12s, background 0.12s;
  }
  .job-actions button:hover { border-color: var(--border-strong); background: var(--code-bg); }
  .job-actions button.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
  .job-actions button.primary:hover { background: var(--accent-strong); }

  /* ---------- Item list ---------- */
  #list { flex: 1; overflow-y: auto; padding: 0 12px 12px; background: var(--bg); }
  #selection-bar {
    margin: 0 0 6px; padding: 7px 10px; border-radius: 9px;
    background: var(--accent-soft); border: 1px solid color-mix(in srgb, var(--accent) 35%, transparent);
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    font-size: 12px; font-weight: 600; color: var(--text);
  }
  .selection-actions { display: flex; gap: 6px; }
  .selection-actions button {
    font-size: 11px; padding: 4px 9px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--panel); color: var(--text); cursor: pointer; font-weight: 600;
    transition: border-color 0.12s, background 0.12s;
  }
  .selection-actions button:hover { border-color: var(--border-strong); background: var(--code-bg); }
  .selection-actions button.primary { background: var(--accent); color: #fff; border-color: var(--accent); }
  .selection-actions button.primary:hover { background: var(--accent-strong); }
  .item-checkbox {
    width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); flex-shrink: 0; margin-top: 2px;
  }
  #list::-webkit-scrollbar, #main::-webkit-scrollbar { width: 10px; }
  #list::-webkit-scrollbar-thumb, #main::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 5px; border: 2px solid var(--bg); }
  .list-divider {
    font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.07em;
    color: var(--faint); padding: 12px 4px 6px;
  }
  .item {
    display: flex; gap: 8px; align-items: flex-start;
    padding: 9px 11px; border-radius: 9px; cursor: pointer; margin-bottom: 4px; font-size: 12.5px;
    background: var(--panel); border: 1px solid var(--border); box-shadow: var(--shadow-sm);
    transition: border-color 0.12s, box-shadow 0.12s;
  }
  .item:hover { border-color: var(--border-strong); box-shadow: var(--shadow-md); }
  .item.selected {
    background: color-mix(in srgb, var(--accent) 8%, var(--panel));
    border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent);
  }
  .item-preview { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-bottom: 2px; font-weight: 500; }
  .item-fns { font-size: 10.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .badge {
    display: inline-block; font-size: 9px; font-weight: 700; padding: 1.5px 6px; border-radius: 4px;
    margin-right: 6px; text-transform: uppercase; letter-spacing: 0.04em;
  }
  .badge-seed { background: color-mix(in srgb, var(--seed) 15%, transparent); color: var(--seed); }
  .badge-synthetic { background: color-mix(in srgb, var(--synthetic) 15%, transparent); color: var(--synthetic); }
  .badge-rejected { background: color-mix(in srgb, var(--rejected) 15%, transparent); color: var(--rejected); }
  .badge-manual { background: color-mix(in srgb, var(--manual) 15%, transparent); color: var(--manual); }
  .item.item-seed { border-left: 3px solid var(--seed); }
  .item.item-synthetic { border-left: 3px solid var(--synthetic); }
  .item.item-manual { border-left: 3px solid var(--manual); }
  .item.item-rejected { border-left: 3px solid var(--rejected); }
  .item.selected.item-seed, .item.selected.item-synthetic, .item.selected.item-manual, .item.selected.item-rejected { border-left-color: var(--accent); }
  .item-provenance { font-size: 10px; color: var(--muted); margin-top: 2px; opacity: 0.85; }

  /* ---------- Batch groups ---------- */
  .batch-group {
    border: 1px solid var(--border); border-radius: 10px; margin-bottom: 8px; overflow: hidden;
    background: var(--panel); box-shadow: var(--shadow-sm);
  }
  .batch-group.batch-new {
    border-color: var(--accent); box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 30%, transparent);
    animation: batch-pulse 1.8s ease-in-out 2;
  }
  .batch-group.batch-active {
    border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-soft);
    background: color-mix(in srgb, var(--accent) 4%, var(--panel));
  }
  .batch-filter-banner {
    padding: 8px 12px; background: var(--accent-soft); border: 1px solid color-mix(in srgb, var(--accent) 35%, transparent);
    border-radius: 8px; font-size: 12px; color: var(--text); margin-bottom: 8px;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
  }
  .batch-filter-banner button {
    font-size: 11px; padding: 3px 9px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--panel); color: var(--text); cursor: pointer; font-weight: 600; white-space: nowrap;
    transition: border-color 0.12s;
  }
  .batch-filter-banner button:hover { border-color: var(--border-strong); }
  @keyframes batch-pulse {
    0%, 100% { box-shadow: 0 0 0 2px color-mix(in srgb, var(--accent) 30%, transparent); }
    50% { box-shadow: 0 0 0 5px color-mix(in srgb, var(--accent) 12%, transparent); }
  }
  .batch-header { display: flex; align-items: center; gap: 9px; padding: 10px 12px; cursor: pointer; user-select: none; transition: background 0.12s; }
  .batch-header:hover { background: var(--code-bg); }
  .batch-toggle { font-size: 10px; color: var(--faint); width: 10px; flex-shrink: 0; transition: transform 0.15s; }
  .batch-toggle.expanded { transform: rotate(90deg); }
  .batch-main { flex: 1; min-width: 0; }
  .batch-title { font-size: 12.5px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .batch-title .fn-name { color: var(--synthetic); }
  .batch-meta { font-size: 10.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 1px; }
  .batch-counts { font-size: 10.5px; font-weight: 600; flex-shrink: 0; display: flex; gap: 8px; align-items: center; }
  .batch-count-kept { color: var(--success); }
  .batch-count-rejected { color: var(--rejected); }
  .batch-actions { display: flex; gap: 6px; padding: 0 12px 10px; flex-wrap: wrap; }
  .batch-mini-btn {
    font-size: 11px; padding: 4px 10px; border-radius: 7px; border: 1px solid var(--border);
    background: var(--panel); color: var(--text); cursor: pointer; font-weight: 600;
    transition: border-color 0.12s, background 0.12s;
  }
  .batch-mini-btn:hover { border-color: var(--border-strong); }
  .batch-mini-btn.accept { color: var(--success); border-color: color-mix(in srgb, var(--success) 45%, var(--border)); }
  .batch-mini-btn.accept:hover { background: color-mix(in srgb, var(--success) 10%, transparent); }
  .batch-mini-btn.reject { color: var(--rejected); border-color: color-mix(in srgb, var(--rejected) 45%, var(--border)); }
  .batch-mini-btn.reject:hover { background: color-mix(in srgb, var(--rejected) 10%, transparent); }
  .batch-mini-btn.review { color: var(--accent); border-color: color-mix(in srgb, var(--accent) 45%, var(--border)); }
  .batch-mini-btn.review:hover { background: var(--accent-soft); }
  .batch-mini-btn.filter-btn { color: var(--accent); border-color: color-mix(in srgb, var(--accent) 45%, var(--border)); }
  .batch-mini-btn.filter-btn:hover { background: var(--accent-soft); }
  .batch-items { padding: 2px 8px 8px; }
  .batch-items .item { margin-left: 4px; }

  /* ---------- Main / transcript ---------- */
  #main { flex: 1; overflow-y: auto; padding: 28px 40px 80px; }
  #empty-state { text-align: center; margin-top: 90px; color: var(--muted); }
  .empty-icon {
    width: 54px; height: 54px; margin: 0 auto 14px; border-radius: 16px; display: grid; place-items: center;
    background: var(--panel); border: 1px solid var(--border); color: var(--faint); box-shadow: var(--shadow-sm);
  }
  .empty-title { margin: 0 0 4px; font-size: 15px; font-weight: 600; color: var(--text); }
  .empty-sub { margin: 0 auto; font-size: 12.5px; max-width: 320px; line-height: 1.6; }
  #item-toolbar {
    position: sticky; top: 0; z-index: 4; display: flex; gap: 8px; margin-bottom: 16px;
    padding: 8px 10px; border-radius: 10px;
    background: color-mix(in srgb, var(--bg) 85%, transparent); backdrop-filter: blur(8px);
    max-width: 680px; margin-left: auto; margin-right: auto;
  }
  .toolbar-btn {
    font-size: 12px; padding: 7px 14px; border-radius: 8px; border: 1px solid var(--border);
    background: var(--panel); color: var(--text); cursor: pointer; font-weight: 600;
    transition: border-color 0.12s, background 0.12s, color 0.12s;
  }
  .toolbar-btn:hover { border-color: var(--border-strong); }
  .toolbar-btn.accept { color: var(--success); border-color: color-mix(in srgb, var(--success) 50%, var(--border)); background: color-mix(in srgb, var(--success) 7%, transparent); }
  .toolbar-btn.accept:hover { background: color-mix(in srgb, var(--success) 16%, transparent); }
  .toolbar-btn.reject { color: var(--rejected); border-color: color-mix(in srgb, var(--rejected) 50%, var(--border)); background: color-mix(in srgb, var(--rejected) 7%, transparent); }
  .toolbar-btn.reject:hover { background: color-mix(in srgb, var(--rejected) 16%, transparent); }
  .toolbar-btn.delete { color: var(--muted); }
  .toolbar-btn:disabled { opacity: 0.4; cursor: default; }
  #transcript-provenance {
    max-width: 680px; margin: 0 auto 16px; padding: 10px 14px; border-radius: 10px;
    background: var(--panel); border: 1px solid var(--border); box-shadow: var(--shadow-sm);
    font-size: 12px; color: var(--muted);
  }
  #transcript { max-width: 680px; margin: 0 auto; }
  .turn { margin-bottom: 12px; display: flex; }
  .turn.user { justify-content: flex-end; }
  .bubble { max-width: 82%; padding: 10px 14px; border-radius: 14px; font-size: 14px; line-height: 1.55; overflow-wrap: anywhere; }
  .turn.user .bubble {
    background: linear-gradient(135deg, var(--accent), var(--accent-strong)); color: #fff;
    border-bottom-right-radius: 4px; box-shadow: var(--shadow-sm);
  }
  .turn.assistant .bubble {
    background: var(--panel); border: 1px solid var(--border); border-bottom-left-radius: 4px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; white-space: pre-wrap;
    box-shadow: var(--shadow-sm);
  }
  .turn .fn-name {
    color: var(--accent); font-weight: 600; background: var(--accent-soft);
    border-radius: 5px; padding: 1px 6px; font-family: inherit;
  }
  .reject-banner {
    background: color-mix(in srgb, var(--rejected) 10%, transparent);
    border: 1px solid color-mix(in srgb, var(--rejected) 40%, transparent);
    color: var(--rejected); border-radius: 10px; padding: 12px 16px; font-size: 13px; margin-bottom: 20px; line-height: 1.5;
  }

  /* ---------- Manual builder ---------- */
  #builder { max-width: 680px; margin: 0 auto; }
  #builder h2 { font-size: 17px; letter-spacing: -0.01em; margin: 0 0 4px; }
  .builder-sub { color: var(--muted); font-size: 12.5px; margin: 0 0 16px; }
  .builder-step {
    display: flex; gap: 8px; align-items: flex-start; margin-bottom: 8px;
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 10px;
    box-shadow: var(--shadow-sm);
  }
  .builder-step input[type=text], .builder-step select, .builder-step textarea {
    padding: 7px 9px; border: 1px solid var(--border); border-radius: 7px; background: var(--bg);
    color: var(--text); font-size: 12.5px; outline: none; font-family: inherit;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .builder-step input[type=text]:focus, .builder-step select:focus, .builder-step textarea:focus {
    border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft);
  }
  .builder-step .step-user { flex: 2; }
  .builder-step .step-fn { flex: 1; }
  .builder-step .step-args { flex: 1.5; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
  .builder-step button {
    align-self: center; width: 26px; height: 26px; flex-shrink: 0; border-radius: 7px; border: 1px solid transparent;
    background: none; color: var(--faint); cursor: pointer; font-size: 13px; line-height: 1; transition: all 0.12s;
  }
  .builder-step button:hover {
    color: var(--rejected); border-color: color-mix(in srgb, var(--rejected) 40%, transparent);
    background: color-mix(in srgb, var(--rejected) 8%, transparent);
  }
  #builder-error { color: var(--rejected); font-size: 12.5px; margin: 8px 0; }
  #builder-save { background: var(--accent); border-color: var(--accent); color: #fff; }
  #builder-save:hover { background: var(--accent-strong); border-color: var(--accent-strong); }

  /* ---------- Review mode ---------- */
  #review-overlay {
    position: fixed; inset: 0; z-index: 50; display: none; align-items: center; justify-content: center; padding: 20px;
    background: color-mix(in srgb, var(--bg) 85%, transparent); backdrop-filter: blur(4px);
  }
  #review-card {
    width: 100%; max-width: 680px; max-height: 88vh; display: flex; flex-direction: column;
    background: var(--panel); border: 1px solid var(--border); border-radius: 16px; padding: 22px 26px;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.30);
  }
  #review-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
  #review-progress { font-size: 13px; color: var(--muted); font-weight: 600; }
  #review-close {
    width: 30px; height: 30px; border-radius: 8px; border: 1px solid var(--border); background: var(--panel);
    color: var(--muted); font-size: 16px; cursor: pointer; line-height: 1; transition: all 0.12s;
  }
  #review-close:hover { color: var(--text); border-color: var(--border-strong); }
  #review-body { overflow-y: auto; flex: 1; min-height: 0; margin-bottom: 18px; padding-right: 4px; }
  #review-controls { display: flex; gap: 10px; }
  .review-btn {
    flex: 1; padding: 12px; border-radius: 10px; border: none; font-size: 13.5px; font-weight: 700; cursor: pointer;
    transition: background 0.12s, transform 0.05s;
  }
  .review-btn:active { transform: translateY(1px); }
  .review-btn.accept { background: color-mix(in srgb, var(--success) 14%, transparent); color: var(--success); border: 1px solid color-mix(in srgb, var(--success) 55%, transparent); }
  .review-btn.accept:hover { background: color-mix(in srgb, var(--success) 24%, transparent); }
  .review-btn.reject { background: color-mix(in srgb, var(--rejected) 14%, transparent); color: var(--rejected); border: 1px solid color-mix(in srgb, var(--rejected) 55%, transparent); }
  .review-btn.reject:hover { background: color-mix(in srgb, var(--rejected) 24%, transparent); }
  .review-hint { text-align: center; font-size: 11px; color: var(--faint); margin-top: 10px; }
  .review-status-tag {
    display: inline-block; font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
    padding: 3px 8px; border-radius: 5px; margin-bottom: 12px;
  }
</style>
</head>
<body>
<nav id="navbar">
  <div class="nav-left">
    <div class="brand">
      <div class="brand-mark">B</div>
      <div class="brand-text">
        <h1>BankCo Dataset</h1>
        <p>Generate &amp; annotate</p>
      </div>
    </div>
    <div class="nav-tabs">
      <button class="nav-tab active" data-view="browse">Browse</button>
      <button class="nav-tab" data-view="generate">Generate</button>
      <button class="nav-tab" data-view="batch-jobs">Batch Jobs</button>
    </div>
  </div>
  <div id="stats"></div>
</nav>

<div id="app">
  <section id="view-browse">
    <aside id="sidebar">
      <div id="controls">
        <div class="control-label">Browse</div>
        <div class="search-wrap">
          <svg class="search-icon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="7" cy="7" r="4.5"/><path d="M10.5 10.5 14 14"/></svg>
          <input id="search" type="text" placeholder="Search user turns...">
        </div>
        <div class="filter-row" id="split-filters"></div>
        <div class="filter-row" id="source-filters"></div>
        <div class="filter-row" id="provider-filters"></div>
        <select id="fn-select"><option value="">All functions</option></select>
        <div class="quick-row">
          <button id="add-btn">+ Add manually</button>
          <button id="review-queue-btn">Review queue</button>
          <button id="export-btn">Export filtered</button>
        </div>
      </div>
      <div id="selection-bar" style="display:none">
        <span id="selection-count"></span>
        <div class="selection-actions">
          <button id="select-all-visible-btn">Select all visible</button>
          <button id="clear-selection-btn">Clear</button>
          <button id="export-selected-btn" class="primary">Export selected</button>
        </div>
      </div>
      <div id="list"></div>
    </aside>

    <main id="main">
      <div id="empty-state">
        <div class="empty-icon">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
        </div>
        <p class="empty-title">No conversation selected</p>
        <p class="empty-sub">Pick a conversation from the list to view and annotate it, or switch to Generate to create new examples.</p>
      </div>
      <div id="item-toolbar" style="display:none"></div>
      <div id="transcript-provenance" style="display:none"></div>
      <div id="transcript" style="display:none"></div>
      <div id="builder" style="display:none">
        <h2>Add a conversation</h2>
        <p class="builder-sub">Each step pairs a user utterance with the tool call the assistant should make.</p>
        <div id="builder-steps"></div>
        <button class="toolbar-btn" id="builder-add-step" style="margin-bottom:12px;">+ Add step</button>
        <div id="builder-error"></div>
        <div style="display:flex;gap:8px;">
          <button class="toolbar-btn" id="builder-save">Save conversation</button>
          <button class="toolbar-btn" id="builder-cancel">Cancel</button>
        </div>
      </div>
    </main>
  </section>

  <section id="view-generate">
    <div class="gen-page">
      <header class="gen-page-head">
        <h2>Generate new examples</h2>
        <p>Runs the generate &rarr; schema-validate &rarr; dedupe &rarr; judge pipeline for one function and appends the results to the dataset. Every click is a real, billed API call.</p>
      </header>

      <div class="gen-card">
        <div class="gen-card-title">Provider &amp; models</div>
        <div class="gen-grid">
          <label>Provider
            <select id="provider-select"></select>
          </label>
          <label>Generation model (cheap/fast)
            <select id="gen-model-select"></select>
          </label>
          <label>Judge model (stronger)
            <select id="judge-model-select"></select>
          </label>
        </div>
        <label class="api-key-label">API key
          <input id="api-key-input" type="password" placeholder="sk-... / sk-ant-... / AIza...">
          <span class="hint">Kept in this tab only — never saved to disk</span>
        </label>
      </div>

      <div class="gen-card">
        <div class="gen-card-title">What to generate</div>
        <div class="gen-target-row">
          <div class="gen-field">
            <span>Split</span>
            <div class="filter-row" id="split-filters-gen"></div>
          </div>
          <div class="gen-field">
            <span>Function</span>
            <select id="fn-select-gen"></select>
          </div>
          <div class="gen-field">
            <span>Count</span>
            <input id="gen-count" type="number" min="1" max="200" value="10">
          </div>
          <div class="gen-field gen-btn-wrap">
            <button id="gen-btn">
              <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 1.5v13M1.5 8h13"/></svg>
              Generate
            </button>
          </div>
        </div>
        <p class="gen-note" id="gen-target"></p>
        <button id="gen-all-btn" class="gen-all-btn">
          <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 1.5v13M1.5 8h13"/></svg>
          Generate <span class="count" id="gen-all-count">10</span> for each function
        </button>
        <button id="batch-btn" class="gen-all-btn batch">
          <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6.5"/><path d="M8 4.5V8l2.5 1.5"/></svg>
          Generate <span class="count" id="batch-count">10</span> for each function — Batch API (background)
        </button>
      </div>

      <div id="gen-status"></div>
      <div id="batch-status"></div>
      <div id="review-cta"></div>
    </div>
  </section>

  <section id="view-batch-jobs">
    <div class="batch-jobs-page">
      <h2>Batch Jobs</h2>
      <p class="page-sub">Jobs submitted via the Batch API run in the background. View status, results, and browse the generated batches when done.</p>
      <div id="batch-jobs-list"></div>
    </div>
  </section>
</div>
<div id="review-overlay">
  <div id="review-card">
    <div id="review-head">
      <span id="review-progress"></span>
      <button id="review-close" title="Exit review">&times;</button>
    </div>
    <div id="review-body"></div>
    <div id="review-controls">
      <button class="review-btn reject" id="review-reject-btn">Reject <span style="opacity:0.6;font-weight:400;">(r)</span></button>
      <button class="review-btn accept" id="review-accept-btn">Accept <span style="opacity:0.6;font-weight:400;">(a)</span></button>
    </div>
    <div class="review-hint">Keyboard: A = accept, R = reject, &rarr; = skip, Esc = exit</div>
  </div>
</div>
<script>
let DATA = { records: [], rejected: [] };
let ITEMS = [];
let state = { split: 'train', source: 'all', fn: '', query: '', batchFilter: '', provider: 'all' };
let selectedIndex = null;
let currentPool = [];
const expandedBatches = new Set();
let highlightBatchId = null;
const selectedItems = new Set();

function timeAgo(iso) {
  if (!iso) return '';
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return '';
  const diffSec = Math.max(0, Math.floor((Date.now() - then) / 1000));
  if (diffSec < 60) return 'just now';
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDay = Math.floor(diffHr / 24);
  return `${diffDay}d ago`;
}

function allItems() {
  const items = DATA.records.map((r, i) => ({ ...r, kind: 'kept', _id: 'k' + i }));
  const rejected = DATA.rejected.map((r, i) => ({ ...r, kind: 'rejected', source: 'rejected', _id: 'r' + i }));
  return items.concat(rejected);
}

function functionCounts() {
  const counts = {};
  ITEMS.forEach(it => it.functions.forEach(f => { counts[f] = (counts[f] || 0) + 1; }));
  return counts;
}

async function loadState() {
  const [trainRes, testRes] = await Promise.all([
    fetch('/api/state?split=train'), fetch('/api/state?split=test')
  ]);
  const train = await trainRes.json();
  const test = await testRes.json();
  DATA = {
    records: train.records.concat(test.records),
    rejected: train.rejected.concat(test.rejected),
  };
  ITEMS = allItems();
  render();
}

function renderStats() {
  const nSeed = DATA.records.filter(r => r.source === 'seed').length;
  const nSynth = DATA.records.filter(r => r.source === 'synthetic').length;
  const nRej = DATA.rejected.length;
  document.getElementById('stats').innerHTML = `
    <span class="stat-pill">${nSeed} seed</span>
    <span class="stat-pill">${nSynth} synthetic</span>
    <span class="stat-pill">${nRej} rejected</span>
  `;
}

function renderFilterButtons(containerId, options, key) {
  const el = document.getElementById(containerId);
  el.innerHTML = options.map(([value, label]) =>
    `<button class="filter-btn${state[key] === value ? ' active' : ''}" data-key="${key}" data-value="${value}">${label}</button>`
  ).join('');
  el.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      state[btn.dataset.key] = btn.dataset.value;
      render();
    });
  });
}

function populateFnSelect() {
  const sel = document.getElementById('fn-select');
  const current = sel.value;
  const counts = functionCounts();
  const names = Object.keys(counts).sort();
  sel.innerHTML = '<option value="">All functions</option>' +
    names.map(f => `<option value="${f}">${f} (${counts[f]})</option>`).join('');
  sel.value = current;

  const genSel = document.getElementById('fn-select-gen');
  genSel.innerHTML = names.map(f => `<option value="${f}">${f} (${counts[f]})</option>`).join('');
  if (names.includes(state.fn)) genSel.value = state.fn;
  else if (names.length) genSel.value = names[0];
}

function badgeFor(item) {
  if (item.kind === 'rejected') return '<span class="badge badge-rejected">rejected</span>';
  if (item.source === 'seed') return '<span class="badge badge-seed">seed</span>';
  if (item.source === 'manual') return '<span class="badge badge-manual">manual</span>';
  return '<span class="badge badge-synthetic">synthetic</span>';
}

function provenanceClass(item) {
  if (item.kind === 'rejected') return 'item-rejected';
  if (item.source === 'seed') return 'item-seed';
  if (item.source === 'manual') return 'item-manual';
  return 'item-synthetic';
}

// One-line "how was this made" summary, shown under the preview text for
// synthetic items so provenance is visible without opening the item.
function provenanceLineFor(item) {
  if (item.source !== 'synthetic' || !item.gen_model) return '';
  let text = escapeHtml(item.gen_model);
  if (item.judge_model && item.judge_model !== item.gen_model) {
    text += ' &rarr; ' + escapeHtml(item.judge_model);
  }
  const when = timeAgo(item.generated_at);
  return `<div class="item-provenance">${text}${when ? ' &middot; ' + when : ''}</div>`;
}

function escapeHtml(s) {
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

function filterItems() {
  return ITEMS.filter(it => {
    if (state.split !== 'all' && it.split !== state.split) return false;
    if (state.source !== 'all') {
      if (state.source === 'rejected' && it.kind !== 'rejected') return false;
      if (state.source !== 'rejected' && (it.kind === 'rejected' || it.source !== state.source)) return false;
    }
    if (state.fn && !it.functions.includes(state.fn)) return false;
    if (state.batchFilter && it.batch_id !== state.batchFilter) return false;
    if (state.provider !== 'all') {
      const p = it.provider || 'seed';
      if (p !== state.provider) return false;
    }
    if (state.query) {
      const q = state.query.toLowerCase();
      const hay = it.user_turns.join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function itemRowHtml(it) {
  const preview = it.user_turns[0] || '(no user turn)';
  const fns = it.functions.filter(f => !['greeting','goodbye','thank_you'].includes(f));
  return `<div class="item ${provenanceClass(it)}" data-idx="${it.__poolIdx}" data-id="${it._id}">
    <input type="checkbox" class="item-checkbox" data-id="${it._id}" ${selectedItems.has(it._id) ? 'checked' : ''}>
    <div style="flex:1;min-width:0">
      <div class="item-preview">${badgeFor(it)}${escapeHtml(preview)}</div>
      <div class="item-fns">${fns.join(', ') || '(dialogue control only)'}</div>
      ${provenanceLineFor(it)}
    </div>
  </div>`;
}

function batchGroupHtml(batchId, group) {
  const meta = group.meta;
  const expanded = expandedBatches.has(batchId);
  const isNew = batchId === highlightBatchId;
  const isActive = batchId === state.batchFilter;
  const nKept = group.kept.length;
  const nRejected = group.rejected.length;
  const when = timeAgo(meta.generated_at);
  const dateText = meta.generated_at
    ? new Date(meta.generated_at).toLocaleString(undefined, { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' })
    : '';
  const modelsStr = meta.judge_model && meta.judge_model !== meta.gen_model
    ? `${escapeHtml(meta.gen_model || '?')} &rarr; ${escapeHtml(meta.judge_model)}`
    : escapeHtml(meta.gen_model || meta.provider || '');
  let actions = `<button class="batch-mini-btn review" data-batch="${batchId}" data-action="review">Review</button>`;
  actions += `<button class="batch-mini-btn" data-batch="${batchId}" data-action="select-all">Select all</button>`;
  if (state.batchFilter !== batchId) {
    actions += `<button class="batch-mini-btn filter-btn" data-batch="${batchId}" data-action="isolate">Isolate</button>`;
  }
  if (nRejected > 0) {
    actions += `<button class="batch-mini-btn accept" data-batch="${batchId}" data-action="accept-all">Accept all (${nRejected})</button>`;
  }
  if (nKept > 0) {
    actions += `<button class="batch-mini-btn reject" data-batch="${batchId}" data-action="reject-all">Reject all (${nKept})</button>`;
  }
  const itemsHtml = expanded
    ? `<div class="batch-items">${group.kept.concat(group.rejected).map(itemRowHtml).join('')}</div>`
    : '';
  return `<div class="batch-group${isNew ? ' batch-new' : ''}${isActive ? ' batch-active' : ''}" data-batch-group="${batchId}">
    <div class="batch-header" data-batch-toggle="${batchId}">
      <span class="batch-toggle${expanded ? ' expanded' : ''}">&#9656;</span>
      <div class="batch-main">
        <div class="batch-title"><span class="fn-name">${escapeHtml(meta.gen_function_name || 'unknown')}</span> &middot; ${modelsStr}</div>
        <div class="batch-meta">${dateText ? dateText + ' &middot; ' : ''}${when} &middot; ${escapeHtml(meta.provider || '')}</div>
      </div>
      <div class="batch-counts">
        <span class="batch-count-kept">${nKept} kept</span>
        <span class="batch-count-rejected">${nRejected} rejected</span>
      </div>
    </div>
    ${expanded ? `<div class="batch-actions">${actions}</div>` : ''}
    ${itemsHtml}
  </div>`;
}

function renderList() {
  currentPool = filterItems();
  currentPool.forEach((it, idx) => { it.__poolIdx = idx; });
  const listEl = document.getElementById('list');
  if (currentPool.length === 0) {
    listEl.innerHTML = '<div style="padding:16px;color:var(--muted);font-size:13px;">No conversations match these filters</div>';
    return;
  }

  const batches = new Map();
  const ungrouped = [];
  currentPool.forEach(it => {
    if (it.batch_id) {
      if (!batches.has(it.batch_id)) batches.set(it.batch_id, { meta: it, kept: [], rejected: [] });
      const group = batches.get(it.batch_id);
      if (it.kind === 'rejected') group.rejected.push(it); else group.kept.push(it);
    } else {
      ungrouped.push(it);
    }
  });
  const batchEntries = [...batches.entries()].sort(
    (a, b) => (b[1].meta.generated_at || '').localeCompare(a[1].meta.generated_at || '')
  );

  let html = '';
  if (state.batchFilter) {
    const filterMeta = currentPool.find(it => it.batch_id === state.batchFilter);
    const label = filterMeta
      ? `${escapeHtml(filterMeta.gen_function_name || '')} &middot; ${escapeHtml(filterMeta.gen_model || '')} &middot; ${timeAgo(filterMeta.generated_at)}`
      : escapeHtml(state.batchFilter);
    html += `<div class="batch-filter-banner">Showing: ${label} <button id="clear-batch-filter">Show all</button></div>`;
  }
  if (batchEntries.length) {
    html += '<div class="list-divider">Generation batches</div>';
    html += batchEntries.map(([id, group]) => batchGroupHtml(id, group)).join('');
  }
  if (batchEntries.length && ungrouped.length) {
    html += '<div class="list-divider">Other conversations</div>';
  }
  html += ungrouped.map(itemRowHtml).join('');

  listEl.innerHTML = html;

  listEl.querySelectorAll('[data-batch-toggle]').forEach(headerEl => {
    headerEl.addEventListener('click', () => {
      const id = headerEl.dataset.batchToggle;
      if (state.batchFilter && id === state.batchFilter) return;
      if (expandedBatches.has(id)) expandedBatches.delete(id); else expandedBatches.add(id);
      if (highlightBatchId === id) highlightBatchId = null;
      renderList();
    });
  });
  listEl.querySelectorAll('[data-action]').forEach(btnEl => {
    btnEl.addEventListener('click', (e) => {
      e.stopPropagation();
      const id = btnEl.dataset.batch;
      const group = batches.get(id);
      if (btnEl.dataset.action === 'review') {
        highlightBatchId = null;
        startReview(group.kept.concat(group.rejected), `Batch: ${group.meta.gen_function_name || ''}`);
      } else if (btnEl.dataset.action === 'accept-all') {
        batchBulkAction(group.rejected, 'accept');
      } else if (btnEl.dataset.action === 'reject-all') {
        batchBulkAction(group.kept, 'reject');
      } else if (btnEl.dataset.action === 'select-all') {
        const items = group.kept.concat(group.rejected);
        items.forEach(it => selectedItems.add(it._id));
        updateSelectionBar();
        renderList();
      } else if (btnEl.dataset.action === 'isolate') {
        state.batchFilter = id;
        expandedBatches.add(id);
        highlightBatchId = null;
        render();
      }
    });
  });
  listEl.querySelectorAll('.item').forEach(el => {
    el.addEventListener('click', (e) => {
      if (e.target.tagName === 'INPUT') return;
      selectedIndex = parseInt(el.dataset.idx, 10);
      renderTranscript();
      listEl.querySelectorAll('.item').forEach(e => e.classList.remove('selected'));
      el.classList.add('selected');
    });
  });
  // Checkbox toggle
  listEl.querySelectorAll('.item-checkbox').forEach(cb => {
    cb.addEventListener('change', () => {
      if (cb.checked) selectedItems.add(cb.dataset.id);
      else selectedItems.delete(cb.dataset.id);
      updateSelectionBar();
    });
  });
  const clearBtn = document.getElementById('clear-batch-filter');
  if (clearBtn) clearBtn.addEventListener('click', () => { state.batchFilter = ''; render(); });
  updateSelectionBar();
}

function updateSelectionBar() {
  const bar = document.getElementById('selection-bar');
  const countEl = document.getElementById('selection-count');
  bar.style.display = selectedItems.size ? 'flex' : 'none';
  countEl.textContent = `${selectedItems.size} selected`;
}

document.getElementById('select-all-visible-btn').addEventListener('click', () => {
  filterItems().forEach(it => selectedItems.add(it._id));
  renderList();
});
document.getElementById('clear-selection-btn').addEventListener('click', () => {
  selectedItems.clear();
  renderList();
});
document.getElementById('export-selected-btn').addEventListener('click', () => {
  const items = ITEMS.filter(it => selectedItems.has(it._id));
  if (!items.length) return alert('No items selected.');
  const lines = items.map(it => JSON.stringify({ messages: it.messages, tools: _TOOLS }));
  const blob = new Blob([lines.join('\\n') + '\\n'], { type: 'application/jsonl' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'selected_export.jsonl';
  a.click();
  URL.revokeObjectURL(url);
});

// Bulk accept/reject for a whole batch. Removals shift subsequent same-file
// row indices down by one, so we process from the highest index to the
// lowest — that way indices we haven't processed yet stay valid.
async function batchBulkAction(items, kind) {
  const sorted = [...items].sort((a, b) => b.index - a.index);
  for (const it of sorted) {
    if (kind === 'accept') {
      await fetch('/api/accept', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ split: it.split, index: it.index }),
      });
    } else {
      await fetch('/api/reject', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ split: it.split, index: it.index, reason: 'Batch-rejected' }),
      });
    }
  }
  await loadState();
}

async function performItemAction(url, body, confirmMsg) {
  if (confirmMsg && !confirm(confirmMsg)) return;
  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      alert('Error: ' + (data.detail || 'unknown error'));
      return;
    }
    await loadState();
  } catch (e) {
    alert('Error: ' + e.message);
  }
}

function renderToolbar(item) {
  const toolbarEl = document.getElementById('item-toolbar');
  toolbarEl.style.display = 'flex';
  if (item.kind === 'rejected') {
    toolbarEl.innerHTML = `
      <button class="toolbar-btn accept" id="accept-btn">Accept</button>
      <button class="toolbar-btn delete" id="delete-btn">Delete</button>
    `;
    document.getElementById('accept-btn').addEventListener('click', () =>
      performItemAction('/api/accept', { split: item.split, index: item.index }));
    document.getElementById('delete-btn').addEventListener('click', () =>
      performItemAction('/api/delete', { split: item.split, index: item.index, kind: 'rejected' },
        'Permanently delete this rejected example?'));
  } else {
    toolbarEl.innerHTML = `
      <button class="toolbar-btn reject" id="reject-btn">Reject</button>
      <button class="toolbar-btn delete" id="delete-btn">Delete</button>
    `;
    document.getElementById('reject-btn').addEventListener('click', () => {
      const reason = prompt('Reason for rejecting (optional):', '') || 'Manually rejected';
      performItemAction('/api/reject', { split: item.split, index: item.index, reason });
    });
    document.getElementById('delete-btn').addEventListener('click', () =>
      performItemAction('/api/delete', { split: item.split, index: item.index, kind: 'kept' },
        'Permanently delete this conversation?'));
  }
}

function renderTranscript() {
  const item = currentPool[selectedIndex];
  const emptyEl = document.getElementById('empty-state');
  const transcriptEl = document.getElementById('transcript');
  const provEl = document.getElementById('transcript-provenance');
  const toolbarEl = document.getElementById('item-toolbar');
  const builderEl = document.getElementById('builder');
  builderEl.style.display = 'none';
  if (!item) {
    emptyEl.style.display = 'block'; transcriptEl.style.display = 'none'; toolbarEl.style.display = 'none';
    provEl.style.display = 'none';
    return;
  }
  emptyEl.style.display = 'none';
  transcriptEl.style.display = 'block';
  renderToolbar(item);

  if (item.source === 'synthetic' && item.gen_model) {
    const when = timeAgo(item.generated_at);
    let text = `<b>${escapeHtml(item.gen_function_name || '')}</b> generated by <b>${escapeHtml(item.gen_model)}</b>`;
    if (item.judge_model && item.judge_model !== item.gen_model) text += `, judged by <b>${escapeHtml(item.judge_model)}</b>`;
    if (item.provider) text += ` via ${escapeHtml(item.provider)}`;
    if (when) text += ` &middot; ${when}`;
    const whenAbs = item.generated_at ? new Date(item.generated_at).toLocaleString(undefined, { month:'short', day:'numeric', hour:'2-digit', minute:'2-digit' }) : '';
    if (whenAbs) text += ` &middot; ${whenAbs}`;
    provEl.innerHTML = text;
    provEl.style.display = 'block';
  } else if (item.source === 'seed') {
    provEl.innerHTML = 'Hand-written seed conversation.';
    provEl.style.display = 'block';
  } else if (item.source === 'manual') {
    provEl.innerHTML = 'Manually added or approved by a human reviewer.';
    provEl.style.display = 'block';
  } else {
    provEl.style.display = 'none';
  }

  let html = '';
  if (item.kind === 'rejected') {
    html += `<div class="reject-banner"><b>${item.stage}</b> rejection: ${escapeHtml(item.reason)}</div>`;
  }
  for (const m of item.messages) {
    if (m.role === 'system') continue;
    if (m.role === 'user') {
      html += `<div class="turn user"><div class="bubble">${escapeHtml(m.content)}</div></div>`;
    } else if (m.role === 'assistant') {
      const fn = m.tool_calls[0].function;
      const argsStr = JSON.stringify(fn.arguments).replace(/,"/g, ', "').replace(/":/g, '": ');
      html += `<div class="turn assistant"><div class="bubble"><span class="fn-name">${fn.name}</span>(${escapeHtml(argsStr)})</div></div>`;
    }
  }
  transcriptEl.innerHTML = html;
}

function render() {
  renderStats();
  populateFnSelect();
  renderFilterButtons('split-filters', [['train','Train'],['test','Test'],['all','All splits']], 'split');
  renderFilterButtons('source-filters', [['all','All'],['seed','Seed'],['synthetic','Synthetic'],['rejected','Rejected']], 'source');
  renderFilterButtons('provider-filters', [['all','All'],['openai','OpenAI'],['gemini','Gemini'],['seed','Seed']], 'provider');
  renderFilterButtons('split-filters-gen', [['train','Train'],['test','Test']], 'split');
  renderList();
  renderGenTarget();
  selectedIndex = null;
  renderTranscript();
}

document.getElementById('search').addEventListener('input', (e) => {
  state.query = e.target.value;
  renderList();
});
document.getElementById('fn-select').addEventListener('change', (e) => {
  state.fn = e.target.value;
  renderList();
});

// Export filtered data
document.getElementById('export-btn').addEventListener('click', () => {
  const params = new URLSearchParams({ split: state.split });
  if (state.source !== 'all') params.set('source', state.source);
  if (state.fn) params.set('fn', state.fn);
  if (state.provider !== 'all') params.set('provider', state.provider);
  if (state.batchFilter) params.set('batch', state.batchFilter);
  if (state.query) params.set('q', state.query);
  window.open(`/api/export?${params.toString()}`, '_blank');
});

// --- View switching (navbar tabs) ---
function switchView(name) {
  if (name !== 'batch-jobs') stopBatchJobsPoll();
  document.querySelectorAll('.nav-tab').forEach(b => b.classList.toggle('active', b.dataset.view === name));
  document.getElementById('view-browse').style.display = name === 'browse' ? 'flex' : 'none';
  document.getElementById('view-generate').style.display = name === 'generate' ? 'block' : 'none';
  document.getElementById('view-batch-jobs').style.display = name === 'batch-jobs' ? 'block' : 'none';
  if (name === 'batch-jobs') renderBatchJobs();
}
document.querySelectorAll('.nav-tab').forEach(btn => {
  btn.addEventListener('click', () => switchView(btn.dataset.view));
});

// --- Generate view: function picker + live summary line ---
function renderGenTarget() {
  const el = document.getElementById('gen-target');
  if (!el) return;
  const fnSel = document.getElementById('fn-select-gen');
  const fn = fnSel && fnSel.value ? fnSel.value : 'a function (pick one)';
  const split = state.split === 'all' ? 'train or test' : state.split;
  const count = parseInt(document.getElementById('gen-count').value, 10) || 10;
  el.innerHTML = `Will generate <b>${count}</b> <b>${escapeHtml(fn)}</b> examples for the <b>${split}</b> split and append them to the dataset.`;
}
document.getElementById('fn-select-gen').addEventListener('change', renderGenTarget);
document.getElementById('gen-count').addEventListener('input', () => {
  const v = document.getElementById('gen-count').value || '10';
  document.getElementById('gen-all-count').textContent = v;
  document.getElementById('batch-count').textContent = v;
  renderGenTarget();
});

document.getElementById('gen-all-btn').addEventListener('click', async () => {
  const statusEl = document.getElementById('gen-status');
  const btn = document.getElementById('gen-all-btn');
  const singleBtn = document.getElementById('gen-btn');
  if (state.split === 'all') {
    statusEl.textContent = 'Pick Train or Test (not "All splits") first.';
    return;
  }
  const apiKey = document.getElementById('api-key-input').value;
  if (!apiKey) {
    statusEl.textContent = 'Enter an API key for the selected provider first.';
    return;
  }
  const count = parseInt(document.getElementById('gen-count').value, 10) || 10;
  const funcs = ALL_FUNCTIONS;
  if (!funcs.length) {
    statusEl.textContent = 'No functions loaded yet — try again in a moment.';
    return;
  }
  const total = count * funcs.length;
  if (!confirm(`Generate ${count} examples for each of the ${funcs.length} functions (${total} examples, real billed API calls)?`)) return;
  const provider = document.getElementById('provider-select').value;
  const genModel = document.getElementById('gen-model-select').value;
  const judgeModel = document.getElementById('judge-model-select').value;
  btn.disabled = true;
  singleBtn.disabled = true;
  let keptTotal = 0, rejectedTotal = 0, failed = 0;
  const batchIds = [];
  try {
    for (let i = 0; i < funcs.length; i++) {
      const fn = funcs[i];
      statusEl.textContent = `Generating ${count} for ${fn} (${i + 1}/${funcs.length}) via ${provider}...`;
      try {
        const res = await fetch('/api/generate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            split: state.split, function_name: fn, count,
            provider, api_key: apiKey, gen_model: genModel, judge_model: judgeModel,
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'unknown error');
        keptTotal += data.kept_count;
        rejectedTotal += data.rejected_count;
        if (data.batch_id) {
          batchIds.push(data.batch_id);
          expandedBatches.add(data.batch_id);
        }
      } catch (e) {
        failed += 1;
        statusEl.textContent = `Error on ${fn}: ${e.message} — continuing with the rest...`;
      }
    }
    statusEl.textContent = failed
      ? `Done with ${failed} failure(s): ${keptTotal} kept, ${rejectedTotal} rejected across ${funcs.length} functions.`
      : `Done: ${keptTotal} kept, ${rejectedTotal} rejected across ${funcs.length} functions.`;
    await loadState();
    if (batchIds.length) {
      highlightBatchId = batchIds[batchIds.length - 1];
      switchView('browse');
    }
  } finally {
    btn.disabled = false;
    singleBtn.disabled = false;
  }
});

// --- Batch API generation (OpenAI / Anthropic): background job + polling ---
document.getElementById('batch-btn').addEventListener('click', async () => {
  const statusEl = document.getElementById('batch-status');
  if (state.split === 'all') {
    statusEl.textContent = 'Pick Train or Test (not "All splits") first.';
    return;
  }
  const apiKey = document.getElementById('api-key-input').value;
  if (!apiKey) {
    statusEl.textContent = 'Enter an API key for the selected provider first.';
    return;
  }
  const provider = document.getElementById('provider-select').value;
  if (!ALL_FUNCTIONS.length) {
    statusEl.textContent = 'No functions loaded yet — try again in a moment.';
    return;
  }
  const count = parseInt(document.getElementById('gen-count').value, 10) || 10;
  const total = count * ALL_FUNCTIONS.length;
  if (!confirm(`Submit a batch: ${count} examples for each of the ${ALL_FUNCTIONS.length} functions (${total} total, ~50% cheaper via the provider Batch API, runs in the background)?`)) return;
  const btn = document.getElementById('batch-btn');
  btn.disabled = true;
  statusEl.textContent = 'Submitting batch...';
  try {
    const res = await fetch('/api/batch-generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        split: state.split, count, provider, api_key: apiKey,
        gen_model: document.getElementById('gen-model-select').value,
        judge_model: document.getElementById('judge-model-select').value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      statusEl.textContent = 'Error: ' + (data.detail || 'unknown error');
      btn.disabled = false;
      return;
    }
    statusEl.textContent = `Batch submitted (${provider}). It runs in the background — you can keep browsing; I'll update this line as it progresses.`;
    pollBatchJob(data.job_id);
  } catch (e) {
    statusEl.textContent = 'Error: ' + e.message;
    btn.disabled = false;
  }
});

function pollBatchJob(jobId) {
  const statusEl = document.getElementById('batch-status');
  const btn = document.getElementById('batch-btn');
  fetch(`/api/batch-status/${jobId}`)
    .then(r => r.json())
    .then(job => {
      if (job.status === 'failed') {
        statusEl.textContent = 'Batch failed: ' + (job.error || 'unknown error');
        btn.disabled = false;
        return;
      }
      if (job.status === 'done' || job.status === 'partial') {
        const extra = job.status === 'partial' ? ` (${Object.keys(job.functions_errors || {}).length} functions skipped)` : '';
        statusEl.textContent = `Batch done: ${job.kept_count} kept, ${job.rejected_count} rejected.${extra}`;
        btn.disabled = false;
        loadState();
        if (document.getElementById('view-batch-jobs').style.display !== 'block') {
          switchView('browse');
        }
        return;
      }
      const label = job.stage === 'generating' ? 'generation in progress (provider-side)'
        : job.stage === 'validating' ? 'validating + deduping locally'
        : job.stage === 'judging' ? 'judge batch in progress'
        : job.stage === 'writing' ? 'writing results to disk'
        : 'queued';
      statusEl.textContent = `Batch running — ${label}. Next check in ~10s.`;
      setTimeout(() => pollBatchJob(jobId), 10000);
    })
    .catch(() => setTimeout(() => pollBatchJob(jobId), 10000));
}

// --- Batch Jobs tab: render all past & present jobs, auto-refresh ---
let batchJobsTimer = null;

function renderBatchJobs() {
  fetch('/api/batch-jobs')
    .then(r => r.json())
    .then(jobs => {
      const el = document.getElementById('batch-jobs-list');
      if (!el) return;
      if (!jobs || jobs.length === 0) {
        el.innerHTML = '<div style="text-align:center;padding:50px 0;color:var(--muted);">No batch jobs yet — submit one from the Generate tab.</div>';
        stopBatchJobsPoll();
        return;
      }
      const hasRunning = jobs.some(j => j.status === 'running');
      const sorted = [...jobs].sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''));

      el.innerHTML = sorted.map(j => {
        const icon = j.status === 'done' ? '✓' : j.status === 'partial' ? '⚠' : j.status === 'failed' ? '✕' : '⟳';
        const cls = j.status === 'partial' ? 'failed' : j.status;  // use warning-ish styling for partial
        const when = timeAgo(j.created_at);
        const kept = j.kept_count != null ? j.kept_count : '-';
        const rejected = j.rejected_count != null ? j.rejected_count : '-';

        let result = '';
        if (j.status === 'done') {
          result = `<div class="job-result"><b>${kept}</b> kept &nbsp; <b>${rejected}</b> rejected &nbsp; &mdash; ${j.count} per fn &times; ${j.split}</div>`;
        } else if (j.status === 'running') {
          result = `<div class="job-result" style="color:var(--muted)">Stage: <b>${escapeHtml(j.stage || 'queued')}</b> &nbsp; &mdash; ${j.count} per fn &times; ${j.split}</div>`;
        }

        let error = '';
        if (j.status === 'failed' && j.error) {
          error = `<div class="job-error">${escapeHtml(j.error)}</div>`;
        }

        let actions = '';
        if (j.status === 'done') {
          actions = `<button onclick="switchView('browse'); loadState();" class="primary">View in Browse</button>`;
        }

        return `<div class="job-card">
          <div class="job-status-icon ${cls}">${icon}</div>
          <div class="job-body">
            <div class="job-head">
              <span class="job-title">${escapeHtml(j.provider)} &rarr; ${escapeHtml(j.gen_model)}</span>
              <span class="job-badge ${cls}">${cls}</span>
            </div>
            <div class="job-meta">
              <span>${escapeHtml(j.gen_model)} / ${escapeHtml(j.judge_model)}</span>
              ${when ? `<span>${when}</span>` : ''}
            </div>
            ${result}
            ${error}
            <div class="job-actions">${actions}</div>
          </div>
        </div>`;
      }).join('');

      if (hasRunning) startBatchJobsPoll();
      else stopBatchJobsPoll();
    });
}

function startBatchJobsPoll() {
  stopBatchJobsPoll();
  batchJobsTimer = setInterval(renderBatchJobs, 10000);
}

function stopBatchJobsPoll() {
  if (batchJobsTimer) { clearInterval(batchJobsTimer); batchJobsTimer = null; }
}

// --- Provider / API key / model settings ---
// Settings (including the API key) live only in sessionStorage: cleared
// when the tab/browser closes, never written to disk, never sent anywhere
// except as part of a /api/generate request you trigger yourself.
const SETTINGS_KEY = 'bankco_datagen_settings';
let PROVIDERS_INFO = { providers: ['openai'], models: {}, defaults: {} };

function loadSettings() {
  try {
    return JSON.parse(sessionStorage.getItem(SETTINGS_KEY) || '{}');
  } catch { return {}; }
}
function saveSettings(settings) {
  sessionStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
}
function currentSettings() {
  return {
    provider: document.getElementById('provider-select').value,
    apiKeys: loadSettings().apiKeys || {},
    genModel: document.getElementById('gen-model-select').value,
    judgeModel: document.getElementById('judge-model-select').value,
  };
}

function populateModelSelect(selectEl, models, selected) {
  selectEl.innerHTML = models.map(m => `<option value="${m}">${m}</option>`).join('');
  if (models.includes(selected)) selectEl.value = selected;
}

function onProviderChange() {
  const provider = document.getElementById('provider-select').value;
  const models = PROVIDERS_INFO.models[provider] || [];
  const defaults = PROVIDERS_INFO.defaults[provider] || {};
  populateModelSelect(document.getElementById('gen-model-select'), models, defaults.gen);
  populateModelSelect(document.getElementById('judge-model-select'), models, defaults.judge);

  const saved = loadSettings();
  const apiKeyInput = document.getElementById('api-key-input');
  apiKeyInput.value = (saved.apiKeys && saved.apiKeys[provider]) || '';
}

async function initProviders() {
  const res = await fetch('/api/providers');
  PROVIDERS_INFO = await res.json();

  const saved = loadSettings();
  const providerSelect = document.getElementById('provider-select');
  providerSelect.innerHTML = PROVIDERS_INFO.providers.map(p => `<option value="${p}">${p}</option>`).join('');
  if (saved.provider && PROVIDERS_INFO.providers.includes(saved.provider)) {
    providerSelect.value = saved.provider;
  }
  onProviderChange();
  if (saved.genModel) document.getElementById('gen-model-select').value = saved.genModel;
  if (saved.judgeModel) document.getElementById('judge-model-select').value = saved.judgeModel;

  providerSelect.addEventListener('change', () => { onProviderChange(); persistSettings(); });
  document.getElementById('gen-model-select').addEventListener('change', persistSettings);
  document.getElementById('judge-model-select').addEventListener('change', persistSettings);
  document.getElementById('api-key-input').addEventListener('input', persistSettings);
}

function persistSettings() {
  const provider = document.getElementById('provider-select').value;
  const apiKey = document.getElementById('api-key-input').value;
  const prev = loadSettings();
  const apiKeys = { ...(prev.apiKeys || {}), [provider]: apiKey };
  saveSettings({
    provider,
    apiKeys,
    genModel: document.getElementById('gen-model-select').value,
    judgeModel: document.getElementById('judge-model-select').value,
  });
}

document.getElementById('gen-btn').addEventListener('click', async () => {
  const statusEl = document.getElementById('gen-status');
  const btn = document.getElementById('gen-btn');
  if (state.split === 'all') {
    statusEl.textContent = 'Pick Train or Test (not "All splits") first.';
    return;
  }
  const fn = document.getElementById('fn-select-gen').value;
  if (!fn) {
    statusEl.textContent = 'Pick a specific function from the dropdown first.';
    return;
  }
  const provider = document.getElementById('provider-select').value;
  const apiKey = document.getElementById('api-key-input').value;
  const genModel = document.getElementById('gen-model-select').value;
  const judgeModel = document.getElementById('judge-model-select').value;
  if (!apiKey) {
    statusEl.textContent = 'Enter an API key for the selected provider first.';
    return;
  }
  const count = parseInt(document.getElementById('gen-count').value, 10) || 10;
  btn.disabled = true;
  statusEl.textContent = `Generating ${count} for ${fn} (${state.split}) via ${provider}... may take ~30-60s`;
  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        split: state.split, function_name: fn, count,
        provider, api_key: apiKey, gen_model: genModel, judge_model: judgeModel,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      statusEl.textContent = 'Error: ' + (data.detail || 'unknown error');
      return;
    }
    statusEl.textContent = `Done: ${data.kept_count} kept, ${data.rejected_count} rejected.`;
    highlightBatchId = data.batch_id;
    if (data.batch_id) expandedBatches.add(data.batch_id);
    await loadState();
    switchView('browse');
    showReviewCta(data.batch_id, data.kept_count, data.rejected_count);
  } catch (e) {
    statusEl.textContent = 'Error: ' + e.message;
  } finally {
    btn.disabled = false;
  }
});

function showReviewCta(batchId, keptCount, rejectedCount) {
  const cta = document.getElementById('review-cta');
  if (!batchId || (keptCount + rejectedCount) === 0) { cta.style.display = 'none'; return; }
  cta.style.display = 'block';
  cta.innerHTML = `Just generated ${keptCount} kept / ${rejectedCount} rejected.<br>` +
    `<button id="review-cta-btn">Review this batch now</button>`;
  document.getElementById('review-cta-btn').addEventListener('click', () => {
    const items = ITEMS.filter(it => it.batch_id === batchId);
    highlightBatchId = null;
    startReview(items, 'Just-generated batch');
    cta.style.display = 'none';
  });
  // Scroll the freshly-generated (and now expanded) batch into view.
  requestAnimationFrame(() => {
    const el = document.querySelector(`[data-batch-group="${batchId}"]`);
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  });
}

// --- Manual "add conversation" builder ---
let ALL_FUNCTIONS = [];
let builderSteps = [];

async function loadFunctions() {
  const res = await fetch('/api/functions');
  const data = await res.json();
  ALL_FUNCTIONS = data.functions;
}

function newBuilderStep() {
  return { user_text: '', function_name: ALL_FUNCTIONS[0] || '', arguments_json: '{}' };
}

function renderBuilder() {
  const stepsEl = document.getElementById('builder-steps');
  stepsEl.innerHTML = builderSteps.map((step, i) => `
    <div class="builder-step" data-i="${i}">
      <input type="text" class="step-user" placeholder="User says..." value="${escapeHtml(step.user_text)}">
      <select class="step-fn">
        ${ALL_FUNCTIONS.map(f => `<option value="${f}" ${f === step.function_name ? 'selected' : ''}>${f}</option>`).join('')}
      </select>
      <textarea class="step-args" rows="1" placeholder='{"key": "value"}'>${escapeHtml(step.arguments_json)}</textarea>
      <button title="Remove step">✕</button>
    </div>
  `).join('');

  stepsEl.querySelectorAll('.builder-step').forEach(rowEl => {
    const i = parseInt(rowEl.dataset.i, 10);
    rowEl.querySelector('.step-user').addEventListener('input', (e) => { builderSteps[i].user_text = e.target.value; });
    rowEl.querySelector('.step-fn').addEventListener('change', (e) => { builderSteps[i].function_name = e.target.value; });
    rowEl.querySelector('.step-args').addEventListener('input', (e) => { builderSteps[i].arguments_json = e.target.value; });
    rowEl.querySelector('button').addEventListener('click', () => {
      builderSteps.splice(i, 1);
      renderBuilder();
    });
  });
}

function openBuilder() {
  document.getElementById('empty-state').style.display = 'none';
  document.getElementById('transcript').style.display = 'none';
  document.getElementById('item-toolbar').style.display = 'none';
  document.getElementById('builder').style.display = 'block';
  document.getElementById('builder-error').textContent = '';
  builderSteps = [newBuilderStep(), newBuilderStep()];
  renderBuilder();
}

function closeBuilder() {
  document.getElementById('builder').style.display = 'none';
  document.getElementById('empty-state').style.display = 'block';
}

document.getElementById('add-btn').addEventListener('click', () => {
  if (state.split === 'all') {
    alert('Pick Train or Test (not "All splits") first, so we know where to save it.');
    return;
  }
  openBuilder();
});
document.getElementById('builder-add-step').addEventListener('click', () => {
  builderSteps.push(newBuilderStep());
  renderBuilder();
});
document.getElementById('builder-cancel').addEventListener('click', closeBuilder);
document.getElementById('builder-save').addEventListener('click', async () => {
  const errorEl = document.getElementById('builder-error');
  errorEl.textContent = '';
  const steps = [];
  for (const step of builderSteps) {
    if (!step.user_text.trim()) { errorEl.textContent = 'Every step needs user text.'; return; }
    let args;
    try {
      args = JSON.parse(step.arguments_json || '{}');
    } catch (e) {
      errorEl.textContent = `Invalid JSON in arguments for "${step.user_text}": ${e.message}`;
      return;
    }
    steps.push({ user_text: step.user_text, function_name: step.function_name, arguments: args });
  }
  try {
    const res = await fetch('/api/add', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ split: state.split, steps }),
    });
    const data = await res.json();
    if (!res.ok) {
      errorEl.textContent = data.detail || 'unknown error';
      return;
    }
    closeBuilder();
    await loadState();
  } catch (e) {
    errorEl.textContent = e.message;
  }
});

// --- One-at-a-time review mode ---
// Steps through an arbitrary list of items (a batch, or the whole rejected
// queue) with big Accept/Reject controls + a progress counter. Mutations are
// sent immediately but the global list isn't reloaded until the session ends,
// so stepping through doesn't jump around underneath the user.
let reviewQueue = [];
let reviewIndex = 0;
let reviewLabel = '';
let reviewTouched = false;

function startReview(items, label) {
  if (!items || items.length === 0) { alert('Nothing to review here.'); return; }
  reviewQueue = items;
  reviewIndex = 0;
  reviewLabel = label || 'Review';
  reviewTouched = false;
  document.getElementById('review-overlay').style.display = 'flex';
  renderReviewCard();
}

function exitReview() {
  document.getElementById('review-overlay').style.display = 'none';
  reviewQueue = [];
  if (reviewTouched) loadState();
}

function renderReviewCard() {
  const bodyEl = document.getElementById('review-body');
  const progressEl = document.getElementById('review-progress');
  const acceptBtn = document.getElementById('review-accept-btn');
  const rejectBtn = document.getElementById('review-reject-btn');

  if (reviewIndex >= reviewQueue.length) {
    progressEl.textContent = `${reviewLabel} — done`;
    bodyEl.innerHTML = '<div style="text-align:center;padding:40px 0;color:var(--muted);">All caught up. Nothing left to review.</div>';
    acceptBtn.style.display = 'none';
    rejectBtn.style.display = 'none';
    return;
  }
  acceptBtn.style.display = '';
  rejectBtn.style.display = '';
  const item = reviewQueue[reviewIndex];
  progressEl.textContent = `${reviewLabel} — ${reviewIndex + 1} of ${reviewQueue.length}`;

  const statusTag = item.kind === 'rejected'
    ? '<span class="review-status-tag" style="background:color-mix(in srgb, var(--rejected) 18%, transparent);color:var(--rejected);">currently rejected</span>'
    : '<span class="review-status-tag" style="background:color-mix(in srgb, var(--success) 18%, transparent);color:var(--success);">currently kept</span>';

  let html = statusTag;
  if (item.kind === 'rejected' && item.reason) {
    html += `<div class="reject-banner"><b>${escapeHtml(item.stage || '')}</b> rejection: ${escapeHtml(item.reason)}</div>`;
  }
  for (const m of item.messages) {
    if (m.role === 'system') continue;
    if (m.role === 'user') {
      html += `<div class="turn user"><div class="bubble">${escapeHtml(m.content)}</div></div>`;
    } else if (m.role === 'assistant') {
      const fn = m.tool_calls[0].function;
      const argsStr = JSON.stringify(fn.arguments).replace(/,"/g, ', "').replace(/":/g, '": ');
      html += `<div class="turn assistant"><div class="bubble"><span class="fn-name">${fn.name}</span>(${escapeHtml(argsStr)})</div></div>`;
    }
  }
  bodyEl.innerHTML = html;

  // Label buttons contextually: accepting an already-kept item or rejecting
  // an already-rejected item is a same-status no-op, so read as "keep/skip".
  acceptBtn.textContent = item.kind === 'rejected' ? 'Accept (a)' : 'Keep (a)';
  rejectBtn.textContent = item.kind === 'kept' ? 'Reject (r)' : 'Leave rejected (r)';
}

async function reviewAction(action) {
  if (reviewIndex >= reviewQueue.length) return;
  const item = reviewQueue[reviewIndex];
  try {
    if (action === 'accept' && item.kind === 'rejected') {
      reviewTouched = true;
      await fetch('/api/accept', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ split: item.split, index: item.index }),
      });
    } else if (action === 'reject' && item.kind === 'kept') {
      reviewTouched = true;
      await fetch('/api/reject', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ split: item.split, index: item.index, reason: 'Rejected during review' }),
      });
    }
  } catch (e) {
    alert('Error: ' + e.message);
    return;
  }
  reviewIndex += 1;
  renderReviewCard();
}

document.getElementById('review-queue-btn').addEventListener('click', () => {
  const rejectedItems = filterItems().filter(it => it.kind === 'rejected');
  startReview(rejectedItems, 'Rejected queue');
});
document.getElementById('review-close').addEventListener('click', exitReview);
document.getElementById('review-accept-btn').addEventListener('click', () => reviewAction('accept'));
document.getElementById('review-reject-btn').addEventListener('click', () => reviewAction('reject'));
document.addEventListener('keydown', (e) => {
  if (document.getElementById('review-overlay').style.display !== 'flex') return;
  if (e.key === 'a' || e.key === 'A') { e.preventDefault(); reviewAction('accept'); }
  else if (e.key === 'r' || e.key === 'R') { e.preventDefault(); reviewAction('reject'); }
  else if (e.key === 'ArrowRight') { e.preventDefault(); reviewIndex = Math.min(reviewIndex + 1, reviewQueue.length); renderReviewCard(); }
  else if (e.key === 'Escape') { e.preventDefault(); exitReview(); }
});

initProviders();
loadFunctions();
loadState();
</script>
</body>
<</html>
"""

HTML_PAGE = HTML_PAGE.replace("<script>", f"<script>const _TOOLS = {json.dumps(TOOLS)};")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8010)

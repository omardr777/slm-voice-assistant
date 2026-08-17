# BankCo SLM Fine-tuning

Training data for a small function-calling model that replicates the intent
routing done by `orchestrator.py` in the main `distil-voice-assistant-banking`
project — but built against the **real backend** (`backend/app/`) we built
there, not the original demo's fixed 14-function schema. Kept as a separate
project since the fine-tuning workflow (Unsloth, GPU training) is independent
of the running voice-assistant app.

## Layout

```
data/
  job_description.json   # task description + 16 function/tool schemas (source of truth)
  train.jsonl             # 42 full multi-turn conversations
  test.jsonl               # 16 full multi-turn conversations
scripts/
  generate_dataset.py       # generates train/test.jsonl from job_description.json
  expand_dataset.py           # synthetic expansion: generate -> validate -> dedupe -> merge
  build_viewer.py               # builds viewer.html to browse the dataset locally
  server.py                       # interactive viewer + on-demand per-function generation
  llm_provider.py                   # unified OpenAI/Anthropic/Gemini structured-output client
  train.py                        # Unsloth LoRA fine-tune of FunctionGemma-270M (needs CUDA)
traces/                       # reserved for future trace-based data (unused so far)
requirements.txt                 # deps for the CUDA training machine only
requirements-datagen.txt            # deps for expand_dataset.py/server.py/build_viewer.py (runs locally)
viewer.html                      # generated — not committed, rebuild anytime
```

## Function set

16 functions in `data/job_description.json`, covering everything the backend
supports: `check_balance`, `get_statement`, `transfer_money` (own accounts
only), `send_to_beneficiary` / `add_beneficiary` (new — not in the original
demo), `pay_bill`, `cancel_card`, `replace_card`, `activate_card`,
`reset_pin`, `report_fraud`, `speak_to_human`, plus dialogue control
(`greeting`, `goodbye`, `thank_you`, `intent_unclear`).

## Data format

Each line in `train.jsonl`/`test.jsonl` is one **complete conversation**:

```json
{"messages": [...], "tools": [...]}
```

`messages` alternates `user` / `assistant` turns (system prompt first), where
every assistant turn is a tool call:

```json
{"role": "assistant", "content": "", "tool_calls": [
  {"type": "function", "function": {"name": "check_balance", "arguments": {"account_type": "checking"}}}
]}
```

This is the shape `tokenizer.apply_chat_template(messages, tools=tools)`
expects. Unlike a "one example per turn boundary" layout, a single
conversation here trains on **every** assistant turn at once — SFT with
`train_on_responses_only` masks the loss to just the assistant spans, so a
5-turn conversation contributes 5 training signals, not just the final one.

Conversations include: single-turn complete requests, progressive multi-turn
slot-filling (args filled in across turns), topic switches mid-conversation,
multi-operation conversations, `intent_unclear` recovery, and ASR-artifact
noise (filler words, homophones, word splits) on a subset of user turns —
mirroring the patterns in the original project's `slm-finetuning/data-analysis.md`.

## Regenerating

```
python3 scripts/generate_dataset.py
```

Edit `TRAIN_SCENARIOS` / `TEST_SCENARIOS` in `scripts/generate_dataset.py` to
add or change conversations — `job_description.json` stays the single source
of truth for the tool schema, so it's read at generation time rather than
duplicated.

## Synthetic expansion

`scripts/expand_dataset.py` expands the 42 train / 16 test hand-written seeds
by ~10-15x via GPT (`gpt-4o-mini` for generation, `gpt-4o` to judge), runs
entirely on this machine (no CUDA needed — it's just API calls, not local
inference). Runs synchronously with concurrency (not the Batch API — at this
volume, Batch API's up-to-24h turnaround costs more in time than its ~50%
discount saves).

Pipeline per split:
1. One grouped generation call per seed conversation, requesting `--multiplier`
   paraphrased variants each (Structured Outputs, so output is always parseable).
2. A handful of additional grouped calls targeting specific gaps the seed set
   under-covers (`GAP_CATEGORIES` in the script: thin `report_fraud`/
   `speak_to_human`/`intent_unclear` coverage, no 3+-function chains, no
   beneficiary+topic-switch conversations, no spelled-out card digits).
3. Free schema validation (real function names, correct enum values/types,
   4-digit `card_last_four`) — no API call.
4. Dedup near-identical variants of the same seed (normalized text similarity).
5. Batched semantic judging (~15 conversations per judge call) — catches
   things schema validation can't, like a value appearing in a tool call
   before the user ever said it.
6. Seeds + surviving synthetic conversations get merged into
   `data/train_full.jsonl` / `data/test_full.jsonl`. The original
   `train.jsonl`/`test.jsonl` seed files are never modified.

```bash
export OPENAI_API_KEY=...
python scripts/expand_dataset.py --split train --multiplier 12
python scripts/expand_dataset.py --split test --multiplier 12
```

This calls a real, billed API — nothing runs automatically, and re-running
regenerates from scratch (it doesn't append to a prior run's output).
`train.py` should be pointed at `train_full.jsonl`/`test_full.jsonl` once
these exist, not the raw seed files.

## Dataset viewer

```bash
python scripts/build_viewer.py
open viewer.html
```

Builds a single self-contained HTML file (data embedded inline, no server,
no build step) for browsing every conversation: search by user-turn text,
filter by split (train/test), by source (seed/synthetic/rejected), or by
function name, and click through to see the full turn-by-turn transcript.
Rejected examples show *why* (schema violation or judge reason) right above
the transcript. Rerun anytime — it always reflects whatever `data/*.jsonl`
files currently exist (falls back to the plain seed files if
`*_full.jsonl`/`*_rejected.jsonl` don't exist yet, i.e. before you've run
the expansion).

### Interactive version: generate on demand

```bash
python scripts/server.py
# open http://127.0.0.1:8010
```

Same browsing UI, but backed by a small FastAPI server (`scripts/server.py`)
instead of a static file. In the page: pick a **provider** (OpenAI, Anthropic,
or Gemini), paste an **API key**, pick a generation model (cheap/fast) and a
judge model (stronger) — model lists come from `scripts/llm_provider.py`.
Then pick a split (train/test) and a function from the dropdown, set a
count, and click **Generate** — it runs the exact same
generate → schema-validate → dedupe → judge pipeline as `expand_dataset.py`
for just that one function, right then, and appends the results to
`data/{split}_full.jsonl` / `data/{split}_rejected.jsonl`. The view refreshes
automatically once it's done (typically ~30-60s).

The API key lives only in the browser tab's `sessionStorage` — cleared when
the tab/browser closes, never written to disk, sent to the server only as
part of the one `/api/generate` request you trigger yourself (the server
doesn't persist or log it either).

Every click on **Generate** is a real, billed API call — nothing happens
just from having the server running. Good for topping up specific thin
functions interactively rather than committing to a full bulk
`expand_dataset.py` run up front.

`scripts/llm_provider.py` is the shared abstraction both `expand_dataset.py`
and `server.py` use — one `LLMClient(provider, api_key).parse(model, prompt,
schema)` interface across OpenAI's native Structured Outputs, Anthropic's
forced tool-use, and Gemini's `response_schema`. `expand_dataset.py`'s CLI
also now takes `--provider` (default `openai`, reading `OPENAI_API_KEY` /
`ANTHROPIC_API_KEY` / `GEMINI_API_KEY` accordingly, or override with
`--api-key-env`).

### Manual curation: accept, reject, add, delete

Every conversation in the transcript view has action buttons:
- A **kept** conversation (seed or synthetic) shows **Reject** (asks for an
  optional reason, moves it to the rejected list) and **Delete** (permanent,
  no trace).
- A **rejected** conversation shows **Accept** (moves it into the kept
  dataset, tagged `manual` — a human overriding the automated judge) and
  **Delete** (permanent).
- **"+ Add conversation manually"** in the sidebar opens a step-by-step
  builder — user text + function + JSON arguments per turn, add/remove
  steps freely — and validates the result through the same
  `validate_structure`/`schema_validate` checks generated data goes through
  before saving it (tagged `source: "manual"`).

None of this ever touches the original hand-written `data/{split}.jsonl`
seed files — only the derived `_full.jsonl`/`_rejected.jsonl`, which get
bootstrapped from the seeds automatically the first time anything writes to
them if `expand_dataset.py` hasn't run yet.

### Batch review

Every `POST /api/generate` call is tagged with a `batch_id`, timestamp,
target function, provider, and gen/judge models — stamped onto every kept
and rejected row it produces. The list groups synthetic rows by batch into
collapsible headers (`function → gen_model → judge_model · N kept / M
rejected · time ago`) with per-batch **Accept all**/**Reject all**, and a
"Review this batch now" prompt appears right after a generation finishes so
reviewing what you just made is the obvious next step, not a hunt through
the whole list. A one-at-a-time **review mode** (keyboard shortcuts `a`/`r`,
progress counter) is available from a batch's "Review" button or a global
"Review rejected queue" button. Rows without a `batch_id` (seed, manual, or
data generated before this existed) render as before, ungrouped.

## Training (on the CUDA machine)

`scripts/train.py` mirrors Unsloth's official
`FunctionGemma_(270M)-Mobile-Actions.ipynb` notebook: `FastLanguageModel` +
LoRA adapters + `SFTTrainer` + `train_on_responses_only`, just pointed at
`data/train.jsonl`/`data/test.jsonl` instead of `google/mobile-actions`. It
also handles the `system` → `developer` role remap noted above internally
(`remap_system_to_developer()`), so the dataset itself stays portable.

This machine (Apple Silicon) can't run it — Unsloth requires CUDA. Copy this
whole folder to the CUDA machine and:

```bash
pip install -r requirements.txt
# xformers is torch-version-dependent — match it to the installed torch:
#   torch 2.10 -> xformers==0.0.34, 2.9 -> 0.0.33.post1, 2.8 -> 0.0.32.post2
pip install --no-deps xformers==<matching version>

python scripts/train.py
```

Useful flags:
- `--max-steps 300` (default 200) or `--num-epochs 3` for a full run instead of a fixed step count
- `--save-gguf` to also export a merged `Q8_0` GGUF after training, ready to drop into `llama-server` the same way as the original model — this path should avoid the broken-chat-template bug hit earlier, since Unsloth embeds its own known-good template on GGUF export rather than whatever the conversion script produced for the original model.

Output: a LoRA adapter (and optional GGUF) under `bankco-functiongemma-lora/`
(gitignored-worthy — not committed).

## Status

- [x] Function schema defined (`data/job_description.json`)
- [x] Seed training data generated (`data/train.jsonl`, `data/test.jsonl`)
- [x] Synthetic expansion pipeline written (`scripts/expand_dataset.py`)
- [x] Dataset viewer built, static (`scripts/build_viewer.py`) and interactive with on-demand generation (`scripts/server.py`)
- [x] Training script written (`scripts/train.py`)
- [ ] Actually run the expansion (needs `OPENAI_API_KEY`, costs real money)
- [ ] Run training on the CUDA machine against the expanded data
- [ ] Evaluate the fine-tuned model on `data/test_full.jsonl`
- [ ] Wire the resulting GGUF into `orchestrator.py` as an alternative to the original banking SLM

### SmolLM2 Modal training

`scripts/modal_train_smollm.py` defaults to the 1,500-step SmolLM2-135M run described
in the handoff and accepts `--model-name HuggingFaceTB/SmolLM2-360M-Instruct` for
the 360M variant. Add `--save-gguf` to export a merged `Q8_0` artifact to the
Modal `bankco-models` volume.

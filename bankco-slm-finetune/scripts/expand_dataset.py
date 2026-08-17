"""Synthetic data expansion: generate -> validate -> dedupe -> merge.

Expands the hand-written seed conversations (data/train.jsonl / test.jsonl,
produced by generate_dataset.py) by ~10-15x using an LLM, in two passes:

1. Paraphrase-expansion: for each seed conversation, one grouped call asking
   for N variants (different wording/values/ASR noise, occasionally a
   different turn-by-turn slot-fill shape), via Structured Outputs.
2. Gap-directed generation: a handful of grouped calls targeting specific
   scenario patterns the seed set under-covers (see GAP_CATEGORIES below),
   producing fresh conversations rather than variants of an existing one.

Every generated conversation is then:
  - schema-validated for free (no API call) against job_description.json
  - semantically judged in batches by a second (stronger) model
  - deduplicated against near-identical variants of the same seed

...before being merged with the original seeds and written to
data/train_full.jsonl / data/test_full.jsonl (the seed files themselves are
left untouched — they stay the hand-authored, version-controlled source).

Requires OPENAI_API_KEY. This calls a real, billed API — nothing here runs
automatically; you invoke it explicitly.

Usage:
    export OPENAI_API_KEY=...
    python scripts/expand_dataset.py --split train --multiplier 12
    python scripts/expand_dataset.py --split test --multiplier 12
"""

import argparse
import asyncio
import difflib
import json
import sys
from pathlib import Path

from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from generate_dataset import SYSTEM_PROMPT, TOOLS, job_description  # noqa: E402
from llm_provider import LLMClient  # noqa: E402

FUNCTION_SCHEMAS: dict[str, dict] = {
    t["function"]["name"]: t["function"]["parameters"] for t in TOOLS
}


# ---------------------------------------------------------------------------
# Structured-output schemas
#
# Deliberately flat and string-typed (arguments serialized as a JSON string,
# not a nested dynamic object) because OpenAI's strict Structured Outputs
# mode requires a fully static schema — it can't express "a dict whose keys
# depend on which of 16 function names was chosen". Real validation of the
# arguments (right keys, right enum values) happens in schema_validate()
# below, in plain Python, against job_description.json.
#
# Each conversation is a list of Steps, NOT a flat list of role-tagged turns.
# An earlier version used {role, user_text, function_name, ...} on one flat
# object with the model choosing "role" freely — in practice, cheap/fast
# models under-specified instructions consistently ignored the alternation
# requirement and emitted all-assistant conversations with zero user turns
# (every single generated example failed this way, reproducibly, across
# providers). Pairing user_text with its resulting tool call in a single
# REQUIRED Step object makes that failure structurally impossible: there is
# no way to emit a Step without a grounding user utterance.
# ---------------------------------------------------------------------------


class Step(BaseModel):
    user_text: str
    function_name: str
    arguments_json: str  # JSON object string, e.g. '{"amount": 200}' or '{}'


class ConversationVariant(BaseModel):
    steps: list[Step]


class ConversationBatch(BaseModel):
    variants: list[ConversationVariant]


class JudgeVerdict(BaseModel):
    index: int
    valid: bool
    reason: str


class JudgeResponse(BaseModel):
    verdicts: list[JudgeVerdict]


# ---------------------------------------------------------------------------
# Gap-directed fresh-generation targets (see README / data-analysis findings)
# ---------------------------------------------------------------------------

GAP_CATEGORIES: list[dict] = [
    {
        "name": "report_fraud_single_shot",
        "count": 22,
        "description": (
            "Conversations where the user reports a fraudulent charge and gives "
            "card_type, card_last_four, AND transaction_amount all in one utterance "
            "(no progressive slot-filling needed). Vary phrasing and values."
        ),
    },
    {
        "name": "speak_to_human_midconversation",
        "count": 22,
        "description": (
            "Conversations where the user starts with an unrelated request "
            "(check_balance, transfer_money, cancel_card, pay_bill, reset_pin, "
            "get_statement, or report_fraud) and then asks to speak to a human agent "
            "partway through, not as the very first turn."
        ),
    },
    {
        "name": "beneficiary_topic_switch",
        "count": 22,
        "description": (
            "Conversations that start with add_beneficiary or send_to_beneficiary, "
            "then the user changes their mind or pivots to an unrelated request "
            "(check_balance, cancel_card, transfer_money, pay_bill, etc.), "
            "or the reverse order (unrelated request, then pivots to a beneficiary action)."
        ),
    },
    {
        "name": "three_plus_function_chains",
        "count": 22,
        "description": (
            "Conversations chaining 3 or more DISTINCT content functions in sequence "
            "(e.g. check_balance -> pay_bill -> get_statement, or "
            "cancel_card -> replace_card -> check_balance). Not just 2-function chains."
        ),
    },
    {
        "name": "spelled_out_card_digits",
        "count": 22,
        "description": (
            "Conversations involving any card function (cancel_card, replace_card, "
            "activate_card, reset_pin, report_fraud) where the last-four digits are "
            "spoken and transcribed as words rather than digits, e.g. "
            "'ending in four four one zero' or 'nine oh eight one', which the tool "
            "call must still resolve to the correct 4-digit string."
        ),
    },
    {
        "name": "intent_unclear_multi_recovery",
        "count": 16,
        "description": (
            "Conversations where the user's intent is unclear MORE THAN ONCE before "
            "it's finally resolved (at least two intent_unclear calls in a row or "
            "spread across the conversation) before landing on a real function call."
        ),
    },
]


def steps_to_messages(steps: list[Step]) -> list[dict]:
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for step in steps:
        messages.append({"role": "user", "content": step.user_text})
        try:
            arguments = json.loads(step.arguments_json or "{}")
        except json.JSONDecodeError:
            arguments = {}
        messages.append(
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "type": "function",
                        "function": {"name": step.function_name, "arguments": arguments},
                    }
                ],
            }
        )
    return messages


def build_messages_from_manual_steps(steps: list[dict]) -> list[dict]:
    """Same shape as steps_to_messages(), for conversations authored directly
    through the UI (not LLM output) — arguments come in as a plain dict
    already, no JSON-string decoding needed."""
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for step in steps:
        messages.append({"role": "user", "content": step["user_text"]})
        messages.append(
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "type": "function",
                        "function": {
                            "name": step["function_name"],
                            "arguments": step.get("arguments") or {},
                        },
                    }
                ],
            }
        )
    return messages


def seed_conversation_to_prompt_text(messages: list[dict]) -> str:
    lines = []
    for m in messages:
        if m["role"] == "user":
            lines.append(f"USER: {m['content']}")
        elif m["role"] == "assistant":
            fn = m["tool_calls"][0]["function"]
            lines.append(f"ASSISTANT: {fn['name']}({json.dumps(fn['arguments'])})")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Schema validation (free, no API call)
# ---------------------------------------------------------------------------


def validate_structure(messages: list[dict]) -> tuple[bool, str]:
    """Checks the conversation shape itself, before any per-argument schema
    check: at least one user turn, strict user/assistant alternation after
    the system turn, and the conversation ends on a "goodbye" call. Catches
    e.g. a generation that's all assistant turns with no grounding user
    text — which schema_validate() can't see, since it only looks at
    individual function-call arguments."""
    content_turns = [m for m in messages if m["role"] != "system"]
    if not content_turns:
        return False, "no turns at all"

    user_count = sum(1 for m in content_turns if m["role"] == "user")
    if user_count == 0:
        return False, "no user turns — conversation is all assistant tool calls"

    expected_role = "user"
    for m in content_turns:
        if m["role"] != expected_role:
            return False, f"broken turn alternation: expected {expected_role}, got {m['role']}"
        expected_role = "assistant" if expected_role == "user" else "user"

    if content_turns[-1]["role"] != "assistant":
        return False, "conversation doesn't end on an assistant turn"
    last_fn = content_turns[-1]["tool_calls"][0]["function"]["name"]
    if last_fn != "goodbye":
        return False, f"conversation doesn't end with goodbye (ends with {last_fn})"

    return True, "ok"


def schema_validate(messages: list[dict]) -> tuple[bool, str]:
    for m in messages:
        if m["role"] != "assistant":
            continue
        fn = m["tool_calls"][0]["function"]
        name = fn["name"]
        args = fn["arguments"]

        if name not in FUNCTION_SCHEMAS:
            return False, f"unknown function name: {name}"

        properties = FUNCTION_SCHEMAS[name]["properties"]
        args = fn["arguments"]
        if not isinstance(args, dict):
            return False, f"{name}: arguments is not a dict (got {type(args).__name__})"
        for key, value in args.items():
            if key not in properties:
                return False, f"{name}: unexpected argument '{key}'"
            prop = properties[key]
            if "enum" in prop and value not in prop["enum"]:
                return False, f"{name}.{key}: '{value}' not in {prop['enum']}"
            if prop.get("type") == "number" and not isinstance(value, (int, float)):
                return False, f"{name}.{key}: expected number, got {type(value).__name__}"
            if prop.get("type") == "string" and not isinstance(value, str):
                return False, f"{name}.{key}: expected string, got {type(value).__name__}"
            if key == "card_last_four" and not (isinstance(value, str) and value.isdigit() and len(value) == 4):
                return False, f"{name}.card_last_four: '{value}' is not a 4-digit string"
    return True, "ok"


# ---------------------------------------------------------------------------
# Dedup: within a batch of variants of the SAME seed/scenario, drop near-dupes
# ---------------------------------------------------------------------------


def dedup_variants(variants: list[list[dict]], threshold: float = 0.92) -> list[list[dict]]:
    def signature(messages: list[dict]) -> str:
        return " | ".join(m["content"] for m in messages if m["role"] == "user")

    kept: list[list[dict]] = []
    kept_signatures: list[str] = []
    for messages in variants:
        sig = signature(messages)
        is_dupe = any(
            difflib.SequenceMatcher(None, sig, other).ratio() >= threshold
            for other in kept_signatures
        )
        if not is_dupe:
            kept.append(messages)
            kept_signatures.append(sig)
    return kept


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------

STRUCTURE_RULES = (
    "Each conversation is a list of steps; each step pairs ONE user utterance with the "
    "single tool call it results in — never generate a tool call without writing the "
    "specific user utterance that triggered it. The final step's tool call must be "
    "\"goodbye\"."
)

PARAPHRASE_PROMPT_TEMPLATE = """You are generating training data variants for a banking voice \
assistant's function-calling model.

Below is one real example conversation. Generate {n} DIFFERENT variants of it that preserve \
the same overall intent(s) and function-call sequence, but vary:
- The wording/phrasing of each user turn (natural, spoken-register English)
- The concrete values (dollar amounts, names, emails, card last-four digits) where the \
schema allows freedom
- About half should include mild ASR transcription noise (filler words like "um"/"uh", \
word splits like "check in"/"save ins", homophones like "trans fur" for "transfer")
- Occasionally restructure WHEN slots get filled across turns — e.g. if the seed fills \
arguments progressively across turns, some variants may give all arguments in one turn \
instead, or split them differently across turns

{structure_rules}

Function schema (valid function names, argument names, and enums):
{tool_schema}

Seed conversation:
{seed_conversation}

Return exactly {n} variants."""

GAP_PROMPT_TEMPLATE = """You are generating training data for a banking voice assistant's \
function-calling model.

Generate {n} DIFFERENT multi-turn conversations matching this scenario pattern:
{description}

{structure_rules}

Use only the functions and arguments defined in this schema (do not invent new ones):
{tool_schema}

Include realistic natural spoken-register phrasing; about a third should include mild ASR \
noise (filler words, word splits, homophones).

Return exactly {n} variants."""

FUNCTION_PROMPT_TEMPLATE = """You are generating training data for a banking voice assistant's \
function-calling model.

Generate {n} DIFFERENT multi-turn conversations that each include at least one call to the \
function "{function_name}". Vary the wording, concrete values, whether other functions are \
also chained into the same conversation, and the turn-by-turn shape (single-shot vs. slots \
filled progressively across turns). About a third should include mild ASR transcription \
noise (filler words, word splits, homophones).

{structure_rules}

Here are some existing real examples that call this function, for reference on style and \
the argument shape (do not just repeat these — vary them):
{examples}

Function schema (valid function names, argument names, and enums):
{tool_schema}

Return exactly {n} variants."""


def examples_for_function(function_name: str, seed_messages_list: list[list[dict]], limit: int = 5) -> str:
    matching = []
    for messages in seed_messages_list:
        names = {
            m["tool_calls"][0]["function"]["name"] for m in messages if m["role"] == "assistant"
        }
        if function_name in names:
            matching.append(seed_conversation_to_prompt_text(messages))
        if len(matching) >= limit:
            break
    return "\n\n---\n\n".join(matching) if matching else "(no existing examples for this function)"


def progressive_fill_examples(seed_messages_list: list[list[dict]], limit: int = 3) -> str:
    """Picks a few real seed conversations that call the same function twice
    with growing arguments — i.e. genuine progressive slot-filling — as
    generic grounding for the judge, so it doesn't mistake a sparse/empty
    tool call for a mistake when the user simply hasn't given that slot yet."""
    matching = []
    for messages in seed_messages_list:
        fn_calls = [
            m["tool_calls"][0]["function"]["name"] for m in messages if m["role"] == "assistant"
        ]
        content_calls = [f for f in fn_calls if f not in ("greeting", "goodbye", "thank_you")]
        if len(content_calls) >= 2 and len(set(content_calls)) == 1:
            matching.append(seed_conversation_to_prompt_text(messages))
        if len(matching) >= limit:
            break
    return "\n\n---\n\n".join(matching) if matching else ""


async def generate_and_validate(
    client: LLMClient,
    gen_model: str,
    judge_model: str,
    prompt: str,
    judge_examples: str | None = None,
) -> tuple[list[list[dict]], list[dict]]:
    """Runs generate -> schema-validate -> dedupe -> judge for ONE grouped prompt.
    Returns (kept, rejected) for just this one call — the building block both
    the bulk CLI expansion and the interactive per-function server use."""
    variants = await generate_batch(client, gen_model, prompt)

    rejected: list[dict] = []
    valid_variants = []
    for messages in variants:
        ok, reason = validate_structure(messages)
        if not ok:
            rejected.append({"messages": messages, "stage": "schema", "reason": reason})
            continue
        ok, reason = schema_validate(messages)
        if not ok:
            rejected.append({"messages": messages, "stage": "schema", "reason": reason})
            continue
        valid_variants.append(messages)
    deduped = dedup_variants(valid_variants)

    kept: list[list[dict]] = []
    judge_batch_size = 15
    for i in range(0, len(deduped), judge_batch_size):
        chunk = deduped[i : i + judge_batch_size]
        verdicts = await judge_batch(client, judge_model, chunk, examples=judge_examples)
        for messages, (valid, reason) in zip(chunk, verdicts):
            if valid:
                kept.append(messages)
            else:
                rejected.append({"messages": messages, "stage": "judge", "reason": reason})

    return kept, rejected


async def generate_batch(client: LLMClient, model: str, prompt: str) -> list[list[dict]]:
    batch = await client.parse(model, prompt, ConversationBatch)
    if batch is None:
        return []
    return [steps_to_messages(v.steps) for v in batch.variants]


def build_judge_prompt(conversations: list[list[dict]], examples: str | None = None) -> str:
    """Builds the semantic-judge prompt for a chunk of conversations. The
    judge checks every tool call against what the user actually said, and is
    explicitly told that sparse/empty arguments are correct in a progressive
    slot-filling system. Shared by the sync path (judge_batch) and the batch
    API path (server.py), so both judge identically."""
    rendered = "\n\n".join(
        f"[{i}]\n{seed_conversation_to_prompt_text(m)}" for i, m in enumerate(conversations)
    )
    examples_block = (
        f"\nHere are real, already-validated example conversations for this function/scenario, "
        f"showing the intended style — including calls with sparse or empty arguments when the "
        f"user hasn't given that slot yet, which is CORRECT, not an error:\n{examples}\n"
        if examples
        else ""
    )
    return (
        "For each numbered conversation below, check whether every assistant tool call's "
        "name and arguments actually match what the user said in that turn and prior turns "
        "(including any values carried over from earlier in the conversation).\n\n"
        "IMPORTANT: this is a progressive slot-filling system. A tool call with missing or "
        "empty arguments is CORRECT and EXPECTED whenever the user hasn't stated that value "
        "yet — e.g. \"I need to activate a card\" -> activate_card({}) with no card_last_four "
        "is right, because the user hasn't given the digits. Do NOT flag a call just for having "
        "fewer arguments than the function schema allows. Only flag: a hallucinated value the "
        "user never said, a value the user DID give (in this turn or earlier) that's missing "
        "from the call, or the wrong function entirely.\n"
        f"{examples_block}\n"
        f"{rendered}\n\n"
        "Return one verdict per conversation index, always including a short reason."
    )


async def judge_batch(
    client: LLMClient,
    model: str,
    conversations: list[list[dict]],
    examples: str | None = None,
) -> list[tuple[bool, str]]:
    """Returns one (valid, reason) pair per conversation, in order."""
    if not conversations:
        return []
    prompt = build_judge_prompt(conversations, examples)
    parsed = await client.parse(model, prompt, JudgeResponse)
    if parsed is None:
        return [(False, "judge call returned no parseable response")] * len(conversations)
    verdicts = {v.index: (v.valid, v.reason) for v in parsed.verdicts}
    return [verdicts.get(i, (False, "missing verdict from judge")) for i in range(len(conversations))]


async def run_expansion(
    seed_messages_list: list[list[dict]],
    multiplier: int,
    provider: str,
    api_key: str,
    gen_model: str,
    judge_model: str,
    concurrency: int,
) -> tuple[list[list[dict]], list[dict]]:
    """Returns (kept_conversations, rejected_records).

    Each rejected record is {"messages", "stage": "schema"|"judge", "reason"},
    kept purely for inspection in the dataset viewer — training data itself
    only ever contains what's kept.
    """
    client = LLMClient(provider, api_key)
    semaphore = asyncio.Semaphore(concurrency)
    tool_schema_str = json.dumps(TOOLS, indent=2)
    judge_examples = progressive_fill_examples(seed_messages_list)

    async def expand_one_seed(seed_messages: list[dict]) -> list[list[dict]]:
        async with semaphore:
            prompt = PARAPHRASE_PROMPT_TEMPLATE.format(
                n=multiplier,
                structure_rules=STRUCTURE_RULES,
                tool_schema=tool_schema_str,
                seed_conversation=seed_conversation_to_prompt_text(seed_messages),
            )
            try:
                return await generate_batch(client, gen_model, prompt)
            except Exception as exc:  # noqa: BLE001
                print(f"  generation failed for a seed: {exc}", file=sys.stderr)
                return []

    async def generate_gap_category(category: dict) -> list[list[dict]]:
        async with semaphore:
            prompt = GAP_PROMPT_TEMPLATE.format(
                n=category["count"],
                description=category["description"],
                structure_rules=STRUCTURE_RULES,
                tool_schema=tool_schema_str,
            )
            try:
                return await generate_batch(client, gen_model, prompt)
            except Exception as exc:  # noqa: BLE001
                print(f"  generation failed for gap category {category['name']}: {exc}", file=sys.stderr)
                return []

    print(f"Generating {multiplier} variants each for {len(seed_messages_list)} seeds...")
    paraphrase_results = await asyncio.gather(
        *(expand_one_seed(s) for s in seed_messages_list)
    )

    print(f"Generating {len(GAP_CATEGORIES)} gap categories...")
    gap_results = await asyncio.gather(
        *(generate_gap_category(c) for c in GAP_CATEGORIES)
    )

    all_generated: list[list[dict]] = []
    rejected: list[dict] = []

    def validate_and_collect(variants: list[list[dict]], label: str) -> list[list[dict]]:
        valid_variants = []
        for messages in variants:
            ok, reason = validate_structure(messages)
            if not ok:
                print(f"  structure-rejected ({label}): {reason}")
                rejected.append({"messages": messages, "stage": "schema", "reason": reason})
                continue
            ok, reason = schema_validate(messages)
            if not ok:
                print(f"  schema-rejected ({label}): {reason}")
                rejected.append({"messages": messages, "stage": "schema", "reason": reason})
                continue
            valid_variants.append(messages)
        return dedup_variants(valid_variants)

    for seed_messages, variants in zip(seed_messages_list, paraphrase_results):
        all_generated.extend(validate_and_collect(variants, "paraphrase"))

    for category, variants in zip(GAP_CATEGORIES, gap_results):
        all_generated.extend(validate_and_collect(variants, category["name"]))

    print(f"{len(all_generated)} conversations passed schema validation + dedup, judging...")

    judge_batch_size = 15
    kept: list[list[dict]] = []
    for i in range(0, len(all_generated), judge_batch_size):
        chunk = all_generated[i : i + judge_batch_size]
        verdicts = await judge_batch(client, judge_model, chunk, examples=judge_examples)
        for messages, (valid, reason) in zip(chunk, verdicts):
            if valid:
                kept.append(messages)
            else:
                rejected.append({"messages": messages, "stage": "judge", "reason": reason})

    print(f"{len(kept)} conversations passed semantic judging. {len(rejected)} total rejected.")
    return kept, rejected


def load_jsonl_messages(path: Path) -> list[list[dict]]:
    with path.open() as f:
        return [json.loads(line)["messages"] for line in f]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")


def main() -> None:
    import os

    from llm_provider import DEFAULT_MODELS, PROVIDERS

    parser = argparse.ArgumentParser(description="Expand BankCo training data via synthetic generation")
    parser.add_argument("--split", choices=["train", "test"], required=True)
    parser.add_argument("--multiplier", type=int, default=12, help="Variants requested per seed")
    parser.add_argument("--provider", choices=PROVIDERS, default="openai")
    parser.add_argument(
        "--api-key-env", type=str, default=None,
        help="Env var holding the API key (default: OPENAI_API_KEY / ANTHROPIC_API_KEY / GEMINI_API_KEY per provider)",
    )
    parser.add_argument("--gen-model", type=str, default=None, help="Defaults to a cheap model for the chosen provider")
    parser.add_argument("--judge-model", type=str, default=None, help="Defaults to a stronger model for the chosen provider")
    parser.add_argument("--concurrency", type=int, default=10)
    args = parser.parse_args()

    default_key_env = {
        "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY",
    }[args.provider]
    api_key = os.environ.get(args.api_key_env or default_key_env)
    if not api_key:
        parser.error(f"Set {args.api_key_env or default_key_env} (or pass --api-key-env)")

    gen_model = args.gen_model or DEFAULT_MODELS[args.provider]["gen"]
    judge_model = args.judge_model or DEFAULT_MODELS[args.provider]["judge"]

    data_dir = ROOT / "data"
    seed_path = data_dir / f"{args.split}.jsonl"
    output_path = data_dir / f"{args.split}_full.jsonl"
    rejected_path = data_dir / f"{args.split}_rejected.jsonl"

    seed_messages_list = load_jsonl_messages(seed_path)
    print(f"Loaded {len(seed_messages_list)} seed conversations from {seed_path}")
    print(f"Using {args.provider}: gen={gen_model}, judge={judge_model}")

    kept, rejected = asyncio.run(
        run_expansion(
            seed_messages_list,
            multiplier=args.multiplier,
            provider=args.provider,
            api_key=api_key,
            gen_model=gen_model,
            judge_model=judge_model,
            concurrency=args.concurrency,
        )
    )

    combined_rows = [
        {"messages": m, "tools": TOOLS, "source": "seed"} for m in seed_messages_list
    ] + [{"messages": m, "tools": TOOLS, "source": "synthetic"} for m in kept]
    write_jsonl(output_path, combined_rows)
    write_jsonl(rejected_path, rejected)

    print(
        f"Wrote {len(combined_rows)} conversations ({len(seed_messages_list)} seed + "
        f"{len(kept)} synthetic) to {output_path}"
    )
    print(f"Wrote {len(rejected)} rejected conversations (with reasons) to {rejected_path}")


if __name__ == "__main__":
    main()

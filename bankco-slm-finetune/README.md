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
  train.py                    # Unsloth LoRA fine-tune of FunctionGemma-270M (needs CUDA)
traces/                       # reserved for future trace-based data (unused so far)
requirements.txt                 # deps for the CUDA training machine only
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
- [x] Training data generated (`data/train.jsonl`, `data/test.jsonl`)
- [x] Training script written (`scripts/train.py`)
- [ ] Actually run training on the CUDA machine
- [ ] Evaluate the fine-tuned model on `data/test.jsonl`
- [ ] Wire the resulting GGUF into `orchestrator.py` as an alternative to the original banking SLM

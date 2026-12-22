# Data, training and scoring

`PY` is `.venv\Scripts\python` on Windows and `.venv/bin/python` elsewhere. Run from the repo root after `install.py`.

## The short version

```
PY bankco-slm-finetune/scripts/eval_slm.py                                             # score the included model
PY bankco-slm-finetune/scripts/train_smollm.py --out bankco-slm-finetune/models/run1    # train your own
PY bankco-slm-finetune/scripts/eval_slm.py --adapter bankco-slm-finetune/models/run1    # score yours
```

Use yours in the app:

```powershell
$env:BANKCO_SLM_ADAPTER = "bankco-slm-finetune/models/run1"     # PowerShell
py -3.11 run.py --slm torch
```

```bash
BANKCO_SLM_ADAPTER=bankco-slm-finetune/models/run1 python3.11 run.py --slm torch    # macOS, Linux
```

## Data

All in `bankco-slm-finetune/data/`. Everything is invented; there is no customer data.

| File | Conversations | In git | What it is |
|---|---|---|---|
| `job_description.json` | | yes | Task description and the 16 function schemas. The source of truth |
| `train.jsonl` / `test.jsonl` | 42 / 16 | yes | Seed examples. Some sentences also appear in VoiceTeller's dataset ([NOTICE](../NOTICE)) |
| `train_synthetic.jsonl` | 2,587 | yes | **What the included model was trained on**, generated with Gemini |
| `test_synthetic.jsonl` | 353 (1,201 assistant turns) | yes | Test set, from the same generator. Shares no conversation with training |
| `train_full.jsonl` | 4,911 | no | Everything generated and accepted (Gemini and OpenAI) |
| `train_rejected.jsonl` | 82 | no | What the checker threw out, with the reason |

One line is one conversation. Every assistant turn is a function call:

```json
{"messages": [
  {"role": "system", "content": "You are a tool-calling model working on: ..."},
  {"role": "user", "content": "Uh cancel my card please"},
  {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "cancel_card", "arguments": {}}}]},
  {"role": "user", "content": "The debit one ending in 7410"},
  {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": "cancel_card", "arguments": {"card_type": "debit", "card_last_four": "7410"}}}]}
 ], "tools": [...]}
```

Values the user has not said are left out, never guessed. That is how the app knows what to ask. For SmolLM2 the call is
written as plain JSON text, `{"name": ..., "arguments": {...}}`, in training, scoring and serving alike.

## Generate more data

This is the only step that needs an API key and costs money. Install its packages once:

```
PY -m pip install -r bankco-slm-finetune/requirements-datagen.txt
```

- **In the browser:** `PY bankco-slm-finetune/scripts/server.py`, open http://127.0.0.1:8010, choose OpenAI, Anthropic or Gemini,
  paste your key, choose a function and a count. You can read, accept, reject, add and export conversations there.
- **In bulk:** set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` or `GEMINI_API_KEY`, then
  `PY bankco-slm-finetune/scripts/expand_dataset.py --split train --provider gemini --multiplier 12`

On Windows set `$env:PYTHONUTF8 = "1"` first. Both paths generate, check against the schemas, remove near-duplicates, then ask a second model to judge.
They write `*_full.jsonl`; train on it with `--train bankco-slm-finetune/data/train_full.jsonl`.
More detail: [bankco-slm-finetune/README.md](../bankco-slm-finetune/README.md).

## Train

`train_smollm.py` works on an NVIDIA GPU, an Apple GPU or the CPU. Defaults match the included model's recipe:

| Setting | Value |
|---|---|
| Base model | `HuggingFaceTB/SmolLM2-135M-Instruct` (`--base HuggingFaceTB/SmolLM2-360M-Instruct` for the larger one) |
| LoRA | rank 16, alpha 16, no dropout, all attention and MLP layers. 4.9 M trained values (3.5%), a 20 MB file |
| Steps and batch | 800 steps, batch 16 × 2 |
| Learning rate | 2e-4, linear decay, 10 warm-up steps |
| Loss | only on the assistant's function calls |

- Out of memory: `--batch-size 4 --grad-accum 8` gives the same effective batch.
- `train_smollm.py` has been run in short form on macOS and Windows. The full 800-step run has only been done with the Modal script, so score your result.
- On a Mac use `--batch-size 2 --grad-accum 16 --max-length 768`; larger batches fill the memory.
- Quick check that everything works: `--limit 40 --max-steps 5`.
- No GPU: a full run on a CPU takes many hours. Use Google Colab, or Modal below.

**Cloud GPU (Modal, paid):** `pip install modal`, `modal setup`, create a secret named `huggingface`, then
`modal run bankco-slm-finetune/scripts/modal_train_smollm.py --max-steps 800`. The included adapter was trained this way, with Unsloth on an L40S.
Get the result with `modal volume get bankco-models smollm2-135m-lora <folder>`.

**Apple Silicon serving:** delete `models/smollm2-135m-bankco-mlx-fp16`, then
`PY bankco-slm-finetune/scripts/build_mlx_model.py --adapter <your folder>`.

## Score

`eval_slm.py` scores 200 random assistant turns (`--limit 0` for all 1,201) and prints:

- **function accuracy:** the right function
- **exact match:** the right function and exactly the right values. This is the main number
- **latency**, and the most common confusions

| Model | Function | Exact match | Samples |
|---|---|---|---|
| Included adapter, MLX 16-bit | 98.5% | 96.5% | 200 |
| Included adapter, PyTorch CPU | 98.0% | 96.0% | 100 |
| Included adapter, PyTorch on a Windows CPU | 97.5% | 95.0% | 40 |
| `train_smollm.py` after only 80 small steps on 160 conversations (under a minute) | 70.0% | 63.3% | 60 |

The report's 99.5% / 97.0% came from another random sample of the same set. All of these are **upper bounds**: the test
data comes from the same generator as the training data. The human-written test set planned for ARTI 521 will give the real numbers.
Never use that test set for training or generation.

## Older experiments, kept for reference

`train.py` (Unsloth), `train_mlx.py` and `colab_train.ipynb` fine-tune FunctionGemma-270M, an earlier candidate that the app does not use.
`modal_grid_search.py` compares learning rates and ranks for SmolLM2; its results were never collected.

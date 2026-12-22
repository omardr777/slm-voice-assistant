"""Fine-tune SmolLM2 with LoRA on Windows, Linux or macOS. Uses an NVIDIA GPU, Apple GPU or the CPU, whichever exists.

From the repo root, with the project's own .venv:
    python bankco-slm-finetune/scripts/train_smollm.py --out bankco-slm-finetune/models/my-run
    python bankco-slm-finetune/scripts/train_smollm.py --out ... --limit 40 --max-steps 5     # quick check

Same data, LoRA settings and loss masking as modal_train_smollm.py (which rents a cloud GPU instead).
Only the assistant's function calls count toward the loss. Next steps are printed at the end.
"""

import argparse
import json
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "bankco-slm-finetune/data"


def encode(conversation: dict, tokenizer, max_length: int) -> dict:
    """SmolLM2's chat format, with labels only on assistant turns."""
    ids, labels = [], []
    for m in conversation["messages"]:
        content = m.get("content") or ""
        if m.get("tool_calls"):
            fn = m["tool_calls"][0]["function"]
            content = json.dumps({"name": fn["name"], "arguments": fn["arguments"]})
        head = tokenizer.encode(f"<|im_start|>{m['role']}\n", add_special_tokens=False)
        body = tokenizer.encode(f"{content}<|im_end|>\n", add_special_tokens=False)
        ids += head + body
        labels += [-100] * len(head) + (body if m["role"] == "assistant" else [-100] * len(body))
    return {"input_ids": ids[:max_length], "labels": labels[:max_length]}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, required=True, help="folder for the adapter; must not exist")
    p.add_argument("--base", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--train", type=Path, default=DATA / "train_synthetic.jsonl")
    p.add_argument("--test", type=Path, default=DATA / "test_synthetic.jsonl")
    p.add_argument("--max-steps", type=int, default=800)
    p.add_argument("--batch-size", type=int, default=16, help="lower it if the GPU runs out of memory")
    p.add_argument("--grad-accum", type=int, default=2)
    p.add_argument("--learning-rate", type=float, default=2e-4)
    p.add_argument("--rank", type=int, default=16)
    p.add_argument("--max-length", type=int, default=2048)
    p.add_argument("--limit", type=int, default=0, help="use only this many conversations (quick checks)")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()
    if args.out.exists():
        raise SystemExit(f"{args.out} already exists. Choose a new folder so no adapter is overwritten.")

    tokenizer = AutoTokenizer.from_pretrained(args.base)
    rows = {}
    for split, path in (("train", args.train), ("test", args.test)):
        data = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if args.limit:
            data = random.Random(args.seed).sample(data, min(len(data), args.limit))
        rows[split] = [encode(c, tokenizer, args.max_length) for c in data]
    device = "NVIDIA GPU" if torch.cuda.is_available() else "Apple GPU" if torch.backends.mps.is_available() else "CPU (slow)"
    print(f"{len(rows['train'])} training and {len(rows['test'])} test conversations, on {device}")

    def collate(batch: list[dict]) -> dict:
        width = max(len(b["input_ids"]) for b in batch)
        pad = lambda key, value: torch.tensor([b[key] + [value] * (width - len(b[key])) for b in batch])
        return {"input_ids": pad("input_ids", tokenizer.pad_token_id or 0), "labels": pad("labels", -100),
                "attention_mask": torch.tensor([[1] * len(b["input_ids"]) + [0] * (width - len(b["input_ids"])) for b in batch])}

    model = get_peft_model(
        AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.float32),
        LoraConfig(r=args.rank, lora_alpha=args.rank, lora_dropout=0, bias="none", task_type="CAUSAL_LM",
                   target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    model.print_trainable_parameters()
    trainer = Trainer(
        model=model, data_collator=collate, train_dataset=rows["train"], eval_dataset=rows["test"],
        args=TrainingArguments(
            output_dir=str(args.out), max_steps=args.max_steps, per_device_train_batch_size=args.batch_size,
            per_device_eval_batch_size=args.batch_size, gradient_accumulation_steps=args.grad_accum,
            learning_rate=args.learning_rate, lr_scheduler_type="linear", warmup_steps=min(10, args.max_steps // 10),
            weight_decay=0.001, bf16=torch.cuda.is_available() and torch.cuda.is_bf16_supported(),
            eval_strategy="steps", eval_steps=min(100, args.max_steps), logging_steps=10 if args.max_steps >= 50 else 1,
            save_strategy="no", report_to="none", seed=args.seed, remove_unused_columns=False,
            dataloader_pin_memory=torch.cuda.is_available()))
    started = time.time()
    trainer.train()
    model.save_pretrained(args.out)
    tokenizer.save_pretrained(args.out)
    print(f"\nSaved {args.out} after {(time.time() - started) / 60:.1f} minutes. Score it with:\n"
          f"  python bankco-slm-finetune/scripts/eval_slm.py --runtime torch --adapter {args.out}\n"
          f"Use it in the app: set BANKCO_SLM_ADAPTER={args.out} and start  python run.py --slm torch")


if __name__ == "__main__":
    main()

"""Fine-tunes FunctionGemma-270M on BankCo data via MLX-LM (Apple Silicon).

Same pipeline as train.py but uses MLX instead of Unsloth — runs natively on
Mac with MPS/ANE acceleration. No CUDA required.

Usage:
    python scripts/train_mlx.py --data /path/to/selected_export.jsonl
    python scripts/train_mlx.py --data /path/to/selected_export.jsonl --iters 1000 --test-split 0.1
"""

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="MLX LoRA fine-tune FunctionGemma on BankCo")
    p.add_argument(
        "--model", type=str, default="unsloth/functiongemma-270m-it",
        help="HF model id or local path",
    )
    p.add_argument("--data", type=str, required=True, help="JSONL file (selected_export.jsonl)")
    p.add_argument("--output-dir", type=str, default=str(ROOT / "bankco-functiongemma-mlx"))
    p.add_argument("--iters", type=int, default=500, help="Training iterations")
    p.add_argument("--batch-size", type=int, default=2)
    p.add_argument("--learning-rate", type=float, default=1e-5)
    p.add_argument("--lora-layers", type=int, default=16, help="Number of layers for LoRA")
    p.add_argument("--val-split", type=float, default=0.05)
    p.add_argument("--test-file", type=str, default=None, help="JSONL test file for exact-match eval")
    p.add_argument("--max-seq-length", type=int, default=2048)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def preprocess(args: argparse.Namespace) -> tuple[Path, Path]:
    """Tokenizes the JSONL data using FunctionGemma's chat template + tools,
    then saves train/valid JSONL files in MLX-LM text-completion format."""
    from transformers import AutoTokenizer

    print(f"Loading tokenizer: {args.model}")
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)

    print(f"Loading data: {args.data}")
    with open(args.data) as f:
        rows = [json.loads(line) for line in f if line.strip()]

    # Split
    import random
    random.seed(args.seed)
    random.shuffle(rows)
    split = int(len(rows) * (1 - args.val_split))
    train_rows, valid_rows = rows[:split], rows[split:]

    out_dir = Path(args.output_dir) / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    for name, subset in [("train", train_rows), ("valid", valid_rows)]:
        texts = []
        for row in subset:
            # Remap system -> developer (FunctionGemma expects "developer")
            messages = [
                {**m, "role": "developer"} if m["role"] == "system" else m
                for m in row["messages"]
            ]
            text = tokenizer.apply_chat_template(
                messages,
                tools=row.get("tools", []),
                tokenize=False,
                add_generation_prompt=False,
            )
            # Trim to max_seq_length tokens
            tokens = tokenizer.encode(text)
            if len(tokens) > args.max_seq_length:
                tokens = tokens[: args.max_seq_length]
                text = tokenizer.decode(tokens, skip_special_tokens=False)
            texts.append({"text": text})

        path = out_dir / f"{name}.jsonl"
        with open(path, "w") as f:
            for t in texts:
                f.write(json.dumps(t) + "\n")
        print(f"  {name}: {len(texts)} examples -> {path}")

    return out_dir / "train.jsonl", out_dir / "valid.jsonl"


def train(args: argparse.Namespace, train_path: Path, valid_path: Path) -> None:
    """Runs LoRA fine-tuning via MLX-LM on the pre-tokenized data."""
    import sys

    print(f"Training with MLX-LM LoRA: {args.iters} iterations …")

    data_dir = str(train_path.parent)
    adapter = str(Path(args.output_dir) / "adapters")

    sys.argv = [
        "mlx_lm.lora",
        "--model", args.model,
        "--data", data_dir,
        "--train",
        "--iters", str(args.iters),
        "--batch-size", str(args.batch_size),
        "--learning-rate", str(args.learning_rate),
        "--val-batches", "10",
        "--save-every", "100",
        "--adapter-path", adapter,
        "--seed", str(args.seed),
    ]

    from mlx_lm import lora
    lora.main()


def fuse(args: argparse.Namespace) -> None:
    """Fuses LoRA adapters back into the model for inference."""
    import subprocess, sys

    adapter = str(Path(args.output_dir) / "adapters")
    fused = str(Path(args.output_dir) / "fused")
    print(f"Fusing adapters: {adapter} -> {fused}")
    subprocess.run(
        [
            sys.executable, "-m", "mlx_lm", "fuse",
            "--model", args.model,
            "--adapter-path", adapter,
            "--save-path", fused,
        ],
        check=True,
    )


def evaluate(args: argparse.Namespace, test_paths: list[str]) -> None:
    """Post-training exact-match evaluation on the test set(s)."""
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    from transformers import AutoTokenizer

    if not test_paths:
        return

    print(f"\n{'='*60}")
    print("EVALUATION — exact-match on function name + arguments")
    print(f"{'='*60}")

    model_path = str(Path(args.output_dir) / "fused")
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    model, _ = load(model_path)

    def extract_call(text: str) -> dict | None:
        import re
        m = re.search(r"<start_function_call>call:(\w+)\{(.*?)\}<end_function_call>", text, re.DOTALL)
        if not m:
            return None
        name = m.group(1)
        args_str = m.group(2)
        args = {}
        if args_str.strip():
            try:
                args = json.loads(args_str)
            except json.JSONDecodeError:
                args = {"_raw": args_str}
        return {"name": name, "parameters": args}

    total = 0
    correct_name = 0
    correct_args = 0
    correct_both = 0

    for test_path in test_paths:
        with open(test_path) as f:
            rows = [json.loads(line) for line in f if line.strip()]
        print(f"\n  {Path(test_path).name}: {len(rows)} examples")

        for row in rows:
            if "messages" in row:
                messages = row["messages"]
                expected = messages[-1]["tool_calls"][0]["function"]
                prompt_msgs = messages[:-1]
            elif "question" in row:
                prompt_msgs = json.loads(row["question"]) if isinstance(row["question"], str) else row["question"]
                ans = json.loads(row["answer"]) if isinstance(row["answer"], str) else row["answer"]
                expected = {"name": ans["name"], "arguments": ans.get("parameters", {})}
            else:
                continue

            prompt_msgs = [
                {**m, "role": "developer"} if m["role"] == "system" else m
                for m in prompt_msgs
            ]
            prompt = tokenizer.apply_chat_template(
                prompt_msgs,
                tools=row.get("tools", []),
                tokenize=False,
                add_generation_prompt=True,
            )
            response = generate(model, tokenizer, prompt=prompt, max_tokens=256, sampler=make_sampler(temp=0.001))
            pred = extract_call(response)

            total += 1
            exp_name = expected.get("name", "")
            exp_args = expected.get("arguments", expected.get("parameters", {}))
            if pred and pred["name"] == exp_name:
                correct_name += 1
            if pred and pred.get("parameters") == exp_args:
                correct_args += 1
            if pred and pred["name"] == exp_name and pred.get("parameters") == exp_args:
                correct_both += 1

    nm = correct_name / total * 100 if total else 0
    ar = correct_args / total * 100 if total else 0
    cb = correct_both / total * 100 if total else 0
    print(f"\n  Total: {total}")
    print(f"  Function name accuracy:  {correct_name}/{total} = {nm:.1f}%")
    print(f"  Arguments accuracy:      {correct_args}/{total} = {ar:.1f}%")
    print(f"  Combined (exact match):  {correct_both}/{total} = {cb:.1f}%")


def main() -> None:
    args = parse_args()

    train_path, valid_path = preprocess(args)
    train(args, train_path, valid_path)
    fuse(args)

    if args.test_file:
        evaluate(args, [args.test_file])

    print(f"\nDone. Fused model at {args.output_dir}/fused")
    print("Test with:")
    print(f"  python -m mlx_lm.generate --model {args.output_dir}/fused --prompt '...'")


if __name__ == "__main__":
    main()

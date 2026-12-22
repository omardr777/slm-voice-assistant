"""Score a trained SmolLM2 on the synthetic test set: function accuracy, exact match, latency.

    python bankco-slm-finetune/scripts/eval_slm.py                      # 200 turns, training prompt
    python bankco-slm-finetune/scripts/eval_slm.py --prompt runtime     # prompt used by voice/orchestrator.py
    python bankco-slm-finetune/scripts/eval_slm.py --adapter <folder>   # your own adapter (uses PyTorch)
    python bankco-slm-finetune/scripts/eval_slm.py --limit 0            # every turn (1,201)

Runs on MLX when the converted model exists (Apple Silicon), otherwise on PyTorch (Windows, Linux).

Every assistant turn is one sample; the model sees the true conversation before it.
The test data comes from the same generator as the training data, so scores are an upper bound.
"""

import argparse
import json
import random
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MLX_MODEL = ROOT / "models/smollm2-135m-bankco-mlx-fp16"
ADAPTER = ROOT / "bankco-slm-finetune/models/smollm2-135m-lora"


def mlx_model(path: Path):
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load(str(path))
    sampler = make_sampler(temp=0.0)
    return lambda messages: generate(
        model, tokenizer, max_tokens=64, sampler=sampler,
        prompt=tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True))


def torch_model(base: str, adapter: Path):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tokenizer = AutoTokenizer.from_pretrained(adapter)
    model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32), adapter).merge_and_unload().to(device).eval()

    def call(messages: list[dict]) -> str:
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(text, return_tensors="pt").to(device)
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=64, do_sample=False, pad_token_id=tokenizer.eos_token_id)
        return tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    return call


def as_text(message: dict) -> dict:
    """Serialize tool calls the way training and serving do: JSON in the assistant content."""
    if message.get("tool_calls"):
        fn = message["tool_calls"][0]["function"]
        return {"role": "assistant", "content": json.dumps({"name": fn["name"], "arguments": fn["arguments"]})}
    return {"role": message["role"], "content": message["content"]}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--runtime", choices=["auto", "mlx", "torch"], default="auto")
    p.add_argument("--adapter", type=Path, help=f"LoRA folder for PyTorch (default {ADAPTER.name})")
    p.add_argument("--base", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--data", type=Path, default=ROOT / "bankco-slm-finetune/data/test_synthetic.jsonl")
    p.add_argument("--prompt", choices=["training", "runtime"], default="training")
    p.add_argument("--limit", type=int, default=200, help="random turns to score; 0 = all")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    samples = []
    for line in args.data.read_text(encoding="utf-8").splitlines():
        messages = json.loads(line)["messages"]
        samples += [(messages[:i], m["tool_calls"][0]["function"]) for i, m in enumerate(messages) if m.get("tool_calls")]
    if args.limit:
        samples = random.Random(args.seed).sample(samples, min(args.limit, len(samples)))

    runtime_prompt = None
    if args.prompt == "runtime":
        sys.path.insert(0, str(ROOT))
        from voice.orchestrator import SYSTEM_PROMPT as runtime_prompt

    use_mlx = args.runtime == "mlx" or args.runtime == "auto" and not args.adapter and MLX_MODEL.exists()
    call = mlx_model(MLX_MODEL) if use_mlx else torch_model(args.base, args.adapter or ADAPTER)
    names, exact, times, wrong = 0, 0, [], Counter()
    for history, expected in samples:
        messages = [as_text(m) for m in history]
        if runtime_prompt:
            messages[0] = runtime_prompt
        started = time.perf_counter()
        output = call(messages)
        times.append((time.perf_counter() - started) * 1000)
        try:
            parsed = json.loads(output)
            name, arguments = parsed["name"], parsed.get("arguments", {})
        except (json.JSONDecodeError, KeyError, TypeError):
            name, arguments = "(invalid output)", None
        if name == expected["name"]:
            names += 1
            exact += arguments == expected["arguments"]
        else:
            wrong[f"{expected['name']} -> {name}"] += 1

    n = len(samples)
    print(f"{n} turns, {args.prompt} prompt, {'MLX' if use_mlx else 'PyTorch'}")
    print(f"function accuracy  {names / n:.1%}")
    print(f"exact match        {exact / n:.1%}")
    print(f"latency            mean {statistics.mean(times):.0f} ms, median {statistics.median(times):.0f} ms")
    for pair, count in wrong.most_common(5):
        print(f"  {count}x {pair}")


if __name__ == "__main__":
    main()

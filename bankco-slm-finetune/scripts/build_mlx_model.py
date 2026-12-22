"""Merge the LoRA adapter into SmolLM2 and convert it to the MLX model the app serves.

Run once after cloning, from the repo root (Apple Silicon, about a minute; downloads the ~270 MB base model):
    .venv/bin/python bankco-slm-finetune/scripts/build_mlx_model.py

Writes models/smollm2-135m-bankco-mlx-fp16, which serve_smolm2_mlx.py loads.
"""

import argparse
import shutil
import tempfile
from pathlib import Path

import torch
from mlx_lm import convert
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--base", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--adapter", type=Path, default=ROOT / "bankco-slm-finetune/models/smollm2-135m-lora")
    p.add_argument("--out", type=Path, default=ROOT / "models/smollm2-135m-bankco-mlx-fp16")
    args = p.parse_args()
    if args.out.exists():
        raise SystemExit(f"{args.out} already exists. Delete it first to rebuild.")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    merged = Path(tempfile.mkdtemp(prefix="bankco-merged-"))
    try:
        base = AutoModelForCausalLM.from_pretrained(args.base, dtype=torch.float32)
        PeftModel.from_pretrained(base, args.adapter).merge_and_unload().save_pretrained(merged)
        AutoTokenizer.from_pretrained(args.adapter).save_pretrained(merged)
        convert(str(merged), str(args.out), dtype="float16")
    finally:
        shutil.rmtree(merged)
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()

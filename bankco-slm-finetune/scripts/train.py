"""Fine-tunes FunctionGemma-270M on the BankCo tool-calling dataset via
Unsloth (LoRA + SFTTrainer + train_on_responses_only).

Mirrors the structure of Unsloth's official
FunctionGemma_(270M)-Mobile-Actions.ipynb notebook, swapping the
google/mobile-actions dataset for data/train.jsonl + data/test.jsonl.

Requires a CUDA GPU — Unsloth does not support Apple Silicon. Run this on
the CUDA machine, not the Mac used for the rest of this project.

Usage:
    python scripts/train.py
    python scripts/train.py --max-steps 300 --output-dir bankco-functiongemma-lora
"""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune FunctionGemma on BankCo tool calls")
    parser.add_argument(
        "--model-name", type=str, default="unsloth/functiongemma-270m-it",
        help="Base model to fine-tune",
    )
    parser.add_argument("--train-file", type=str, default=str(ROOT / "data" / "train.jsonl"))
    parser.add_argument("--test-file", type=str, default=str(ROOT / "data" / "test.jsonl"))
    parser.add_argument("--output-dir", type=str, default=str(ROOT / "bankco-functiongemma-lora"))
    parser.add_argument("--max-seq-length", type=int, default=2048)
    parser.add_argument("--lora-r", type=int, default=16)
    parser.add_argument("--lora-alpha", type=int, default=16)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--grad-accum", type=int, default=2)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument(
        "--max-steps", type=int, default=200,
        help="Set to -1 and use --num-epochs for a full run instead of a fixed step count",
    )
    parser.add_argument("--num-epochs", type=float, default=None)
    parser.add_argument("--seed", type=int, default=3407)
    parser.add_argument(
        "--save-gguf", action="store_true",
        help="Also export a merged Q8_0 GGUF after training (needs llama.cpp build deps)",
    )
    return parser.parse_args()


def remap_system_to_developer(messages: list[dict]) -> list[dict]:
    """The dataset was generated with role="system" for portability across
    model families. FunctionGemma's chat template expects the system-equivalent
    turn to use role="developer" instead (per Unsloth's FunctionGemma docs)."""
    return [
        {**m, "role": "developer"} if m["role"] == "system" else m for m in messages
    ]


def main() -> None:
    args = parse_args()

    from unsloth import FastLanguageModel
    from unsloth.chat_templates import train_on_responses_only
    from datasets import load_dataset
    from trl import SFTTrainer, SFTConfig

    print(f"Loading base model: {args.model_name}")
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model_name,
        max_seq_length=args.max_seq_length,
        load_in_4bit=False,
        load_in_8bit=False,
        load_in_16bit=True,
        full_finetuning=False,
    )

    model = FastLanguageModel.get_peft_model(
        model,
        r=args.lora_r,
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        lora_alpha=args.lora_alpha,
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=args.seed,
        use_rslora=False,
        loftq_config=None,
    )

    print(f"Loading dataset: {args.train_file} / {args.test_file}")
    dataset = load_dataset(
        "json",
        data_files={"train": args.train_file, "test": args.test_file},
    )

    def process_row(row: dict) -> dict:
        messages = remap_system_to_developer(row["messages"])
        text = tokenizer.apply_chat_template(
            messages,
            tools=row["tools"],
            tokenize=False,
            add_generation_prompt=False,
        )
        return {"text": text}

    dataset = dataset.map(process_row)

    print("Sample rendered conversation:")
    print(dataset["train"][0]["text"])

    sft_config_kwargs = dict(
        dataset_text_field="text",
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        warmup_steps=5,
        eval_steps=10,
        eval_strategy="steps",
        learning_rate=args.learning_rate,
        logging_steps=1,
        optim="adamw_8bit",
        weight_decay=0.001,
        lr_scheduler_type="linear",
        seed=args.seed,
        report_to="none",
    )
    if args.num_epochs is not None:
        sft_config_kwargs["num_train_epochs"] = args.num_epochs
    else:
        sft_config_kwargs["max_steps"] = args.max_steps

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset["train"],
        eval_dataset=dataset["test"],
        args=SFTConfig(**sft_config_kwargs),
    )

    # Mask the loss to assistant tool-call spans only — otherwise the model
    # would also be trained to reproduce the system prompt and user turns
    # verbatim, diluting the actual tool-calling signal.
    trainer = train_on_responses_only(trainer)

    print("Starting training...")
    trainer.train()

    print(f"Saving LoRA adapter to {args.output_dir}")
    model.save_pretrained(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)

    if args.save_gguf:
        gguf_dir = f"{args.output_dir}-gguf"
        print(f"Exporting merged GGUF (Q8_0) to {gguf_dir}")
        model.save_pretrained_gguf(gguf_dir, tokenizer, quantization_method="Q8_0")

    print("Done.")


if __name__ == "__main__":
    main()

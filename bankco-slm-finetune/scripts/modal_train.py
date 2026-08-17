"""Train FunctionGemma-270M on BankCo data via Modal (L40S GPU).

Usage:
    modal run scripts/modal_train.py
"""

import modal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "unsloth==2026.8.7",
        "transformers>=4.49",
        "datasets",
        "trl",
        "huggingface_hub",
        "accelerate",
    )
    .add_local_file(
        str(DATA_DIR / "train_synthetic.jsonl"),
        "/data/train_synthetic.jsonl",
    )
    .add_local_file(
        str(DATA_DIR / "test_synthetic.jsonl"),
        "/data/test_synthetic.jsonl",
    )
)

app = modal.App("bankco-finetune", image=image)


@app.function(
    gpu="L40S",
    timeout=3600,
    secrets=[modal.Secret.from_name("huggingface")],
)
def train():
    import json
    from unsloth import FastLanguageModel
    from unsloth.chat_templates import train_on_responses_only
    from datasets import load_dataset
    from trl import SFTTrainer, SFTConfig

    dataset = load_dataset("json", data_files={
        "train": "/data/train_synthetic.jsonl",
        "test": "/data/test_synthetic.jsonl",
    })
    print(f"Train: {len(dataset['train'])} | Test: {len(dataset['test'])}")

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name="unsloth/functiongemma-270m-it",
        max_seq_length=5000,
        load_in_4bit=False,
        load_in_16bit=True,
        full_finetuning=False,
    )

    model = FastLanguageModel.get_peft_model(
        model, r=16,
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],
        lora_alpha=16, lora_dropout=0, bias="none",
        use_gradient_checkpointing="unsloth", random_state=42,
    )

    def process_row(row):
        messages = [{**m, "role": "developer"} if m["role"] == "system" else m for m in row["messages"]]
        text = tokenizer.apply_chat_template(messages, tools=row["tools"], tokenize=False, add_generation_prompt=False)
        return {"text": text}

    dataset = dataset.map(process_row)

    trainer = SFTTrainer(
        model=model, tokenizer=tokenizer,
        train_dataset=dataset["train"], eval_dataset=dataset["test"],
        args=SFTConfig(
            dataset_text_field="text", max_seq_length=5000,
            per_device_train_batch_size=16, gradient_accumulation_steps=2,
            warmup_steps=10, max_steps=600, eval_steps=100, eval_strategy="steps",
            learning_rate=2e-4, logging_steps=5,
            optim="adamw_8bit", weight_decay=0.001, lr_scheduler_type="linear",
            seed=42, report_to="none",
        ),
    )
    trainer = train_on_responses_only(trainer)
    trainer.train()

    # Save locally in the container
    output = "/output"
    model.save_pretrained(output)
    tokenizer.save_pretrained(output)
    model.save_pretrained_gguf(f"{output}-gguf", tokenizer, quantization_method="Q8_0")
    print(f"✓ Saved to {output} and {output}-gguf")


@app.local_entrypoint()
def main():
    train.remote()

"""Train SmolLM2-135M on BankCo data via Modal (L40S GPU)."""

import modal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "unsloth",
        "transformers>=4.49",
        "datasets",
        "trl",
        "huggingface_hub",
        "accelerate",
    )
    .add_local_file(str(DATA_DIR / "train_synthetic.jsonl"), "/data/train_synthetic.jsonl")
    .add_local_file(str(DATA_DIR / "test_synthetic.jsonl"), "/data/test_synthetic.jsonl")
)

app = modal.App("bankco-finetune-smollm", image=image)

vol = modal.Volume.from_name("bankco-models", create_if_missing=True)


@app.function(gpu="L40S", timeout=5400, secrets=[modal.Secret.from_name("huggingface")], volumes={"/output": vol})
def train(
    model_name: str = "HuggingFaceTB/SmolLM2-135M-Instruct",
    output_dir: str = "",
    max_steps: int = 1500,
    save_gguf: bool = False,
):
    if not output_dir:
        output_dir = f"/output/{model_name.split('/')[-1].replace('-Instruct','').lower()}-lora"
    import json, torch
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
        model_name=model_name,
        max_seq_length=2048,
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
        # SmolLM2 doesn't have native tool_calls — serialize as JSON text
        msgs = []
        for m in row["messages"]:
            if m["role"] == "assistant" and m.get("tool_calls"):
                fn = m["tool_calls"][0]["function"]
                m = {**m, "content": json.dumps({"name": fn["name"], "arguments": fn["arguments"]})}
            msgs.append(m)
        text = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=False)
        return {"text": text}

    dataset = dataset.map(process_row)

    trainer = SFTTrainer(
        model=model, tokenizer=tokenizer,
        train_dataset=dataset["train"], eval_dataset=dataset["test"],
        args=SFTConfig(
            dataset_text_field="text", max_seq_length=2048,
            per_device_train_batch_size=16, gradient_accumulation_steps=2,
             warmup_steps=10, max_steps=max_steps, eval_steps=100, eval_strategy="steps",
            learning_rate=2e-4, logging_steps=10,
            optim="adamw_8bit", weight_decay=0.001, lr_scheduler_type="linear",
            seed=42, report_to="none",
        ),
    )
    trainer = train_on_responses_only(
        trainer,
        instruction_part="<|im_start|>user\n",
        response_part="<|im_start|>assistant\n",
    )
    trainer.train()

    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    if save_gguf:
        gguf_dir = f"{output_dir}-gguf"
        model.save_pretrained_gguf(gguf_dir, tokenizer, quantization_method="Q8_0")
        print(f"✓ Saved GGUF to {gguf_dir}")
    print(f"✓ Saved to {output_dir}")


@app.local_entrypoint()
def main(
    model_name: str = "HuggingFaceTB/SmolLM2-135M-Instruct",
    max_steps: int = 1500,
    save_gguf: bool = False,
):
    train.remote(model_name=model_name, max_steps=max_steps, save_gguf=save_gguf)

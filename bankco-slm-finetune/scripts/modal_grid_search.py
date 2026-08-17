"""Grid search SmolLM2-135M and 360M on BankCo data via Modal (L40S GPU)."""

import asyncio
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

app = modal.App("bankco-grid-search", image=image)
vol = modal.Volume.from_name("bankco-models", create_if_missing=True)


@app.function(
    gpu="L40S",
    timeout=1800,
    secrets=[modal.Secret.from_name("huggingface")],
    volumes={"/output": vol},
)
@modal.concurrent(max_inputs=3)
def train_one(
    model_name: str,
    run_label: str,
    lora_r: int = 16,
    lora_alpha: int = 16,
    learning_rate: float = 2e-4,
    batch_size: int = 16,
    grad_accum: int = 2,
    max_steps: int = 600,
):
    import json, torch
    from unsloth import FastLanguageModel
    from unsloth.chat_templates import train_on_responses_only
    from datasets import load_dataset
    from trl import SFTTrainer, SFTConfig

    dataset = load_dataset("json", data_files={
        "train": "/data/train_synthetic.jsonl",
        "test": "/data/test_synthetic.jsonl",
    })

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name,
        max_seq_length=2048,
        load_in_4bit=False,
        load_in_16bit=True,
        full_finetuning=False,
        device_map=None,
    )

    model = FastLanguageModel.get_peft_model(
        model, r=lora_r,
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"],
        lora_alpha=lora_alpha, lora_dropout=0, bias="none",
        use_gradient_checkpointing="unsloth", random_state=42,
    )

    def process_row(row):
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
            per_device_train_batch_size=batch_size, gradient_accumulation_steps=grad_accum,
            warmup_steps=10, max_steps=max_steps, eval_steps=100, eval_strategy="steps",
            learning_rate=learning_rate, logging_steps=10,
            optim="adamw_8bit", weight_decay=0.001, lr_scheduler_type="linear",
            seed=42, report_to="none",
        ),
    )
    trainer = train_on_responses_only(
        trainer,
        instruction_part="<|im_start|>user\n",
        response_part="<|im_start|>assistant\n",
    )
    result = trainer.train()

    # Extract final eval loss
    eval_loss = None
    for log in reversed(result.log_history):
        if "eval_loss" in log:
            eval_loss = log["eval_loss"]
            break

    output_dir = f"/output/{run_label}"
    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)

    return {
        "run": run_label,
        "model": model_name,
        "lora_r": lora_r,
        "lora_alpha": lora_alpha,
        "lr": learning_rate,
        "batch_size": batch_size,
        "grad_accum": grad_accum,
        "max_steps": max_steps,
        "eval_loss": float(eval_loss) if eval_loss else None,
    }


@app.local_entrypoint()
async def main():
    # Grid definition
    models = [
        "HuggingFaceTB/SmolLM2-135M-Instruct",
        "HuggingFaceTB/SmolLM2-360M-Instruct",
    ]
    lrs = [1e-4, 2e-4, 5e-4]
    lora_rs = [8, 16]
    base_batch = {  # smaller model can handle bigger batch
        "HuggingFaceTB/SmolLM2-135M-Instruct": (24, 2),
        "HuggingFaceTB/SmolLM2-360M-Instruct": (16, 2),
    }

    runs = []
    for model in models:
        batch, ga = base_batch[model]
        for lr in lrs:
            for r in lora_rs:
                label = f"{model.split('/')[-1].replace('-Instruct','')}_r{r}_lr{lr:.0e}_bs{batch}"
                runs.append((model, label, r, r, lr, batch, ga))

    print(f"Submitting {len(runs)} parallel runs...")
    results = []
    for m, label, r, a, lr, bs, ga in runs:
        res = train_one.remote.aio(m, label, r, a, lr, bs, ga)
        results.append(res)

    all_results = await asyncio.gather(*results)

    # Print sorted results
    print("\n" + "=" * 90)
    print("RESULTS — sorted by eval loss")
    print("=" * 90)
    print(f"{'Run':<40} {'Model':<15} {'r':>3} {'LR':>8} {'BS':>4} {'Eval Loss':>10}")
    print("-" * 90)

    for r in sorted(all_results, key=lambda x: x["eval_loss"] or 999):
        print(f"{r['run']:<40} {r['model'].split('/')[-1]:<15} {r['lora_r']:>3} {r['lr']:.0e} {r['batch_size']:>4} {r['eval_loss']:>10.4f}" if r['eval_loss'] else f"{r['run']:<40} {'?':>15} {r['lora_r']:>3} {r['lr']:.0e} {'?':>4} {'N/A':>10}")
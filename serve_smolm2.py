"""OpenAI-compatible API server for SmolLM2-135M + LoRA adapter.

Usage:
    python serve_smolm2.py --port 8002
"""

import argparse, json, os, re
import torch
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

app = FastAPI(title="SmolLM2-BankCo-Server")

MODEL_NAME = os.getenv("BANKCO_SLM_BASE", "HuggingFaceTB/SmolLM2-135M-Instruct")
ADAPTER_PATH = os.getenv("BANKCO_SLM_ADAPTER", "bankco-slm-finetune/models/smollm2-135m-lora")
MODEL_DEVICE = os.getenv("BANKCO_SLM_DEVICE", "cpu")
QUANTIZE = os.getenv("BANKCO_SLM_QUANTIZE", "none")
MAX_NEW_TOKENS = int(os.getenv("BANKCO_SLM_MAX_NEW_TOKENS", "64"))
MODEL_DTYPE = torch.float16 if MODEL_DEVICE == "mps" else torch.float32

# ── Load once at startup ──
print(f"Loading {MODEL_NAME}...")
base = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype=MODEL_DTYPE)
model = PeftModel.from_pretrained(base, ADAPTER_PATH)
if QUANTIZE == "int8":
    model = torch.ao.quantization.quantize_dynamic(
        model, {torch.nn.Linear}, dtype=torch.qint8
    )
if MODEL_DEVICE != "cpu":
    model.to(MODEL_DEVICE)
tokenizer = AutoTokenizer.from_pretrained(ADAPTER_PATH)
model.eval()
print(f"Model loaded (device={MODEL_DEVICE}, quantize={QUANTIZE}, max_tokens={MAX_NEW_TOKENS})")


class ChatMessage(BaseModel):
    role: str
    content: str | None = None
    tool_calls: list | None = None


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    temperature: float = 0.1
    max_tokens: int = MAX_NEW_TOKENS


@app.post("/v1/chat/completions")
def chat(req: ChatRequest):
    # Build prompt — include tool definitions in system message if present
    msgs = []
    for m in req.messages:
        role = m.role
        content = m.content or ""
        if m.tool_calls:
            tool_call = m.tool_calls[0] if isinstance(m.tool_calls, list) else m.tool_calls
            function = tool_call.get("function", {}) if isinstance(tool_call, dict) else tool_call.function
            if isinstance(function, dict):
                name = function.get("name", "")
                arguments = function.get("arguments", "{}")
            else:
                name = function.name
                arguments = function.arguments
            content = json.dumps({"name": name, "arguments": arguments})
        msgs.append({"role": role, "content": content})

    text = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt")
    if MODEL_DEVICE != "cpu":
        inputs = {key: value.to(MODEL_DEVICE) for key, value in inputs.items()}
    with torch.inference_mode():
        out = model.generate(**inputs, max_new_tokens=req.max_tokens, temperature=req.temperature, do_sample=True if req.temperature > 0 else False)
    input_length = inputs["input_ids"].shape[1]
    resp = tokenizer.decode(out[0][input_length:], skip_special_tokens=True).strip()

    # Try to parse as JSON tool call
    tool_calls = None
    content = resp
    try:
        parsed = json.loads(resp)
        if "name" in parsed:
            tool_calls = [{
                "type": "function",
                "function": {
                    "name": parsed["name"],
                    "arguments": json.dumps(parsed.get("arguments", {}))
                }
            }]
            content = ""
    except (json.JSONDecodeError, TypeError):
        pass

    return JSONResponse({
        "choices": [{
            "message": {
                "role": "assistant",
                "content": content,
                "tool_calls": tool_calls,
            }
        }]
    })


@app.get("/health")
def health():
    return {"status": "ok", "device": MODEL_DEVICE, "quantize": QUANTIZE}


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8002)
    parser.add_argument("--host", type=str, default="127.0.0.1")
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)

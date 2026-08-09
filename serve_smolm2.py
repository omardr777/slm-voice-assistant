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

MODEL_NAME = "HuggingFaceTB/SmolLM2-135M-Instruct"
ADAPTER_PATH = "bankco-slm-finetune/models/smollm2-135m-lora"
MAX_NEW_TOKENS = 80

# ── Load once at startup ──
print(f"Loading {MODEL_NAME}...")
base = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float32)
model = PeftModel.from_pretrained(base, ADAPTER_PATH)
tokenizer = AutoTokenizer.from_pretrained(ADAPTER_PATH)
model.eval()
print("✓ Model loaded")


class ChatMessage(BaseModel):
    role: str
    content: str | None = None
    tool_calls: list | None = None


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    temperature: float = 0.1
    max_tokens: int = 80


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
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=req.max_tokens, temperature=req.temperature, do_sample=True if req.temperature > 0 else False)
    resp = tokenizer.decode(out[0][len(inputs.input_ids[0]):], skip_special_tokens=True).strip()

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
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8002)
    parser.add_argument("--host", type=str, default="127.0.0.1")
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)

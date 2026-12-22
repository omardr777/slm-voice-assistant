"""Fast MLX inference server for SmolLM2 — M3-native, 4-bit quantized.

Usage:
    python serve_smolm2_mlx.py --port 8002
"""

import argparse, json, os, re
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

MODEL_PATH = os.getenv("BANKCO_SLM_MLX_MODEL", "models/smollm2-135m-bankco-mlx-fp16")

app = FastAPI()

from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler

print(f"Loading MLX model from {MODEL_PATH}...")
model, tokenizer = load(MODEL_PATH)
print("MLX model loaded")


class ChatMessage(BaseModel):
    role: str
    content: str | None = None
    tool_calls: list | None = None


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    temperature: float = 0.0
    max_tokens: int = 64


@app.post("/v1/chat/completions")
def chat(req: ChatRequest):
    msgs = []
    for m in req.messages:
        role = m.role
        content = m.content or ""
        if m.tool_calls:
            tool_call = m.tool_calls[0]
            function = tool_call.get("function", {}) if isinstance(tool_call, dict) else tool_call.function
            if isinstance(function, dict):
                name = function.get("name", "")
                arguments = function.get("arguments", "{}")
            else:
                name = function.name
                arguments = function.arguments
            content = json.dumps({"name": name, "arguments": arguments})
        msgs.append({"role": role, "content": content})
    prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    
    response = generate(
        model, tokenizer, prompt=prompt,
        max_tokens=req.max_tokens,
        sampler=make_sampler(temp=0.0 if req.temperature == 0 else req.temperature),
    )
    
    # Parse JSON tool call from response
    tool_calls = None
    content = response
    try:
        parsed = json.loads(response)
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
    return {"status": "ok", "runtime": "mlx", "model": MODEL_PATH}


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8002)
    args = parser.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port)

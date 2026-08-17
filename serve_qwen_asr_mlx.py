"""MLX Qwen3-ASR service for the Apple Silicon voice pipeline.

Run with the isolated MLX environment:
    .venv-mlx/bin/python serve_qwen_asr_mlx.py --port 8007
"""

import argparse
import os
import tempfile

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse

MODEL_PATH = "mlx-community/Qwen3-ASR-0.6B-8bit"
app = FastAPI(title="Qwen3-ASR MLX Server")

from mlx_audio.stt import load

print(f"Loading MLX ASR model from {MODEL_PATH}...")
model = load(MODEL_PATH)
print("MLX ASR model loaded")


def _write_wav(audio_data: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_data)
        return tmp.name


@app.post("/v1/audio/transcriptions")
async def transcribe(audio: UploadFile = File(...)):
    audio_data = await audio.read()
    path = _write_wav(audio_data)
    try:
        result = model.generate(path, language="English")
        return {"text": result.text}
    finally:
        os.unlink(path)


@app.get("/health")
def health():
    return {"status": "ok", "runtime": "mlx", "model": MODEL_PATH}


if __name__ == "__main__":
    import uvicorn

    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8007)
    args = parser.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port)

# BankCo Voice Banking Assistant

A voice-enabled banking assistant: a React dashboard where users speak natural-language
requests, and a local pipeline transcribes, routes, and executes them against a real
banking API — powered by a fine-tuned small language model (SLM) running entirely on-device.

```
Browser (React) → Voice HTTP Server (FastAPI) → ASR → SLM → Orchestrator → TTS → Browser
                                                      │
                                              SmolLM2-135M (LoRA)
```

## Components

| Directory / file | Purpose |
|---|---|
| `backend/` | FastAPI banking backend — auth, accounts, cards, transactions, beneficiaries |
| `frontend/` | React + TypeScript admin dashboard with the embedded voice assistant |
| `voice/` | Voice pipeline package: `asr.py` (ASR backends), `orchestrator.py` (SLM client + dialogue manager), `tts.py` (TTS backends) |
| `voice_http_server.py` | HTTP endpoint (POST `/`) — receives browser audio, runs ASR → SLM → TTS, returns JSON + WAV |
| `serve_smolm2.py` / `serve_smolm2_mlx.py` | OpenAI-compatible inference servers for the fine-tuned SmolLM2 model (PyTorch / MLX) |
| `serve_qwen_asr_mlx.py` | Isolated MLX Qwen3-ASR service |
| `bankco-slm-finetune/` | Fine-tuning data, dataset generation, and training scripts for the SLM |

## Running

One command (seeds demo data, then starts backend, SLM, ASR, voice server, and frontend):

```bash
./run.sh
```

Demo credentials: `demo@bankco.io` / `demo1234`. Dashboard at http://localhost:5173.

To run the services manually instead:

```bash
source .venv/bin/activate

# 1. Banking backend
cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 &

# 2. SmolLM2 inference (MLX)
python serve_smolm2_mlx.py --port 8002 &

# 3. Qwen3-ASR (isolated MLX environment)
.venv-mlx/bin/python serve_qwen_asr_mlx.py --port 8007 &

# 4. Voice HTTP server
python voice_http_server.py --port 8766 --slm-port 8002 --asr-backend qwen-mlx --mlx-asr-url http://127.0.0.1:8007 &

# 5. Frontend
cd frontend && npm run dev
```

## Voice pipeline

1. Browser records via `MediaRecorder` (WebM/Opus or MP4) and POSTs to `:8766`
2. Server decodes to 16 kHz PCM via `ffmpeg`
3. ASR transcribes speech → text
4. The SLM returns a structured function call for the intent and its slots
5. `TextOrchestrator` handles slot elicitation, then executes against the backend
6. TTS synthesizes the response, returned as base64 WAV for playback

The SLM covers 16 banking functions — balances, statements, transfers, beneficiaries,
bill payments, card management, fraud reports, and human handoff.

## SLM fine-tuning

See [`bankco-slm-finetune/`](bankco-slm-finetune/) for the dataset, generation, and
training scripts. The model is `HuggingFaceTB/SmolLM2-135M-Instruct` fine-tuned with a
LoRA adapter to emit `{"name": ..., "arguments": {...}}` tool calls.

## Requirements

- Python 3.11+ with venv at `.venv/`
- `ffmpeg` (`brew install ffmpeg`)
- Node.js for the frontend
- Optional MLX ASR uses an isolated `.venv-mlx/` environment

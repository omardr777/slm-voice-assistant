# BankCo Voice Assistant — Project Handoff

## Architecture Overview

```
Browser (React) → Voice HTTP Server (FastAPI) → ASR → SLM → Orchestrator → TTS → Browser
                                                      │
                                              SmolLM2-135M (LoRA)
```

---

## Running Services (working)

| Service | Port | Command | Status |
|---|---|---|---|
| Banking Backend | 8001 | `cd backend && uvicorn app.main:app --port 8001` | ✓ running |
| SmolLM2 Inference | 8002 | `python serve_smolm2_mlx.py --port 8002` | ✓ running |
| Qwen3-ASR MLX | 8007 | `.venv-mlx/bin/python serve_qwen_asr_mlx.py --port 8007` | ✓ running |
| Voice HTTP Server | 8766 | `python voice_http_server.py --port 8766 --slm-port 8002 --asr-backend qwen-mlx` | ✓ running |
| React Frontend | 5173 | `cd frontend && npm run dev` | ✓ running |

**To restart all services after reboot:**

```bash
cd /Users/omardr777/Desktop/programming/projects/ai/distil-voice-assistant-banking
source .venv/bin/activate

# 1. Backend
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001 &
sleep 2

# 2. SmolLM2 MLX
python serve_smolm2_mlx.py --port 8002 &
sleep 30  # model loading takes ~30s

# 3. Qwen3-ASR MLX (separate environment; transformers 5.x)
.venv-mlx/bin/python serve_qwen_asr_mlx.py --port 8007 &
sleep 45  # model loading takes ~40s

# 4. Voice server
python voice_http_server.py --port 8766 --slm-port 8002 --asr-backend qwen-mlx --mlx-asr-url http://127.0.0.1:8007 &
sleep 45  # ASR+TTS loading takes ~40s

# 5. Frontend
cd frontend && npm run dev &
```

---

## Key Files

| File | Purpose |
|---|---|
| `voice_http_server.py` | HTTP endpoint (POST /) — receives WebM audio, runs MLX ASR→MLX SLM→Kokoro TTS, returns JSON + base64 WAV; `/stream` provides NDJSON progress |
| `serve_smolm2_mlx.py` | MLX FastAPI wrapper for `models/smollm2-135m-bankco-mlx-fp16`; exposes `/v1/chat/completions` (OpenAI-compatible) |
| `serve_qwen_asr_mlx.py` | Isolated MLX Qwen3-ASR-0.6B-8bit service on port 8007 |
| `voice/orchestrator.py` | `SLMClient` (OpenAI SDK client for SLM) + `TextOrchestrator` (dialogue manager + response templates) + `BankingAPIClient` (backend API client) |
| `voice/asr.py` | Qwen PyTorch, MLX Qwen client, and optional Whisper Tiny ASR backends |
| `voice/tts.py` | `KokoroTTS` — fast default 82M TTS voice, plus macOS `say` and Qwen3 voice-clone backends |
| `frontend/src/components/VoiceAssistant.tsx` | React component — floating circle button with chat panel. Records via MediaRecorder, POSTs to :8766, plays audio response |
| `bankco-slm-finetune/scripts/modal_train_smollm.py` | Modal (cloud) training script for SmolLM2 |
| `bankco-slm-finetune/scripts/train_mlx.py` | MLX training script for Mac (FunctionGemma) |

---

## SmolLM2 Model

- **Base**: `HuggingFaceTB/SmolLM2-135M-Instruct` (135M params, Llama architecture)
- **Adapter**: `bankco-slm-finetune/models/smollm2-135m-lora/` (LoRA r=16)
- **Training**: 2,587 conversations, 800 steps, eval loss 0.0133, 59% function accuracy on test set
- **Inference**: CPU on this Mac, 50-token response in ~2 seconds
- **Format**: Trained to output `{"name": "check_balance", "arguments": {...}}` JSON

---

## Voice Pipeline Flow

1. User clicks circle → browser records via `MediaRecorder` (WebM/Opus)
2. On stop → POSTs `FormData(audio=blob)` to `http://127.0.0.1:8766/`
3. Server decodes WebM → PCM via `ffmpeg -f s16le -ar 16000 -ac 1`
4. `Qwen3ASR.transcribe(audio, 16000)` → text transcript
5. `TextOrchestrator.process_utterance(transcript)`:
   - Sends to SmolLM2 via OpenAI-compatible API → gets function call
   - Matches against banking templates → returns response text
6. `Qwen3TTS.synthesize(response_text)` → audio array
7. Returns JSON `{transcript, response, audio_base64}` → browser plays via `<Audio>` element

### Voice API Coverage

The voice orchestrator covers the 16-function BankCo tool set: balances,
statements, own-account transfers, beneficiary creation and transfers, bill
payments, card cancellation/replacement/activation/PIN reset, fraud reports,
human handoff, and greeting/goodbye/thanks/clarification. Beneficiary transfers
resolve by nickname, email, or email local-part and use the authenticated
browser account.

Qwen ASR remains the default for banking accuracy. Whisper Tiny English is
available for latency experiments with `--asr-backend whisper-tiny`; it is
faster but should be accuracy-tested before becoming the default.

---

## Known Issues

### Voice upload (fixed)
- **Status**: Fixed and verified with WebM and Safari-style MP4 fixtures
- **Root cause**: The browser was sending a real upload, but the local Homebrew `ffmpeg` binary was broken by an `x265` library version mismatch; the client also hard-coded WebM and did not guard empty recordings
- **Fix**: `VoiceAssistant.tsx` negotiates WebM/Opus or MP4, forwards the logged-in browser JWT, records with a 250 ms timeslice, handles microphone/empty-upload errors, surfaces non-2xx server responses, refreshes banking views after a voice action, and times out stalled requests. `voice_http_server.py` chooses the uploaded container, cleans up temp files, runs model work off the event loop, uses the request's authenticated user, auto-selects Apple MPS, uses Kokoro-82M neural TTS by default, warms ASR/TTS at startup, logs stage timings, bounds the pipeline, and exposes `GET /health`. macOS `say` remains available with `--tts-backend mac-say`; Qwen voice cloning remains available with `--tts-backend qwen` and is capped at 256 codec tokens.
- **Debugging**: Check browser console and `/tmp/voice-http.log`. Restart the voice server after repairing ffmpeg if `/health` is unavailable
- **Fallback**: The orchestrator pipeline works perfectly in isolation — test with:
  ```python
  from voice.orchestrator import SLMClient, TextOrchestrator, BankingAPIClient
  slm = SLMClient("model", "not-needed", "http://127.0.0.1:8002/v1")
  backend = BankingAPIClient("http://127.0.0.1:8001", "demo@bankco.io", "demo1234")
  orch = TextOrchestrator(slm, backend)
  print(orch.process_utterance("What is my checking balance?"))
  # Returns: "Your checking balance is $2500.00."
  ```

### Demo credentials
- **Banking dashboard**: `demo@bankco.io` / `demo1234`
- **Frontend URL**: http://localhost:5173

---

## Data Generation (bankco-slm-finetune/)

### Dataset
- **Seed**: 42 conversations in `data/train.jsonl`
- **Synthetic**: ~4,900 conversations in `data/train_full.jsonl` (OpenAI + Gemini)
- **Test**: 353 conversations in `data/test_synthetic.jsonl`
- **Format**: `{"messages": [...], "tools": [...]}` with 16 banking functions

### Server
- **URL**: http://127.0.0.1:8010 (when running)
- **Command**: `cd bankco-slm-finetune && python scripts/server.py`
- **Features**: Browse conversations, filter by provider/function/batch, select + export, generate new examples

### Training on Modal
- **Script**: `bankco-slm-finetune/scripts/modal_train_smollm.py`
- **Models saved**: Modal Volume `bankco-models` → downloaded to `bankco-slm-finetune/models/`
- **Grid search**: `bankco-slm-finetune/scripts/modal_grid_search.py` (needs tqdm fix)

---

## Requirements

- Python 3.11+ with venv at `.venv/`
- `ffmpeg` installed (`brew install ffmpeg`)
- Node.js for frontend
- Key pip packages: `fastapi uvicorn transformers peft torch openai sounddevice numpy websockets`
- ASR/TTS: `qwen-asr qwen-tts kokoro faster-whisper`; optional MLX Qwen ASR uses isolated `.venv-mlx/`

---

## Next Steps (for next agent)

1. **Fix voice audio upload** — done; client MIME negotiation, timesliced recording, container-aware decoding, and health endpoint are implemented and verified
2. **Improve SmolLM2 accuracy** — `modal_train_smollm.py` now defaults to 1500 steps and accepts the 360M model via `--model-name`; cloud training still needs to be run
3. **Add GGUF export** — `modal_train_smollm.py --save-gguf` now exports a merged Q8_0 artifact; cloud training still needs to be run
4. **Test with Qwen3-0.6B GGUF** — the existing model at `models/Qwen3-voice-assistant-slm-0.6B-gguf/` already works with llama-server

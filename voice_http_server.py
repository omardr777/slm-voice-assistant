# Modified from Distil Labs' VoiceTeller (Apache License 2.0). See NOTICE.
"""Simple HTTP voice server — POST audio, get JSON + WAV back."""

import argparse, asyncio, base64, io, json, os, subprocess, tempfile, time, wave
from collections.abc import Callable
import numpy as np
from fastapi import FastAPI, File, Header, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from voice.asr import MLXQwenASR, Qwen3ASR, WhisperASR
from voice.tts import KokoroTTS, MacSayTTS, Qwen3TTS
from voice.orchestrator import SLMClient, BankingAPIClient, TextOrchestrator

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

asr_model = None
tts_model = None
orchestrator = None
active_authorization = None
PIPELINE_TIMEOUT_SECONDS = 90


def _audio_suffix(upload: UploadFile) -> str:
    """Choose a container suffix so ffmpeg can probe browser uploads reliably."""
    filename = (upload.filename or "").lower()
    if filename.endswith((".m4a", ".mp4")) or upload.content_type in {"audio/mp4", "audio/m4a"}:
        return ".m4a"
    if filename.endswith(".ogg") or upload.content_type == "audio/ogg":
        return ".ogg"
    if filename.endswith(".wav") or upload.content_type == "audio/wav":
        return ".wav"
    return ".webm"


def _decode_audio(audio_data: bytes, suffix: str) -> bytes:
    """Decode a browser container to mono 16 kHz signed PCM for ASR."""
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(audio_data)
            tmp_path = tmp.name

        result = subprocess.run(
            [
                "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", tmp_path,
                "-f", "s16le", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", "-",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=30,
        )
        if result.returncode != 0 or not result.stdout:
            detail = result.stderr.decode("utf-8", errors="replace").strip()
            detail = f": {detail[:200]}" if detail else ""
            raise ValueError(f"Audio decode failed{detail}")
        return result.stdout
    except OSError as exc:
        raise ValueError(f"ffmpeg is unavailable: {exc}") from exc
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except FileNotFoundError:
                pass


@app.on_event("startup")
def startup():
    global asr_model, tts_model, orchestrator
    device = args.device
    if device == "auto":
        import torch
        device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    if args.asr_backend == "qwen-mlx":
        print(f"Connecting to MLX Qwen ASR at {args.mlx_asr_url}...")
        asr_model = MLXQwenASR(args.mlx_asr_url)
    elif args.asr_backend in {"whisper", "whisper-tiny"}:
        name = "tiny.en" if args.asr_backend == "whisper-tiny" else args.whisper_model
        print(f"Loading Whisper {name} on CPU...")
        asr_model = WhisperASR(name)
    else:
        print(f"Loading Qwen ASR on {device}...")
        asr_model = Qwen3ASR(device=device)
    if args.tts_backend == "kokoro":
        print(f"Loading Kokoro TTS ({args.kokoro_voice}) on {device}...")
        tts_model = KokoroTTS(voice=args.kokoro_voice, device=device)
    elif args.tts_backend == "mac-say":
        print("Using macOS system TTS")
        tts_model = MacSayTTS()
    else:
        print(f"Loading TTS on {device}...")
        tts_model = Qwen3TTS(device=device)
    slm = SLMClient("model", "not-needed", f"http://127.0.0.1:{args.slm_port}/v1")
    backend = BankingAPIClient(f"http://127.0.0.1:{args.backend_port}", "demo@bankco.io", "demo1234")
    orchestrator = TextOrchestrator(slm, backend, debug=False)
    print("Warming up ASR/TTS...")
    asr_model.transcribe(np.zeros(1600, dtype=np.float32), 16000)
    tts_model.synthesize("Ready.")
    print("Ready")


def _run_pipeline(
    audio_data: bytes,
    suffix: str,
    authorization: str | None = None,
    progress: Callable[[dict], None] | None = None,
) -> dict:
    """Run blocking model work outside FastAPI's event loop."""
    global active_authorization
    if authorization:
        if authorization != active_authorization:
            orchestrator.reset()
            active_authorization = authorization
        orchestrator.backend.set_access_token(authorization)
    started = time.perf_counter()
    pcm_data = _decode_audio(audio_data, suffix)
    decoded_at = time.perf_counter()
    audio_np = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32) / 32768.0
    if progress:
        progress({"type": "stage", "stage": "transcribing"})
    transcript = asr_model.transcribe(audio_np, 16000)
    print(f"[ASR] {transcript[:200]}")
    asr_at = time.perf_counter()
    if not transcript.strip():
        print(f"[TIMING] decode={decoded_at - started:.2f}s asr={asr_at - decoded_at:.2f}s total={asr_at - started:.2f}s")
        return {"transcript": "", "response": "I didn't catch that."}

    if progress:
        progress({"type": "stage", "stage": "thinking", "transcript": transcript})
    response_text = orchestrator.process_utterance(transcript) or "I'm not sure how to help with that."
    orchestrated_at = time.perf_counter()
    if progress:
        progress({
            "type": "stage",
            "stage": "synthesizing",
            "transcript": transcript,
            "response": response_text,
        })
    tts_result = tts_model.synthesize(response_text)
    tts_at = time.perf_counter()
    encode_started = time.perf_counter()
    result_data = {"transcript": transcript, "response": response_text}
    if tts_result is not None:
        if isinstance(tts_result, tuple):
            tts_audio, sample_rate = tts_result
        else:
            tts_audio, sample_rate = tts_result, 24000
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes((np.asarray(tts_audio) * 32767).astype(np.int16).tobytes())
        result_data["audio_base64"] = base64.b64encode(buf.getvalue()).decode()
    encoded_at = time.perf_counter()
    timings = getattr(orchestrator, "last_timings", {})
    print(
        f"[TIMING] decode={decoded_at - started:.3f}s "
        f"asr={asr_at - decoded_at:.3f}s "
        f"slm_http={timings.get('slm_ms', 0) / 1000:.3f}s "
        f"backend={timings.get('backend_ms', 0) / 1000:.3f}s "
        f"orchestration_total={timings.get('orchestrator_total_ms', 0) / 1000:.3f}s "
        f"tts={tts_at - orchestrated_at:.3f}s "
        f"wav_base64={encoded_at - encode_started:.3f}s "
        f"total={encoded_at - started:.3f}s"
    )
    return result_data


def _stream_event(payload: dict) -> str:
    return json.dumps(payload, separators=(",", ":")) + "\n"


@app.post("/")
async def process_audio(
    audio: UploadFile = File(...),
    authorization: str | None = Header(default=None),
):
    request_started = time.perf_counter()
    try:
        audio_data = await audio.read()
        upload_read_at = time.perf_counter()
        print(f"[AUDIO] Received {len(audio_data)} bytes ({audio.content_type}, {audio.filename})")
        if len(audio_data) < 1000:
            return JSONResponse({"error": "Audio upload was empty or too short."}, status_code=400)

        result = await asyncio.wait_for(
            asyncio.to_thread(_run_pipeline, audio_data, _audio_suffix(audio), authorization),
            timeout=PIPELINE_TIMEOUT_SECONDS,
        )
        pipeline_returned_at = time.perf_counter()
        response = JSONResponse(result)
        response_ready_at = time.perf_counter()
        print(
            f"[REQUEST_TIMING] upload_read={upload_read_at - request_started:.3f}s "
            f"pipeline_wait={pipeline_returned_at - upload_read_at:.3f}s "
            f"json_response={response_ready_at - pipeline_returned_at:.3f}s "
            f"server_total={response_ready_at - request_started:.3f}s"
        )
        return response
    except asyncio.TimeoutError:
        print(f"[ERROR] Voice pipeline exceeded {PIPELINE_TIMEOUT_SECONDS}s")
        return JSONResponse(
            {"error": "Voice processing timed out. Please try again."}, status_code=504
        )
    except ValueError as e:
        return JSONResponse({"error": str(e)[:200]}, status_code=400)
    except Exception as e:
        import traceback
        print(f"[ERROR] {e}")
        traceback.print_exc()
        return JSONResponse({"error": str(e)[:200]}, status_code=500)


@app.post("/stream")
async def process_audio_stream(
    audio: UploadFile = File(...),
    authorization: str | None = Header(default=None),
):
    async def event_stream():
        try:
            audio_data = await audio.read()
            if len(audio_data) < 1000:
                yield _stream_event({"type": "error", "error": "Audio upload was empty or too short."})
                return

            loop = asyncio.get_running_loop()
            events: asyncio.Queue[dict] = asyncio.Queue()

            def progress(event: dict) -> None:
                loop.call_soon_threadsafe(events.put_nowait, event)

            task = asyncio.create_task(
                asyncio.to_thread(_run_pipeline, audio_data, _audio_suffix(audio), authorization, progress)
            )
            yield _stream_event({"type": "stage", "stage": "transcribing"})

            while True:
                if task.done() and events.empty():
                    break
                try:
                    event = await asyncio.wait_for(events.get(), timeout=0.1)
                    yield _stream_event(event)
                except asyncio.TimeoutError:
                    continue

            result = await asyncio.wait_for(task, timeout=PIPELINE_TIMEOUT_SECONDS)
            yield _stream_event({"type": "complete", "result": result})
        except asyncio.TimeoutError:
            yield _stream_event({"type": "error", "error": "Voice processing timed out. Please try again."})
        except Exception as exc:
            print(f"[ERROR] Streaming voice pipeline: {exc}")
            yield _stream_event({"type": "error", "error": str(exc)[:200]})

    from fastapi.responses import StreamingResponse
    return StreamingResponse(event_stream(), media_type="application/x-ndjson")


@app.get("/health")
def health():
    return {"status": "ok", "ready": asr_model is not None and tts_model is not None and orchestrator is not None}


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--slm-port", type=int, default=8002)
    parser.add_argument("--backend-port", type=int, default=8001)
    parser.add_argument("--device", type=str, default="auto", choices=["auto", "cpu", "mps", "cuda"])
    parser.add_argument("--asr-backend", type=str, default="qwen", choices=["qwen", "qwen-mlx", "whisper", "whisper-tiny"])
    parser.add_argument("--whisper-model", type=str, default="base.en")
    parser.add_argument("--mlx-asr-url", type=str, default="http://127.0.0.1:8007")
    parser.add_argument("--tts-backend", type=str, default="kokoro", choices=["kokoro", "mac-say", "qwen"])
    parser.add_argument("--kokoro-voice", type=str, default="af_heart")
    global args
    args = parser.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port)

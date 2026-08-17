"""WebSocket voice assistant — browser records, server runs ASR → SLM → TTS.

Usage:
    python voice_server.py --slm-port 8002 --backend-url http://127.0.0.1:8001
"""

import argparse, asyncio, io, json, os, sys, subprocess, tempfile, wave
import numpy as np
import websockets

sys.path.insert(0, os.path.dirname(__file__))

from asr import Qwen3ASR
from tts import Qwen3TTS
from orchestrator import SLMClient, BankingAPIClient, TextOrchestrator


async def handler(websocket, orchestrator, asr_model, tts_model):
    audio_buffer = bytearray()
    sample_rate = 16000

    async for message in websocket:
        if isinstance(message, bytes):
            audio_buffer.extend(message)
            print(f"[BINARY] +{len(message)} bytes (total: {len(audio_buffer)})")
        elif isinstance(message, str):
            print(f"[TEXT] {message[:200]}")
            data = json.loads(message)
            if data.get("type") == "end":
                if len(audio_buffer) < 1000:
                    await websocket.send(json.dumps({"type": "error", "message": "Too short"}))
                    audio_buffer = bytearray()
                    continue

                try:
                    # Decode WebM → raw PCM via ffmpeg directly
                    import tempfile as _tmpfile
                    
                    tmp = _tmpfile.NamedTemporaryFile(suffix=".webm", delete=False)
                    tmp.write(bytes(audio_buffer))
                    tmp.close()
                    print(f"[AUDIO] {len(audio_buffer)} bytes saved to {tmp.name}")
                    
                    result = subprocess.run(
                        ["ffmpeg", "-y", "-i", tmp.name, "-f", "s16le", "-acodec", "pcm_s16le",
                         "-ar", str(sample_rate), "-ac", "1", "-"],
                        capture_output=True,
                        timeout=10,
                    )
                    print(f"[FFMPEG] rc={result.returncode} stdout={len(result.stdout)} stderr={result.stderr[:200]}")
                    # Keep the tmp file for debugging
                    # os.unlink(tmp.name)
                    
                    if result.returncode != 0 or len(result.stdout) == 0:
                        await websocket.send(json.dumps({"type": "error", "message": "Audio decode failed"}))
                        audio_buffer = bytearray()
                        continue
                    
                    audio = np.frombuffer(result.stdout, dtype=np.int16).astype(np.float32) / 32768.0
                    audio_buffer = bytearray()
                    transcript = asr_model.transcribe(audio, sample_rate)
                    print(f"[ASR] {transcript[:100]}")
                    
                    if not transcript.strip():
                        await websocket.send(json.dumps({"type": "text", "transcript": "", "response": "I didn't catch that."}))
                        continue

                    response_text = orchestrator.process_utterance(transcript) or "I'm not sure how to help with that."
                    print(f"[ORCH] {response_text[:100]}")

                    tts_audio = tts_model.synthesize(response_text)
                    if tts_audio is not None:
                        buf = io.BytesIO()
                        with wave.open(buf, "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(24000)
                            wf.writeframes((tts_audio * 32767).astype(np.int16).tobytes())
                        await websocket.send(json.dumps({
                            "type": "result",
                            "transcript": transcript,
                            "response": response_text,
                        }) + "\n" + buf.getvalue())
                    else:
                        await websocket.send(json.dumps({
                            "type": "text",
                            "transcript": transcript,
                            "response": response_text,
                        }))
                except Exception as e:
                    import traceback as _tb2
                    print(f"[ERROR] {e}")
                    _tb2.print_exc()
                    await websocket.send(json.dumps({"type": "error", "message": str(e)[:200]}))


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--slm-port", type=int, default=8002)
    parser.add_argument("--backend-url", type=str, default="http://127.0.0.1:8001")
    args = parser.parse_args()

    print("Loading ASR...")
    asr_model = Qwen3ASR(device="cpu")
    print("Loading TTS...")
    tts_model = Qwen3TTS()

    print(f"Connecting to SLM at port {args.slm_port}...")
    slm_client = SLMClient("model", "not-needed", f"http://127.0.0.1:{args.slm_port}/v1")
    
    # Try to connect to banking backend (optional for text-only demo)
    try:
        backend = BankingAPIClient(args.backend_url, "demo@bankco.com", "demo123")
        print("✓ Banking backend connected")
    except Exception:
        backend = BankingAPIClient(args.backend_url, "", "")
        print("⚠ Backend unavailable — voice commands return text only")

    orchestrator = TextOrchestrator(slm_client, backend, debug=False)
    print(f"✓ Voice server ready on ws://127.0.0.1:{args.port}")
    
    async with websockets.serve(
        lambda ws: handler(ws, orchestrator, asr_model, tts_model),
        "127.0.0.1", args.port, max_size=10_000_000,
    ):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())

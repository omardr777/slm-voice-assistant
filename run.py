"""Start the whole app on Windows, Linux or macOS: backend, model, speech, voice server, website.

    python run.py                  # then open http://localhost:5173  (demo@bankco.io / demo1234)
    python run.py --smoke-test     # start everything, speak one request through it, stop

Uses MLX and Qwen3-ASR on Apple Silicon, PyTorch and Whisper everywhere else. Logs are in .run/.
"""

import argparse
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / ".run"
BIN = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
PYTHON = ROOT / ".venv" / BIN
APPLE_SILICON = sys.platform == "darwin" and platform.machine() == "arm64"
MLX_MODEL = ROOT / "models/smollm2-135m-bankco-mlx-fp16"
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
services: list[tuple[str, subprocess.Popen]] = []


def start(name: str, cmd: list, health: str, timeout: int, cwd: Path = ROOT, env: dict | None = None) -> None:
    log = LOGS / f"{name}.log"
    print(f"  {name:<9}", end="", flush=True)
    if answers(health):
        raise SystemExit(f"cannot start: something else already answers at {health}. Stop it first.")
    with log.open("w", encoding="utf-8") as out:
        process = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env={**ENV, **(env or {})}, stdout=out, stderr=subprocess.STDOUT)
    services.append((name, process))
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            break
        if answers(health):
            print("ready")
            return
        time.sleep(1)
    print("FAILED\n" + "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]))
    raise SystemExit(f"{name} did not start. Full log: {log}")


def answers(url: str) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=3):
            return True
    except urllib.error.HTTPError:
        return True
    except OSError:
        return False


def smoke_test(port: int) -> None:
    """Speak "What is my checking balance?" and check that the demo user's balance comes back."""
    script = "import sys,soundfile;from voice.tts import KokoroTTS;a,r=KokoroTTS(device='cpu').synthesize('What is my checking balance?');soundfile.write(sys.argv[1],a,r)"
    request = LOGS / "smoke-request.wav"
    subprocess.run([str(PYTHON), "-c", script, str(request)], cwd=ROOT, env=ENV, check=True, stdout=subprocess.DEVNULL)
    boundary = uuid.uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="audio"; filename="request.wav"\r\n'
            f"Content-Type: audio/wav\r\n\r\n").encode() + request.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    started = time.time()
    with urllib.request.urlopen(urllib.request.Request(
            f"http://127.0.0.1:{port}/", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"}), timeout=120) as r:
        result = json.load(r)
    print(f"\nheard:    {result['transcript']}\nanswered: {result['response']}  ({time.time() - started:.1f}s)")
    import base64
    with wave.open(io.BytesIO(base64.b64decode(result["audio_base64"]))) as audio:
        seconds = audio.getnframes() / audio.getframerate()
    if "checking balance is $" not in result["response"] or seconds < 0.5:
        raise SystemExit("Smoke test FAILED")
    print(f"Smoke test passed ({seconds:.1f}s of spoken reply)")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--asr", choices=["auto", "qwen-mlx", "whisper", "whisper-tiny", "qwen"], default="auto")
    p.add_argument("--whisper-model", default="base.en", help="faster-whisper model for --asr whisper, e.g. small.en")
    p.add_argument("--slm", choices=["auto", "mlx", "torch"], default="auto")
    p.add_argument("--voice-port", type=int, default=8766)
    p.add_argument("--smoke-test", action="store_true")
    args = p.parse_args()

    if not PYTHON.exists():
        raise SystemExit("Not installed yet. Run:  python install.py")
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is not on PATH (see docs/SETUP.md).")
    slm = args.slm if args.slm != "auto" else "mlx" if APPLE_SILICON and MLX_MODEL.exists() else "torch"
    asr = args.asr if args.asr != "auto" else "qwen-mlx" if APPLE_SILICON else "whisper"
    LOGS.mkdir(exist_ok=True)

    print(f"Model: {slm}   Speech recognition: {asr}\nCreating demo users...")
    for module in ("app.seed", "app.seed_demo_data"):  # both skip users that already exist
        subprocess.run([str(PYTHON), "-m", module], cwd=ROOT / "backend", env=ENV, check=True, stdout=subprocess.DEVNULL)

    print("Starting (the first run downloads speech models, which can take minutes):")
    try:
        start("backend", [PYTHON, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001"],
              "http://127.0.0.1:8001/health", 60, cwd=ROOT / "backend")
        cuda = slm == "torch" and subprocess.run([str(PYTHON), "-c", "import torch,sys;sys.exit(not torch.cuda.is_available())"]).returncode == 0
        start("slm", [PYTHON, "serve_smolm2_mlx.py" if slm == "mlx" else "serve_smolm2.py", "--port", "8002"],
              "http://127.0.0.1:8002/health", 600, env={"BANKCO_SLM_DEVICE": "cuda"} if cuda else None)
        if asr == "qwen-mlx":
            isolated = ROOT / ".venv-mlx" / BIN  # older setups kept Qwen3-ASR in its own environment
            start("asr", [isolated if isolated.exists() else PYTHON, "serve_qwen_asr_mlx.py", "--port", "8007"],
                  "http://127.0.0.1:8007/health", 900)
        start("voice", [PYTHON, "voice_http_server.py", "--port", args.voice_port, "--slm-port", "8002",
                        "--asr-backend", asr, "--whisper-model", args.whisper_model],
              f"http://127.0.0.1:{args.voice_port}/health", 900)
        start("website", [shutil.which("node"), "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--strictPort"],
              "http://127.0.0.1:5173", 60, cwd=ROOT / "frontend",
              env={"VITE_VOICE_API_URL": f"http://127.0.0.1:{args.voice_port}"})
        if args.smoke_test:
            with urllib.request.urlopen("http://127.0.0.1:5173/src/pages/OverviewPage.tsx", timeout=60):
                print("Website pages compile")
            smoke_test(args.voice_port)
            return
        print("\nOpen http://localhost:5173 and sign in with demo@bankco.io / demo1234\nPress Ctrl+C to stop.")
        while True:
            for name, process in services:
                if process.poll() is not None:
                    raise SystemExit(f"{name} stopped. See .run/{name}.log")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        print("\nStopping...")
        for _, process in reversed(services):
            process.terminate()
        for _, process in services:
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()

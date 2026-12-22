"""Set up the whole project on Windows, Linux or macOS. Safe to run again.

    python install.py            # CPU (or Apple Silicon)
    python install.py --cuda     # Windows/Linux with an NVIDIA GPU

Needs Python 3.11 or 3.12, Node.js 20+ and ffmpeg. Then start the app with:  python run.py
"""

import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WINDOWS = sys.platform == "win32"
APPLE_SILICON = sys.platform == "darwin" and platform.machine() == "arm64"
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
HINTS = {
    "node": "https://nodejs.org or: winget install OpenJS.NodeJS.LTS / brew install node",
    "ffmpeg": "winget install Gyan.FFmpeg / brew install ffmpeg / sudo apt install ffmpeg",
}


def run(*cmd, cwd=ROOT) -> None:
    print("\n>", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=cwd, check=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--cuda", action="store_true", help="install the NVIDIA GPU build of PyTorch")
    p.add_argument("--cuda-index", default="https://download.pytorch.org/whl/cu126", help="PyTorch wheel index for --cuda")
    args = p.parse_args()

    if sys.version_info[:2] not in ((3, 11), (3, 12)):
        sys.exit(f"Python 3.11 or 3.12 is required, this is {platform.python_version()}. On Windows: py -3.11 install.py")
    missing = [tool for tool in HINTS if not shutil.which(tool)]
    if missing:
        sys.exit("Missing tools. Install them, open a new terminal and run this again:\n"
                 + "\n".join(f"  {t}: {HINTS[t]}" for t in missing))

    if not PYTHON.exists():
        run(sys.executable, "-m", "venv", ROOT / ".venv")
    run(PYTHON, "-m", "pip", "install", "--upgrade", "pip")
    if args.cuda:
        run(PYTHON, "-m", "pip", "install", "torch==2.13.0", "--index-url", args.cuda_index)
    run(PYTHON, "-m", "pip", "install", "-r", "requirements.txt")
    run(shutil.which("npm"), "ci", cwd=ROOT / "frontend")
    if APPLE_SILICON and not (ROOT / "models/smollm2-135m-bankco-mlx-fp16").exists():
        run(PYTHON, "bankco-slm-finetune/scripts/build_mlx_model.py")
    print("\nInstalled. Start the app with:  python run.py")


if __name__ == "__main__":
    main()

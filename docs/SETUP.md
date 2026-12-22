# Install, run, fix problems

## 1. Tools you need

| Tool | Windows | macOS | Ubuntu |
|---|---|---|---|
| Python 3.11 or 3.12 (not 3.13+) | `winget install Python.Python.3.11` | `brew install python@3.11` | `sudo apt install python3.11 python3.11-venv` |
| Node.js 22 | `winget install OpenJS.NodeJS.LTS` | `brew install node` | [nodejs.org](https://nodejs.org) |
| ffmpeg | `winget install Gyan.FFmpeg` | `brew install ffmpeg` | `sudo apt install ffmpeg` |

Open a **new** terminal afterwards so it finds them. Allow about 4 GB of disk (more with `--cuda`). No API key is needed to run or train.

Clone into a short path such as `C:\dev\slm-voice-assistant`. The speech library fails when the folder path is very long (about 160 characters).

## 2. Install

```
py -3.11 install.py              # Windows
python3.11 install.py            # macOS, Linux
```

With an NVIDIA GPU on Windows or Linux add `--cuda`. It makes training much faster; the app itself does not need it.
If your GPU needs another CUDA build, pass `--cuda-index` with the address from [pytorch.org](https://pytorch.org/get-started/locally/).

The script creates `.venv`, installs the Python and website packages, and on Apple Silicon converts the model to MLX. It is safe to run again.

## 3. Run

```
py -3.11 run.py                  # Windows
python3.11 run.py                # macOS, Linux
```

The first start downloads the speech models, so give it a few minutes. Then open http://localhost:5173.

| Demo user | Password | Notes |
|---|---|---|
| `demo@bankco.io` | `demo1234` | $2,500 checking, $8,000 savings, two active cards |
| `alice@`, `bob@`, `carol@`, `dave@bankco.io` | `demo1234` | Have transactions and beneficiaries; Dave's debit and Bob's credit card are cancelled |

Card numbers are random, so look on the Cards page for your last four digits. Things to say:

- "What is my checking balance?"
- "Please cancel my debit card." It asks for the last four digits; answer "It ends in …"
- "Transfer fifty dollars from checking to savings."

Check everything without a microphone: `python run.py --smoke-test`.

### What runs

| Service | Port | File | Windows / Linux | Apple Silicon |
|---|---|---|---|---|
| Website | 5173 | `frontend/` | Vite | same |
| Bank API | 8001 | `backend/app/main.py` | FastAPI | same |
| Model | 8002 | `serve_smolm2.py` or `serve_smolm2_mlx.py` | PyTorch | MLX |
| Speech recognition | 8007 | `serve_qwen_asr_mlx.py` | not used: Whisper runs inside the voice server | Qwen3-ASR on MLX |
| Voice server | 8766 | `voice_http_server.py` | port 8766 | same |

### Options

| Option | Effect |
|---|---|
| `--asr whisper --whisper-model small.en` | More accurate, slower speech recognition than the default `base.en` |
| `--slm torch` | Use PyTorch for the model on a Mac |
| `--voice-port 8776` | Use another port for the voice server |

| Environment variable | Default | Effect |
|---|---|---|
| `BANKCO_SLM_ADAPTER` | the included adapter | Adapter folder used by `--slm torch` |
| `BANKCO_SLM_BASE` | `HuggingFaceTB/SmolLM2-135M-Instruct` | Base model of that adapter |
| `BANKCO_SLM_DEVICE` | `cuda` if available, else `cpu` | Where PyTorch runs the model |
| `BANKCO_SECRET_KEY` | an insecure development key | Signs login tokens. Set it for anything other than a local demo |

## Problems

| You see | Do this |
|---|---|
| `something else already answers at …` | Another program uses that port. Stop it, or for 8766 use `--voice-port` |
| `Python 3.11 or 3.12 is required` | Windows: start with `py -3.11`. `py -0` lists what is installed |
| `Missing tools` right after installing them | Open a new terminal |
| `voice did not start` with `phontab` in the log | The folder path is too long. Move the project to a short path and run `install.py` again |
| `<name> did not start` | Read `.run/<name>.log` |
| The browser can't record | Allow the microphone, and use `localhost`, not your network address |
| "your BankCo session has expired" | Log out and in again. A login lasts 60 minutes |
| It keeps mishearing you | Try `--whisper-model small.en` |
| You want a clean bank | Stop the app and delete `backend/bankco.db`; the next start creates it again |

Windows, macOS and Linux package sets all resolve, and the full app was tested on Apple Silicon and on Windows
(GitHub Actions, CPU). It was not tested on a real NVIDIA GPU or on Linux.

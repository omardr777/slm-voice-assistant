# BankCo voice assistant

Say *"Please cancel my debit card"* and a small language model, running on your own computer, turns
the sentence into the right action, asks for what is missing, and the bank does it.

This is the working prototype of our graduation project (ARTI 511/521, Imam Abdulrahman Bin Faisal
University): **an organization-specific voice assistant platform using adapted small language
models**. The bank is simulated.

```
You speak ─► speech to text ─► small model picks the action ─► fixed rules ask or act ─► text to speech
             Whisper / Qwen3    SmolLM2-135M + LoRA adapter     bank API (FastAPI)        Kokoro
```

## Run it (Windows, macOS or Linux)

You need Python 3.11 or 3.12, Node.js 22 and ffmpeg. The trained model is included. No API keys, no GPU.

Windows (PowerShell):

```powershell
winget install Python.Python.3.11 OpenJS.NodeJS.LTS Gyan.FFmpeg   # then open a new terminal
py -3.11 install.py
py -3.11 run.py
```

macOS:

```bash
brew install python@3.11 node ffmpeg
python3.11 install.py
python3.11 run.py
```

Open http://localhost:5173 and sign in with `demo@bankco.io` / `demo1234`. Click the round button at
the bottom right and say *"What is my checking balance?"*

Something wrong? See [docs/SETUP.md](docs/SETUP.md).

## Find what you need

| Question | Read |
|---|---|
| What is the project, what is done, what is next? | [docs/PROJECT.md](docs/PROJECT.md) |
| How do I install, run and fix problems? | [docs/SETUP.md](docs/SETUP.md) |
| How does the code work? APIs, functions, limits | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| How do I make data, train, and test a model? | [docs/TRAINING.md](docs/TRAINING.md) |
| Graduation presentation (20 minutes, six speakers) | [PowerPoint slides](docs/presentation/Presentation.pptx) · [speaker script](<docs/presentation/Speaker Script.docx>) · [agenda and evidence](docs/presentation/talk-agenda.md) |
| **Continue the slides or the film:** every decision, the design and what is next | [docs/HANDOFF.md](docs/HANDOFF.md) |
| All slides and videos, and how to change them | [docs/PRESENTATION.md](docs/PRESENTATION.md) |
| The full ARTI 511 report | [docs/report/REPORT.md](docs/report/REPORT.md) |
| I am an AI agent working on this repo | [AGENTS.md](AGENTS.md) |

## What is in the repo

| Path | Purpose |
|---|---|
| `install.py`, `run.py` | Set up everything; start everything |
| `frontend/` | React website with the voice button |
| `backend/` | The simulated bank: login, accounts, cards, transfers (FastAPI, SQLite) |
| `voice/`, `voice_http_server.py` | Speech in, dialogue rules, speech out |
| `serve_smolm2.py`, `serve_smolm2_mlx.py` | Serve the model with PyTorch (any computer) or MLX (Apple Silicon) |
| `serve_qwen_asr_mlx.py` | Qwen3 speech recognition (Apple Silicon) |
| `bankco-slm-finetune/` | Training data, trained adapter, and scripts to generate, train and score |
| `docs/` | Documentation, report, slides and videos |

## Credit and licence

The prototype started from [VoiceTeller](https://github.com/distil-labs/distil-voice-assistant-banking), an open-source
banking demo by Distil Labs (Apache License 2.0). Parts of the dialogue rules, speech modules and function schemas still
come from it, and the first 10 commits are theirs. [NOTICE](NOTICE) lists the files; the licence is in [LICENSE](LICENSE).

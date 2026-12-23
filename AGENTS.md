# Guide for AI agents

BankCo voice assistant: speech → text → small model → fixed dialogue rules → bank API → speech.
Read [docs/PROJECT.md](docs/PROJECT.md) for the goal and status, then the doc for your task:
[SETUP](docs/SETUP.md) · [ARCHITECTURE](docs/ARCHITECTURE.md) · [TRAINING](docs/TRAINING.md) ·
[PRESENTATION](docs/PRESENTATION.md) · [HANDOFF](docs/HANDOFF.md) (slides and film: decisions, design, next steps) · [report](docs/report/REPORT.md) (long: search it, don't load it all).

## Commands

`PY` is `.venv\Scripts\python` on Windows and `.venv/bin/python` elsewhere. Run everything from the repo root.

| Task | Command |
|---|---|
| Install | `python install.py` (NVIDIA GPU: add `--cuda`). Use Python 3.11 or 3.12 |
| Start the app | `python run.py`, stop with Ctrl+C. Logs in `.run/` |
| Check the whole app | `python run.py --smoke-test` speaks one request through it and exits non-zero on failure |
| Score the model | `PY bankco-slm-finetune/scripts/eval_slm.py --limit 40` |
| Train | `PY bankco-slm-finetune/scripts/train_smollm.py --out bankco-slm-finetune/models/<name>` |
| Type-check and build the website | `npm run build` in `frontend/` |

There are no unit tests. After changing code, run the smoke test; after changing the model, prompt or
training data, also run `eval_slm.py`. The *Smoke test* workflow in GitHub Actions does all of this on Windows.

## Rules that are easy to break

- **The model only picks an action.** It returns `{"name", "arguments"}` and never writes the reply.
  Replies are the templates in `voice/orchestrator.py`.
- **A bank function is defined in three places** that must agree: `data/job_description.json` (training
  schema), `voice/orchestrator.py` (tools, required values, question, reply, API call) and
  `backend/app/routers/`. Adding one also means retraining. Steps: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#add-a-function).
- **Training, scoring and serving must use the same chat format.** The assistant turn is plain JSON text.
  A mismatch once cut measured accuracy from 99% to 59%.
- **Serve 16-bit weights, not 4-bit.** 4-bit drops exact match from 97% to 63%.
- **Call the 97% an upper bound.** The test data comes from the same generator as the training data.
- **Never say we beat Gemini.** Accuracy was about the same on generated data that Gemini wrote ([numbers](docs/PROJECT.md#measured-results)).
- **Don't edit `Presentation.pptx` or `Speaker Script.docx` by hand:** they are built from `docs/presentation/src/` ([how](docs/PRESENTATION.md)).
- Code must run on Windows: use `pathlib`, pass `encoding="utf-8"`, avoid bash-only steps. MLX exists only on Apple Silicon.
- `.gitignore` hides `lib/`, `build/` and `models/`. After adding files run `git status` and check they appear.
- Keep `LICENSE`, `NOTICE` and the "Modified from" headers: parts of the code come from Distil Labs' VoiceTeller (Apache 2.0).
- Never commit `.env`, API keys or recordings of real people.

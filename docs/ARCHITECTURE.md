# How the code works

## One voice turn

```mermaid
sequenceDiagram
    participant B as Website
    participant V as Voice server :8766
    participant M as Model :8002
    participant K as Bank API :8001
    B->>V: POST /stream (recording + login token)
    V->>V: ffmpeg to 16 kHz, speech to text
    V->>M: conversation so far
    M-->>V: {"name": "cancel_card", "arguments": {"card_type": "debit"}}
    V-->>B: a value is missing: "Could you provide the last 4 digits?" (text + audio)
    B->>V: "It ends in 7410"
    V->>M: conversation so far
    M-->>V: cancel_card, debit, 7410
    V->>K: find the card, POST /cards/{id}/cancel (user's own token)
    K-->>V: done
    V-->>B: "Done. Your debit card ending in 7410 has been cancelled."
```

The model never writes the reply and never talks to the bank. The orchestrator does both, with fixed templates.

## Files

| File | What it does |
|---|---|
| `frontend/src/components/VoiceAssistant.tsx` | Records with `MediaRecorder`, sends to `/stream`, shows progress, plays the reply |
| `frontend/src/api/`, `context/AuthContext.tsx` | Bank API client; the login token lives in `localStorage` (`bankco_token`) |
| `voice_http_server.py` | HTTP entry point. Decodes audio and runs speech → model → reply → speech, with a 90 s limit |
| `voice/asr.py` | Speech to text: `WhisperASR`, `MLXQwenASR` (client for :8007), `Qwen3ASR` |
| `voice/orchestrator.py` | `SLMClient` (calls the model), `TextOrchestrator` (dialogue rules), `BankingAPIClient` (calls the bank) |
| `voice/tts.py` | Text to speech: `KokoroTTS` (default), `MacSayTTS`, `Qwen3TTS` |
| `serve_smolm2.py`, `serve_smolm2_mlx.py` | OpenAI-style `/v1/chat/completions` around the model |
| `backend/app/` | The bank. SQLite file `backend/bankco.db`, created on first start |

Each speech part is a small class with one method (`transcribe` or `synthesize`), so adding an engine means adding a
class and one line in `voice_http_server.py`.

## Dialogue rules (`TextOrchestrator`)

1. Add the user's text to the history. The model sees the system prompt and the last 8 messages.
2. "List / show / who are my beneficiaries" is recognized by a rule, without the model.
3. Clean account names ("checkin", "saveings" → `checking`, `savings`).
4. `intent_unclear` or invalid output → ask the user to repeat.
5. A required value is missing → ask for it and keep the history. The model merges the answer on the next turn.
6. Everything is there → call the bank, fill the reply template, clear the history.
7. The bank refuses (no money, no such card) → say why and clear the history.

## The functions

| Function | Required values | Optional | Bank call |
|---|---|---|---|
| `check_balance` | account_type | | `GET /accounts` |
| `get_statement` | account_type | period | `POST /accounts/{id}/statement` |
| `transfer_money` | amount, from_account, to_account | | `POST /transactions` |
| `send_to_beneficiary` | amount, from_account, beneficiary_name | | `POST /transactions` |
| `add_beneficiary` | email | nickname | `POST /beneficiaries` |
| `list_beneficiaries` | | | `GET /beneficiaries` (rule, not trained) |
| `pay_bill` | payee, amount | from_account (checking) | `POST /transactions` |
| `cancel_card` | card_type, card_last_four | reason | `POST /cards/{id}/cancel` |
| `replace_card` | card_type, card_last_four | | `POST /cards/{id}/replace` |
| `activate_card` | card_last_four | | `POST /cards/{id}/activate` |
| `reset_pin` | card_type, card_last_four | | `POST /cards/{id}/reset-pin` |
| `report_fraud` | card_type | card_last_four, transaction_amount | `POST /cards/{id}/fraud-reports` |
| `speak_to_human`, `greeting`, `goodbye`, `thank_you`, `intent_unclear` | | | none, fixed reply |

Accounts are `checking`, `savings` or `credit`. Cards are `debit` or `credit`.

## HTTP interfaces

**Voice server :8766.** Send the recording as form field `audio`, with the user's `Authorization: Bearer …` header.
Without the header it keeps using the previous login (the demo user after a start).

- `POST /` → `{"transcript", "response", "audio_base64"}` (WAV)
- `POST /stream` → one JSON object per line: `{"type":"stage","stage":"transcribing|thinking|synthesizing",…}`, then `{"type":"complete","result":{…}}` or `{"type":"error",…}`
- `GET /health`

**Model :8002.** `POST /v1/chat/completions`, `GET /health`. It ignores the `tools` field: the functions are learned in the adapter.

**Bank :8001.** Interactive documentation at http://127.0.0.1:8001/docs. `POST /auth/register`, `POST /auth/login`, and for
the logged-in user `/accounts`, `/cards`, `/beneficiaries`, `/transactions`. Tables: users, accounts, cards, transactions,
beneficiaries, fraud_reports. New users get three accounts and two cards.

### Try the dialogue without a microphone

With the app running, save this as `try.py` in the repo root and run it with the `.venv` Python:

```python
from voice.orchestrator import BankingAPIClient, SLMClient, TextOrchestrator

bot = TextOrchestrator(
    SLMClient("model", "not-needed", "http://127.0.0.1:8002/v1"),
    BankingAPIClient("http://127.0.0.1:8001", "demo@bankco.io", "demo1234"),
    debug=True,  # prints what the model returned
)
while (reply := bot.process_utterance(input("you: "))) is not None:
    print("bot:", reply)
```

## Add a function

1. Bank endpoint in `backend/app/routers/`.
2. Schema in `bankco-slm-finetune/data/job_description.json`.
3. In `voice/orchestrator.py`: `TOOLS`, `FUNCTION_REQUIRED_ARGS`, `INDIVIDUAL_SLOT_PROMPTS`, `SUCCESS_TEMPLATES`, a method on `BankingAPIClient` and a branch in `call_backend_api`.
4. Training conversations for it, then retrain and score: [TRAINING.md](TRAINING.md). The model does not know a function until it is trained.

## Known limits

- **One conversation at a time.** The voice server keeps one shared history. A different login resets it; two people talking at once would mix.
- **No confirmation** before transfers and cancellations. The first complete request runs.
- **One action per sentence.**
- **The model makes mistakes on real speech.** Seen in tests: "I lost my card…" can drop the digits or guess *credit*; digits spoken as words can lose one; a short answer such as "It's debit, last four 7410" can add an invented reason. The bank only acts on a card that exists, but check the result.
- **"Goodbye" ends without the goodbye reply.** `goodbye` returns nothing, so the voice server says "I'm not sure how to help with that."
- **Demo security only:** default signing key, SQLite, no HTTPS, voice server open to any origin on your own computer. Statements, PIN resets and human transfer are simulated.
- The runtime system prompt lacks one phrase of the training prompt ("merging slot values …"). Measured: no difference in accuracy.

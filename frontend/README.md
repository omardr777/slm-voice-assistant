# Website

React 19, TypeScript, Vite and Tailwind. Pages: login, overview, accounts, cards, transactions, plus the voice button on every page
(`src/components/VoiceAssistant.tsx`).

`python run.py` from the repo root starts it with everything it needs. On its own: `npm ci`, `npm run dev`.
Check your changes with `npm run build` (includes type-checking) and `npm run lint`.

| Variable | Default |
|---|---|
| `VITE_API_BASE_URL` | `http://127.0.0.1:8001` (bank API) |
| `VITE_VOICE_API_URL` | `http://127.0.0.1:8766` (voice server) |

The bank API only accepts requests from port 5173. After a voice action the assistant fires a `bankco:data-changed` event and the pages reload their data.
How it fits together: [../docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md).

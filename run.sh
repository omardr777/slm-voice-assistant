#!/usr/bin/env bash
# Launch the full BankCo voice banking app: backend, SLM, ASR, voice server, frontend.
# Usage: ./run.sh
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

GREEN='\033[0;32m'; RED='\033[0;31m'; YELLOW='\033[1;33m'; NC='\033[0m'

VENV="$ROOT/.venv"
PYTHON="$VENV/bin/python"
MLX_PYTHON="$ROOT/.venv-mlx/bin/python"
LOG_DIR="$ROOT/.run"
mkdir -p "$LOG_DIR"

PIDS=()

log()  { printf '%b\n' "$*"; }
ok()   { printf "${GREEN}✓${NC} %s\n" "$*"; }
fail() { printf "${RED}✗${NC} %s\n" "$*"; }

cleanup() {
  echo
  log "${YELLOW}Shutting down all services...${NC}"
  for pid in "${PIDS[@]:-}"; do
    kill "$pid" 2>/dev/null || true
  done
  # Kill any lingering children (npm/vite spawns)
  jobs -p 2>/dev/null | xargs kill 2>/dev/null || true
  wait 2>/dev/null || true
  log "${GREEN}Done.${NC}"
}
trap cleanup EXIT INT TERM

wait_for_health() {
  local url="$1" name="$2" timeout="${3:-120}"
  printf "  %-24s" "$name"
  for _ in $(seq 1 "$timeout"); do
    if curl -sf "$url" >/dev/null 2>&1; then
      printf "${GREEN} ready${NC}\n"
      return 0
    fi
    sleep 1
  done
  printf "${RED} timeout${NC} (see $LOG_DIR/${name// /_}.log)\n"
  return 1
}

# --- Preflight checks ---
[ -x "$PYTHON" ] || { fail "Missing $VENV — create a venv and install backend deps."; exit 1; }
[ -x "$MLX_PYTHON" ] || { fail "Missing $ROOT/.venv-mlx — MLX ASR env not found."; exit 1; }
[ -d "$ROOT/frontend/node_modules" ] || { fail "Frontend deps missing — run: cd frontend && npm install"; exit 1; }
command -v curl >/dev/null 2>&1 || { fail "curl is required."; exit 1; }
command -v ffmpeg >/dev/null 2>&1 || { fail "ffmpeg is required (brew install ffmpeg)."; exit 1; }

# --- Seed demo data (idempotent) ---
log "Seeding demo data..."
if (cd "$ROOT/backend" && "$PYTHON" -m app.seed_demo_data >"$LOG_DIR/seed.log" 2>&1); then
  ok "demo users ready (demo@bankco.io / demo1234)"
else
  fail "Seeding failed — see $LOG_DIR/seed.log"
  exit 1
fi

log "Starting services..."

# 1. Backend (port 8001)
(cd "$ROOT/backend" && exec "$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port 8001) \
  >"$LOG_DIR/backend.log" 2>&1 &
PIDS+=("$!")

# 2. SmolLM2 inference (port 8002)
"$PYTHON" serve_smolm2_mlx.py --port 8002 >"$LOG_DIR/slm.log" 2>&1 &
PIDS+=("$!")

# 3. Qwen ASR (port 8007, isolated MLX env)
"$MLX_PYTHON" serve_qwen_asr_mlx.py --port 8007 >"$LOG_DIR/asr.log" 2>&1 &
PIDS+=("$!")

# Wait for backend, SLM, ASR before the voice server (it warms them up at startup)
wait_for_health "http://127.0.0.1:8001/health" "backend" 30 || exit 1
wait_for_health "http://127.0.0.1:8002/health" "slm" 120 || exit 1
wait_for_health "http://127.0.0.1:8007/health" "asr" 120 || exit 1

# 4. Voice HTTP server (port 8766)
"$PYTHON" voice_http_server.py --port 8766 --slm-port 8002 \
  --asr-backend qwen-mlx --mlx-asr-url http://127.0.0.1:8007 \
  >"$LOG_DIR/voice.log" 2>&1 &
PIDS+=("$!")

wait_for_health "http://127.0.0.1:8766/health" "voice-server" 120 || exit 1

# 5. Frontend (port 5173)
(cd "$ROOT/frontend" && exec "$ROOT/frontend/node_modules/.bin/vite" --host 127.0.0.1) \
  >"$LOG_DIR/frontend.log" 2>&1 &
PIDS+=("$!")

wait_for_health "http://127.0.0.1:5173" "frontend" 60 || exit 1

echo
log "${GREEN}All services running.${NC}"
log "  Dashboard : ${GREEN}http://localhost:5173${NC}"
log "  Login     : ${GREEN}demo@bankco.io${NC} / ${GREEN}demo1234${NC}"
log "  Logs      : $LOG_DIR/"
echo
log "Press Ctrl+C to stop everything."

wait

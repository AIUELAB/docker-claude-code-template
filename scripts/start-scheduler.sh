#!/bin/bash
# Tech Auto-Adopter Scheduler起動スクリプト

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PROJECT_ROOT="${PROJECT_ROOT:-$DEFAULT_PROJECT_ROOT}"
VENV_PATH="${VENV_PATH:-$PROJECT_ROOT/.venv}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
PID_FILE="$PROJECT_ROOT/.scheduler.pid"
ACTIVATE_PATH="$VENV_PATH/bin/activate"

if [[ -f "$ACTIVATE_PATH" ]]; then
  # shellcheck disable=SC1090
  source "$ACTIVATE_PATH"
else
  echo "Warning: virtual environment not found at $ACTIVATE_PATH. Falling back to system Python." >&2
fi

cd "$PROJECT_ROOT"

# 既存のプロセスをチェック
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "Scheduler is already running (PID: $OLD_PID)"
        exit 0
    fi
fi

# スケジューラー起動
echo "Starting Tech Discovery Scheduler..."
mkdir -p "$PROJECT_ROOT/logs"
nohup "$PYTHON_BIN" src/tech_auto_adopter/scheduler/scheduler.py > "$PROJECT_ROOT/logs/scheduler.log" 2>&1 &

# PID保存
SCHEDULER_PID=$!
echo $SCHEDULER_PID > "$PID_FILE"

echo "Scheduler started successfully (PID: $SCHEDULER_PID)"
echo "Log: logs/scheduler.log"
echo "Next run: 9:00 AM daily"

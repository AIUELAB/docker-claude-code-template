#!/bin/bash
# Tech Auto-Adopter Scheduler停止スクリプト

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PROJECT_ROOT="${PROJECT_ROOT:-$DEFAULT_PROJECT_ROOT}"
PID_FILE="$PROJECT_ROOT/.scheduler.pid"

if [ ! -f "$PID_FILE" ]; then
    echo "Scheduler is not running (PID file not found)"
    exit 0
fi

PID=$(cat "$PID_FILE")

if ps -p "$PID" > /dev/null 2>&1; then
    echo "Stopping scheduler (PID: $PID)..."
    kill "$PID"
    rm "$PID_FILE"
    echo "Scheduler stopped successfully"
else
    echo "Scheduler is not running (PID: $PID not found)"
    rm "$PID_FILE"
fi

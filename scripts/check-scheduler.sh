#!/bin/bash
# Tech Auto-Adopter Scheduler状態確認

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PROJECT_ROOT="${PROJECT_ROOT:-$DEFAULT_PROJECT_ROOT}"
PID_FILE="$PROJECT_ROOT/.scheduler.pid"

echo "=== Tech Auto-Adopter Scheduler Status ==="
echo ""

if [ ! -f "$PID_FILE" ]; then
    echo "Status: Not running"
    exit 1
fi

PID=$(cat "$PID_FILE")

if ps -p "$PID" > /dev/null 2>&1; then
    echo "Status: Running"
    echo "PID: $PID"
    echo ""

    # プロセス情報
    ps -p "$PID" -o pid,ppid,user,%cpu,%mem,etime,command

    echo ""
    echo "=== Recent Logs ==="
    if [ -f "$PROJECT_ROOT/logs/scheduler.log" ]; then
        tail -20 "$PROJECT_ROOT/logs/scheduler.log"
    else
        echo "Log file not found"
    fi
else
    echo "Status: Not running (PID file exists but process not found)"
    rm "$PID_FILE"
    exit 1
fi

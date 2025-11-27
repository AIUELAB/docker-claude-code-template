#!/bin/bash
# Cursor Exit Monitor 停止スクリプト

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PID_FILE="$PROJECT_ROOT/.rca_kaizen/cursor_monitor.pid"

echo "⏹️  Stopping Cursor Exit Monitor..."

if [ ! -f "$PID_FILE" ]; then
    echo "❌ Monitor not running (PID file not found)"
    exit 1
fi

MONITOR_PID=$(cat "$PID_FILE")

if ps -p "$MONITOR_PID" > /dev/null 2>&1; then
    kill "$MONITOR_PID"
    echo "✅ Monitor stopped (PID: $MONITOR_PID)"
    rm "$PID_FILE"
else
    echo "⚠️  Monitor process not found (PID: $MONITOR_PID)"
    echo "🧹 Removing stale PID file..."
    rm "$PID_FILE"
fi

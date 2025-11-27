#!/bin/bash
# Cursor Exit Monitor 起動スクリプト
# RCA-Kaizen統合版

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MONITOR_SCRIPT="$PROJECT_ROOT/scripts/cursor_exit_monitor.py"
PID_FILE="$PROJECT_ROOT/.rca_kaizen/cursor_monitor.pid"
LOG_FILE="$PROJECT_ROOT/.rca_kaizen/cursor_monitor.log"

echo "🔍 Cursor Exit Monitor (RCA-Kaizen統合版)"
echo "================================================"

# 既存プロセスチェック
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null 2>&1; then
        echo "⚠️  Monitor already running (PID: $OLD_PID)"
        echo ""
        echo "Options:"
        echo "  1. Kill existing monitor: kill $OLD_PID"
        echo "  2. View logs: tail -f $LOG_FILE"
        exit 1
    else
        echo "🧹 Removing stale PID file..."
        rm "$PID_FILE"
    fi
fi

# Python環境確認
if [ -d "$PROJECT_ROOT/venv" ]; then
    echo "✅ Using Python from venv"
    PYTHON="$PROJECT_ROOT/venv/bin/python3"
else
    echo "✅ Using system Python"
    PYTHON="python3"
fi

# ディレクトリ作成
mkdir -p "$PROJECT_ROOT/.rca_kaizen"
mkdir -p "$PROJECT_ROOT/.session/snapshots"

# バックグラウンドで起動
echo "🚀 Starting Cursor Exit Monitor..."
nohup $PYTHON "$MONITOR_SCRIPT" > "$LOG_FILE" 2>&1 &
MONITOR_PID=$!

# PID確認
sleep 2
if ps -p $MONITOR_PID > /dev/null 2>&1; then
    echo "✅ Monitor started successfully (PID: $MONITOR_PID)"
    echo ""
    echo "📊 Status:"
    echo "   PID: $MONITOR_PID"
    echo "   Log: $LOG_FILE"
    echo ""
    echo "💡 Commands:"
    echo "   View logs:    tail -f $LOG_FILE"
    echo "   Stop monitor: kill $MONITOR_PID"
    echo "   Check status: ps -p $MONITOR_PID"
else
    echo "❌ Failed to start monitor"
    echo "📋 Check logs: cat $LOG_FILE"
    exit 1
fi

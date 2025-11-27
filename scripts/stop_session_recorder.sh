#!/bin/bash
# セッション記録デーモンの停止スクリプト

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_FILE="$PROJECT_ROOT/.mcp_pids/session_recorder.json"

cd "$PROJECT_ROOT"

if [ ! -f "$PID_FILE" ]; then
    echo "⚠️  セッション記録デーモンは起動していません"
    exit 0
fi

PID=$(python3 -c "import json; print(json.load(open('$PID_FILE')).get('pid', 0))" 2>/dev/null || echo 0)

if [ "$PID" -eq 0 ] || ! ps -p "$PID" > /dev/null 2>&1; then
    echo "⚠️  プロセスが見つかりません。PIDファイルを削除します"
    rm -f "$PID_FILE"
    exit 0
fi

echo "🛑 セッション記録デーモンを停止しています (PID: $PID)..."

# GRACEFULな停止（SIGTERM）
kill -TERM "$PID" 2>/dev/null || true

# 最大10秒待機
for _ in {1..10}; do
    if ! ps -p "$PID" > /dev/null 2>&1; then
        echo "✅ セッション記録デーモンを停止しました"
        rm -f "$PID_FILE"
        exit 0
    fi
    sleep 1
done

# 強制停止（SIGKILL）
echo "⚠️  強制停止を試みています..."
kill -KILL "$PID" 2>/dev/null || true
sleep 1

if ! ps -p "$PID" > /dev/null 2>&1; then
    echo "✅ セッション記録デーモンを強制停止しました"
    rm -f "$PID_FILE"
else
    echo "❌ セッション記録デーモンの停止に失敗しました"
    exit 1
fi

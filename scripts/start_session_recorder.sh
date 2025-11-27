#!/bin/bash
# セッション記録デーモンの起動スクリプト

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_FILE="$PROJECT_ROOT/.mcp_pids/session_recorder.json"
LOG_FILE="$PROJECT_ROOT/logs/session_recorder.log"

cd "$PROJECT_ROOT"

# PIDディレクトリ作成
mkdir -p "$(dirname "$PID_FILE")"
mkdir -p "$(dirname "$LOG_FILE")"

# 既に起動しているかチェック
if [ -f "$PID_FILE" ]; then
    existing_pid=$(python3 -c "import json; print(json.load(open('$PID_FILE')).get('pid', 0))" 2>/dev/null || echo 0)
    if ps -p "$existing_pid" > /dev/null 2>&1; then
        echo "✅ セッション記録デーモンは既に起動しています (PID: $existing_pid)"
        exit 0
    else
        echo "⚠️  古いPIDファイルを削除します"
        rm -f "$PID_FILE"
    fi
fi

echo "🚀 セッション記録デーモンを起動しています..."

# バックグラウンドでデーモンを起動
nohup python3 "$SCRIPT_DIR/session_recorder_daemon.py" >> "$LOG_FILE" 2>&1 &
PID=$!

# PID情報を保存
cat > "$PID_FILE" << EOFJSON
{
  "name": "session_recorder",
  "pid": $PID,
  "started_at": "$(date -u +"%Y-%m-%dT%H:%M:%S.%6N")",
  "log_file": "$LOG_FILE",
  "status": "running"
}
EOFJSON

# 起動確認（3秒待機）
sleep 3

if ps -p "$PID" > /dev/null 2>&1; then
    echo "✅ セッション記録デーモンが起動しました (PID: $PID)"
    echo "📝 ログファイル: $LOG_FILE"
    echo "📊 ステータス: cat .session/STATUS.md"
else
    echo "❌ セッション記録デーモンの起動に失敗しました"
    echo "📝 ログを確認してください: tail -20 $LOG_FILE"
    rm -f "$PID_FILE"
    exit 1
fi

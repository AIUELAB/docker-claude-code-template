#!/bin/bash
# YouTube API Quota Dashboard 起動スクリプト (Phase 5)
#
# 使用方法:
#   ./scripts/start-tech-dashboard.sh        # デフォルトポート8100で起動
#   ./scripts/start-tech-dashboard.sh 8200   # カスタムポートで起動

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PATH="$PROJECT_ROOT/venv"
PORT="${1:-8100}"  # デフォルト: 8100
LOG_DIR="$PROJECT_ROOT/logs"
LOG_FILE="$LOG_DIR/tech_dashboard.log"
PID_FILE="$PROJECT_ROOT/.mcp_pids/tech_dashboard.json"

# ディレクトリ作成
mkdir -p "$LOG_DIR"
mkdir -p "$PROJECT_ROOT/.mcp_pids"

# ログ関数
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $1" | tee -a "$LOG_FILE" >&2
}

# 既存プロセスの確認
check_existing_process() {
    if [ -f "$PID_FILE" ]; then
        local existing_pid=$(jq -r '.pid' "$PID_FILE")
        if ps -p "$existing_pid" > /dev/null 2>&1; then
            log "⚠️  Dashboard is already running (PID: $existing_pid)"
            log "   To stop: kill $existing_pid"
            exit 1
        else
            log "   Cleaning up stale PID file"
            rm "$PID_FILE"
        fi
    fi
}

# ポートチェック
check_port() {
    if lsof -i ":$PORT" > /dev/null 2>&1; then
        error "Port $PORT is already in use"
        lsof -i ":$PORT"
        exit 1
    fi
}

# 依存関係チェック
check_dependencies() {
    log "🔍 Checking dependencies..."

    # 仮想環境
    if [ ! -d "$VENV_PATH" ]; then
        error "Virtual environment not found: $VENV_PATH"
        exit 1
    fi

    # 必要なファイル
    if [ ! -f "$PROJECT_ROOT/.env" ]; then
        error ".env file not found"
        exit 1
    fi

    log "✅ Dependencies check passed"
}

# ダッシュボード起動
start_dashboard() {
    log "═══════════════════════════════════════════════════════════"
    log "🚀 Starting Tech Auto-Adopter Dashboard"
    log "═══════════════════════════════════════════════════════════"
    log "   Port: $PORT"
    log "   Log:  $LOG_FILE"
    log ""

    # 仮想環境有効化
    source "$VENV_PATH/bin/activate"

    # Pythonモジュールとして起動
    cd "$PROJECT_ROOT"

    # バックグラウンドで起動（Web UI Dashboard）
    nohup python3 -m uvicorn src.tech_auto_adopter.web.app:app \
        --host 0.0.0.0 \
        --port "$PORT" \
        --log-level info \
        >> "$LOG_FILE" 2>&1 &

    local PID=$!

    # PIDファイルに記録
    cat > "$PID_FILE" << EOF
{
  "pid": $PID,
  "port": $PORT,
  "started_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "log_file": "$LOG_FILE",
  "url": "http://localhost:$PORT"
}
EOF

    # 起動確認（最大30秒待機）
    log "⏳ Waiting for dashboard to start..."
    local max_attempts=30
    local attempt=0

    while [ $attempt -lt $max_attempts ]; do
        if curl -s -o /dev/null -w "%{http_code}" "http://localhost:$PORT/health" | grep -q "200"; then
            log "✅ Dashboard started successfully!"
            log ""
            log "─────────────────────────────────────────────────────────"
            log "📊 Dashboard Information:"
            log "   URL:        http://localhost:$PORT"
            log "   API Docs:   http://localhost:$PORT/api/docs"
            log "   PID:        $PID"
            log "   Log file:   $LOG_FILE"
            log "─────────────────────────────────────────────────────────"
            log ""
            log "To stop dashboard: kill $PID"
            log "To view logs: tail -f $LOG_FILE"
            log "═══════════════════════════════════════════════════════════"
            return 0
        fi

        sleep 1
        ((attempt++))
    done

    error "Failed to start dashboard after $max_attempts seconds"
    error "Check log file: $LOG_FILE"

    # プロセスをクリーンアップ
    if ps -p "$PID" > /dev/null 2>&1; then
        kill "$PID"
    fi
    rm -f "$PID_FILE"

    exit 1
}

# メイン処理
main() {
    check_existing_process
    check_port
    check_dependencies
    start_dashboard
}

# トラップ設定（Ctrl+C対応）
trap 'log "⚠️  Interrupted by user"; exit 130' INT

main

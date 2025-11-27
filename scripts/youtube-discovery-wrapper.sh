#!/bin/bash
# YouTube Discovery Wrapper Script
# エラーハンドリングと通知機能付きのラッパースクリプト

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PATH="/Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/venv"
SCRIPT_PATH="$PROJECT_ROOT/run_youtube_discovery.py"
LOG_DIR="$PROJECT_ROOT/logs"
LOG_FILE="$LOG_DIR/youtube-discovery-$(date +%Y%m%d-%H%M%S).log"
ERROR_LOG="$LOG_DIR/youtube-discovery-errors.log"

# ログディレクトリ作成
mkdir -p "$LOG_DIR"

# ログ関数
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: $1" | tee -a "$LOG_FILE" >> "$ERROR_LOG"
}

# 実行開始
log "═══════════════════════════════════════════════════════════"
log "🚀 YouTube Discovery Pipeline Starting..."
log "═══════════════════════════════════════════════════════════"

# 環境チェック
log "🔍 Checking environment..."

# 仮想環境の確認
if [ ! -d "$VENV_PATH" ]; then
    error "Virtual environment not found: $VENV_PATH"
    exit 1
fi

# スクリプトの確認
if [ ! -f "$SCRIPT_PATH" ]; then
    error "Script not found: $SCRIPT_PATH"
    exit 1
fi

# .envファイルの確認
if [ ! -f "$PROJECT_ROOT/.env" ]; then
    error ".env file not found"
    exit 1
fi

log "✅ Environment check passed"

# 仮想環境の有効化
log "🔧 Activating virtual environment..."
source "$VENV_PATH/bin/activate"

# Python実行
log "🐍 Starting Python script..."
log "   Script: $SCRIPT_PATH"
log "   Hours back: ${HOURS_BACK:-24}"
log "   Threshold: ${THRESHOLD:-70.0}"
log "   Verbose: ${VERBOSE:-false}"

# 実行（引数を環境変数から取得可能）
HOURS_ARG="${HOURS_BACK:---hours 24}"
THRESHOLD_ARG="${THRESHOLD:---threshold 70.0}"
VERBOSE_ARG="${VERBOSE:+--verbose}"

cd "$PROJECT_ROOT"

if python3 "$SCRIPT_PATH" $HOURS_ARG $THRESHOLD_ARG $VERBOSE_ARG >> "$LOG_FILE" 2>&1; then
    log "✅ YouTube discovery completed successfully"
    EXIT_CODE=0
else
    EXIT_CODE=$?
    error "YouTube discovery failed with exit code $EXIT_CODE"

    # エラーログの最後の30行を表示
    log "📋 Error details (last 30 lines):"
    tail -30 "$LOG_FILE" | tee -a "$ERROR_LOG"
fi

# 統計情報
log ""
log "─────────────────────────────────────────────────────────"
log "📊 Statistics:"

# キャッシュファイルの確認
EVAL_FILE="$PROJECT_ROOT/.tech_cache/youtube_evaluations.jsonl"
CANDIDATE_FILE="$PROJECT_ROOT/.tech_cache/youtube_high_score_candidates.jsonl"
ADOPTED_FILE="$PROJECT_ROOT/.tech_cache/auto_adopted_urls.json"

if [ -f "$EVAL_FILE" ]; then
    EVAL_COUNT=$(wc -l < "$EVAL_FILE")
    log "  Evaluations: $EVAL_COUNT"
fi

if [ -f "$CANDIDATE_FILE" ]; then
    CANDIDATE_COUNT=$(wc -l < "$CANDIDATE_FILE")
    log "  High-score candidates: $CANDIDATE_COUNT"
fi

if [ -f "$ADOPTED_FILE" ]; then
    ADOPTED_COUNT=$(jq -r '.count // 0' "$ADOPTED_FILE")
    log "  Auto-adopted URLs: $ADOPTED_COUNT"
fi

log "─────────────────────────────────────────────────────────"
log "📝 Log file: $LOG_FILE"
log "═══════════════════════════════════════════════════════════"

# 仮想環境の無効化
deactivate

exit $EXIT_CODE

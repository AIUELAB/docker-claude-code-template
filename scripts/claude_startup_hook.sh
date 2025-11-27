#!/bin/bash
# ============================================
# Claude Code 起動時フック
# Claude Code Startup Hook
# ============================================
#
# このスクリプトはClaude Code起動時に自動実行されます
# - ポート競合自動検出・解決
# - レジストリクリーンアップ
# - 統合MCP管理システム起動
#
# 実行時間: <2秒（フック許容範囲内）
# ============================================

set -e

# プロジェクトルートディレクトリ
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

# ログファイル
LOG_DIR="$PROJECT_ROOT/logs"
mkdir -p "$LOG_DIR"
HOOK_LOG="$LOG_DIR/startup_hook.log"

# ログ関数
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$HOOK_LOG"
}

log "=========================================="
log "Claude Code Startup Hook - BEGIN"
log "=========================================="

# ============================================
# Phase 1: レジストリクリーンアップ
# ============================================
log "Phase 1: Cleaning up stale registry entries..."

if python3 "$PROJECT_ROOT/scripts/port_conflict_auto_resolver.py" \
    --project-root "$PROJECT_ROOT" \
    --cleanup-only >> "$HOOK_LOG" 2>&1; then
    log "✅ Registry cleanup completed"
else
    log "⚠️  Registry cleanup failed (non-critical)"
fi

# ============================================
# Phase 2: ポート競合検出・自動解決
# ============================================
log "Phase 2: Detecting and resolving port conflicts..."

# JSON形式で結果を取得
RESULT=$(python3 "$PROJECT_ROOT/scripts/port_conflict_auto_resolver.py" \
    --project-root "$PROJECT_ROOT" \
    --json 2>&1)

# 結果をパース
STATUS=$(echo "$RESULT" | python3 -c "import sys, json; print(json.load(sys.stdin).get('status', 'error'))" 2>/dev/null || echo "error")
CONFLICTS_DETECTED=$(echo "$RESULT" | python3 -c "import sys, json; print(json.load(sys.stdin).get('conflicts_detected', 0))" 2>/dev/null || echo "0")
CONFLICTS_RESOLVED=$(echo "$RESULT" | python3 -c "import sys, json; print(json.load(sys.stdin).get('conflicts_resolved', 0))" 2>/dev/null || echo "0")

log "  Status: $STATUS"
log "  Conflicts Detected: $CONFLICTS_DETECTED"
log "  Conflicts Resolved: $CONFLICTS_RESOLVED"

# アクションログを出力
echo "$RESULT" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    for action in data.get('actions', []):
        print(f'  {action}')
except:
    pass
" >> "$HOOK_LOG" 2>&1

if [ "$STATUS" = "success" ]; then
    log "✅ Port conflict resolution completed successfully"
elif [ "$STATUS" = "warning" ]; then
    log "⚠️  Port conflict resolution completed with warnings"
else
    log "❌ Port conflict resolution failed"
fi

# ============================================
# Phase 3: 統合MCP管理システム起動確認
# ============================================
log "Phase 3: Checking UnifiedMCPManager status..."

if command -v python3 >/dev/null 2>&1; then
    # システム状態確認（詳細は非表示）
    if python3 scripts/mcp-unified-manager.py status --quiet >> "$HOOK_LOG" 2>&1; then
        log "✅ UnifiedMCPManager is ready"
    else
        log "⚠️  UnifiedMCPManager status check returned warnings"
    fi
else
    log "⚠️  Python3 not found, skipping UnifiedMCPManager check"
fi

# ============================================
# Phase 4: 環境変数エクスポート（オプション）
# ============================================
# NOTE: フックから環境変数をエクスポートすることはできないため、
# 必要に応じて.envファイルに書き込むなどの対応が必要

# ============================================
# 完了
# ============================================
log "=========================================="
log "Claude Code Startup Hook - END"
log "Status: $STATUS"
log "=========================================="

# 終了コード
if [ "$STATUS" = "success" ]; then
    exit 0
elif [ "$STATUS" = "warning" ]; then
    exit 0  # 警告は許容
else
    exit 1  # エラーは通知
fi

#!/bin/bash
###############################################################################
# 高度な自動修復スクリプト
# システム障害を自動的に検出・分析・修復
###############################################################################

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

# ログディレクトリ
REPAIR_LOG_DIR=".session/repair_logs"
mkdir -p "$REPAIR_LOG_DIR"
REPAIR_LOG="$REPAIR_LOG_DIR/repair_$(date +%Y%m%d_%H%M%S).log"

# ログ関数
log() {
    echo -e "$1" | tee -a "$REPAIR_LOG"
}

log_header() {
    log "${BOLD}${CYAN}════════════════════════════════════════════════════════════════${NC}"
    log "${BOLD}${CYAN}$1${NC}"
    log "${BOLD}${CYAN}════════════════════════════════════════════════════════════════${NC}"
}

log_section() {
    log "\n${BOLD}${MAGENTA}━━━ $1 ━━━${NC}\n"
}

log_success() {
    log "${GREEN}✅ $1${NC}"
}

log_warning() {
    log "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    log "${RED}❌ $1${NC}"
}

log_info() {
    log "${BLUE}ℹ️  $1${NC}"
}

###############################################################################
# 修復統計
###############################################################################
TOTAL_CHECKS=0
ISSUES_FOUND=0
ISSUES_FIXED=0
CRITICAL_ISSUES=0

###############################################################################
# メイン処理開始
###############################################################################
log_header "🔧 自動修復システム起動"
log_info "開始時刻: $(date '+%Y-%m-%d %H:%M:%S')"
log_info "ログファイル: $REPAIR_LOG"
log ""

###############################################################################
# 1. 環境チェック
###############################################################################
log_section "環境チェック"
((TOTAL_CHECKS++))

# Python3確認
if command -v python3 &>/dev/null; then
    PYTHON_VERSION=$(python3 --version 2>&1)
    log_success "Python3: $PYTHON_VERSION"
else
    log_error "Python3が見つかりません"
    ((ISSUES_FOUND++))
    ((CRITICAL_ISSUES++))
fi

# jq確認
if command -v jq &>/dev/null; then
    log_success "jq: インストール済み"
else
    log_warning "jqが見つかりません（推奨ツール）"
    ((ISSUES_FOUND++))
fi

# curl確認
if command -v curl &>/dev/null; then
    log_success "curl: インストール済み"
else
    log_error "curlが見つかりません"
    ((ISSUES_FOUND++))
    ((CRITICAL_ISSUES++))
fi

###############################################################################
# 2. ディレクトリ構造チェック
###############################################################################
log_section "ディレクトリ構造チェック"
((TOTAL_CHECKS++))

REQUIRED_DIRS=(
    ".mcp_pids"
    ".session"
    ".rca_kaizen"
    ".tech_cache"
    "logs"
    "scripts"
    "src"
)

for dir in "${REQUIRED_DIRS[@]}"; do
    if [ -d "$dir" ]; then
        log_success "ディレクトリ存在: $dir"
    else
        log_warning "ディレクトリなし: $dir - 作成中..."
        mkdir -p "$dir"
        if [ -d "$dir" ]; then
            log_success "作成完了: $dir"
            ((ISSUES_FOUND++))
            ((ISSUES_FIXED++))
        else
            log_error "作成失敗: $dir"
            ((ISSUES_FOUND++))
        fi
    fi
done

###############################################################################
# 3. UnifiedMCPManager修復
###############################################################################
log_section "UnifiedMCPManager修復"
((TOTAL_CHECKS++))

if python3 scripts/mcp-unified-manager.py health &>/dev/null; then
    log_success "UnifiedMCPManager正常稼働"
else
    log_warning "UnifiedMCPManager問題検出 - 修復試行中..."
    ((ISSUES_FOUND++))

    # 停止している全サービスを起動
    log_info "サービス再起動中..."
    if python3 scripts/mcp-unified-manager.py start >>"$REPAIR_LOG" 2>&1; then
        log_success "サービス起動完了"
        ((ISSUES_FIXED++))

        # 再度ヘルスチェック
        sleep 2
        if python3 scripts/mcp-unified-manager.py health >/dev/null 2>&1; then
            log_success "修復成功: UnifiedMCPManager"
        else
            log_error "修復失敗: UnifiedMCPManager"
            ((CRITICAL_ISSUES++))
        fi
    else
        log_error "サービス起動失敗"
        ((CRITICAL_ISSUES++))
    fi
fi

###############################################################################
# 4. Serena MCP修復
###############################################################################
log_section "Serena MCP修復"
((TOTAL_CHECKS++))

# プロセスチェック優先（/healthエンドポイントが未実装の可能性）
if [ -f .mcp_pids/serena.json ]; then
    PID=$(jq -r '.pid' .mcp_pids/serena.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" >/dev/null 2>&1; then
        log_success "Serena MCP正常稼働 (PID: $PID, Port: 8000)"
    elif ps aux | grep -E "serena-mcp-server.*--port 8000" | grep -v grep >/dev/null; then
        log_success "Serena MCP正常稼働 (Port: 8000で実行中)"
    else
        log_warning "Serena MCPプロセス不在 - 修復試行中..."
        ((ISSUES_FOUND++))

        log_info "Serena MCP再起動中..."
        python3 scripts/mcp-unified-manager.py restart serena >>"$REPAIR_LOG" 2>&1
        sleep 5

        if ps aux | grep -E "serena-mcp-server.*--port 8000" | grep -v grep >/dev/null; then
            log_success "修復成功: Serena MCP (再起動)"
            ((ISSUES_FIXED++))
        else
            log_error "修復失敗: Serena MCP"
            ((CRITICAL_ISSUES++))
        fi
    fi
else
    log_warning "Serena MCP未起動 - 起動中..."
    ((ISSUES_FOUND++))

    python3 scripts/mcp-unified-manager.py start serena >>"$REPAIR_LOG" 2>&1
    sleep 5

    if ps aux | grep -E "serena-mcp-server.*--port 8000" | grep -v grep >/dev/null; then
        log_success "修復成功: Serena MCP (起動)"
        ((ISSUES_FIXED++))
    else
        log_error "修復失敗: Serena MCP"
        ((CRITICAL_ISSUES++))
    fi
fi

###############################################################################
# 5. Codex MCP修復
###############################################################################
log_section "Codex MCP修復"
((TOTAL_CHECKS++))

if [ -f .mcp_pids/codex.json ]; then
    PID=$(jq -r '.pid' .mcp_pids/codex.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" &>/dev/null; then
        log_success "Codex MCP正常稼働 (PID: $PID)"
    else
        log_warning "Codex MCPプロセス不在 - 修復試行中..."
        ((ISSUES_FOUND++))
        python3 scripts/mcp-unified-manager.py restart codex >>"$REPAIR_LOG" 2>&1
        sleep 2
        if [ -f .mcp_pids/codex.json ]; then
            NEW_PID=$(jq -r '.pid' .mcp_pids/codex.json 2>/dev/null || echo "")
            if [ -n "$NEW_PID" ] && ps -p "$NEW_PID" &>/dev/null; then
                log_success "修復成功: Codex MCP (PID: $NEW_PID)"
                ((ISSUES_FIXED++))
            else
                log_error "修復失敗: Codex MCP"
                ((CRITICAL_ISSUES++))
            fi
        else
            log_error "修復失敗: Codex MCP"
            ((CRITICAL_ISSUES++))
        fi
    fi
else
    log_warning "Codex MCP未起動 - 起動中..."
    ((ISSUES_FOUND++))
    python3 scripts/mcp-unified-manager.py start codex >>"$REPAIR_LOG" 2>&1
    sleep 2
    if [ -f .mcp_pids/codex.json ]; then
        PID=$(jq -r '.pid' .mcp_pids/codex.json 2>/dev/null || echo "")
        if [ -n "$PID" ] && ps -p "$PID" &>/dev/null; then
            log_success "修復成功: Codex MCP (PID: $PID)"
            ((ISSUES_FIXED++))
        else
            log_error "修復失敗: Codex MCP"
            ((CRITICAL_ISSUES++))
        fi
    else
        log_error "修復失敗: Codex MCP"
        ((CRITICAL_ISSUES++))
    fi
fi

###############################################################################
# 6. PDCAガーディアン修復
###############################################################################
log_section "PDCAガーディアン修復"
((TOTAL_CHECKS++))

if [ -f .mcp_pids/pdca_guardian.json ]; then
    PID=$(jq -r '.pid' .mcp_pids/pdca_guardian.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" &>/dev/null; then
        log_success "PDCAガーディアン正常稼働 (PID: $PID)"
    else
        log_warning "PDCAガーディアンプロセス不在 - 修復試行中..."
        ((ISSUES_FOUND++))
        python3 scripts/mcp-unified-manager.py restart pdca_guardian >>"$REPAIR_LOG" 2>&1
        sleep 2
        if [ -f .mcp_pids/pdca_guardian.json ]; then
            NEW_PID=$(jq -r '.pid' .mcp_pids/pdca_guardian.json 2>/dev/null || echo "")
            if [ -n "$NEW_PID" ] && ps -p "$NEW_PID" &>/dev/null; then
                log_success "修復成功: PDCAガーディアン (PID: $NEW_PID)"
                ((ISSUES_FIXED++))
            else
                log_warning "修復試行完了だが確認不可"
            fi
        else
            log_warning "PIDファイル生成されず"
        fi
    fi
else
    log_info "PDCAガーディアン - PIDファイルなし（オプション）"
fi

###############################################################################
# 7. セッション記録システムチェック
###############################################################################
log_section "セッション記録システムチェック"
((TOTAL_CHECKS++))

if [ -f .session/STATUS.md ]; then
    log_success "セッション記録システム稼働中"
else
    log_warning "セッションステータスファイルなし - 初期化不要"
fi

###############################################################################
# 最終サマリー
###############################################################################
log ""
log_header "📊 修復結果サマリー"
log ""
log_info "総チェック数: $TOTAL_CHECKS"
log_info "問題検出数: $ISSUES_FOUND"
log_success "修復成功数: $ISSUES_FIXED"
if [ $CRITICAL_ISSUES -gt 0 ]; then
    log_error "重大問題: $CRITICAL_ISSUES"
fi
log ""

# 終了コード決定
if [ $CRITICAL_ISSUES -gt 0 ]; then
    log_error "重大な問題が残っています - 手動確認が必要です"
    log_info "詳細ログ: $REPAIR_LOG"
    log ""
    exit 1
elif [ $ISSUES_FOUND -eq 0 ]; then
    log_success "すべてのシステムが正常です"
    log ""
    exit 0
elif [ $ISSUES_FIXED -eq $ISSUES_FOUND ]; then
    log_success "すべての問題を自動修復しました"
    log ""
    exit 0
else
    REMAINING=$((ISSUES_FOUND - ISSUES_FIXED))
    log_warning "未解決の問題が ${REMAINING}件 あります"
    log_info "詳細ログ: $REPAIR_LOG"
    log ""
    exit 2
fi

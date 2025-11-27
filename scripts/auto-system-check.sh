#!/bin/bash
###############################################################################
# 自動システムヘルスチェック＆修復スクリプト
# Claude Code起動時に自動実行され、全システムの状態を確認・修復
###############################################################################

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ログ関数
log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

# ヘッダー表示
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  🔍 システムヘルスチェック - 自動診断・修復"
echo "═══════════════════════════════════════════════════════════════"
echo ""

# 問題カウンター
ISSUES_FOUND=0
ISSUES_FIXED=0

###############################################################################
# 1. UnifiedMCPManager状態確認
###############################################################################
log_info "UnifiedMCPManager状態を確認中..."

# statusコマンドは常に詳細情報を出力するため、ヘルスチェックのみ実施
if python3 scripts/mcp-unified-manager.py health >/dev/null 2>&1; then
    log_success "UnifiedMCPManager稼働中"
else
    log_warning "UnifiedMCPManagerに問題あり"
    ((ISSUES_FOUND++))

    log_info "問題のあるサービスを再起動中..."
    # 失敗しているサービスを個別に再起動
    FAILED_SERVICES=$(python3 scripts/mcp-unified-manager.py status 2>/dev/null | grep "❌" | awk '{print $2}' || echo "")
    if [ -n "$FAILED_SERVICES" ]; then
        for service in $FAILED_SERVICES; do
            log_info "  - $service を再起動中..."
            if python3 scripts/mcp-unified-manager.py restart "$service" >/dev/null 2>&1; then
                log_success "    $service 再起動完了"
                ((ISSUES_FIXED++))
            else
                log_error "    $service 再起動失敗"
            fi
        done
    fi
fi

###############################################################################
# 2. Serena MCP状態確認
###############################################################################
log_info "Serena MCP状態を確認中..."

# プロセスチェック優先（/healthエンドポイント未実装のため）
if [ -f .mcp_pids/serena.json ]; then
    PID=$(jq -r '.pid' .mcp_pids/serena.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" >/dev/null 2>&1; then
        log_success "Serena MCP稼働中 (PID: $PID)"
    elif ps aux | grep -E "serena-mcp-server.*--port 8000" | grep -v grep >/dev/null 2>&1; then
        log_success "Serena MCP稼働中 (Port: 8000)"
    else
        log_warning "Serena MCPプロセス不在 - 再起動中..."
        ((ISSUES_FOUND++))

        if python3 scripts/mcp-unified-manager.py restart serena 2>/dev/null; then
            log_success "Serena MCP再起動完了"
            ((ISSUES_FIXED++))
        else
            log_error "Serena MCP再起動失敗"
        fi
    fi
elif ps aux | grep -E "serena-mcp-server.*--port 8000" | grep -v grep >/dev/null 2>&1; then
    log_success "Serena MCP稼働中 (Port: 8000)"
else
    log_warning "Serena MCP未起動 - 起動中..."
    ((ISSUES_FOUND++))

    if python3 scripts/mcp-unified-manager.py start serena 2>/dev/null; then
        log_success "Serena MCP起動完了"
        ((ISSUES_FIXED++))
    else
        log_error "Serena MCP起動失敗"
    fi
fi

###############################################################################
# 3. Codex MCP状態確認
###############################################################################
log_info "Codex MCP状態を確認中..."

if [ -f .mcp_pids/codex.json ]; then
    PID=$(jq -r '.pid' .mcp_pids/codex.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" >/dev/null 2>&1; then
        log_success "Codex MCP稼働中 (PID: $PID)"
    else
        log_warning "Codex MCP PIDファイル存在するがプロセス不在"
        ((ISSUES_FOUND++))

        log_info "Codex MCPを再起動中..."
        if python3 scripts/mcp-unified-manager.py restart codex 2>/dev/null; then
            log_success "Codex MCP再起動完了"
            ((ISSUES_FIXED++))
        else
            log_error "Codex MCP再起動失敗"
        fi
    fi
else
    log_warning "Codex MCP未起動"
    ((ISSUES_FOUND++))

    log_info "Codex MCPを起動中..."
    if python3 scripts/mcp-unified-manager.py start codex 2>/dev/null; then
        log_success "Codex MCP起動完了"
        ((ISSUES_FIXED++))
    else
        log_error "Codex MCP起動失敗"
    fi
fi

###############################################################################
# 4. PDCAガーディアン状態確認
###############################################################################
log_info "PDCAガーディアン状態を確認中..."

if [ -f .mcp_pids/pdca_guardian.json ]; then
    PID=$(jq -r '.pid' .mcp_pids/pdca_guardian.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" >/dev/null 2>&1; then
        log_success "PDCAガーディアン稼働中 (PID: $PID)"
    else
        log_warning "PDCAガーディアン PIDファイル存在するがプロセス不在"
        ((ISSUES_FOUND++))

        log_info "PDCAガーディアンを再起動中..."
        if python3 scripts/mcp-unified-manager.py restart pdca_guardian 2>/dev/null; then
            log_success "PDCAガーディアン再起動完了"
            ((ISSUES_FIXED++))
        else
            log_error "PDCAガーディアン再起動失敗"
        fi
    fi
else
    log_warning "PDCAガーディアン未起動"
    ((ISSUES_FOUND++))
fi

###############################################################################
# 5. セッション記録システム状態確認
###############################################################################
log_info "セッション記録システム状態を確認中..."

if [ -f .session/STATUS.md ]; then
    log_success "セッション記録システム稼働中"
else
    log_warning "セッション記録システム初期化されていない"
    ((ISSUES_FOUND++))
fi

###############################################################################
# 6. KAIROS CLI状態確認
###############################################################################
log_info "KAIROS CLI状態を確認中..."

if [ -x bin/kairos ]; then
    if bin/kairos --version >/dev/null 2>&1; then
        log_success "KAIROS CLI動作確認"
    else
        log_warning "KAIROS CLI実行エラー"
        ((ISSUES_FOUND++))
    fi
else
    log_error "KAIROS CLIが見つかりません"
    ((ISSUES_FOUND++))
fi

###############################################################################
# 7. RCA-Kaizen Loop状態確認
###############################################################################
log_info "RCA-Kaizen Loop状態を確認中..."

if [ -f .rca_kaizen/kaizen_loop_state.json ]; then
    ACTIVE=$(jq -r '.active' .rca_kaizen/kaizen_loop_state.json 2>/dev/null || echo "false")
    if [ "$ACTIVE" = "true" ]; then
        log_success "RCA-Kaizen Loop稼働中"
    else
        log_warning "RCA-Kaizen Loop非アクティブ"
    fi
else
    log_warning "RCA-Kaizen Loop状態ファイルなし"
fi

###############################################################################
# 8. Tech Auto-Adopter状態確認
###############################################################################
log_info "Tech Auto-Adopter状態を確認中..."

if [ -f .tech_cache/auto_adopted_urls.json ]; then
    log_success "Tech Auto-Adopter稼働中"
else
    log_warning "Tech Auto-Adopter初期化されていない"
fi

###############################################################################
# 9. Code Conductor状態確認
###############################################################################
log_info "Code Conductor状態を確認中..."

if [ -f src/tools/code-conductor/bootstrap.ts ]; then
    log_success "Code Conductor配置済み"
else
    log_error "Code Conductor未配置"
    ((ISSUES_FOUND++))
fi

###############################################################################
# 10. サブエージェントシステム状態確認
###############################################################################
log_info "サブエージェントシステム状態を確認中..."

if [ -d .claude/agents ] && [ -f src/agent_orchestrator.py ]; then
    # エージェント数をチェック
    AGENT_COUNT=$(find .claude/agents -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
    if [ "$AGENT_COUNT" -gt 0 ]; then
        log_success "サブエージェントシステム稼働中 (${AGENT_COUNT}エージェント)"
    else
        log_warning "サブエージェントディレクトリが空 - 初期化中..."
        ((ISSUES_FOUND++))

        mkdir -p .claude/agents/{performance,security,refactoring,testing}
        if [ -d .claude/agents/performance ]; then
            log_success "サブエージェント初期化完了"
            ((ISSUES_FIXED++))
        fi
    fi
else
    log_warning "サブエージェントシステム未構成 - 初期化中..."
    ((ISSUES_FOUND++))

    mkdir -p .claude/agents/{performance,security,refactoring,testing}
    if [ -d .claude/agents ]; then
        log_success "サブエージェントディレクトリ作成完了"
        ((ISSUES_FIXED++))
    fi
fi

###############################################################################
# 11. Project Resource Manager状態確認
###############################################################################
log_info "Project Resource Manager状態を確認中..."

if [ -d src/tools/prm ]; then
    log_success "Project Resource Manager配置済み"
else
    log_warning "Project Resource Manager未配置"
    ((ISSUES_FOUND++))
fi

###############################################################################
# サマリー表示
###############################################################################
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  📊 診断結果サマリー"
echo "═══════════════════════════════════════════════════════════════"
echo ""

if [ $ISSUES_FOUND -eq 0 ]; then
    log_success "すべてのシステムが正常稼働中です！"
    exit 0
else
    log_warning "検出された問題: ${ISSUES_FOUND}件"
    log_success "自動修復完了: ${ISSUES_FIXED}件"

    if [ $ISSUES_FIXED -eq $ISSUES_FOUND ]; then
        log_success "すべての問題を自動修復しました！"
        exit 0
    else
        REMAINING=$((ISSUES_FOUND - ISSUES_FIXED))
        log_error "未解決の問題: ${REMAINING}件"
        log_info "詳細確認: python3 scripts/mcp-unified-manager.py status"
        exit 1
    fi
fi

#!/bin/bash
# ============================================================
# 🚀 Claude Code統合起動システム v6.0 - RCA-Kaizen完全統合版
# ============================================================
# UnifiedMCPManager + RCA-Kaizen Loop完全統合
# - セッション記録・復元システム
# - PDCAガーディアンシステム
# - AI協調分析システム
# - 統合MCP管理システム（UnifiedMCPManager）
# - RCA-Kaizen Loop（自動問題追跡・学習）
# ============================================================

set -e  # エラーで即座に停止

# ============================================================
# カラー定義
# ============================================================
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly CYAN='\033[0;36m'
readonly MAGENTA='\033[0;35m'
readonly WHITE='\033[1;37m'
readonly NC='\033[0m'

# ============================================================
# プロジェクト設定
# ============================================================
readonly PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly SCRIPT_DIR="${PROJECT_ROOT}/scripts"
readonly PID_DIR="${PROJECT_ROOT}/.pids"
readonly LOG_DIR="${PROJECT_ROOT}/logs"
readonly STARTUP_LOG="${LOG_DIR}/unified_startup_$(date +%Y%m%d_%H%M%S).log"

# ディレクトリ作成
mkdir -p "$PID_DIR" "$LOG_DIR"

# ============================================================
# ログ関数
# ============================================================
log() {
    local level=$1
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] [$level] $message" | tee -a "$STARTUP_LOG"
}

log_info() { log "INFO" "$@"; }
log_success() { log "SUCCESS" "$@"; }
log_error() { log "ERROR" "$@"; }
log_warn() { log "WARN" "$@"; }

# ============================================================
# RCA-Kaizen統合関数
# ============================================================
rca_record_issue() {
    local issue_type=$1
    local service_name=$2
    local description=$3
    local severity=${4:-"WARNING"}
    local resolution=${5:-""}

    python3 -c "
import sys
sys.path.insert(0, '${PROJECT_ROOT}')
from src.rca_kaizen.startup_auto_tracker import get_auto_tracker

tracker = get_auto_tracker('${PROJECT_ROOT}')
tracker.tracker.record_issue(
    issue_type='${issue_type}',
    service_name='${service_name}',
    description='${description}',
    severity='${severity}',
    resolution='${resolution}' if '${resolution}' else None
)
" 2>/dev/null || log_warn "Failed to record RCA issue"
}

rca_check_recurring() {
    local service_name=$1
    python3 -c "
import sys
sys.path.insert(0, '${PROJECT_ROOT}')
from src.rca_kaizen.startup_auto_tracker import get_auto_tracker

tracker = get_auto_tracker('${PROJECT_ROOT}')
results = tracker.check_for_recurring_issues('${service_name}')
if any(results.values()):
    print('RECURRING')
" 2>/dev/null
}

rca_get_suggestions() {
    local service_name=$1
    local issue_type=$2
    python3 -c "
import sys
sys.path.insert(0, '${PROJECT_ROOT}')
from src.rca_kaizen.startup_auto_tracker import get_auto_tracker

tracker = get_auto_tracker('${PROJECT_ROOT}')
suggestions = tracker.get_suggested_actions('${service_name}', '${issue_type}')
if suggestions:
    print('\n'.join(suggestions[:3]))
" 2>/dev/null
}

rca_generate_report() {
    python3 -c "
import sys
sys.path.insert(0, '${PROJECT_ROOT}')
from src.rca_kaizen.startup_auto_tracker import get_auto_tracker

tracker = get_auto_tracker('${PROJECT_ROOT}')
print(tracker.generate_report())
" 2>/dev/null || echo "⚠️  RCA-Kaizenレポート生成に失敗"
}

# ============================================================
# バナー表示
# ============================================================
show_banner() {
    echo -e "${CYAN}"
    cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   🚀 Claude Code 統合起動システム v6.0                     ║
║   RCA-Kaizen Loop完全統合版                                  ║
║                                                              ║
║   ✨ セッション記録・復元システム                          ║
║   🎯 PDCAガーディアンシステム                              ║
║   🤖 AI協調分析システム                                    ║
║   🔧 統合MCP管理システム（UnifiedMCPManager）              ║
║   🔄 RCA-Kaizen Loop（自動問題追跡・学習）                 ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}\n"
}

# ============================================================
# メイン起動シーケンス
# ============================================================
main() {
    log_info "========== Claude Code Unified Startup v6.0 Begin =========="
    show_banner

    cd "$PROJECT_ROOT" || {
        echo -e "${RED}❌ プロジェクトディレクトリに移動できません${NC}"
        exit 1
    }

    # ============================================================
    # Phase 0: 起動前プレチェック・クリーンアップ
    # ============================================================
    echo -e "${MAGENTA}Phase 0: 起動前プレチェック・クリーンアップ${NC}\n"
    log_info "Phase 0: Pre-startup check and cleanup"

    if [ -f "${SCRIPT_DIR}/startup_precheck.sh" ]; then
        if bash "${SCRIPT_DIR}/startup_precheck.sh"; then
            echo -e "${GREEN}✅ プレチェック完了 - システムクリーン${NC}\n"
            log_success "Pre-check completed successfully"
        else
            echo -e "${YELLOW}⚠️  プレチェックで問題を検出しましたが続行します${NC}\n"
            log_warn "Pre-check detected issues but continuing"
        fi
    else
        echo -e "${YELLOW}⚠️  startup_precheck.sh が見つかりません - スキップ${NC}\n"
        log_warn "startup_precheck.sh not found"
    fi

    # ============================================================
    # Phase 1: 環境チェック
    # ============================================================
    echo -e "${MAGENTA}Phase 1: 環境チェック${NC}\n"
    log_info "Phase 1: Environment check"

    # Python確認
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}❌ Python3が見つかりません${NC}"
        log_error "Python3 not found"
        exit 1
    fi
    echo -e "${GREEN}✅ Python3${NC} - $(python3 --version)"

    # 仮想環境の有効化
    if [ -d "venv" ]; then
        echo -e "${CYAN}🐍 仮想環境を有効化${NC}"
        source venv/bin/activate
        log_info "Virtual environment activated"
    fi

    # 必須モジュールチェック
    local required_modules=(
        "src/unified_mcp/manager.py"
        "src/rca_kaizen/startup_auto_tracker.py"
        "scripts/mcp-unified-manager.py"
        "startup_config.json"
        "pdca_guardian.py"
    )

    for module in "${required_modules[@]}"; do
        if [ ! -f "$module" ]; then
            echo -e "${RED}❌ 必須モジュールが見つかりません: $module${NC}"
            log_error "Required module not found: $module"
            exit 1
        fi
    done
    echo -e "${GREEN}✅ 必須モジュール確認完了${NC}\n"

    # ============================================================
    # Phase 2: UnifiedMCPManager による統合起動（RCA-Kaizen統合）
    # ============================================================
    echo -e "${MAGENTA}Phase 2: UnifiedMCPManager統合起動（RCA-Kaizen統合）${NC}\n"
    log_info "Phase 2: UnifiedMCPManager startup with RCA-Kaizen integration"

    echo -e "${CYAN}🔧 UnifiedMCPManagerを使用してMCPサーバーを起動...${NC}"

    # 起動リトライメカニズム（最大3回）+ RCA記録
    local max_retries=3
    local retry_count=0
    local startup_success=false

    while [ $retry_count -lt $max_retries ]; do
        if [ $retry_count -gt 0 ]; then
            echo -e "${YELLOW}🔄 リトライ ${retry_count}/${max_retries}...${NC}"
            log_warn "Retry attempt ${retry_count}/${max_retries}"
            sleep 3  # リトライ前に少し待機
        fi

        # UnifiedMCPManagerで自動起動サービスを開始
        if python3 "${SCRIPT_DIR}/mcp-unified-manager.py" start 2>&1 | tee -a "$STARTUP_LOG"; then
            echo -e "${GREEN}✅ UnifiedMCPManager起動成功${NC}"
            log_success "UnifiedMCPManager started successfully"
            startup_success=true
            break
        else
            local exit_code=${PIPESTATUS[0]}
            echo -e "${YELLOW}⚠️  起動に失敗しました (試行 $((retry_count + 1))/${max_retries})${NC}"
            log_warn "Startup failed (attempt $((retry_count + 1))/${max_retries})"

            # RCA-Kaizenに記録
            rca_record_issue "service_failure" "unified_mcp_manager" \
                "Failed to start services (attempt $((retry_count + 1)))" \
                "WARNING" \
                "Automatic retry with cleanup"

            ((retry_count++))

            # 失敗時はクリーンアップしてリトライ
            if [ $retry_count -lt $max_retries ]; then
                echo -e "${CYAN}🧹 クリーンアップしてリトライします...${NC}"
                python3 "${SCRIPT_DIR}/mcp-unified-manager.py" cleanup 2>/dev/null || true
            fi
        fi
    done

    if [ "$startup_success" = false ]; then
        echo -e "${RED}❌ UnifiedMCPManagerの起動に失敗しました${NC}"
        log_error "UnifiedMCPManager startup failed after ${max_retries} retries"

        # RCA-Kaizenに最終的な失敗を記録
        rca_record_issue "service_failure" "unified_mcp_manager" \
            "Failed to start after ${max_retries} retries" \
            "ERROR" \
            ""

        # 繰り返し問題のチェック
        local recurring=$(rca_check_recurring "unified_mcp_manager")
        if [ "$recurring" = "RECURRING" ]; then
            echo -e "${RED}🚨 これは繰り返し発生している問題です${NC}"
            echo -e "${CYAN}💡 推奨解決策:${NC}"
            rca_get_suggestions "unified_mcp_manager" "service_failure"
        fi
    fi

    echo ""

    # ============================================================
    # Phase 3: 詳細ヘルスチェック + 自動修復 + RCA記録
    # ============================================================
    echo -e "${MAGENTA}Phase 3: 詳細ヘルスチェック + 自動修復 + RCA記録${NC}\n"
    log_info "Phase 3: Enhanced health check with auto-recovery and RCA tracking"

    sleep 3  # システム安定化待機

    # UnifiedMCPManagerのヘルスチェック
    echo -e "${CYAN}🏥 UnifiedMCPManagerヘルスチェック${NC}"
    python3 "${SCRIPT_DIR}/mcp-unified-manager.py" health
    local health_result=$?

    # ヘルスチェック失敗時の自動修復 + RCA記録
    if [ $health_result -ne 0 ]; then
        echo -e "${YELLOW}⚠️  ヘルスチェックで問題を検出しました${NC}"
        log_warn "Health check detected issues"

        # 失敗したサービスを特定
        local failed_services=$(python3 -c "
import sys
sys.path.insert(0, '${PROJECT_ROOT}')
from src.unified_mcp import UnifiedMCPManager
manager = UnifiedMCPManager('.')
services = manager.list_services()
failed = [s.name for s in services if s.status == 'failed']
print(' '.join(failed))
" 2>/dev/null || echo "")

        if [ -n "$failed_services" ]; then
            echo -e "${YELLOW}失敗したサービス: ${failed_services}${NC}\n"

            for service in $failed_services; do
                echo -e "${CYAN}🔄 ${service} を再起動中...${NC}"

                # RCA-Kaizenに記録
                rca_record_issue "health_check_failure" "$service" \
                    "Service failed health check" \
                    "WARNING" \
                    "Automatic service restart"

                # 繰り返し問題チェック
                local recurring=$(rca_check_recurring "$service")
                if [ "$recurring" = "RECURRING" ]; then
                    echo -e "${RED}🚨 ${service} は繰り返し失敗しています${NC}"
                    echo -e "${CYAN}💡 推奨解決策:${NC}"
                    rca_get_suggestions "$service" "health_check_failure"
                fi

                # 再起動試行
                if python3 "${SCRIPT_DIR}/mcp-unified-manager.py" restart "$service" 2>/dev/null; then
                    echo -e "${GREEN}✅ ${service} 再起動成功${NC}"
                    log_success "${service} restarted successfully"

                    # 成功を記録
                    rca_record_issue "auto_recovery_success" "$service" \
                        "Successfully restarted after health check failure" \
                        "INFO" \
                        "Automatic service restart"
                else
                    echo -e "${RED}❌ ${service} 再起動失敗${NC}"
                    log_error "${service} restart failed"

                    # 失敗を記録
                    rca_record_issue "auto_recovery_failure" "$service" \
                        "Failed to restart after health check failure" \
                        "ERROR" \
                        ""
                fi
            done

            # 再度ヘルスチェック
            echo -e "\n${CYAN}🏥 修復後のヘルスチェック${NC}"
            python3 "${SCRIPT_DIR}/mcp-unified-manager.py" health
            health_result=$?
        fi
    fi

    # システムヘルスチェックスクリプト
    if [ -f "${SCRIPT_DIR}/check_system_health.sh" ]; then
        echo -e "\n${CYAN}🏥 詳細システムヘルスチェック${NC}"
        bash "${SCRIPT_DIR}/check_system_health.sh"
    fi

    echo ""

    # ============================================================
    # Phase 4: RCA-Kaizen Loop 統合レポート
    # ============================================================
    echo -e "${MAGENTA}Phase 4: RCA-Kaizen Loop 統合レポート${NC}\n"
    log_info "Phase 4: RCA-Kaizen Loop integration report"

    # RCA-Kaizen Loopレポートを生成
    rca_generate_report

    echo ""

    # ============================================================
    # Phase 5: 起動完了レポート
    # ============================================================
    echo -e "${MAGENTA}Phase 5: 起動完了レポート${NC}\n"
    log_info "Phase 5: Startup completion report"

    echo -e "${WHITE}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${WHITE}║                                                              ║${NC}"
    echo -e "${WHITE}║   ✨ Claude Code 統合起動完了！                            ║${NC}"
    echo -e "${WHITE}║   RCA-Kaizen Loop完全統合版 v6.0                             ║${NC}"
    echo -e "${WHITE}║                                                              ║${NC}"
    echo -e "${WHITE}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    # UnifiedMCPManagerステータス表示
    echo -e "${CYAN}📊 UnifiedMCPManager統合ステータス:${NC}"
    python3 "${SCRIPT_DIR}/mcp-unified-manager.py" status

    echo ""
    echo -e "${CYAN}📝 便利なコマンド:${NC}"
    echo "  • 統合ステータス: python3 scripts/mcp-unified-manager.py status"
    echo "  • ヘルスチェック: python3 scripts/mcp-unified-manager.py health"
    echo "  • サービス一覧: python3 scripts/mcp-unified-manager.py list"
    echo "  • システム停止: ./scripts/stop_ai_collaboration.sh"
    echo "  • 詳細ヘルスチェック: ./scripts/check_system_health.sh"
    echo "  • ログ確認: tail -f ${STARTUP_LOG}"
    echo "  • RCA-Kaizenレポート: python3 -c 'from src.rca_kaizen.startup_auto_tracker import get_auto_tracker; print(get_auto_tracker(\".\").generate_report())'"
    echo "  • RCA分析: bin/rca-analyze <event-id>"
    echo ""

    # 成功音
    if [ "$(uname)" = "Darwin" ] && [ $health_result -eq 0 ]; then
        afplay /System/Library/Sounds/Glass.aiff 2>/dev/null &
    fi

    log_info "========== Claude Code Unified Startup v6.0 Complete =========="

    exit $health_result
}

# 起動実行
main "$@"

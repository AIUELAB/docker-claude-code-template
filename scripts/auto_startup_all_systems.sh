#!/bin/bash
# ============================================================
# 🚀 統合自動起動システム - 4システム完全自動起動
# ============================================================
# 以下の4システムをエラーなく自動起動:
#   1. UnifiedMCPManager（統合MCP管理システム）
#   2. Serena MCP
#   3. Codex MCP
#   4. AI協調分析システム（Consultation System）
#   5. PDCAガーディアン
#   6. セッション記録・復元システム
# ============================================================

set -euo pipefail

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
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
readonly PID_DIR="${PROJECT_ROOT}/.pids"
readonly LOG_DIR="${PROJECT_ROOT}/logs"
readonly STARTUP_LOG="${LOG_DIR}/auto_startup_$(date +%Y%m%d_%H%M%S).log"

# ディレクトリ作成
mkdir -p "$PID_DIR" "$LOG_DIR"

# ============================================================
# ログ関数
# ============================================================
log() {
    local level=$1; shift
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] [$level] $*" | tee -a "$STARTUP_LOG"
}

log_info() { echo -e "${CYAN}ℹ️  $*${NC}"; log "INFO" "$*"; }
log_success() { echo -e "${GREEN}✅ $*${NC}"; log "SUCCESS" "$*"; }
log_error() { echo -e "${RED}❌ $*${NC}"; log "ERROR" "$*"; }
log_warn() { echo -e "${YELLOW}⚠️  $*${NC}"; log "WARN" "$*"; }

# ============================================================
# エラーハンドリング
# ============================================================
cleanup_on_error() {
    log_error "起動中にエラーが発生しました。クリーンアップを実行します..."
    # 起動に失敗したプロセスをクリーンアップ
    if [ -f "$PID_DIR/startup_temp.pids" ]; then
        while read -r pid; do
            if ps -p "$pid" > /dev/null 2>&1; then
                kill "$pid" 2>/dev/null || true
            fi
        done < "$PID_DIR/startup_temp.pids"
        rm -f "$PID_DIR/startup_temp.pids"
    fi
    exit 1
}

trap cleanup_on_error ERR

# ============================================================
# リトライ機能付きサービス起動関数
# ============================================================
start_service_with_retry() {
    local service_name=$1
    local start_command=$2
    local max_retries=${3:-3}
    local retry_delay=${4:-2}
    local pid_file="${5:-}"

    log_info "起動中: $service_name (最大${max_retries}回リトライ)"

    for ((i=1; i<=max_retries; i++)); do
        if eval "$start_command"; then
            log_success "$service_name 起動成功 (試行 $i/$max_retries)"
            return 0
        else
            if [ $i -lt $max_retries ]; then
                log_warn "$service_name 起動失敗 (試行 $i/$max_retries) - ${retry_delay}秒後にリトライ..."
                sleep $retry_delay
            else
                log_error "$service_name 起動失敗 ($max_retries回試行後)"
                return 1
            fi
        fi
    done

    return 1
}

# ============================================================
# プロセス健全性チェック
# ============================================================
check_process_health() {
    local pid=$1
    local service_name=$2
    local timeout=${3:-5}

    for ((i=1; i<=timeout; i++)); do
        if ps -p "$pid" > /dev/null 2>&1; then
            log_success "$service_name プロセス確認 (PID: $pid)"
            return 0
        fi
        sleep 1
    done

    log_error "$service_name プロセスが${timeout}秒以内に開始されませんでした"
    return 1
}

# ============================================================
# バナー表示
# ============================================================
show_banner() {
    echo -e "${CYAN}"
    cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   🚀 統合自動起動システム                                  ║
║   4システム完全自動起動 with エラーハンドリング            ║
║                                                              ║
║   1️⃣  UnifiedMCPManager（統合MCP管理）                     ║
║   2️⃣  Serena MCP Server                                    ║
║   3️⃣  Codex MCP Server                                     ║
║   4️⃣  AI協調分析システム                                   ║
║   5️⃣  PDCAガーディアン                                     ║
║   6️⃣  セッション記録・復元                                 ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}\n"
}

# ============================================================
# メイン起動シーケンス
# ============================================================
main() {
    log_info "========== 統合自動起動システム 開始 =========="
    show_banner

    cd "$PROJECT_ROOT" || {
        log_error "プロジェクトディレクトリに移動できません: $PROJECT_ROOT"
        exit 1
    }

    # ============================================================
    # Phase 1: 環境チェック
    # ============================================================
    echo -e "${MAGENTA}Phase 1: 環境チェック${NC}\n"

    # Python確認
    if ! command -v python3 &> /dev/null; then
        log_error "Python3が見つかりません"
        exit 1
    fi
    log_success "Python3確認完了: $(python3 --version)"

    # 仮想環境の有効化
    if [ -d "venv" ]; then
        log_info "仮想環境を有効化"
        source venv/bin/activate
    fi

    # 必須ファイル確認
    local required_files=(
        "src/unified_mcp/manager.py"
        "scripts/mcp-unified-manager.py"
        "mcp_unified_config.yaml"
    )

    for file in "${required_files[@]}"; do
        if [ ! -f "$file" ]; then
            log_error "必須ファイルが見つかりません: $file"
            exit 1
        fi
    done
    log_success "必須ファイル確認完了\n"

    # ============================================================
    # Phase 2: ポート競合チェックと自動解決
    # ============================================================
    echo -e "${MAGENTA}Phase 2: ポート競合チェック${NC}\n"

    log_info "ポート競合を診断中..."
    if [ -f "${SCRIPT_DIR}/diagnose_port_conflicts.sh" ]; then
        bash "${SCRIPT_DIR}/diagnose_port_conflicts.sh" || log_warn "ポート診断で警告が発生"
    fi

    log_info "ポート競合を自動修正中..."
    if [ -f "${SCRIPT_DIR}/auto_fix_port_conflicts.sh" ]; then
        bash "${SCRIPT_DIR}/auto_fix_port_conflicts.sh" --auto-confirm || log_warn "ポート修正で警告が発生"
    fi

    echo ""

    # ============================================================
    # Phase 3: UnifiedMCPManager起動
    # ============================================================
    echo -e "${MAGENTA}Phase 3: UnifiedMCPManager起動${NC}\n"

    start_service_with_retry \
        "UnifiedMCPManager" \
        "python3 '${SCRIPT_DIR}/mcp-unified-manager.py' start" \
        3 2

    sleep 2
    echo ""

    # ============================================================
    # Phase 4: 個別システム起動確認
    # ============================================================
    echo -e "${MAGENTA}Phase 4: システム起動確認${NC}\n"

    # Serena確認
    if pgrep -f "serena" > /dev/null; then
        log_success "Serena MCP起動確認"
    else
        log_warn "Serena MCP未起動 - 手動起動を試行"
        start_service_with_retry \
            "Serena MCP" \
            "python3 '${SCRIPT_DIR}/start_serena_server.py' > '${LOG_DIR}/serena.log' 2>&1 &" \
            2 3
    fi

    # Codex確認
    if pgrep -f "codex" > /dev/null; then
        log_success "Codex MCP起動確認"
    else
        log_warn "Codex MCP未起動 - 手動起動を試行"
        start_service_with_retry \
            "Codex MCP" \
            "python3 '${SCRIPT_DIR}/start_codex_server.py' > '${LOG_DIR}/codex.log' 2>&1 &" \
            2 3
    fi

    # AI協調分析確認
    if pgrep -f "consultation" > /dev/null; then
        log_success "AI協調分析システム起動確認"
    else
        log_warn "AI協調分析システム未起動 - 手動起動を試行"
        if [ -f "${SCRIPT_DIR}/start_consultation_system.sh" ]; then
            start_service_with_retry \
                "AI協調分析" \
                "bash '${SCRIPT_DIR}/start_consultation_system.sh'" \
                2 3
        fi
    fi

    # PDCAガーディアン確認
    if pgrep -f "pdca_guardian" > /dev/null; then
        log_success "PDCAガーディアン起動確認"
    else
        log_info "PDCAガーディアン起動中..."
        if [ -f "${PROJECT_ROOT}/pdca_guardian_daemon.py" ]; then
            python3 "${PROJECT_ROOT}/pdca_guardian_daemon.py" > "${LOG_DIR}/pdca_guardian.log" 2>&1 &
            local pdca_pid=$!
            if check_process_health "$pdca_pid" "PDCAガーディアン" 5; then
                echo "$pdca_pid" > "${PID_DIR}/pdca_guardian.pid"
            fi
        fi
    fi

    echo ""

    # ============================================================
    # Phase 5: ヘルスチェック
    # ============================================================
    echo -e "${MAGENTA}Phase 5: ヘルスチェック${NC}\n"

    sleep 3  # システム安定化待機

    log_info "UnifiedMCPManagerヘルスチェック実行中..."
    python3 "${SCRIPT_DIR}/mcp-unified-manager.py" health
    local health_status=$?

    if [ $health_status -eq 0 ]; then
        log_success "ヘルスチェック完了: 全システム正常"
    else
        log_warn "ヘルスチェック完了: 一部システムに問題あり"
    fi

    echo ""

    # ============================================================
    # Phase 6: 起動完了レポート
    # ============================================================
    echo -e "${MAGENTA}Phase 6: 起動完了レポート${NC}\n"

    echo -e "${WHITE}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${WHITE}║                                                              ║${NC}"
    echo -e "${WHITE}║   ✨ 統合自動起動完了！                                    ║${NC}"
    echo -e "${WHITE}║   4システム自動起動システム                                ║${NC}"
    echo -e "${WHITE}║                                                              ║${NC}"
    echo -e "${WHITE}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    # ステータス表示
    echo -e "${CYAN}📊 システムステータス:${NC}"
    python3 "${SCRIPT_DIR}/mcp-unified-manager.py" status

    echo ""
    echo -e "${CYAN}📝 便利なコマンド:${NC}"
    echo "  • 統合ステータス: python3 scripts/mcp-unified-manager.py status"
    echo "  • ヘルスチェック: python3 scripts/mcp-unified-manager.py health"
    echo "  • システム停止: ./scripts/stop_ai_collaboration.sh"
    echo "  • ログ確認: tail -f ${STARTUP_LOG}"
    echo ""

    # 成功音
    if [ "$(uname)" = "Darwin" ] && [ $health_status -eq 0 ]; then
        afplay /System/Library/Sounds/Glass.aiff 2>/dev/null &
    fi

    # 一時ファイルクリーンアップ
    rm -f "$PID_DIR/startup_temp.pids"

    log_info "========== 統合自動起動システム 完了 =========="

    exit 0
}

# 起動実行
main "$@"

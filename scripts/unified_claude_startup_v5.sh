#!/bin/bash
# ============================================================
# 🚀 Claude Code統合起動システム v5.0 - UnifiedMCPManager統合版
# ============================================================
# UnifiedMCPManager を活用した次世代統合起動システム
# - セッション記録・復元システム
# - PDCAガーディアンシステム
# - AI協調分析システム
# - 統合MCP管理システム（UnifiedMCPManager）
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
# バナー表示
# ============================================================
show_banner() {
    echo -e "${CYAN}"
    cat << 'EOF'
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   🚀 Claude Code 統合起動システム v5.0                     ║
║   UnifiedMCPManager統合版                                    ║
║                                                              ║
║   🎯 Unified Dashboard - 統合監視ダッシュボード（NEW）    ║
║   🛡️  Cursor Guardian - リソース監視システム               ║
║   📊 Project Resource Manager (PRM) - プロジェクト判定      ║
║   ⚡ Auto Optimizer - 自動最適化システム                   ║
║   ✨ セッション記録・復元システム                          ║
║   🎯 PDCAガーディアンシステム                              ║
║   🤖 AI協調分析システム                                    ║
║   🔧 統合MCP管理システム（UnifiedMCPManager）              ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}\n"
}

# ============================================================
# メイン起動シーケンス
# ============================================================
main() {
    log_info "========== Claude Code Unified Startup v5.0 Begin =========="
    show_banner

    cd "$PROJECT_ROOT" || {
        echo -e "${RED}❌ プロジェクトディレクトリに移動できません${NC}"
        exit 1
    }

    # ============================================================
    # Phase 0: 起動前プレチェック・クリーンアップ（NEW）
    # ============================================================
    echo -e "${MAGENTA}Phase 0: 起動前プレチェック・クリーンアップ${NC}\n"
    log_info "Phase 0: Pre-startup check and cleanup"

    # Cursor Guardian起動前チェック
    if [ -f "${SCRIPT_DIR}/cursor-guardian.py" ]; then
        echo -e "${CYAN}🛡️  Cursor Guardian起動前チェック実行中...${NC}"
        if python3 "${SCRIPT_DIR}/cursor-guardian.py" check; then
            echo -e "${GREEN}✅ Cursor Guardian${NC} - システムリソース良好"
            log_success "Cursor Guardian pre-check passed"
        else
            echo -e "${RED}❌ Cursor Guardian${NC} - リソース不足の可能性があります"
            echo -e "${YELLOW}  推奨: 不要なプロセスを終了してから再実行してください${NC}"
            log_error "Cursor Guardian pre-check failed - insufficient resources"

            # リスク評価を取得
            local risk_info=$(python3 "${SCRIPT_DIR}/cursor-guardian.py" status --json 2>/dev/null | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"{data.get('risk_level', 'UNKNOWN')} (スコア: {data.get('risk_score', 0):.2f})\")" 2>/dev/null || echo "評価不可")
            echo -e "${YELLOW}  リスクレベル: ${risk_info}${NC}"

            # 自動最適化提案
            echo -e "${CYAN}  最適化実行: python3 scripts/cursor-guardian.py optimize${NC}"

            read -p "続行しますか？ (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                echo -e "${RED}起動を中止しました${NC}"
                log_error "Startup aborted by user due to resource concerns"
                exit 1
            fi
        fi
    else
        echo -e "${YELLOW}⚠️  cursor-guardian.py が見つかりません（スキップ）${NC}"
        log_warn "cursor-guardian.py not found"
    fi

    echo ""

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

    # UnifiedMCPManager必須モジュールチェック
    local required_modules=(
        "src/unified_mcp/manager.py"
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
    # Phase 2: UnifiedMCPManager による統合起動（自動リトライ付き）
    # ============================================================
    echo -e "${MAGENTA}Phase 2: UnifiedMCPManager統合起動${NC}\n"
    log_info "Phase 2: UnifiedMCPManager startup with auto-retry"

    echo -e "${CYAN}🔧 UnifiedMCPManagerを使用してMCPサーバーを起動...${NC}"

    # 起動リトライメカニズム（最大3回）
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
        if python3 "${SCRIPT_DIR}/mcp-unified-manager.py" start; then
            echo -e "${GREEN}✅ UnifiedMCPManager起動成功${NC}"
            log_success "UnifiedMCPManager started successfully"
            startup_success=true
            break
        else
            echo -e "${YELLOW}⚠️  起動に失敗しました (試行 $((retry_count + 1))/${max_retries})${NC}"
            log_warn "Startup failed (attempt $((retry_count + 1))/${max_retries})"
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
        # 起動失敗でも続行（一部サービスは起動している可能性があるため）
    fi

    echo ""

    # ============================================================
    # Phase 2.5: 統合ダッシュボード起動（バックグラウンド）
    # ============================================================
    echo -e "${MAGENTA}Phase 2.5: 統合ダッシュボード起動${NC}\n"
    log_info "Phase 2.5: Unified Dashboard startup"

    if [ -x "${PROJECT_ROOT}/bin/dashboard" ] && [ -f "${PROJECT_ROOT}/src/dashboard/dashboard_server.py" ]; then
        echo -e "${CYAN}🎯 統合ダッシュボード起動中（バックグラウンド）...${NC}"

        # バックグラウンドで起動
        nohup python3 "${PROJECT_ROOT}/src/dashboard/dashboard_server.py" > "${LOG_DIR}/dashboard.log" 2>&1 &
        local dashboard_pid=$!
        echo "$dashboard_pid" > "${PID_DIR}/dashboard.pid"

        # 起動確認（最大5秒待機）
        local wait_count=0
        local dashboard_ready=false
        while [ $wait_count -lt 5 ]; do
            if lsof -i:8100 > /dev/null 2>&1; then
                dashboard_ready=true
                break
            fi
            sleep 1
            ((wait_count++))
        done

        if [ "$dashboard_ready" = true ]; then
            echo -e "${GREEN}✅ 統合ダッシュボード${NC} - 起動成功 (PID: $dashboard_pid)"
            echo -e "${CYAN}   URL: http://localhost:8100${NC}"
            log_success "Unified Dashboard started (PID: $dashboard_pid, Port: 8100)"
        else
            echo -e "${YELLOW}⚠️  統合ダッシュボード${NC} - 起動中（確認に時間がかかっています）"
            echo -e "${CYAN}   確認: ./bin/dashboard status${NC}"
            log_warn "Unified Dashboard startup verification timeout"
        fi
    else
        echo -e "${YELLOW}⚠️  統合ダッシュボードが見つかりません（スキップ）${NC}"
        log_warn "Unified Dashboard not found"
    fi

    echo ""

    # ============================================================
    # Phase 3: PDCAガーディアン起動（UnifiedMCPManager管理外）
    # ============================================================
    echo -e "${MAGENTA}Phase 3: PDCAガーディアン起動${NC}\n"
    log_info "Phase 3: PDCA Guardian startup"

    # PDCAガーディアンは独自のデーモンとして起動
    if [ -f "${PROJECT_ROOT}/pdca_guardian_daemon.py" ]; then
        if python3 "${PROJECT_ROOT}/pdca_guardian_daemon.py" > "${LOG_DIR}/pdca_guardian.log" 2>&1 &
        then
            local pdca_pid=$!
            echo "$pdca_pid" > "${PID_DIR}/pdca_guardian.pid"

            # 起動確認
            sleep 3
            if ps -p "$pdca_pid" > /dev/null 2>&1; then
                echo -e "${GREEN}✅ PDCAガーディアン${NC} - 起動成功 (PID: $pdca_pid)"
                log_success "PDCA Guardian started (PID: $pdca_pid)"
            else
                echo -e "${RED}❌ PDCAガーディアン${NC} - 起動失敗"
                log_error "PDCA Guardian failed to start"
            fi
        fi
    else
        echo -e "${YELLOW}⚠️  pdca_guardian_daemon.py が見つかりません${NC}"
        log_warn "pdca_guardian_daemon.py not found"
    fi

    echo ""

    # ============================================================
    # Phase 3.5: Tech Auto-Adopter Dashboard起動
    # ============================================================
    echo -e "${MAGENTA}Phase 3.5: Tech Auto-Adopter Dashboard起動${NC}\n"
    log_info "Phase 3.5: Tech Dashboard startup"

    if [ -f "${PROJECT_ROOT}/src/tech_auto_adopter/web/app.py" ]; then
        echo -e "${CYAN}📊 Tech Dashboard起動中（バックグラウンド）...${NC}"

        # 既存プロセスチェック
        if lsof -i:8100 > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Tech Dashboard${NC} - すでに起動中"
            log_info "Tech Dashboard already running"
        else
            # バックグラウンドで起動
            nohup python3 -c "
from src.tech_auto_adopter.web.app import create_app
import uvicorn
import json
import os

# PIDファイル作成
pid = os.getpid()
pid_dir = '.mcp_pids'
os.makedirs(pid_dir, exist_ok=True)
pid_file = os.path.join(pid_dir, 'tech_dashboard.json')
with open(pid_file, 'w') as f:
    json.dump({
        'pid': pid,
        'port': 8100,
        'status': 'running',
        'name': 'tech_dashboard',
        'url': 'http://localhost:8100'
    }, f, indent=2)

app = create_app()
uvicorn.run(app, host='0.0.0.0', port=8100, log_level='info')
" > "${LOG_DIR}/tech_dashboard.log" 2>&1 &

            local tech_dashboard_pid=$!

            # 起動確認（最大5秒待機）
            local wait_count=0
            local tech_dashboard_ready=false
            while [ $wait_count -lt 5 ]; do
                if lsof -i:8100 > /dev/null 2>&1; then
                    tech_dashboard_ready=true
                    break
                fi
                sleep 1
                ((wait_count++))
            done

            if [ "$tech_dashboard_ready" = true ]; then
                echo -e "${GREEN}✅ Tech Dashboard${NC} - 起動成功 (PID: $tech_dashboard_pid)"
                echo -e "${CYAN}   URL: http://localhost:8100${NC}"
                log_success "Tech Dashboard started (PID: $tech_dashboard_pid, Port: 8100)"
            else
                echo -e "${YELLOW}⚠️  Tech Dashboard${NC} - 起動中（確認に時間がかかっています）"
                echo -e "${CYAN}   確認: lsof -i :8100${NC}"
                log_warn "Tech Dashboard startup verification timeout"
            fi
        fi
    else
        echo -e "${YELLOW}⚠️  Tech Dashboardが見つかりません（スキップ）${NC}"
        log_warn "Tech Dashboard not found"
    fi

    echo ""

    # ============================================================
    # Phase 4: セッション記録・周辺システム起動
    # ============================================================
    echo -e "${MAGENTA}Phase 4: セッション記録・周辺システム起動${NC}\n"
    log_info "Phase 4: Session recording and additional systems startup"

    # Cursor Exit Monitor（RCA-Kaizen統合）
    if [ -f "${SCRIPT_DIR}/start_cursor_monitor.sh" ]; then
        echo -e "${CYAN}🔍 Cursor Exit Monitor起動中（RCA-Kaizen統合）...${NC}"

    # セッション記録デーモン（リアルタイムセッション記録）
    if [ -f "${SCRIPT_DIR}/start_session_recorder.sh" ]; then
        echo -e "${CYAN}📝 セッション記録デーモン起動中...${NC}"
        if bash "${SCRIPT_DIR}/start_session_recorder.sh" >> "${STARTUP_LOG}" 2>&1; then
            echo -e "${GREEN}✅ セッション記録デーモン${NC} - リアルタイム記録開始"
            log_success "Session Recorder Daemon started"
        else
            echo -e "${YELLOW}⚠️  セッション記録デーモン${NC} - 起動に失敗しましたが続行します"
            log_warn "Session Recorder Daemon failed to start"
        fi
    else
        echo -e "${YELLOW}⚠️  start_session_recorder.sh が見つかりません${NC}"
        log_warn "start_session_recorder.sh not found"
    fi
        if bash "${SCRIPT_DIR}/start_cursor_monitor.sh" >> "${STARTUP_LOG}" 2>&1; then
            echo -e "${GREEN}✅ Cursor Exit Monitor${NC} - RCA-Kaizen統合起動成功"
            log_success "Cursor Exit Monitor started (RCA-Kaizen integrated)"
        else
            echo -e "${YELLOW}⚠️  Cursor Exit Monitor${NC} - 起動に失敗しましたが続行します"
            log_warn "Cursor Exit Monitor failed to start"
        fi
    else
        echo -e "${YELLOW}⚠️  start_cursor_monitor.sh が見つかりません${NC}"
        log_warn "start_cursor_monitor.sh not found"
    fi

    # 自動同期システム
    if [ -f "${PROJECT_ROOT}/auto_startup_sync.py" ]; then
        if python3 "${PROJECT_ROOT}/auto_startup_sync.py" > "${LOG_DIR}/auto_sync.log" 2>&1 &
        then
            local sync_pid=$!
            echo "$sync_pid" > "${PID_DIR}/auto_sync.pid"
            echo -e "${GREEN}✅ 自動同期システム${NC} - 起動成功 (PID: $sync_pid)"
            log_success "Auto sync started (PID: $sync_pid)"
        fi
    else
        echo -e "${YELLOW}⚠️  auto_startup_sync.py が見つかりません（スキップ）${NC}"
        log_warn "auto_startup_sync.py not found"
    fi

    # ファクトチェッカー（1回のみ実行）
    if [ -f "${SCRIPT_DIR}/fact_checker.py" ]; then
        echo -e "${CYAN}🔍 ファクトチェック実行中...${NC}"
        if python3 "${SCRIPT_DIR}/fact_checker.py" > /dev/null 2>&1; then
            echo -e "${GREEN}✅ ファクトチェック完了${NC}"
            log_success "Fact check completed"
        else
            echo -e "${YELLOW}⚠️  ファクトチェックで誤記を検出${NC}"
            echo -e "${YELLOW}  → 修正: python3 scripts/fact_checker.py --fix${NC}"
            log_warn "Fact check detected errors"
        fi
    fi

    echo ""

    # ============================================================
    # Phase 5: 統合ヘルスチェック + 自動修復
    # ============================================================
    echo -e "${MAGENTA}Phase 5: 統合ヘルスチェック + 自動修復${NC}\n"
    log_info "Phase 5: Integrated health check with auto-recovery"

    sleep 3  # システム安定化待機

    # UnifiedMCPManagerのヘルスチェック
    echo -e "${CYAN}🏥 UnifiedMCPManagerヘルスチェック${NC}"
    python3 "${SCRIPT_DIR}/mcp-unified-manager.py" health
    local health_result=$?

    # ヘルスチェック失敗時の自動修復
    if [ $health_result -ne 0 ]; then
        echo -e "${YELLOW}⚠️  ヘルスチェックで問題を検出しました${NC}"
        log_warn "Health check detected issues"

        echo -e "${CYAN}🔧 自動修復を試行します...${NC}"

        # 失敗したサービスを特定して再起動
        local failed_services=$(python3 -c "
from src.unified_mcp import UnifiedMCPManager
manager = UnifiedMCPManager('.')
services = manager.list_services()
failed = [s.name for s in services if s.status == 'failed']
print(' '.join(failed))
" 2>/dev/null || echo "")

        if [ -n "$failed_services" ]; then
            echo -e "${YELLOW}失敗したサービス: ${failed_services}${NC}"

            for service in $failed_services; do
                echo -e "${CYAN}🔄 ${service} を再起動中...${NC}"
                if python3 "${SCRIPT_DIR}/mcp-unified-manager.py" restart "$service" 2>/dev/null; then
                    echo -e "${GREEN}✅ ${service} 再起動成功${NC}"
                    log_success "${service} restarted successfully"
                else
                    echo -e "${RED}❌ ${service} 再起動失敗${NC}"
                    log_error "${service} restart failed"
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

    # Cursor Guardian最終ステータス確認
    if [ -f "${SCRIPT_DIR}/cursor-guardian.py" ]; then
        echo -e "\n${CYAN}🛡️  Cursor Guardian最終ステータス${NC}"
        python3 "${SCRIPT_DIR}/cursor-guardian.py" status
        local guardian_result=$?

        if [ $guardian_result -ne 0 ]; then
            echo -e "${YELLOW}⚠️  Cursor Guardian警告: システムリソースを監視することを推奨します${NC}"
            echo -e "${CYAN}  監視コマンド: python3 scripts/cursor-guardian.py monitor${NC}"
            log_warn "Cursor Guardian detected potential resource issues"
        else
            echo -e "${GREEN}✅ Cursor Guardian${NC} - システムリソース健全"
            log_success "Cursor Guardian final status check passed"
        fi
    fi

    # Project Resource Manager (PRM) 最終チェック
    if [ -x "${PROJECT_ROOT}/bin/prm" ]; then
        echo -e "\n${CYAN}📊 Project Resource Manager (PRM) 最終チェック${NC}"
        if "${PROJECT_ROOT}/bin/prm" can-start "${PROJECT_ROOT}" > /dev/null 2>&1; then
            echo -e "${GREEN}✅ PRM${NC} - プロジェクト起動条件良好"
            log_success "PRM final check passed"
        else
            echo -e "${YELLOW}⚠️  PRM警告: リソース使用率が高めです${NC}"
            echo -e "${CYAN}  詳細確認: ./bin/prm status${NC}"
            log_warn "PRM detected high resource usage"
        fi
    fi

    # Auto Optimizer チェックと自動最適化
    if [ -x "${PROJECT_ROOT}/bin/auto-optimizer" ]; then
        echo -e "\n${CYAN}⚡ Auto Optimizer システムチェック${NC}"

        # 最適化チェック実行（JSONで結果を取得）
        local opt_result=$(python3 src/auto_optimizer.py check 2>/dev/null)
        local opt_status=$(echo "$opt_result" | python3 -c "import json, sys; data=json.load(sys.stdin); print(data.get('status', 'unknown'))" 2>/dev/null || echo "unknown")

        if [ "$opt_status" = "healthy" ]; then
            echo -e "${GREEN}✅ Auto Optimizer${NC} - システム健全、最適化不要"
            log_success "Auto Optimizer check: system healthy"
        elif [ "$opt_status" = "optimizing" ]; then
            echo -e "${YELLOW}⚠️  Auto Optimizer警告: 最適化推奨${NC}"
            echo -e "${CYAN}  自動最適化を実行しますか？ [y/N]: ${NC}\c"

            # 非対話モードの場合は自動実行
            if [ -t 0 ]; then
                read -r -n 1 optimize_choice
                echo ""
                if [[ $optimize_choice =~ ^[Yy]$ ]]; then
                    echo -e "${CYAN}🔧 自動最適化実行中...${NC}"
                    "${PROJECT_ROOT}/bin/auto-optimizer" optimize
                    log_success "Auto Optimizer executed optimization"
                else
                    echo -e "${YELLOW}  手動実行: ./bin/auto-optimizer optimize${NC}"
                fi
            else
                echo -e "${YELLOW}  推奨コマンド: ./bin/auto-optimizer optimize${NC}"
            fi
            log_warn "Auto Optimizer recommended optimization"
        else
            echo -e "${YELLOW}⚠️  Auto Optimizerチェックをスキップ${NC}"
            log_warn "Auto Optimizer check skipped"
        fi
    fi

    echo ""

    # ============================================================
    # Phase 6: RCA-Kaizen Loop 統合レポート（NEW）
    # ============================================================
    echo -e "${MAGENTA}Phase 6: RCA-Kaizen Loop 統合レポート${NC}\n"
    log_info "Phase 6: RCA-Kaizen Loop integration report"

    # RCA-Kaizen Loopレポートを生成
    if python3 -c "from src.rca_kaizen.startup_issue_tracker import get_tracker; print(get_tracker('.').generate_startup_report())" 2>/dev/null; then
        echo ""
    else
        echo -e "${YELLOW}⚠️  RCA-Kaizen Loopレポート生成に失敗${NC}"
        log_warn "RCA-Kaizen Loop report generation failed"
    fi

    echo ""

    # ============================================================
    # Phase 7: 起動完了レポート
    # ============================================================
    echo -e "${MAGENTA}Phase 7: 起動完了レポート${NC}\n"
    log_info "Phase 7: Startup completion report"

    echo -e "${WHITE}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${WHITE}║                                                              ║${NC}"
    echo -e "${WHITE}║   ✨ Claude Code 統合起動完了！                            ║${NC}"
    echo -e "${WHITE}║   UnifiedMCPManager統合版 v5.0 + RCA-Kaizen Loop             ║${NC}"
    echo -e "${WHITE}║                                                              ║${NC}"
    echo -e "${WHITE}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    # UnifiedMCPManagerステータス表示
    echo -e "${CYAN}📊 UnifiedMCPManager統合ステータス:${NC}"
    python3 "${SCRIPT_DIR}/mcp-unified-manager.py" status

    echo ""
    echo -e "${CYAN}📝 便利なコマンド:${NC}"
    echo "  • 統合ダッシュボード: ./bin/dashboard open (http://localhost:8100)"
    echo "  • ダッシュボード状態: ./bin/dashboard status"
    echo "  • 統合ステータス: python3 scripts/mcp-unified-manager.py status"
    echo "  • ヘルスチェック: python3 scripts/mcp-unified-manager.py health"
    echo "  • サービス一覧: python3 scripts/mcp-unified-manager.py list"
    echo "  • システム停止: ./scripts/stop_ai_collaboration.sh"
    echo "  • 詳細ヘルスチェック: ./scripts/check_system_health.sh"
    echo "  • Cursor Guardian監視: python3 scripts/cursor-guardian.py monitor"
    echo "  • PRM状態確認: ./bin/prm status"
    echo "  • PRM起動判定: ./bin/prm can-start ."
    echo "  • 自動最適化チェック: ./bin/auto-optimizer check"
    echo "  • 自動最適化実行: ./bin/auto-optimizer optimize"
    echo "  • 継続監視モード: ./bin/auto-optimizer monitor"
    echo "  • KAIROS CLI: ./bin/kairos version"
    echo "  • ログ確認: tail -f ${STARTUP_LOG}"
    echo "  • RCA-Kaizen統計: python3 -c 'from src.rca_kaizen.startup_issue_tracker import get_tracker; print(get_tracker(\".\").generate_startup_report())'"
    echo ""

    # 成功音
    if [ "$(uname)" = "Darwin" ] && [ $health_result -eq 0 ]; then
        afplay /System/Library/Sounds/Glass.aiff 2>/dev/null &
    fi

    log_info "========== Claude Code Unified Startup v5.0 Complete =========="

    exit $health_result
}

# 起動実行
main "$@"

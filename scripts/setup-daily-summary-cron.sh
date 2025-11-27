#!/usr/bin/env bash
# ========================================
# Daily Summary Cron Setup Script
# ========================================
# Tech Auto-Adopter デイリーサマリー自動送信のCronジョブをセットアップ

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# カラーコード
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_header() {
    echo ""
    echo "========================================="
    echo "$1"
    echo "========================================="
    echo ""
}

# 現在のCronジョブを確認
check_existing_cron() {
    print_header "Existing Cron Jobs Check"

    if crontab -l 2>/dev/null | grep -q "send-daily-summary.py"; then
        print_warning "Daily summary cron job already exists"
        return 0
    else
        print_info "No existing daily summary cron job found"
        return 1
    fi
}

# Cronジョブをインストール
install_cron() {
    print_header "Install Daily Summary Cron Job"

    # Python実行可能パス
    PYTHON_BIN="$(which python3)"

    # スクリプトパス
    DAILY_SUMMARY_SCRIPT="$PROJECT_ROOT/scripts/send-daily-summary.py"

    if [ ! -f "$DAILY_SUMMARY_SCRIPT" ]; then
        print_error "Daily summary script not found: $DAILY_SUMMARY_SCRIPT"
        exit 1
    fi

    # 実行権限を確認
    chmod +x "$DAILY_SUMMARY_SCRIPT"

    # Cronジョブエントリ
    # 毎日18:00（夕方6時）にデイリーサマリーを送信
    CRON_ENTRY="0 18 * * * cd $PROJECT_ROOT && $PYTHON_BIN $DAILY_SUMMARY_SCRIPT >> $PROJECT_ROOT/logs/daily-summary-cron.log 2>&1"

    # 既存のcrontabを取得（存在しない場合は空）
    (crontab -l 2>/dev/null || echo "") | grep -v "send-daily-summary.py" > /tmp/temp_crontab

    # 新しいエントリを追加
    echo "$CRON_ENTRY" >> /tmp/temp_crontab

    # crontabを更新
    crontab /tmp/temp_crontab
    rm /tmp/temp_crontab

    print_success "Daily summary cron job installed successfully"
    print_info "Schedule: Every day at 18:00 (6:00 PM)"
    print_info "Log: $PROJECT_ROOT/logs/daily-summary-cron.log"
}

# Cronジョブをアンインストール
uninstall_cron() {
    print_header "Uninstall Daily Summary Cron Job"

    if crontab -l 2>/dev/null | grep -q "send-daily-summary.py"; then
        # send-daily-summary.pyを含まない行のみを保持
        crontab -l 2>/dev/null | grep -v "send-daily-summary.py" | crontab -
        print_success "Daily summary cron job removed successfully"
    else
        print_info "No daily summary cron job found (already removed)"
    fi
}

# Cronジョブの状態を表示
status_cron() {
    print_header "Daily Summary Cron Job Status"

    if crontab -l 2>/dev/null | grep -q "send-daily-summary.py"; then
        print_success "Daily summary cron job is ACTIVE"
        echo ""
        print_info "Cron entry:"
        crontab -l 2>/dev/null | grep "send-daily-summary.py"

        # ログファイルの確認
        LOG_FILE="$PROJECT_ROOT/logs/daily-summary-cron.log"
        if [ -f "$LOG_FILE" ]; then
            echo ""
            print_info "Log file exists: $LOG_FILE"
            LOG_SIZE=$(du -h "$LOG_FILE" | cut -f1)
            print_info "Log size: $LOG_SIZE"

            # 最新の実行ログ
            if [ -s "$LOG_FILE" ]; then
                echo ""
                print_info "Last 10 lines of log:"
                tail -10 "$LOG_FILE"
            fi
        else
            print_warning "Log file not created yet (will be created on first run)"
        fi
    else
        print_warning "Daily summary cron job is NOT ACTIVE"
    fi

    echo ""
}

# 手動でデイリーサマリーをテスト実行
test_run() {
    print_header "Test Daily Summary Execution"

    print_info "Running daily summary script manually..."

    PYTHON_BIN="$(which python3)"
    DAILY_SUMMARY_SCRIPT="$PROJECT_ROOT/scripts/send-daily-summary.py"

    if [ ! -f "$DAILY_SUMMARY_SCRIPT" ]; then
        print_error "Daily summary script not found: $DAILY_SUMMARY_SCRIPT"
        exit 1
    fi

    cd "$PROJECT_ROOT"
    "$PYTHON_BIN" "$DAILY_SUMMARY_SCRIPT"

    echo ""
    print_success "Test run completed"
}

# ヘルプメッセージ
show_help() {
    cat << EOF
Tech Auto-Adopter Daily Summary Cron Setup

Usage:
    $0 [COMMAND]

Commands:
    install     Install daily summary cron job (18:00 daily)
    uninstall   Remove daily summary cron job
    status      Show current cron job status
    test        Run daily summary manually (test)
    help        Show this help message

Examples:
    $0 install          # Install cron job
    $0 status           # Check status
    $0 test             # Test execution
    $0 uninstall        # Remove cron job

EOF
}

# メイン処理
main() {
    case "${1:-status}" in
        install)
            if check_existing_cron; then
                read -p "Cron job already exists. Reinstall? (y/N): " -n 1 -r
                echo
                if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                    print_info "Installation cancelled"
                    exit 0
                fi
                uninstall_cron
            fi
            install_cron
            status_cron
            ;;
        uninstall)
            uninstall_cron
            ;;
        status)
            status_cron
            ;;
        test)
            test_run
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_error "Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

# スクリプト実行
main "$@"

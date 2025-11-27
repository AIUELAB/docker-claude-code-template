#!/bin/bash
# ================================================================
# Tech Auto-Adopter Daily Evaluation Cron Setup
# ================================================================
#
# 毎日午前2時にクロール・評価を自動実行するcronジョブを設定
#
# Usage:
#   ./scripts/setup_daily_evaluation.sh
#

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CRON_LOG_DIR="$PROJECT_ROOT/logs"
CRON_LOG_FILE="$CRON_LOG_DIR/daily_evaluation_cron.log"

# ================================================================
# Color output
# ================================================================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# ================================================================
# Prerequisites check
# ================================================================
check_prerequisites() {
    info "Checking prerequisites..."

    # Python環境確認
    if ! command -v python3 &> /dev/null; then
        error "python3 not found. Please install Python 3.11+"
        exit 1
    fi

    # 必要なスクリプト存在確認
    if [[ ! -f "$PROJECT_ROOT/scripts/crawl_official_sources.py" ]]; then
        error "crawl_official_sources.py not found"
        exit 1
    fi

    if [[ ! -f "$PROJECT_ROOT/scripts/evaluate_youtube_videos.py" ]]; then
        error "evaluate_youtube_videos.py not found"
        exit 1
    fi

    # ログディレクトリ作成
    mkdir -p "$CRON_LOG_DIR"

    success "Prerequisites check passed"
}

# ================================================================
# Cron job template
# ================================================================
create_cron_entry() {
    info "Creating cron entry..."

    # crontab用のエントリ
    CRON_ENTRY="# Tech Auto-Adopter Daily Evaluation (2:00 AM)"
    CRON_ENTRY+="\n0 2 * * * cd $PROJECT_ROOT && DATABASE_URL=\"mysql+aiomysql://aiuelab_user:5968@localhost:3306/aiuelab_db\" python3 scripts/crawl_official_sources.py --source all >> $CRON_LOG_FILE 2>&1"
    CRON_ENTRY+="\n15 2 * * * cd $PROJECT_ROOT && DATABASE_URL=\"mysql+aiomysql://aiuelab_user:5968@localhost:3306/aiuelab_db\" python3 scripts/evaluate_youtube_videos.py --batch-size 50 >> $CRON_LOG_FILE 2>&1"

    echo "$CRON_ENTRY"
}

# ================================================================
# Install cron job
# ================================================================
install_cron() {
    info "Installing cron job..."

    # 既存のcrontabを取得
    CURRENT_CRON=$(crontab -l 2>/dev/null || echo "")

    # すでに存在するか確認
    if echo "$CURRENT_CRON" | grep -q "Tech Auto-Adopter Daily Evaluation"; then
        warning "Cron job already exists. Updating..."
        # 既存のエントリを削除
        NEW_CRON=$(echo "$CURRENT_CRON" | grep -v "Tech Auto-Adopter Daily Evaluation" | grep -v "crawl_official_sources.py" | grep -v "evaluate_youtube_videos.py")
    else
        NEW_CRON="$CURRENT_CRON"
    fi

    # 新しいエントリを追加
    CRON_ENTRY=$(create_cron_entry)
    UPDATED_CRON="$NEW_CRON"
    UPDATED_CRON+="\n\n$CRON_ENTRY"

    # crontabに書き込み
    echo -e "$UPDATED_CRON" | crontab -

    success "Cron job installed successfully"
}

# ================================================================
# Verify installation
# ================================================================
verify_installation() {
    info "Verifying installation..."

    # crontabを確認
    if crontab -l 2>/dev/null | grep -q "Tech Auto-Adopter Daily Evaluation"; then
        success "Cron job verification passed"
        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "Installed Cron Jobs:"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        crontab -l | grep -A 2 "Tech Auto-Adopter Daily Evaluation"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    else
        error "Cron job verification failed"
        exit 1
    fi
}

# ================================================================
# Show usage instructions
# ================================================================
show_usage() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Daily Evaluation Cron Setup Complete"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "Schedule:"
    echo "  2:00 AM - Crawl official sources (RSS + GitHub Trending)"
    echo "  2:15 AM - Evaluate all unevaluated discoveries"
    echo ""
    echo "Log file:"
    echo "  $CRON_LOG_FILE"
    echo ""
    echo "Useful commands:"
    echo "  # View cron jobs"
    echo "  crontab -l"
    echo ""
    echo "  # Edit cron jobs manually"
    echo "  crontab -e"
    echo ""
    echo "  # Remove cron jobs"
    echo "  crontab -r"
    echo ""
    echo "  # View log file"
    echo "  tail -f $CRON_LOG_FILE"
    echo ""
    echo "  # Test crawl manually"
    echo "  python3 scripts/crawl_official_sources.py --source all"
    echo ""
    echo "  # Test evaluation manually"
    echo "  python3 scripts/evaluate_youtube_videos.py --batch-size 50"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

# ================================================================
# Main execution
# ================================================================
main() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Tech Auto-Adopter Daily Evaluation Cron Setup"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""

    check_prerequisites
    install_cron
    verify_installation
    show_usage

    echo ""
    success "Setup complete!"
}

main "$@"

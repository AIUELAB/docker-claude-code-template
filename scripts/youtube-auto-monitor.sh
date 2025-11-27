#!/bin/bash
################################################################################
# YouTube Auto-Monitoring Script
# YouTube動画の自動監視・評価システム
#
# 実行内容:
#   1. YouTube Discovery（新規動画検出）
#   2. データベースインポート
#   3. AI評価 + 人気度スコア取得
#   4. 高スコア動画の通知（オプション）
#
# 実行頻度: 1日1回（デフォルト）
################################################################################

set -euo pipefail

# プロジェクトルート
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

# ログ設定
LOG_DIR="$PROJECT_ROOT/logs"
mkdir -p "$LOG_DIR"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="$LOG_DIR/youtube-auto-monitor-${TIMESTAMP}.log"

# カラー出力
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}❌ $1${NC}" | tee -a "$LOG_FILE"
}

################################################################################
# メイン処理開始
################################################################################
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "🎬 YouTube Auto-Monitoring System"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "Start Time: $(date '+%Y-%m-%d %H:%M:%S')"
log_info "Project: $PROJECT_ROOT"
log_info "Log File: $LOG_FILE"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

################################################################################
# 環境チェック
################################################################################
log_info "環境チェック中..."

# Python確認
if ! command -v python3 &> /dev/null; then
    log_error "Python3が見つかりません"
    exit 1
fi
log_success "Python3: $(python3 --version)"

# YouTube API Key確認
if [ -z "${YOUTUBE_API_KEY:-}" ] && [ -z "${GOOGLE_API_KEY:-}" ]; then
    log_warning "YouTube API Keyが設定されていません（人気度スコア取得不可）"
else
    log_success "YouTube API Key: 設定済み"
fi

# データベース確認
DB_FILE="$PROJECT_ROOT/tech_auto_adopter.db"
if [ ! -f "$DB_FILE" ]; then
    log_warning "データベースファイルが見つかりません: $DB_FILE"
else
    log_success "Database: $DB_FILE"
fi

################################################################################
# Step 1: 統合YouTube同期実行
################################################################################
log_info ""
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "Step 1/3: YouTube同期実行中..."
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

SYNC_SCRIPT="$PROJECT_ROOT/scripts/youtube-sync.sh"

if [ ! -f "$SYNC_SCRIPT" ]; then
    log_error "youtube-sync.shが見つかりません: $SYNC_SCRIPT"
    exit 1
fi

# youtube-sync.sh実行（Discovery → Import → Evaluation）
if bash "$SYNC_SCRIPT" >> "$LOG_FILE" 2>&1; then
    log_success "YouTube同期完了"
else
    EXIT_CODE=$?
    log_error "YouTube同期失敗 (Exit Code: $EXIT_CODE)"
    log_info "詳細はログファイルを確認してください: $LOG_FILE"
    exit $EXIT_CODE
fi

################################################################################
# Step 2: 結果サマリー取得
################################################################################
log_info ""
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "Step 2/3: 結果サマリー取得中..."
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if command -v sqlite3 &> /dev/null && [ -f "$DB_FILE" ]; then
    # 動画総数
    TOTAL_VIDEOS=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube';" 2>/dev/null || echo "0")
    log_info "YouTube動画総数: ${TOTAL_VIDEOS}件"

    # 評価済み動画数
    EVALUATED_VIDEOS=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube' AND evaluated_at IS NOT NULL;" 2>/dev/null || echo "0")
    log_info "評価済み動画数: ${EVALUATED_VIDEOS}件"

    # 人気度スコア取得済み動画数
    POPULARITY_VIDEOS=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube' AND popularity_score > 0;" 2>/dev/null || echo "0")
    log_info "人気度スコア取得済み: ${POPULARITY_VIDEOS}件"

    # 高スコア動画数（総合スコア70以上）
    HIGH_SCORE_VIDEOS=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube' AND total_score >= 70;" 2>/dev/null || echo "0")
    log_info "高スコア動画（≥70）: ${HIGH_SCORE_VIDEOS}件"

    # TOP 3動画表示
    log_info ""
    log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log_info "📊 TOP 3 Videos by Total Score"
    log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    TOP3_VIDEOS=$(sqlite3 "$DB_FILE" << 'EOSQL' 2>/dev/null
.mode list
.separator '|'
SELECT
    SUBSTR(title, 1, 50) || '...' as title,
    ROUND(total_score, 1) as score,
    ROUND(popularity_score, 1) as popularity,
    package_name as channel
FROM discoveries
WHERE source='youtube' AND evaluated_at IS NOT NULL
ORDER BY total_score DESC
LIMIT 3;
EOSQL
)

    if [ -n "$TOP3_VIDEOS" ]; then
        echo "$TOP3_VIDEOS" | while IFS='|' read -r title score popularity channel; do
            log_info "📹 $title"
            log_info "   総合: ${score}/100 | 人気度: ${popularity}/100 | ${channel}"
        done
    else
        log_info "評価済み動画がありません"
    fi
else
    log_warning "sqlite3コマンドまたはデータベースが見つかりません"
fi

################################################################################
# Step 3: 高スコア動画の通知（オプション）
################################################################################
log_info ""
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "Step 3/3: 高スコア動画チェック中..."
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 閾値設定（総合スコア70以上）
SCORE_THRESHOLD=70

if command -v sqlite3 &> /dev/null && [ -f "$DB_FILE" ]; then
    # 高スコア動画を取得
    HIGH_SCORE_COUNT=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube' AND total_score >= $SCORE_THRESHOLD;" 2>/dev/null || echo "0")

    if [ "$HIGH_SCORE_COUNT" -gt 0 ]; then
        log_success "🌟 高スコア動画発見: ${HIGH_SCORE_COUNT}件（≥${SCORE_THRESHOLD}）"

        # 通知ファイル作成（オプション）
        NOTIFICATION_FILE="$LOG_DIR/high-score-videos-${TIMESTAMP}.txt"
        {
            echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            echo "🌟 High Score YouTube Videos (≥${SCORE_THRESHOLD})"
            echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            echo "Detected: $(date '+%Y-%m-%d %H:%M:%S')"
            echo "Total: ${HIGH_SCORE_COUNT} videos"
            echo ""

            sqlite3 "$DB_FILE" << 'EOSQL'
.mode column
.headers on
SELECT
    title,
    ROUND(total_score, 1) as total,
    ROUND(popularity_score, 1) as popularity,
    package_name as channel,
    url
FROM discoveries
WHERE source='youtube' AND total_score >= 70
ORDER BY total_score DESC;
EOSQL
        } > "$NOTIFICATION_FILE"

        log_success "通知ファイル作成: $NOTIFICATION_FILE"

        # TODO: Slack通知やGitHub Issue作成などの連携
        # 例: curl -X POST "$SLACK_WEBHOOK_URL" -d "{'text':'High score video found!'}"
    else
        log_info "高スコア動画なし（≥${SCORE_THRESHOLD}）"
    fi
else
    log_warning "高スコアチェックスキップ（sqlite3未インストール）"
fi

################################################################################
# 完了
################################################################################
log_info ""
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_success "🎉 YouTube Auto-Monitoring Completed!"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "End Time: $(date '+%Y-%m-%d %H:%M:%S')"
log_info "Log File: $LOG_FILE"
log_info "Dashboard: http://localhost:8100"
log_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

exit 0

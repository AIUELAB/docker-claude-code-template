#!/bin/bash
################################################################################
# YouTube Sync Cron Setup Script
# YouTube同期の自動実行を設定
################################################################################

set -euo pipefail

# プロジェクトルート
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# カラー出力
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}YouTube Sync Cron Setup${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

################################################################################
# スケジュール選択
################################################################################
echo -e "${YELLOW}スケジュールを選択してください:${NC}"
echo "1) 毎日 朝6時 (推奨)"
echo "2) 毎日 夜12時"
echo "3) 12時間ごと (6時と18時)"
echo "4) 6時間ごと (0時、6時、12時、18時)"
echo "5) カスタム"
echo "6) 無効化（cron削除）"
echo ""
read -p "選択 (1-6): " choice

case $choice in
    1)
        CRON_SCHEDULE="0 6 * * *"
        DESCRIPTION="毎日朝6時"
        ;;
    2)
        CRON_SCHEDULE="0 0 * * *"
        DESCRIPTION="毎日夜12時"
        ;;
    3)
        CRON_SCHEDULE="0 6,18 * * *"
        DESCRIPTION="12時間ごと (6時と18時)"
        ;;
    4)
        CRON_SCHEDULE="0 0,6,12,18 * * *"
        DESCRIPTION="6時間ごと (0時、6時、12時、18時)"
        ;;
    5)
        echo ""
        echo -e "${YELLOW}cron形式で入力してください (例: 0 */2 * * * = 2時間ごと)${NC}"
        read -p "cron schedule: " CRON_SCHEDULE
        DESCRIPTION="カスタム: $CRON_SCHEDULE"
        ;;
    6)
        echo ""
        echo -e "${YELLOW}YouTube sync cronを削除します...${NC}"
        crontab -l 2>/dev/null | grep -v "youtube-sync.sh" | crontab - || true
        echo -e "${GREEN}✅ cron削除完了${NC}"
        exit 0
        ;;
    *)
        echo -e "${RED}❌ 無効な選択です${NC}"
        exit 1
        ;;
esac

################################################################################
# cron設定
################################################################################
echo ""
echo -e "${BLUE}ℹ️  設定内容:${NC}"
echo "   スケジュール: $DESCRIPTION"
echo "   cron: $CRON_SCHEDULE"
echo "   スクリプト: $PROJECT_ROOT/scripts/youtube-sync.sh"
echo ""
read -p "この設定でよろしいですか？ (y/n): " confirm

if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}⚠️  キャンセルしました${NC}"
    exit 0
fi

################################################################################
# 既存のcron削除
################################################################################
echo ""
echo -e "${BLUE}ℹ️  既存のYouTube sync cronを削除中...${NC}"
crontab -l 2>/dev/null | grep -v "youtube-sync.sh" | crontab - || true

################################################################################
# 新規cron追加
################################################################################
echo -e "${BLUE}ℹ️  新規cronを追加中...${NC}"

# 環境変数設定（必要に応じて.envから読み込み）
ENV_VARS=""
if [ -f "$PROJECT_ROOT/.env" ]; then
    # YOUTUBE_API_KEYを抽出
    if grep -q "YOUTUBE_API_KEY" "$PROJECT_ROOT/.env"; then
        YOUTUBE_KEY=$(grep "YOUTUBE_API_KEY" "$PROJECT_ROOT/.env" | cut -d'=' -f2- | tr -d '"' | tr -d "'")
        if [ -n "$YOUTUBE_KEY" ]; then
            ENV_VARS="YOUTUBE_API_KEY=$YOUTUBE_KEY "
        fi
    fi
    # GOOGLE_API_KEYを抽出
    if grep -q "GOOGLE_API_KEY" "$PROJECT_ROOT/.env"; then
        GOOGLE_KEY=$(grep "GOOGLE_API_KEY" "$PROJECT_ROOT/.env" | cut -d'=' -f2- | tr -d '"' | tr -d "'")
        if [ -n "$GOOGLE_KEY" ]; then
            ENV_VARS="${ENV_VARS}GOOGLE_API_KEY=$GOOGLE_KEY "
        fi
    fi
fi

# cron追加
CRON_COMMAND="$CRON_SCHEDULE cd $PROJECT_ROOT && ${ENV_VARS}$PROJECT_ROOT/scripts/youtube-sync.sh >> $PROJECT_ROOT/logs/youtube-sync-cron.log 2>&1"

(crontab -l 2>/dev/null || true; echo "$CRON_COMMAND") | crontab -

################################################################################
# 確認
################################################################################
echo ""
echo -e "${GREEN}✅ cron設定完了！${NC}"
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}設定されたcron:${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
crontab -l | grep "youtube-sync.sh"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}📝 メモ:${NC}"
echo "  • ログファイル: $PROJECT_ROOT/logs/youtube-sync-cron.log"
echo "  • スケジュール: $DESCRIPTION"
echo "  • 手動実行: $PROJECT_ROOT/scripts/youtube-sync.sh"
echo "  • cron確認: crontab -l"
echo "  • cron削除: $0 を再実行して「6」を選択"
echo ""
echo -e "${GREEN}✅ セットアップ完了！${NC}"

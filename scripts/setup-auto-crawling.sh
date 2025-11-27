#!/bin/bash
################################################################################
# 自動クローリングシステム セットアップスクリプト
# Tech Auto-Adopter自動化の包括的なセットアップ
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
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}Tech Auto-Adopter 自動クローリングシステム${NC}"
echo -e "${BLUE}セットアップウィザード${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

################################################################################
# システムチェック
################################################################################
echo -e "${CYAN}📋 システム環境チェック...${NC}"
echo ""

# OSチェック
OS_TYPE="$(uname -s)"
echo -e "  OS: ${GREEN}$OS_TYPE${NC}"

# Pythonチェック
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo -e "  Python: ${GREEN}$PYTHON_VERSION${NC}"
else
    echo -e "${RED}❌ Python3が見つかりません${NC}"
    exit 1
fi

# 必要なスクリプトチェック
echo ""
echo -e "${CYAN}📂 必要なスクリプト確認...${NC}"
REQUIRED_SCRIPTS=(
    "scripts/tech-discover.py"
    "scripts/youtube-sync.sh"
    "scripts/evaluate_youtube_videos.py"
)

for script in "${REQUIRED_SCRIPTS[@]}"; do
    if [ -f "$PROJECT_ROOT/$script" ]; then
        echo -e "  ✅ $script"
    else
        echo -e "  ${RED}❌ $script が見つかりません${NC}"
        exit 1
    fi
done

echo ""
echo -e "${GREEN}✅ システムチェック完了${NC}"
echo ""

################################################################################
# スケジュール選択
################################################################################
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${YELLOW}自動クローリングスケジュールを選択してください:${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "1) 推奨設定（初めての方向け）"
echo "   • ニュース記事: 毎日朝9時"
echo "   • YouTube動画: 毎日朝6時"
echo "   • 評価実行: 毎日夜10時"
echo ""
echo "2) 高頻度設定（積極的な情報収集）"
echo "   • ニュース記事: 6時間ごと (0,6,12,18時)"
echo "   • YouTube動画: 12時間ごと (6,18時)"
echo "   • 評価実行: 8時間ごと (2,10,18時)"
echo ""
echo "3) 低頻度設定（軽量運用）"
echo "   • ニュース記事: 週1回（月曜9時）"
echo "   • YouTube動画: 週1回（月曜6時）"
echo "   • 評価実行: 週1回（月曜22時）"
echo ""
echo "4) カスタム設定"
echo "5) 無効化（全cron削除）"
echo "6) キャンセル"
echo ""
read -p "選択 (1-6): " choice

case $choice in
    1)
        # 推奨設定
        NEWS_CRON="0 9 * * *"
        YOUTUBE_CRON="0 6 * * *"
        EVAL_CRON="0 22 * * *"
        PROFILE="recommended"
        DESCRIPTION="推奨設定"
        ;;
    2)
        # 高頻度設定
        NEWS_CRON="0 0,6,12,18 * * *"
        YOUTUBE_CRON="0 6,18 * * *"
        EVAL_CRON="0 2,10,18 * * *"
        PROFILE="high-frequency"
        DESCRIPTION="高頻度設定"
        ;;
    3)
        # 低頻度設定
        NEWS_CRON="0 9 * * 1"
        YOUTUBE_CRON="0 6 * * 1"
        EVAL_CRON="0 22 * * 1"
        PROFILE="low-frequency"
        DESCRIPTION="低頻度設定"
        ;;
    4)
        # カスタム設定
        echo ""
        echo -e "${YELLOW}カスタム設定 (cron形式で入力)${NC}"
        echo ""
        read -p "ニュース記事クローリング (例: 0 9 * * *): " NEWS_CRON
        read -p "YouTube動画同期 (例: 0 6 * * *): " YOUTUBE_CRON
        read -p "評価実行 (例: 0 22 * * *): " EVAL_CRON
        PROFILE="custom"
        DESCRIPTION="カスタム設定"
        ;;
    5)
        # 無効化
        echo ""
        echo -e "${YELLOW}⚠️  自動クローリングを無効化します...${NC}"
        crontab -l 2>/dev/null | grep -v "tech-discover" | grep -v "youtube-sync" | grep -v "evaluate_youtube" | crontab - || true
        echo -e "${GREEN}✅ 自動クローリング無効化完了${NC}"
        exit 0
        ;;
    6)
        echo -e "${YELLOW}⚠️  キャンセルしました${NC}"
        exit 0
        ;;
    *)
        echo -e "${RED}❌ 無効な選択です${NC}"
        exit 1
        ;;
esac

################################################################################
# 設定確認
################################################################################
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}設定内容確認${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "  プロファイル: ${GREEN}$DESCRIPTION${NC}"
echo ""
echo -e "  📰 ニュース記事クローリング:"
echo -e "     スケジュール: ${CYAN}$NEWS_CRON${NC}"
echo ""
echo -e "  📺 YouTube動画同期:"
echo -e "     スケジュール: ${CYAN}$YOUTUBE_CRON${NC}"
echo ""
echo -e "  ⚡ 評価実行:"
echo -e "     スケジュール: ${CYAN}$EVAL_CRON${NC}"
echo ""
echo -e "  📂 ログディレクトリ: ${CYAN}$PROJECT_ROOT/logs${NC}"
echo ""
read -p "この設定で実行しますか？ (y/n): " confirm

if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}⚠️  キャンセルしました${NC}"
    exit 0
fi

################################################################################
# 環境変数読み込み
################################################################################
echo ""
echo -e "${CYAN}🔑 環境変数確認...${NC}"

ENV_VARS=""
if [ -f "$PROJECT_ROOT/.env" ]; then
    # YOUTUBE_API_KEY
    if grep -q "YOUTUBE_API_KEY" "$PROJECT_ROOT/.env"; then
        YOUTUBE_KEY=$(grep "YOUTUBE_API_KEY" "$PROJECT_ROOT/.env" | cut -d'=' -f2- | tr -d '"' | tr -d "'")
        if [ -n "$YOUTUBE_KEY" ]; then
            ENV_VARS="YOUTUBE_API_KEY=$YOUTUBE_KEY "
            echo -e "  ✅ YOUTUBE_API_KEY"
        fi
    fi

    # GOOGLE_API_KEY
    if grep -q "GOOGLE_API_KEY" "$PROJECT_ROOT/.env"; then
        GOOGLE_KEY=$(grep "GOOGLE_API_KEY" "$PROJECT_ROOT/.env" | cut -d'=' -f2- | tr -d '"' | tr -d "'")
        if [ -n "$GOOGLE_KEY" ]; then
            ENV_VARS="${ENV_VARS}GOOGLE_API_KEY=$GOOGLE_KEY "
            echo -e "  ✅ GOOGLE_API_KEY"
        fi
    fi

    # ANTHROPIC_API_KEY
    if grep -q "ANTHROPIC_API_KEY" "$PROJECT_ROOT/.env"; then
        ANTHROPIC_KEY=$(grep "ANTHROPIC_API_KEY" "$PROJECT_ROOT/.env" | cut -d'=' -f2- | tr -d '"' | tr -d "'")
        if [ -n "$ANTHROPIC_KEY" ]; then
            ENV_VARS="${ENV_VARS}ANTHROPIC_API_KEY=$ANTHROPIC_KEY "
            echo -e "  ✅ ANTHROPIC_API_KEY"
        fi
    fi
else
    echo -e "  ${YELLOW}⚠️  .envファイルが見つかりません${NC}"
fi

################################################################################
# cron設定クリーンアップ
################################################################################
echo ""
echo -e "${CYAN}🧹 既存のcron設定をクリーンアップ...${NC}"
crontab -l 2>/dev/null | grep -v "tech-discover" | grep -v "youtube-sync" | grep -v "evaluate_youtube" | crontab - || true

################################################################################
# 新規cron追加
################################################################################
echo -e "${CYAN}➕ 新規cron設定を追加...${NC}"

# ニュース記事クローリング
NEWS_CMD="$NEWS_CRON cd $PROJECT_ROOT && ${ENV_VARS}python3 scripts/tech-discover.py discover --limit 50 >> $PROJECT_ROOT/logs/tech-discover-cron.log 2>&1"

# YouTube動画同期
YOUTUBE_CMD="$YOUTUBE_CRON cd $PROJECT_ROOT && ${ENV_VARS}$PROJECT_ROOT/scripts/youtube-sync.sh >> $PROJECT_ROOT/logs/youtube-sync-cron.log 2>&1"

# 評価実行
EVAL_CMD="$EVAL_CRON cd $PROJECT_ROOT && ${ENV_VARS}python3 scripts/evaluate_youtube_videos.py >> $PROJECT_ROOT/logs/youtube-eval-cron.log 2>&1"

# crontabに追加
(
    crontab -l 2>/dev/null || true
    echo "# Tech Auto-Adopter 自動クローリングシステム ($PROFILE)"
    echo "$NEWS_CMD"
    echo "$YOUTUBE_CMD"
    echo "$EVAL_CMD"
) | crontab -

################################################################################
# ログディレクトリ作成
################################################################################
echo -e "${CYAN}📁 ログディレクトリ作成...${NC}"
mkdir -p "$PROJECT_ROOT/logs"

################################################################################
# 設定ファイル保存
################################################################################
CONFIG_FILE="$PROJECT_ROOT/.auto-crawling-config.json"
cat > "$CONFIG_FILE" << EOF
{
  "profile": "$PROFILE",
  "description": "$DESCRIPTION",
  "schedules": {
    "news_crawling": "$NEWS_CRON",
    "youtube_sync": "$YOUTUBE_CRON",
    "evaluation": "$EVAL_CRON"
  },
  "enabled": true,
  "created_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "log_directory": "$PROJECT_ROOT/logs"
}
EOF

echo -e "  ✅ 設定ファイル保存: ${CYAN}$CONFIG_FILE${NC}"

################################################################################
# 完了
################################################################################
echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ 自動クローリングシステム セットアップ完了！${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${BLUE}設定されたcronジョブ:${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
crontab -l | grep -A 3 "Tech Auto-Adopter"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}📝 重要な情報:${NC}"
echo ""
echo -e "  ログファイル:"
echo -e "    • ニュース: ${CYAN}$PROJECT_ROOT/logs/tech-discover-cron.log${NC}"
echo -e "    • YouTube: ${CYAN}$PROJECT_ROOT/logs/youtube-sync-cron.log${NC}"
echo -e "    • 評価: ${CYAN}$PROJECT_ROOT/logs/youtube-eval-cron.log${NC}"
echo ""
echo -e "  手動実行:"
echo -e "    • ニュース: ${CYAN}python3 scripts/tech-discover.py discover --limit 50${NC}"
echo -e "    • YouTube: ${CYAN}bash scripts/youtube-sync.sh${NC}"
echo -e "    • 評価: ${CYAN}python3 scripts/evaluate_youtube_videos.py${NC}"
echo ""
echo -e "  管理コマンド:"
echo -e "    • cron確認: ${CYAN}crontab -l${NC}"
echo -e "    • 再設定: ${CYAN}$0${NC}"
echo -e "    • 無効化: ${CYAN}$0${NC} を実行して「5」を選択"
echo ""
echo -e "${GREEN}🎉 次回から自動的にデータが収集されます！${NC}"

#!/bin/bash
################################################################################
# YouTube Sync LaunchAgent Setup Script (macOS推奨)
# launchdを使用してYouTube同期を自動実行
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

PLIST_SOURCE="$PROJECT_ROOT/config/com.aiuelab.youtube-sync.plist"
PLIST_DEST="$HOME/Library/LaunchAgents/com.aiuelab.youtube-sync.plist"

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}YouTube Sync LaunchAgent Setup (macOS)${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

################################################################################
# アクション選択
################################################################################
echo -e "${YELLOW}実行するアクションを選択してください:${NC}"
echo "1) インストール（毎日朝6時に実行）"
echo "2) アンインストール（自動実行を停止）"
echo "3) ステータス確認"
echo "4) 今すぐ実行（テスト）"
echo ""
read -p "選択 (1-4): " choice

case $choice in
    1)
        ################################################################################
        # インストール
        ################################################################################
        echo ""
        echo -e "${BLUE}ℹ️  LaunchAgentをインストール中...${NC}"

        # LaunchAgentsディレクトリ作成
        mkdir -p "$HOME/Library/LaunchAgents"

        # 既存のエージェントをアンロード
        if [ -f "$PLIST_DEST" ]; then
            echo -e "${YELLOW}⚠️  既存のエージェントをアンロード中...${NC}"
            launchctl unload "$PLIST_DEST" 2>/dev/null || true
        fi

        # plistファイルをコピー
        cp "$PLIST_SOURCE" "$PLIST_DEST"
        echo -e "${GREEN}✅ plistファイルをコピー: $PLIST_DEST${NC}"

        # エージェントをロード
        launchctl load "$PLIST_DEST"
        echo -e "${GREEN}✅ LaunchAgentをロード完了${NC}"

        echo ""
        echo -e "${GREEN}✅ インストール完了！${NC}"
        echo ""
        echo -e "${YELLOW}📝 設定内容:${NC}"
        echo "  • スケジュール: 毎日朝6時"
        echo "  • ログファイル: $PROJECT_ROOT/logs/youtube-sync-launchd.log"
        echo "  • エラーログ: $PROJECT_ROOT/logs/youtube-sync-launchd.error.log"
        echo ""
        echo -e "${YELLOW}💡 ヒント:${NC}"
        echo "  • ステータス確認: $0 (オプション3を選択)"
        echo "  • テスト実行: $0 (オプション4を選択)"
        echo "  • アンインストール: $0 (オプション2を選択)"
        ;;

    2)
        ################################################################################
        # アンインストール
        ################################################################################
        echo ""
        echo -e "${YELLOW}⚠️  LaunchAgentをアンインストール中...${NC}"

        if [ -f "$PLIST_DEST" ]; then
            # エージェントをアンロード
            launchctl unload "$PLIST_DEST" 2>/dev/null || true
            
            # plistファイルを削除
            rm "$PLIST_DEST"
            echo -e "${GREEN}✅ アンインストール完了${NC}"
        else
            echo -e "${YELLOW}⚠️  インストールされていません${NC}"
        fi
        ;;

    3)
        ################################################################################
        # ステータス確認
        ################################################################################
        echo ""
        echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
        echo -e "${BLUE}ステータス${NC}"
        echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

        if [ -f "$PLIST_DEST" ]; then
            echo -e "${GREEN}✅ LaunchAgent: インストール済み${NC}"
            echo "   ファイル: $PLIST_DEST"
            echo ""
            
            # launchctlでステータス確認
            if launchctl list | grep -q "com.aiuelab.youtube-sync"; then
                echo -e "${GREEN}✅ ステータス: 実行中${NC}"
            else
                echo -e "${YELLOW}⚠️  ステータス: 停止中${NC}"
            fi

            echo ""
            echo -e "${BLUE}次回実行予定:${NC}"
            echo "   毎日朝6時"

            # ログファイル確認
            LOG_FILE="$PROJECT_ROOT/logs/youtube-sync-launchd.log"
            if [ -f "$LOG_FILE" ]; then
                echo ""
                echo -e "${BLUE}最新ログ (最新5行):${NC}"
                tail -5 "$LOG_FILE" | sed 's/^/   /'
            fi
        else
            echo -e "${YELLOW}⚠️  LaunchAgent: 未インストール${NC}"
            echo "   インストール: $0 (オプション1を選択)"
        fi

        echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
        ;;

    4)
        ################################################################################
        # 今すぐ実行（テスト）
        ################################################################################
        echo ""
        echo -e "${BLUE}ℹ️  YouTube同期を今すぐ実行します...${NC}"
        echo ""
        
        if [ -f "$PLIST_DEST" ]; then
            launchctl start com.aiuelab.youtube-sync
            echo -e "${GREEN}✅ 実行開始しました${NC}"
            echo ""
            echo -e "${YELLOW}📝 ログを確認してください:${NC}"
            echo "   tail -f $PROJECT_ROOT/logs/youtube-sync-launchd.log"
        else
            echo -e "${YELLOW}⚠️  LaunchAgentがインストールされていません${NC}"
            echo "   先にインストールしてください (オプション1)"
        fi
        ;;

    *)
        echo -e "${RED}❌ 無効な選択です${NC}"
        exit 1
        ;;
esac

#!/bin/bash

# Fastlane MCP統合スクリプト
# 使用方法: ./scripts/fastlane-mcp.sh [action] [platform]
# 例: ./scripts/fastlane-mcp.sh beta ios
#     ./scripts/fastlane-mcp.sh release ios

ACTION=${1:-beta}
PLATFORM=${2:-ios}

# カラー出力用の設定
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "🚀 Fastlane MCP: $PLATFORM $ACTION"
echo "================================"

# Fastlaneの確認
if ! command -v fastlane &> /dev/null; then
    echo -e "${RED}Fastlaneがインストールされていません${NC}"
    echo "インストール: brew install fastlane"
    exit 1
fi

# 環境変数の読み込み
if [ -f ".env.mcp" ]; then
    export $(cat .env.mcp | grep -v '^#' | xargs)
fi

# Fastfileの確認
if [ ! -f "fastlane/Fastfile" ]; then
    echo -e "${YELLOW}Fastfileが見つかりません。初期化しています...${NC}"
    fastlane init
fi

# アクションの実行
case "$ACTION" in
    beta)
        echo "📱 TestFlightにベータ版をデプロイ中..."
        fastlane $PLATFORM beta
        ;;
    release)
        echo "🎯 App Storeにリリース版をデプロイ中..."
        fastlane $PLATFORM release
        ;;
    test)
        echo "🧪 テストを実行中..."
        fastlane $PLATFORM test
        ;;
    build)
        echo "🔨 ビルド中..."
        fastlane $PLATFORM build
        ;;
    certificates)
        echo "🔐 証明書を同期中..."
        fastlane $PLATFORM certificates
        ;;
    screenshots)
        echo "📸 スクリーンショットを生成中..."
        fastlane $PLATFORM screenshots
        ;;
    *)
        echo -e "${RED}不明なアクション: $ACTION${NC}"
        echo "利用可能なアクション: beta, release, test, build, certificates, screenshots"
        exit 1
        ;;
esac

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ $ACTION が正常に完了しました${NC}"
else
    echo -e "${RED}❌ $ACTION が失敗しました${NC}"
    exit 1
fi
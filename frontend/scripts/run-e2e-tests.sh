#!/bin/bash

# Tech Auto-Adopter Dashboard - E2E Test Runner
# Phase 25: CI/CD統合

set -e

# カラー出力
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}  Tech Auto-Adopter Dashboard - E2E Test Runner${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# 引数のパース
MODE=${1:-"all"}  # all, chromium, firefox, headed
PARALLEL=${2:-"true"}

cd "$(dirname "$0")/.."

# Tech Dashboardバックエンドの確認
echo -e "${YELLOW}📡 Tech Dashboardバックエンドの確認...${NC}"
if lsof -i :8100 > /dev/null 2>&1; then
    echo -e "${GREEN}✅ バックエンドが起動中（ポート8100）${NC}"
else
    echo -e "${RED}❌ バックエンドが起動していません${NC}"
    echo -e "${YELLOW}以下のコマンドでバックエンドを起動してください:${NC}"
    echo -e "  python3 scripts/mcp-unified-manager.py start tech_dashboard"
    exit 1
fi

echo ""

# テスト実行
case $MODE in
  "chromium")
    echo -e "${BLUE}🚀 Chromiumのみでテスト実行${NC}"
    npx playwright test --project=chromium --reporter=html,list
    ;;

  "firefox")
    echo -e "${BLUE}🦊 Firefoxのみでテスト実行${NC}"
    npx playwright test --project=firefox --reporter=html,list
    ;;

  "headed")
    echo -e "${BLUE}🖥️  ヘッドモードでテスト実行${NC}"
    npx playwright test --headed --project=chromium --reporter=html,list
    ;;

  "all")
    if [ "$PARALLEL" = "true" ]; then
      echo -e "${BLUE}⚡ 全ブラウザで並列テスト実行${NC}"
      npx playwright test --reporter=html,list
    else
      echo -e "${BLUE}📋 全ブラウザで順次テスト実行${NC}"
      npx playwright test --workers=1 --reporter=html,list
    fi
    ;;

  *)
    echo -e "${RED}❌ 不明なモード: $MODE${NC}"
    echo -e "${YELLOW}使用方法:${NC}"
    echo -e "  ./scripts/run-e2e-tests.sh [mode] [parallel]"
    echo -e ""
    echo -e "${YELLOW}モード:${NC}"
    echo -e "  all       - 全ブラウザでテスト（デフォルト）"
    echo -e "  chromium  - Chromiumのみ"
    echo -e "  firefox   - Firefoxのみ"
    echo -e "  headed    - ヘッドモード（UI表示）"
    echo -e ""
    echo -e "${YELLOW}並列実行:${NC}"
    echo -e "  true      - 並列実行（デフォルト）"
    echo -e "  false     - 順次実行"
    exit 1
    ;;
esac

# 結果確認
if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}✅ テストが正常に完了しました！${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "${BLUE}📊 HTMLレポート: ${NC}playwright-report/index.html"
    echo -e "${BLUE}🔍 レポートを開く: ${NC}npx playwright show-report"
else
    echo ""
    echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${RED}❌ テストが失敗しました${NC}"
    echo -e "${RED}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "${YELLOW}📊 エラーログを確認してください${NC}"
    echo -e "${BLUE}🔍 レポートを開く: ${NC}npx playwright show-report"
    exit 1
fi

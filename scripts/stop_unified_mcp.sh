#!/bin/bash
#
# 統合MCP管理システム停止スクリプト
# Unified MCP Management System Stop Script
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}   統合MCP管理システム 停止${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# 仮想環境確認・有効化
if [ -d "venv" ]; then
    source venv/bin/activate
fi

echo -e "\n${YELLOW}▶ 全サービスを停止します${NC}"

# Pythonスクリプト経由でサービス停止
python3 ./scripts/mcp-unified-manager.py stop

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ 統合MCP管理システム停止完了${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

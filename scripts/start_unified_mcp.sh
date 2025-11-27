#!/bin/bash
#
# 統合MCP管理システム起動スクリプト
# Unified MCP Management System Startup Script
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}   統合MCP管理システム 起動${NC}"
echo -e "${BLUE}   Unified MCP Management System${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# ===========================================
# 環境確認
# ===========================================

echo -e "\n${YELLOW}▶ 環境確認${NC}"

# Python環境確認
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python3が見つかりません${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Python3: $(python3 --version)${NC}"

# 仮想環境確認・有効化
if [ -d "venv" ]; then
    source venv/bin/activate
    echo -e "${GREEN}✓ 仮想環境: 有効${NC}"
else
    echo -e "${YELLOW}⚠ 仮想環境が見つかりません${NC}"
    echo -e "  作成しますか？ (y/n)"
    read -r answer
    if [ "$answer" = "y" ]; then
        python3 -m venv venv
        source venv/bin/activate
        pip install -r requirements.txt
        echo -e "${GREEN}✓ 仮想環境を作成しました${NC}"
    else
        echo -e "${YELLOW}⚠ 仮想環境なしで続行します${NC}"
    fi
fi

# 必要なPythonパッケージ確認
echo -e "\n${YELLOW}▶ 依存関係確認${NC}"
if ! python3 -c "import psutil, yaml" 2>/dev/null; then
    echo -e "${YELLOW}⚠ 必要なパッケージが不足しています${NC}"
    echo "  インストール中..."
    pip install psutil pyyaml
fi
echo -e "${GREEN}✓ 依存関係: OK${NC}"

# ===========================================
# システムクリーンアップ（オプション）
# ===========================================

if [ "$1" = "--clean" ]; then
    echo -e "\n${YELLOW}▶ システムクリーンアップ実行${NC}"
    python3 ./scripts/mcp-unified-manager.py cleanup || true
fi

# ===========================================
# 統合MCPマネージャーで起動
# ===========================================

echo -e "\n${CYAN}▶ 統合MCPマネージャーを使用してサービスを起動${NC}"
echo ""

# Pythonスクリプト経由でサービス起動
python3 ./scripts/mcp-unified-manager.py start

# ===========================================
# 起動確認
# ===========================================

echo -e "\n${YELLOW}▶ システム状態確認${NC}"
sleep 2

# ヘルスチェック
python3 ./scripts/mcp-unified-manager.py health

# ===========================================
# 使用方法表示
# ===========================================

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ 統合MCP管理システム起動完了${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${YELLOW}📋 管理コマンド:${NC}"
echo "  • 状態確認:     ./scripts/mcp-unified-manager.py status"
echo "  • ヘルス:       ./scripts/mcp-unified-manager.py health"
echo "  • サービス一覧: ./scripts/mcp-unified-manager.py list"
echo "  • 停止:         ./scripts/mcp-unified-manager.py stop"
echo "  • 再起動:       ./scripts/mcp-unified-manager.py restart <service>"
echo "  • クリーンアップ: ./scripts/mcp-unified-manager.py cleanup"

echo -e "\n${YELLOW}📊 APIエンドポイント:${NC}"
if [ -f ".mcp_pids/consultation_api.json" ]; then
    API_PORT=$(python3 -c "import json; print(json.load(open('.mcp_pids/consultation_api.json'))['port'])" 2>/dev/null || echo "8001")
    echo "  • APIサーバー:     http://localhost:${API_PORT}"
    echo "  • ヘルスチェック:  http://localhost:${API_PORT}/health"
    echo "  • ドキュメント:    http://localhost:${API_PORT}/api/docs"
fi

echo -e "\n${YELLOW}📝 ログファイル:${NC}"
echo "  • ログディレクトリ: logs/"
echo "  • ログ確認: tail -f logs/*.log"

echo -e "\n${GREEN}システムは正常に稼働中です${NC}"

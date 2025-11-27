#!/bin/bash
#
# Claude Code + Codex MCP AI協調分析システム起動スクリプト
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
echo -e "${BLUE}   AI協調分析システム 起動${NC}"
echo -e "${BLUE}   Claude Code + Codex MCP 協議システム${NC}"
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

# 仮想環境確認
if [ -d "venv" ]; then
    source venv/bin/activate
    echo -e "${GREEN}✓ 仮想環境: 有効${NC}"
else
    echo -e "${YELLOW}⚠ 仮想環境が見つかりません。作成しますか？ (y/n)${NC}"
    read -r answer
    if [ "$answer" = "y" ]; then
        python3 -m venv venv
        source venv/bin/activate
        pip install -r requirements.txt
        echo -e "${GREEN}✓ 仮想環境を作成しました${NC}"
    fi
fi

# 必要なファイル確認
REQUIRED_FILES=(
    "src/consultation_api_server.py"
    "src/claude_codex_consultation.py"
    "src/claude_codex_live_integration.py"
    "src/claude_code_auto_consultation.py"
    "src/consultation_optimizer.py"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [ ! -f "$file" ]; then
        echo -e "${RED}❌ 必要なファイルが見つかりません: $file${NC}"
        exit 1
    fi
done
echo -e "${GREEN}✓ 必要なファイル: すべて存在${NC}"

# ===========================================
# サービス状態確認
# ===========================================

echo -e "\n${YELLOW}▶ サービス状態確認${NC}"

# Codex MCPサーバー確認
if ps aux | grep -q "[c]odex_mcp_server.py"; then
    echo -e "${GREEN}✓ Codex MCPサーバー: 起動中${NC}"
else
    echo -e "${YELLOW}⚠ Codex MCPサーバーが起動していません${NC}"
    echo "  起動中..."
    # Codex MCPサーバー起動（バックグラウンド）
    python3 src/codex_mcp_server.py > logs/codex_mcp.log 2>&1 &
    echo $! > .codex_mcp.pid
    sleep 2
    echo -e "${GREEN}✓ Codex MCPサーバーを起動しました (PID: $(cat .codex_mcp.pid))${NC}"
fi

# APIサーバー確認
if lsof -i :8000 &> /dev/null; then
    echo -e "${YELLOW}⚠ ポート8000が使用中です。APIサーバーが既に起動している可能性があります${NC}"
    echo "  既存のサーバーを停止しますか？ (y/n)"
    read -r answer
    if [ "$answer" = "y" ]; then
        if [ -f ".api_server.pid" ]; then
            kill $(cat .api_server.pid) 2>/dev/null || true
            rm .api_server.pid
        fi
        # ポートが開放されるまで待機
        sleep 2
    else
        echo -e "${YELLOW}⚠ 既存のサーバーを使用します${NC}"
        SKIP_API_START=true
    fi
fi

# ===========================================
# AI協調分析システム起動
# ===========================================

echo -e "\n${YELLOW}▶ AI協調分析システムを起動します${NC}"

# ログディレクトリ作成
mkdir -p logs

# 1. 協議APIサーバー起動
if [ -z "$SKIP_API_START" ]; then
    echo "  APIサーバー起動中..."
    python3 src/consultation_api_server.py > logs/api_server.log 2>&1 &
    API_PID=$!
    echo $API_PID > .api_server.pid

    # サーバー起動待機
    for i in {1..10}; do
        if curl -s http://localhost:8000/health > /dev/null 2>&1; then
            echo -e "${GREEN}✓ APIサーバー起動完了 (PID: $API_PID)${NC}"
            break
        fi
        sleep 1
    done
fi

# 2. リアルタイム監視システム起動
echo "  リアルタイム監視起動中..."
python3 src/consultation_monitor.py > logs/monitor.log 2>&1 &
MONITOR_PID=$!
echo $MONITOR_PID > .monitor.pid
echo -e "${GREEN}✓ リアルタイム監視起動完了 (PID: $MONITOR_PID)${NC}"

# 3. 自動協議システム起動（デーモンモード）
echo "  自動協議システム起動中..."
python3 src/claude_code_auto_consultation.py > logs/auto_consultation.log 2>&1 &
AUTO_PID=$!
echo $AUTO_PID > .auto_consultation.pid

# 起動確認（少し待ってからプロセスが存在するか確認）
sleep 2
if ps -p $AUTO_PID > /dev/null 2>&1; then
    echo -e "${GREEN}✓ 自動協議システム起動完了 (PID: $AUTO_PID)${NC}"
else
    echo -e "${RED}❌ 自動協議システムの起動に失敗しました${NC}"
    echo "  ログを確認してください: tail -30 logs/auto_consultation.log"
    # 失敗してもシステム全体は継続
fi

# ===========================================
# ステータス表示
# ===========================================

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ AI協調分析システム起動完了${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${YELLOW}📊 システムステータス:${NC}"
echo "  • APIサーバー: http://localhost:8000"
echo "  • APIドキュメント: http://localhost:8000/api/docs"
echo "  • ヘルスチェック: http://localhost:8000/health"

echo -e "\n${YELLOW}📝 実行中のサービス:${NC}"
[ -f .codex_mcp.pid ] && echo "  • Codex MCPサーバー (PID: $(cat .codex_mcp.pid))"
[ -f .api_server.pid ] && echo "  • 協議APIサーバー (PID: $(cat .api_server.pid))"
[ -f .monitor.pid ] && echo "  • リアルタイム監視 (PID: $(cat .monitor.pid))"
[ -f .auto_consultation.pid ] && echo "  • 自動協議システム (PID: $(cat .auto_consultation.pid))"

echo -e "\n${YELLOW}💡 使用方法:${NC}"
echo "  1. Claude Codeで通常通り作業を開始"
echo "  2. 複雑なタスクは自動的に協議システムへ"
echo "  3. Claude CodeとCodex MCPが協調して最適解を導出"

echo -e "\n${YELLOW}🔧 コマンド:${NC}"
echo "  • 状態確認: ./scripts/check_consultation_status.sh"
echo "  • 停止: ./scripts/stop_consultation_system.sh"
echo "  • ログ確認: tail -f logs/*.log"

echo -e "\n${GREEN}システムは正常に稼働中です${NC}"
echo "すべての入力が自動的にClaude CodeとCodex MCPで協議されます"
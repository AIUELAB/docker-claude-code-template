#!/bin/bash
#
# AI協調分析システム停止スクリプト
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
echo -e "${BLUE}   AI協調分析システム 停止${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# PIDファイルからプロセスを停止
stop_service() {
    local pid_file=$1
    local service_name=$2

    if [ -f "$pid_file" ]; then
        PID=$(cat "$pid_file")
        if ps -p $PID > /dev/null 2>&1; then
            echo -e "  ${service_name} (PID: $PID) を停止中..."
            kill $PID 2>/dev/null || true
            sleep 1

            # 強制終了が必要な場合
            if ps -p $PID > /dev/null 2>&1; then
                kill -9 $PID 2>/dev/null || true
            fi

            rm "$pid_file"
            echo -e "  ${GREEN}✓ ${service_name} 停止完了${NC}"
        else
            echo -e "  ${YELLOW}⚠ ${service_name} は既に停止しています${NC}"
            rm "$pid_file"
        fi
    else
        echo -e "  ${YELLOW}⚠ ${service_name} のPIDファイルが見つかりません${NC}"
    fi
}

echo -e "\n${YELLOW}▶ サービスを停止します${NC}"

# 各サービスを停止
stop_service ".auto_consultation.pid" "自動協議システム"
stop_service ".monitor.pid" "リアルタイム監視"
stop_service ".api_server.pid" "協議APIサーバー"
stop_service ".codex_mcp.pid" "Codex MCPサーバー"

# ポート確認
echo -e "\n${YELLOW}▶ ポート状態確認${NC}"
if ! lsof -i :8000 &> /dev/null; then
    echo -e "  ${GREEN}✓ ポート8000: 開放済み${NC}"
else
    echo -e "  ${YELLOW}⚠ ポート8000がまだ使用中です${NC}"
fi

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ AI協調分析システム停止完了${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
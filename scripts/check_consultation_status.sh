#!/bin/bash
#
# AI協調分析システム状態確認スクリプト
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
echo -e "${BLUE}   AI協調分析システム ステータス${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# ===========================================
# サービス状態確認
# ===========================================

echo -e "\n${CYAN}▶ サービス稼働状況${NC}"

check_service() {
    local pid_file=$1
    local service_name=$2
    local port=$3

    if [ -f "$pid_file" ]; then
        PID=$(cat "$pid_file")
        if ps -p $PID > /dev/null 2>&1; then
            echo -e "  ${GREEN}✅ ${service_name}${NC}"
            echo "     PID: $PID"

            # メモリ使用量
            if [ "$(uname)" = "Darwin" ]; then
                MEM=$(ps aux | grep -E "^[^ ]+[ ]+$PID" | awk '{print $4}')
                echo "     メモリ: ${MEM}%"
            fi

            # ポート確認
            if [ ! -z "$port" ]; then
                if lsof -i :$port -P | grep -q LISTEN; then
                    echo "     ポート: $port (LISTENING)"
                fi
            fi
        else
            echo -e "  ${RED}❌ ${service_name} (停止)${NC}"
            echo "     PIDファイルは存在しますが、プロセスが見つかりません"
        fi
    else
        echo -e "  ${YELLOW}⚠️  ${service_name} (未起動)${NC}"
    fi
}

check_service ".codex_mcp.pid" "Codex MCPサーバー" ""
check_service ".api_server.pid" "協議APIサーバー" "8000"
check_service ".monitor.pid" "リアルタイム監視" ""
check_service ".auto_consultation.pid" "自動協議システム" ""

# ===========================================
# API エンドポイント確認
# ===========================================

echo -e "\n${CYAN}▶ APIエンドポイント状態${NC}"

# ヘルスチェック
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    HEALTH=$(curl -s http://localhost:8000/health)
    echo -e "  ${GREEN}✅ ヘルスチェック: 正常${NC}"
    echo "     レスポンス: $HEALTH"
else
    echo -e "  ${RED}❌ ヘルスチェック: 応答なし${NC}"
fi

# ===========================================
# キャッシュ状態
# ===========================================

echo -e "\n${CYAN}▶ キャッシュ状態${NC}"

if [ -f "cache_stats.json" ]; then
    HITS=$(cat cache_stats.json | python3 -c "import json,sys; data=json.load(sys.stdin); print(data.get('hits', 0))" 2>/dev/null || echo "0")
    MISSES=$(cat cache_stats.json | python3 -c "import json,sys; data=json.load(sys.stdin); print(data.get('misses', 0))" 2>/dev/null || echo "0")

    if [ "$HITS" != "0" ] || [ "$MISSES" != "0" ]; then
        HIT_RATE=$(echo "scale=2; $HITS * 100 / ($HITS + $MISSES)" | bc 2>/dev/null || echo "0")
        echo "  ヒット数: $HITS"
        echo "  ミス数: $MISSES"
        echo "  ヒット率: ${HIT_RATE}%"
    else
        echo "  ${YELLOW}キャッシュデータなし${NC}"
    fi
else
    echo "  ${YELLOW}キャッシュ統計ファイルが見つかりません${NC}"
fi

# ===========================================
# ログファイル確認
# ===========================================

echo -e "\n${CYAN}▶ ログファイル状態${NC}"

if [ -d "logs" ]; then
    for log_file in logs/*.log; do
        if [ -f "$log_file" ]; then
            FILE_NAME=$(basename "$log_file")
            FILE_SIZE=$(du -h "$log_file" | cut -f1)
            LAST_MODIFIED=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$log_file" 2>/dev/null || stat -c "%y" "$log_file" 2>/dev/null | cut -d' ' -f1,2)
            echo "  • $FILE_NAME ($FILE_SIZE) - 最終更新: $LAST_MODIFIED"

            # 最新のエラーチェック
            ERROR_COUNT=$(grep -c "ERROR" "$log_file" 2>/dev/null || echo "0")
            if [ "$ERROR_COUNT" -gt 0 ]; then
                echo "    ${YELLOW}⚠ エラー: $ERROR_COUNT 件${NC}"
            fi
        fi
    done
else
    echo "  ${YELLOW}ログディレクトリが見つかりません${NC}"
fi

# ===========================================
# 協議統計
# ===========================================

echo -e "\n${CYAN}▶ 協議統計${NC}"

if [ -f "consultation_stats.json" ]; then
    TOTAL=$(cat consultation_stats.json | python3 -c "import json,sys; data=json.load(sys.stdin); print(data.get('total_consultations', 0))" 2>/dev/null || echo "0")
    AVG_TIME=$(cat consultation_stats.json | python3 -c "import json,sys; data=json.load(sys.stdin); print(data.get('avg_response_time', 0))" 2>/dev/null || echo "0")
    SUCCESS_RATE=$(cat consultation_stats.json | python3 -c "import json,sys; data=json.load(sys.stdin); print(data.get('success_rate', 0))" 2>/dev/null || echo "0")

    echo "  総協議数: $TOTAL"
    echo "  平均応答時間: ${AVG_TIME}秒"
    echo "  成功率: ${SUCCESS_RATE}%"
else
    echo "  ${YELLOW}協議統計データがまだありません${NC}"
fi

# ===========================================
# システム推奨事項
# ===========================================

echo -e "\n${CYAN}▶ システム推奨事項${NC}"

ISSUES=0

# サービス起動確認
if [ ! -f ".api_server.pid" ]; then
    echo -e "  ${YELLOW}💡 APIサーバーが起動していません${NC}"
    echo "     実行: ./scripts/start_consultation_system.sh"
    ISSUES=$((ISSUES + 1))
fi

# エラーログ確認
if [ -d "logs" ]; then
    for log_file in logs/*.log; do
        if [ -f "$log_file" ]; then
            ERROR_COUNT=$(grep -c "ERROR" "$log_file" 2>/dev/null || echo "0")
            if [ "$ERROR_COUNT" -gt 10 ]; then
                echo -e "  ${YELLOW}⚠ $(basename $log_file) に多数のエラーがあります ($ERROR_COUNT 件)${NC}"
                ISSUES=$((ISSUES + 1))
            fi
        fi
    done
fi

if [ "$ISSUES" -eq 0 ]; then
    echo -e "  ${GREEN}✅ システムは正常に稼働しています${NC}"
fi

# ===========================================
# サマリー
# ===========================================

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# 全体ステータス判定
RUNNING_SERVICES=0
[ -f ".codex_mcp.pid" ] && [ -n "$(ps -p $(cat .codex_mcp.pid) 2>/dev/null)" ] && RUNNING_SERVICES=$((RUNNING_SERVICES + 1))
[ -f ".api_server.pid" ] && [ -n "$(ps -p $(cat .api_server.pid) 2>/dev/null)" ] && RUNNING_SERVICES=$((RUNNING_SERVICES + 1))
[ -f ".monitor.pid" ] && [ -n "$(ps -p $(cat .monitor.pid) 2>/dev/null)" ] && RUNNING_SERVICES=$((RUNNING_SERVICES + 1))
[ -f ".auto_consultation.pid" ] && [ -n "$(ps -p $(cat .auto_consultation.pid) 2>/dev/null)" ] && RUNNING_SERVICES=$((RUNNING_SERVICES + 1))

if [ "$RUNNING_SERVICES" -eq 4 ]; then
    echo -e "${GREEN}✅ AI協調分析システム: 完全稼働中${NC}"
    echo "   すべてのサービスが正常に動作しています"
elif [ "$RUNNING_SERVICES" -gt 0 ]; then
    echo -e "${YELLOW}⚠️  AI協調分析システム: 部分稼働中${NC}"
    echo "   $RUNNING_SERVICES/4 サービスが動作中"
else
    echo -e "${RED}❌ AI協調分析システム: 停止中${NC}"
    echo "   ./scripts/start_consultation_system.sh で起動してください"
fi

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
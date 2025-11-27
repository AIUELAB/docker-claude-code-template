#!/bin/bash
# 統合MCP管理システム - ヘルスチェック自動化スクリプト

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# カラー定義
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# ヘルスチェック実行
perform_health_check() {
    echo -e "${BLUE}🏥 統合MCP管理システム - ヘルスチェック${NC}\n"

    # システムステータス確認
    echo -e "${BLUE}📊 システムステータス:${NC}"
    python3 scripts/mcp-unified-manager.py status
    echo ""

    # ヘルスチェック実行
    echo -e "${BLUE}🔍 ヘルスチェック実行:${NC}"
    python3 scripts/mcp-unified-manager.py health
    echo ""

    # ポート使用状況確認
    echo -e "${BLUE}🔌 ポート使用状況:${NC}"
    local ports=(8000 8001 8002 8003 8004 8005 8765 24282)
    for port in "${ports[@]}"; do
        if lsof -i ":$port" > /dev/null 2>&1; then
            echo -e "  ${GREEN}✓${NC} ポート $port: 使用中"
        else
            echo -e "  ${YELLOW}○${NC} ポート $port: 空き"
        fi
    done
    echo ""

    # ログファイル確認
    echo -e "${BLUE}📝 最近のログ:${NC}"
    if [ -d "logs" ]; then
        find logs -type f -name "*.log" -mtime -1 -exec echo "  - {}" \; | head -5
    else
        echo "  ログディレクトリが見つかりません"
    fi
    echo ""

    # プロセス確認
    echo -e "${BLUE}⚙️  実行中のプロセス:${NC}"
    ps aux | grep -E "(serena|codex|pdca|consultation)" | grep -v grep | \
        awk '{printf "  PID: %-6s CPU: %-5s MEM: %-5s CMD: %s\n", $2, $3"%", $4"%", substr($0, index($0,$11))}'
}

# 異常検出
detect_issues() {
    local issues=0

    echo -e "${BLUE}🔍 異常検出:${NC}"

    # 必須サーバーの稼働確認
    local required_servers=("serena" "codex" "pdca_guardian")
    for server in "${required_servers[@]}"; do
        if python3 scripts/mcp-unified-manager.py status 2>&1 | grep -q "$server.*running"; then
            echo -e "  ${GREEN}✓${NC} $server: 稼働中"
        else
            echo -e "  ${RED}✗${NC} $server: 停止中"
            ((issues++))
        fi
    done

    # ポート競合確認
    local conflict_count=0
    for port in 8000 8001 8765; do
        local count=$(lsof -i ":$port" 2>/dev/null | grep -c LISTEN || echo "0")
        if [ "$count" -gt 1 ]; then
            echo -e "  ${RED}✗${NC} ポート$port: 競合検出 ($count プロセス)"
            ((issues++))
            ((conflict_count++))
        fi
    done

    if [ $conflict_count -eq 0 ]; then
        echo -e "  ${GREEN}✓${NC} ポート競合: なし"
    fi

    # ディスク容量確認
    local disk_usage=$(df -h . | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$disk_usage" -gt 90 ]; then
        echo -e "  ${RED}✗${NC} ディスク使用率: ${disk_usage}% (警告)"
        ((issues++))
    else
        echo -e "  ${GREEN}✓${NC} ディスク使用率: ${disk_usage}%"
    fi

    echo ""

    if [ $issues -eq 0 ]; then
        echo -e "${GREEN}✅ すべてのチェックが正常です${NC}"
        return 0
    else
        echo -e "${RED}⚠️  $issues 件の問題が検出されました${NC}"
        return 1
    fi
}

# 自動修復
auto_repair() {
    echo -e "${YELLOW}🔧 自動修復を試行中...${NC}\n"

    # 停止しているサーバーを再起動
    local stopped_servers=$(python3 scripts/mcp-unified-manager.py status 2>&1 | \
        grep "stopped" | awk '{print $2}' | sed 's/://')

    if [ -n "$stopped_servers" ]; then
        echo "以下のサーバーを再起動します:"
        echo "$stopped_servers" | sed 's/^/  - /'
        echo ""

        for server in $stopped_servers; do
            echo -e "${BLUE}▶ $server を再起動中...${NC}"
            python3 scripts/mcp-unified-manager.py start "$server" 2>&1 | grep -v "INFO" || true
        done
    else
        echo "再起動が必要なサーバーはありません"
    fi
}

# メインメニュー
show_menu() {
    cat << EOF
🏥 統合MCP管理システム - ヘルスチェックツール

使用方法:
  $0 [command]

コマンド:
  check       ヘルスチェック実行（デフォルト）
  detect      異常検出のみ実行
  repair      自動修復を実行
  watch       継続監視モード（10秒ごと）
  full        フルチェック（check + detect + repair）

例:
  $0              # 基本ヘルスチェック
  $0 detect       # 異常検出
  $0 repair       # 自動修復
  $0 watch        # 継続監視

EOF
}

# 継続監視モード
watch_mode() {
    echo -e "${BLUE}👁️  継続監視モード開始（Ctrl+Cで終了）${NC}\n"

    while true; do
        clear
        echo "=== $(date '+%Y-%m-%d %H:%M:%S') ==="
        perform_health_check
        detect_issues || true
        echo ""
        echo -e "${YELLOW}次回更新まで 10秒...${NC}"
        sleep 10
    done
}

# メイン処理
main() {
    case "${1:-check}" in
        check)
            perform_health_check
            ;;
        detect)
            detect_issues
            ;;
        repair)
            auto_repair
            echo ""
            perform_health_check
            ;;
        watch)
            watch_mode
            ;;
        full)
            perform_health_check
            echo ""
            if ! detect_issues; then
                echo ""
                auto_repair
                echo ""
                perform_health_check
                detect_issues
            fi
            ;;
        help|-h|--help)
            show_menu
            ;;
        *)
            echo -e "${RED}不明なコマンド: $1${NC}"
            echo ""
            show_menu
            exit 1
            ;;
    esac
}

main "$@"

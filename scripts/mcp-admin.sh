#!/bin/bash
# 統合MCP管理システム - 簡単管理スクリプト

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

MANAGER="python3 scripts/mcp-unified-manager.py"

# カラー定義
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# ヘルプメッセージ
show_help() {
    cat << EOF
🎯 統合MCP管理システム - 簡単管理ツール

使用方法:
  ./scripts/mcp-admin.sh <command> [options]

📋 基本コマンド:
  status              全サービスの稼働状態を表示
  start [name]        サービスを起動（名前省略で全起動）
  stop [name]         サービスを停止（名前省略で全停止）
  restart [name]      サービスを再起動
  logs <name>         サービスのログを表示

📊 管理コマンド:
  list                全MCPサーバー一覧を表示
  validate            設定の検証
  health              ヘルスチェック実行

🔧 メンテナンスコマンド:
  migrate             Claude Desktop設定を統合
  discover            プロジェクトから自動検出
  registry            サーバーレジストリを表示

📦 サーバー管理:
  add <name>          新しいサーバーを追加（対話型）
  enable <name>       サーバーを有効化
  disable <name>      サーバーを無効化

💡 例:
  ./scripts/mcp-admin.sh status
  ./scripts/mcp-admin.sh start serena
  ./scripts/mcp-admin.sh logs codex
  ./scripts/mcp-admin.sh add my_server

EOF
}

# ステータス表示
cmd_status() {
    echo -e "${BLUE}📊 統合MCP管理システム - ステータス${NC}\n"
    $MANAGER status
}

# サービス起動
cmd_start() {
    if [ -z "$1" ]; then
        echo -e "${GREEN}🚀 全サービスを起動中...${NC}"
        $MANAGER start
    else
        echo -e "${GREEN}🚀 $1 を起動中...${NC}"
        $MANAGER start "$1"
    fi
}

# サービス停止
cmd_stop() {
    if [ -z "$1" ]; then
        echo -e "${YELLOW}⏹️  全サービスを停止中...${NC}"
        $MANAGER stop
    else
        echo -e "${YELLOW}⏹️  $1 を停止中...${NC}"
        $MANAGER stop "$1"
    fi
}

# サービス再起動
cmd_restart() {
    if [ -z "$1" ]; then
        echo -e "${BLUE}🔄 全サービスを再起動中...${NC}"
        cmd_stop
        sleep 2
        cmd_start
    else
        echo -e "${BLUE}🔄 $1 を再起動中...${NC}"
        $MANAGER restart "$1"
    fi
}

# ログ表示
cmd_logs() {
    if [ -z "$1" ]; then
        echo -e "${RED}❌ エラー: サーバー名を指定してください${NC}"
        echo "使用方法: $0 logs <server_name>"
        exit 1
    fi

    LOG_FILE="logs/${1}.log"
    if [ ! -f "$LOG_FILE" ]; then
        echo -e "${RED}❌ ログファイルが見つかりません: $LOG_FILE${NC}"
        exit 1
    fi

    echo -e "${BLUE}📋 $1 のログを表示中...${NC}\n"
    tail -f "$LOG_FILE"
}

# サーバー一覧
cmd_list() {
    echo -e "${BLUE}📦 全MCPサーバー一覧${NC}\n"
    $MANAGER list
}

# 設定検証
cmd_validate() {
    echo -e "${BLUE}🔍 設定を検証中...${NC}\n"
    $MANAGER validate
}

# ヘルスチェック
cmd_health() {
    echo -e "${BLUE}🏥 ヘルスチェック実行中...${NC}\n"
    $MANAGER health
}

# 移行
cmd_migrate() {
    echo -e "${BLUE}🔄 Claude Desktop設定を移行中...${NC}\n"
    python3 scripts/migrate_claude_desktop_to_unified.py
}

# 自動検出
cmd_discover() {
    echo -e "${BLUE}🔍 プロジェクトからMCPサーバーを検出中...${NC}\n"
    $MANAGER discover
}

# レジストリ表示
cmd_registry() {
    echo -e "${BLUE}📚 サーバーレジストリ${NC}\n"
    $MANAGER registry
}

# サーバー追加
cmd_add() {
    if [ -z "$1" ]; then
        echo -e "${BLUE}🆕 新しいMCPサーバーを追加${NC}\n"
        # 対話型ウィザード起動
        bash scripts/setup-new-mcp-server.sh
    else
        echo -e "${BLUE}🆕 $1 を追加中...${NC}\n"
        $MANAGER add "$1"
    fi
}

# サーバー有効化
cmd_enable() {
    if [ -z "$1" ]; then
        echo -e "${RED}❌ エラー: サーバー名を指定してください${NC}"
        exit 1
    fi
    echo -e "${GREEN}✅ $1 を有効化中...${NC}\n"
    $MANAGER enable "$1"
}

# サーバー無効化
cmd_disable() {
    if [ -z "$1" ]; then
        echo -e "${RED}❌ エラー: サーバー名を指定してください${NC}"
        exit 1
    fi
    echo -e "${YELLOW}⏸️  $1 を無効化中...${NC}\n"
    $MANAGER disable "$1"
}

# メイン処理
main() {
    if [ $# -eq 0 ]; then
        show_help
        exit 0
    fi

    COMMAND="$1"
    shift

    case "$COMMAND" in
        status)     cmd_status "$@" ;;
        start)      cmd_start "$@" ;;
        stop)       cmd_stop "$@" ;;
        restart)    cmd_restart "$@" ;;
        logs)       cmd_logs "$@" ;;
        list)       cmd_list "$@" ;;
        validate)   cmd_validate "$@" ;;
        health)     cmd_health "$@" ;;
        migrate)    cmd_migrate "$@" ;;
        discover)   cmd_discover "$@" ;;
        registry)   cmd_registry "$@" ;;
        add)        cmd_add "$@" ;;
        enable)     cmd_enable "$@" ;;
        disable)    cmd_disable "$@" ;;
        help|-h|--help)  show_help ;;
        *)
            echo -e "${RED}❌ 不明なコマンド: $COMMAND${NC}"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

main "$@"

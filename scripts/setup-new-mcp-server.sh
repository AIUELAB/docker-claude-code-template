#!/bin/bash

# Interactive wizard to create a new MCP server
# Guides users through server creation process

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Server type definitions (matching ServerRegistry)
declare -A SERVER_TYPES=(
    ["1"]="api_server|8000-8099|REST APIサーバー"
    ["2"]="dashboard|8100-8199|Webダッシュボード"
    ["3"]="consultation|8200-8299|協議システム"
    ["4"]="custom|9000-9999|カスタムサーバー"
)

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}                    新規MCPサーバー作成ウィザード                                ${NC}"
echo -e "${BLUE}                  Interactive MCP Server Setup Wizard                         ${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# Step 1: Server name
echo -e "\n${CYAN}${BOLD}Step 1/5: サーバー名${NC}"
echo -e "${YELLOW}サーバー名を入力してください（例: my_api_server, custom_dashboard）${NC}"
read -p "Server name: " SERVER_NAME

if [ -z "$SERVER_NAME" ]; then
    echo -e "${RED}✗ サーバー名は必須です${NC}"
    exit 1
fi

# Check if server already exists
if [ -d "$PROJECT_ROOT/plugins/$SERVER_NAME" ]; then
    echo -e "${RED}✗ サーバー '$SERVER_NAME' は既に存在します${NC}"
    exit 1
fi

echo -e "${GREEN}✓ サーバー名: $SERVER_NAME${NC}"

# Step 2: Server type
echo -e "\n${CYAN}${BOLD}Step 2/5: サーバータイプ${NC}"
echo -e "${YELLOW}サーバータイプを選択してください:${NC}"
for key in $(echo "${!SERVER_TYPES[@]}" | tr ' ' '\n' | sort -n); do
    IFS='|' read -r type port_range desc <<< "${SERVER_TYPES[$key]}"
    echo "  $key) $desc ($type) - ポート範囲: $port_range"
done

read -p "選択 (1-4): " TYPE_CHOICE

if [ -z "${SERVER_TYPES[$TYPE_CHOICE]}" ]; then
    echo -e "${RED}✗ 無効な選択です${NC}"
    exit 1
fi

IFS='|' read -r SERVER_TYPE PORT_RANGE TYPE_DESC <<< "${SERVER_TYPES[$TYPE_CHOICE]}"
echo -e "${GREEN}✓ サーバータイプ: $TYPE_DESC ($SERVER_TYPE)${NC}"

# Step 3: Port number
echo -e "\n${CYAN}${BOLD}Step 3/5: ポート番号${NC}"
echo -e "${YELLOW}推奨ポート範囲: $PORT_RANGE${NC}"

IFS='-' read -r PORT_MIN PORT_MAX <<< "$PORT_RANGE"
SUGGESTED_PORT=$PORT_MIN

read -p "ポート番号 (Enterで推奨ポート $SUGGESTED_PORT を使用): " PORT_INPUT

if [ -z "$PORT_INPUT" ]; then
    SERVER_PORT=$SUGGESTED_PORT
else
    SERVER_PORT=$PORT_INPUT

    # Validate port number
    if ! [[ "$SERVER_PORT" =~ ^[0-9]+$ ]] || [ "$SERVER_PORT" -lt 1024 ] || [ "$SERVER_PORT" -gt 65535 ]; then
        echo -e "${RED}✗ 無効なポート番号です (1024-65535)${NC}"
        exit 1
    fi

    # Warn if outside recommended range
    if [ "$SERVER_PORT" -lt "$PORT_MIN" ] || [ "$SERVER_PORT" -gt "$PORT_MAX" ]; then
        echo -e "${YELLOW}⚠️  ポート $SERVER_PORT は推奨範囲外です ($PORT_RANGE)${NC}"
        read -p "続行しますか？ (y/n): " CONFIRM
        if [ "$CONFIRM" != "y" ]; then
            exit 1
        fi
    fi
fi

echo -e "${GREEN}✓ ポート番号: $SERVER_PORT${NC}"

# Step 4: Description
echo -e "\n${CYAN}${BOLD}Step 4/5: 説明${NC}"
echo -e "${YELLOW}サーバーの説明を入力してください${NC}"
read -p "Description: " SERVER_DESC

if [ -z "$SERVER_DESC" ]; then
    SERVER_DESC="Custom MCP server: $SERVER_NAME"
fi

echo -e "${GREEN}✓ 説明: $SERVER_DESC${NC}"

# Step 5: Environment variables
echo -e "\n${CYAN}${BOLD}Step 5/5: 環境変数（オプション）${NC}"
echo -e "${YELLOW}必要な環境変数がありますか？ (y/n)${NC}"
read -p "環境変数を設定: " NEED_ENV

ENV_VARS=""
if [ "$NEED_ENV" = "y" ]; then
    echo -e "${YELLOW}環境変数を入力してください（カンマ区切り、例: API_KEY,DATABASE_URL）${NC}"
    read -p "環境変数: " ENV_INPUT
    if [ -n "$ENV_INPUT" ]; then
        ENV_VARS="$ENV_INPUT"
        echo -e "${GREEN}✓ 環境変数: $ENV_VARS${NC}"
    fi
fi

# Summary
echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}${BOLD}設定サマリー${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "サーバー名:     ${BOLD}$SERVER_NAME${NC}"
echo -e "タイプ:         ${BOLD}$SERVER_TYPE${NC} ($TYPE_DESC)"
echo -e "ポート:         ${BOLD}$SERVER_PORT${NC}"
echo -e "説明:           ${BOLD}$SERVER_DESC${NC}"
if [ -n "$ENV_VARS" ]; then
    echo -e "環境変数:       ${BOLD}$ENV_VARS${NC}"
fi
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

read -p "この設定で作成しますか？ (y/n): " CONFIRM_CREATE

if [ "$CONFIRM_CREATE" != "y" ]; then
    echo -e "${YELLOW}キャンセルしました${NC}"
    exit 0
fi

# Create server using CLI tool
echo -e "\n${CYAN}🚀 サーバーを作成中...${NC}"

cd "$PROJECT_ROOT"

# Build add command
ADD_CMD="python3 scripts/mcp-unified-manager.py add $SERVER_NAME --type $SERVER_TYPE --port $SERVER_PORT"

echo -e "${YELLOW}実行: $ADD_CMD${NC}"
$ADD_CMD

if [ $? -ne 0 ]; then
    echo -e "${RED}✗ サーバー作成に失敗しました${NC}"
    exit 1
fi

echo -e "${GREEN}✓ サーバー作成完了${NC}"

# Update config if needed
CONFIG_FILE="$PROJECT_ROOT/mcp_unified_config.yaml"

if [ -f "$CONFIG_FILE" ]; then
    echo -e "\n${CYAN}📝 設定ファイルを更新中...${NC}"

    # Check if server already in config
    if grep -q "^  $SERVER_NAME:" "$CONFIG_FILE"; then
        echo -e "${YELLOW}⚠️  '$SERVER_NAME' は既に設定ファイルに存在します${NC}"
    else
        echo -e "${YELLOW}設定ファイルに追加しますか？ (y/n)${NC}"
        read -p "追加: " ADD_TO_CONFIG

        if [ "$ADD_TO_CONFIG" = "y" ]; then
            # Add server config
            cat >> "$CONFIG_FILE" << EOF
  $SERVER_NAME:
    name: $SERVER_NAME
    type: $SERVER_TYPE
    enabled: false
    port: $SERVER_PORT
    command:
      - python3
      - plugins/$SERVER_NAME/$SERVER_NAME.py
    env: null
    auto_start: false
    depends_on: null
EOF
            echo -e "${GREEN}✓ 設定ファイルに追加しました${NC}"
        fi
    fi
fi

# Validate configuration
echo -e "\n${CYAN}🔍 設定を検証中...${NC}"
python3 scripts/mcp-unified-manager.py validate

# Show next steps
echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}${BOLD}✅ サーバー作成完了！${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${CYAN}${BOLD}次のステップ:${NC}"
echo -e "  ${YELLOW}1.${NC} サーバー実装を編集:"
echo -e "     ${BOLD}vi plugins/$SERVER_NAME/$SERVER_NAME.py${NC}"

if [ -n "$ENV_VARS" ]; then
    echo -e "\n  ${YELLOW}2.${NC} 環境変数を設定:"
    IFS=',' read -ra ENV_ARRAY <<< "$ENV_VARS"
    for env in "${ENV_ARRAY[@]}"; do
        echo -e "     export $env=your_value"
    done
    echo -e "     ${BOLD}または .env.mcp に追加${NC}"
fi

echo -e "\n  ${YELLOW}3.${NC} サーバーを起動:"
echo -e "     ${BOLD}python3 scripts/mcp-unified-manager.py start $SERVER_NAME${NC}"

echo -e "\n  ${YELLOW}4.${NC} 状態確認:"
echo -e "     ${BOLD}python3 scripts/mcp-unified-manager.py status${NC}"

echo -e "\n  ${YELLOW}5.${NC} ログ確認:"
echo -e "     ${BOLD}tail -f .mcp_pids/$SERVER_NAME.log${NC}"

echo -e "\n${GREEN}作成されたファイル:${NC}"
echo -e "  📁 ${BOLD}plugins/$SERVER_NAME/${NC}"
echo -e "     ├── $SERVER_NAME.py      (サーバー本体)"
echo -e "     ├── README.md            (ドキュメント)"
echo -e "     └── manifest.json        (プラグイン設定)"

echo -e "\n${CYAN}${BOLD}ドキュメント:${NC}"
echo -e "  📚 ${BOLD}docs/PLUGIN_DEVELOPMENT_GUIDE.md${NC}  - プラグイン開発ガイド"
echo -e "  📚 ${BOLD}docs/UNIFIED_MCP_GUIDE.md${NC}         - 統合MCP管理ガイド"

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

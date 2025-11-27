#!/bin/bash
#
# 協議システム用MCPサーバーセットアップ
# Claude CodeとCodex MCPサーバーを設定します
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# プロジェクトルート
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MCP_CONFIG_DIR="$PROJECT_ROOT/mcp-config"

# ログ関数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# ===========================================
# Codex MCPサーバーインストール
# ===========================================

install_codex_mcp() {
    log_info "Codex MCPサーバーをインストール中..."

    # Codexバイナリ確認
    if command -v codex &> /dev/null; then
        log_success "Codex MCPサーバーは既にインストール済み"
        return 0
    fi

    # インストール方法選択
    echo ""
    echo "Codex MCPサーバーのインストール方法:"
    echo "  1. cargo install (Rust必要)"
    echo "  2. バイナリダウンロード"
    echo "  3. スキップ（後で手動インストール）"
    echo ""
    read -p "選択 (1-3): " choice

    case $choice in
        1)
            # Cargo経由でインストール
            if command -v cargo &> /dev/null; then
                log_info "Cargoでインストール中..."
                cargo install codex-mcp --locked
                log_success "Codex MCPインストール完了"
            else
                log_error "Rustがインストールされていません"
                log_info "https://rustup.rs/ からRustをインストールしてください"
                return 1
            fi
            ;;

        2)
            # バイナリダウンロード
            log_info "バイナリをダウンロード中..."

            # OSとアーキテクチャ検出
            OS=$(uname -s | tr '[:upper:]' '[:lower:]')
            ARCH=$(uname -m)

            if [ "$ARCH" = "x86_64" ]; then
                ARCH="amd64"
            elif [ "$ARCH" = "aarch64" ] || [ "$ARCH" = "arm64" ]; then
                ARCH="arm64"
            fi

            BINARY_URL="https://github.com/ryankennedy/codex/releases/latest/download/codex-${OS}-${ARCH}"

            # ダウンロード
            curl -L -o /tmp/codex "$BINARY_URL"
            chmod +x /tmp/codex
            sudo mv /tmp/codex /usr/local/bin/

            if command -v codex &> /dev/null; then
                log_success "Codex MCPバイナリインストール完了"
            else
                log_error "バイナリインストール失敗"
                return 1
            fi
            ;;

        3)
            log_warning "Codex MCPインストールをスキップしました"
            log_info "後で手動でインストールしてください"
            ;;

        *)
            log_error "無効な選択"
            return 1
            ;;
    esac
}

# ===========================================
# その他のMCPサーバー
# ===========================================

install_filesystem_mcp() {
    log_info "Filesystem MCPサーバー確認中..."

    if npm list -g @modelcontextprotocol/server-filesystem &>/dev/null; then
        log_success "Filesystem MCPサーバーインストール済み"
    else
        log_info "Filesystem MCPサーバーをインストール中..."
        npm install -g @modelcontextprotocol/server-filesystem
        log_success "Filesystem MCPサーバーインストール完了"
    fi
}

install_github_mcp() {
    log_info "GitHub MCPサーバー確認中..."

    if npm list -g @modelcontextprotocol/server-github &>/dev/null; then
        log_success "GitHub MCPサーバーインストール済み"
    else
        log_info "GitHub MCPサーバーをインストール中..."
        npm install -g @modelcontextprotocol/server-github
        log_success "GitHub MCPサーバーインストール完了"
    fi
}

# ===========================================
# MCP設定ファイル生成
# ===========================================

generate_mcp_config() {
    log_info "MCP設定ファイルを生成中..."

    mkdir -p "$MCP_CONFIG_DIR"

    # 基本設定ファイル
    cat > "$MCP_CONFIG_DIR/claude_consultation_config.json" << 'EOF'
{
  "mcpServers": {
    "codex": {
      "command": "codex",
      "args": ["--mode", "server"],
      "env": {
        "CODEX_MODEL": "gpt-4o",
        "CODEX_SAFE_MODE": "false",
        "CODEX_MAX_TOKENS": "2000"
      }
    },
    "filesystem": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem",
        "."
      ]
    },
    "github": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-github"
      ],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  },
  "consultation": {
    "enabled": true,
    "parallel_processing": true,
    "consensus_required": true,
    "cache_enabled": true,
    "timeout_seconds": 30
  }
}
EOF

    log_success "MCP設定ファイル生成完了: $MCP_CONFIG_DIR/claude_consultation_config.json"
}

# ===========================================
# 環境変数設定
# ===========================================

setup_env_variables() {
    log_info "環境変数設定中..."

    ENV_FILE="$PROJECT_ROOT/.env.consultation"

    if [ -f "$ENV_FILE" ]; then
        log_warning ".env.consultationは既に存在します"
        read -p "上書きしますか？ (y/n): " overwrite
        if [ "$overwrite" != "y" ]; then
            return 0
        fi
    fi

    cat > "$ENV_FILE" << 'EOF'
# 協議システム環境変数

# API Keys
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
GITHUB_TOKEN=your_github_token_here

# Codex MCP Settings
CODEX_MODEL=gpt-4o
CODEX_TEMPERATURE=0.7
CODEX_MAX_TOKENS=2000

# Claude Settings
CLAUDE_MODEL=claude-3-opus-20240229
CLAUDE_MAX_TOKENS=2000

# System Settings
CONSULTATION_CACHE_TTL=3600
CONSULTATION_TIMEOUT=30
CONSULTATION_MAX_RETRIES=3

# Redis (Optional)
REDIS_URL=redis://localhost:6379/0

# Monitoring
METRICS_ENABLED=true
METRICS_PORT=9090
EOF

    log_success "環境変数ファイル生成: $ENV_FILE"
    log_warning "APIキーを設定してください: $ENV_FILE"
}

# ===========================================
# 動作確認
# ===========================================

verify_installation() {
    log_info "インストール確認中..."

    echo ""
    echo "インストール状態:"

    # Codex
    if command -v codex &> /dev/null; then
        echo -e "  Codex MCP:       ${GREEN}✓${NC} $(codex --version 2>/dev/null || echo 'installed')"
    else
        echo -e "  Codex MCP:       ${RED}✗${NC} 未インストール"
    fi

    # Filesystem
    if npm list -g @modelcontextprotocol/server-filesystem &>/dev/null; then
        echo -e "  Filesystem MCP:  ${GREEN}✓${NC} インストール済み"
    else
        echo -e "  Filesystem MCP:  ${RED}✗${NC} 未インストール"
    fi

    # GitHub
    if npm list -g @modelcontextprotocol/server-github &>/dev/null; then
        echo -e "  GitHub MCP:      ${GREEN}✓${NC} インストール済み"
    else
        echo -e "  GitHub MCP:      ${YELLOW}○${NC} オプション"
    fi

    # 環境変数
    if [ -f "$PROJECT_ROOT/.env.consultation" ]; then
        echo -e "  環境変数:         ${GREEN}✓${NC} 設定ファイルあり"
    else
        echo -e "  環境変数:         ${YELLOW}○${NC} 要設定"
    fi

    # 設定ファイル
    if [ -f "$MCP_CONFIG_DIR/claude_consultation_config.json" ]; then
        echo -e "  MCP設定:         ${GREEN}✓${NC} 設定済み"
    else
        echo -e "  MCP設定:         ${RED}✗${NC} 未設定"
    fi

    echo ""
}

# ===========================================
# テスト実行
# ===========================================

test_mcp_connection() {
    log_info "MCP接続テスト中..."

    # Pythonでテスト
    python3 << 'EOF'
import subprocess
import json
import sys

# Codexテスト
try:
    result = subprocess.run(
        ["codex", "--version"],
        capture_output=True,
        text=True,
        timeout=5
    )
    if result.returncode == 0:
        print("  ✓ Codex MCP: 接続可能")
    else:
        print("  ✗ Codex MCP: 接続失敗")
except:
    print("  ✗ Codex MCP: 未インストール")

# Filesystemテスト
try:
    result = subprocess.run(
        ["npx", "-y", "@modelcontextprotocol/server-filesystem", "--help"],
        capture_output=True,
        text=True,
        timeout=5
    )
    if result.returncode == 0:
        print("  ✓ Filesystem MCP: 接続可能")
    else:
        print("  ✗ Filesystem MCP: 接続失敗")
except:
    print("  ✗ Filesystem MCP: 未インストール")
EOF

    echo ""
}

# ===========================================
# メイン処理
# ===========================================

main() {
    echo ""
    echo -e "${CYAN}╔══════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║   協議システム MCPサーバーセットアップ           ║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════════════════╝${NC}"
    echo ""

    # Node.js確認
    if ! command -v node &> /dev/null; then
        log_error "Node.jsがインストールされていません"
        log_info "https://nodejs.org/ からインストールしてください"
        exit 1
    fi

    # 各コンポーネントインストール
    install_codex_mcp
    install_filesystem_mcp
    install_github_mcp

    # 設定ファイル生成
    generate_mcp_config
    setup_env_variables

    # 確認
    verify_installation
    test_mcp_connection

    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}セットアップ完了！${NC}"
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "次のステップ:"
    echo "  1. APIキーを設定: .env.consultation"
    echo "  2. 協議テスト実行: python src/real_mcp_integration.py"
    echo "  3. システム起動: ./scripts/start-consultation-system.sh start"
    echo ""
}

# 実行
main "$@"
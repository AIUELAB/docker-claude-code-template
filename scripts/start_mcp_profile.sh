#!/bin/bash
# 統合MCP管理システム - プロファイル起動スクリプト

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# カラー定義
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# プロファイル定義（関数で実装）
get_profile_servers() {
    local profile="$1"

    case "$profile" in
        minimal)
            echo "serena consultation_api consultation_monitor auto_consultation codex pdca_guardian"
            ;;
        standard)
            echo "serena consultation_api consultation_monitor auto_consultation codex pdca_guardian github filesystem brave-search context7 playwright docker"
            ;;
        development)
            echo "serena consultation_api consultation_monitor auto_consultation codex pdca_guardian github filesystem brave-search context7 playwright docker sequential-thinking memory augments ide firecrawl news-api sonarqube kubernetes"
            ;;
        design)
            echo "serena consultation_api consultation_monitor auto_consultation codex pdca_guardian figma sketch playwright firecrawl brave-search memory context7 notion excel"
            ;;
        full)
            echo "ALL"
            ;;
        *)
            echo ""
            ;;
    esac
}

# ヘルプメッセージ
show_help() {
    cat << EOF
🎯 統合MCP管理システム - プロファイル起動

使用方法:
  $0 <profile>

📋 利用可能なプロファイル:

  minimal      必要最小限（6サーバー）
               - 自動起動設定のサーバーのみ
               - serena, consultation系, codex, pdca_guardian

  standard     標準開発セット（12サーバー）
               - minimal + 基本開発ツール
               - GitHub, filesystem, brave-search, context7, playwright, docker

  development  開発推奨セット（20サーバー）
               - standard + AI/思考ツール + 高度な開発支援
               - sequential-thinking, memory, augments, ide, firecrawl, etc.

  design       デザイン作業セット（15サーバー）
               - minimal + デザインツール + Web/ドキュメント系
               - figma, sketch, playwright, notion, excel, etc.

  full         全サーバー起動（55サーバー）
               - プロジェクト内のすべてのMCPサーバーを起動

💡 例:
  $0 minimal       # 最小構成で起動
  $0 standard      # 標準開発環境
  $0 design        # デザイン作業用

📊 現在の状態:
  $(./scripts/mcp-admin.sh status 2>/dev/null | grep "稼働中:" || echo "  状態: 確認できませんでした")

EOF
}

# プロファイルに基づいてサーバーを起動
start_profile() {
    local profile="$1"
    local servers=$(get_profile_servers "$profile")

    if [ -z "$servers" ]; then
        echo -e "${RED}❌ エラー: 不明なプロファイル '$profile'${NC}"
        echo ""
        show_help
        exit 1
    fi

    echo -e "${BLUE}🚀 プロファイル '$profile' で起動中...${NC}\n"

    if [ "$servers" = "ALL" ]; then
        echo -e "${GREEN}📦 全サーバーを起動します${NC}"
        ./scripts/mcp-admin.sh start
    else
        echo -e "${GREEN}📦 以下のサーバーを起動します:${NC}"
        echo "$servers" | tr ' ' '\n' | sed 's/^/  - /'
        echo ""

        for server in $servers; do
            echo -e "${BLUE}▶ $server を起動中...${NC}"
            ./scripts/mcp-admin.sh start "$server" 2>&1 | grep -v "INFO" || true
        done
    fi

    echo ""
    echo -e "${GREEN}✅ プロファイル '$profile' の起動が完了しました${NC}"
    echo ""
    echo -e "${BLUE}📊 現在のステータス:${NC}"
    ./scripts/mcp-admin.sh status
}

# メイン処理
main() {
    if [ $# -eq 0 ]; then
        show_help
        exit 0
    fi

    PROFILE="$1"

    case "$PROFILE" in
        help|-h|--help)
            show_help
            ;;
        list)
            echo "利用可能なプロファイル:"
            for profile in minimal standard development design full; do
                echo "  - $profile"
            done
            ;;
        *)
            start_profile "$PROFILE"
            ;;
    esac
}

main "$@"

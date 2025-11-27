#!/bin/bash
# Cursor 安全起動スクリプト
# リソースチェックを行ってからCursorを起動します

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# 色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "==========================================="
echo "  Cursor ガーディアン - 安全起動チェック"
echo "==========================================="
echo ""

# リソースチェック実行
echo "リソース使用状況をチェックしています..."
echo ""

if python3 "$SCRIPT_DIR/cursor-guardian.py" check --project-root "$PROJECT_ROOT"; then
    echo ""
    echo -e "${GREEN}✅ システムは安全です。Cursorを起動します...${NC}"
    echo ""

    # Cursorを起動（プロジェクトディレクトリで）
    cd "$PROJECT_ROOT"

    if command -v cursor &> /dev/null; then
        cursor .
    elif command -v code &> /dev/null; then
        # Cursorがインストールされていない場合はVS Codeで代替
        echo -e "${YELLOW}Cursorが見つかりません。VS Codeで開きます...${NC}"
        code .
    else
        echo -e "${RED}エラー: CursorまたはVS Codeが見つかりません${NC}"
        echo "手動でエディタを起動してください: $PROJECT_ROOT"
        exit 1
    fi
else
    echo ""
    echo -e "${RED}⛔ 警告: システムが高負荷です${NC}"
    echo ""
    echo "Cursorの起動は推奨されません。以下の対処を行ってください："
    echo ""

    # 最適化推奨を表示
    python3 "$SCRIPT_DIR/cursor-guardian.py" optimize --project-root "$PROJECT_ROOT"

    echo ""
    echo "対処後、再度このスクリプトを実行してください。"
    echo ""

    # ユーザーに確認
    read -p "それでも起動しますか？ (y/N): " -n 1 -r
    echo ""

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${YELLOW}⚠️  強制起動します...${NC}"
        cd "$PROJECT_ROOT"

        if command -v cursor &> /dev/null; then
            cursor .
        elif command -v code &> /dev/null; then
            code .
        else
            echo -e "${RED}エラー: CursorまたはVS Codeが見つかりません${NC}"
            exit 1
        fi
    else
        echo "起動を中止しました。"
        exit 1
    fi
fi

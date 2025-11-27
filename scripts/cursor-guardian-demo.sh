#!/bin/bash
# Cursor ガーディアン - デモスクリプト

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# 色定義
BLUE='\033[0;34m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "==========================================="
echo "  Cursor ガーディアン - 機能デモ"
echo "==========================================="
echo ""

# 1. 起動前チェック
echo -e "${BLUE}[1/5] 起動前安全性チェック${NC}"
echo "コマンド: ./scripts/cursor-guardian check"
echo ""
python3 "$SCRIPT_DIR/cursor-guardian.py" check --project-root "$PROJECT_ROOT"
echo ""
echo "Press Enter to continue..."
read

# 2. 詳細ステータス
echo ""
echo -e "${BLUE}[2/5] 詳細ステータス表示${NC}"
echo "コマンド: ./scripts/cursor-guardian status"
echo ""
python3 "$SCRIPT_DIR/cursor-guardian.py" status --project-root "$PROJECT_ROOT"
echo ""
echo "Press Enter to continue..."
read

# 3. 最適化推奨
echo ""
echo -e "${BLUE}[3/5] 最適化推奨アクション${NC}"
echo "コマンド: ./scripts/cursor-guardian optimize"
echo ""
python3 "$SCRIPT_DIR/cursor-guardian.py" optimize --project-root "$PROJECT_ROOT"
echo ""
echo "Press Enter to continue..."
read

# 4. TOPプロセス
echo ""
echo -e "${BLUE}[4/5] 高負荷プロセスTOP10${NC}"
echo "コマンド: ./scripts/cursor-guardian top"
echo ""
python3 "$SCRIPT_DIR/cursor-guardian.py" top --limit 10
echo ""
echo "Press Enter to continue..."
read

# 5. リアルタイム監視（5秒間）
echo ""
echo -e "${BLUE}[5/5] リアルタイム監視（5秒間）${NC}"
echo "コマンド: ./scripts/cursor-guardian monitor"
echo ""
echo -e "${YELLOW}Ctrl+C で停止します...${NC}"
sleep 2

# タイムアウト付きで監視を開始
timeout 5 python3 "$SCRIPT_DIR/cursor-guardian.py" monitor --project-root "$PROJECT_ROOT" || true

echo ""
echo ""
echo -e "${GREEN}==========================================="
echo "  デモ完了！"
echo "==========================================${NC}"
echo ""
echo "利用可能なコマンド:"
echo "  ./scripts/cursor-guardian check    - 起動前チェック"
echo "  ./scripts/cursor-guardian status   - 詳細ステータス"
echo "  ./scripts/cursor-guardian optimize - 最適化推奨"
echo "  ./scripts/cursor-guardian top      - TOPプロセス"
echo "  ./scripts/cursor-guardian monitor  - リアルタイム監視"
echo ""
echo "詳細: docs/CURSOR_GUARDIAN_README.md"
echo ""

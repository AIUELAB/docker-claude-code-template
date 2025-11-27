#!/bin/bash
# ============================================================
# プロファイル切り替えスクリプト
# ============================================================
# 使い方:
#   ./scripts/switch-profile.sh standard  # 標準プロファイル
#   ./scripts/switch-profile.sh advanced  # 高度プロファイル
#   ./scripts/switch-profile.sh status    # 現在の状態表示
# ============================================================

set -e

# カラー定義
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly BLUE='\033[0;34m'
readonly CYAN='\033[0;36m'
readonly RED='\033[0;31m'
readonly NC='\033[0m'

# プロジェクトルート
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# 引数チェック
if [ $# -eq 0 ]; then
    echo -e "${YELLOW}使い方:${NC}"
    echo "  $0 standard   # 標準プロファイル（推奨）"
    echo "  $0 advanced   # 高度プロファイル（開発者向け）"
    echo "  $0 status     # 現在の状態表示"
    echo ""
    echo -e "${CYAN}標準 vs 高度:${NC}"
    echo "  standard: UnifiedMCPManager + 基本システム"
    echo "  advanced: standard + RCA-Kaizen Loop自動追跡"
    exit 1
fi

COMMAND=$1

# ============================================================
# ステータス表示
# ============================================================
if [ "$COMMAND" = "status" ]; then
    python3 scripts/profile_manager.py status
    exit 0
fi

# ============================================================
# プロファイル切り替え
# ============================================================
if [ "$COMMAND" != "standard" ] && [ "$COMMAND" != "advanced" ]; then
    echo -e "${RED}エラー: 無効なプロファイル: $COMMAND${NC}"
    echo "  使用可能: standard, advanced, status"
    exit 1
fi

echo -e "${CYAN}🔄 プロファイル切り替え中...${NC}\n"

# プロファイルマネージャーで切り替え
python3 scripts/profile_manager.py switch --profile "$COMMAND" --reason "Manual switch via script"

# .superclaude.json を更新
if [ -f ".superclaude.json" ]; then
    echo -e "\n${CYAN}📝 .superclaude.json を更新中...${NC}"

    # jqが使えればそれを使う、なければPythonで更新
    if command -v jq &> /dev/null; then
        # jqで startup_profile を更新
        jq ".startup_profile = \"$COMMAND\"" .superclaude.json > .superclaude.json.tmp
        mv .superclaude.json.tmp .superclaude.json
        echo -e "${GREEN}✅ .superclaude.json 更新完了${NC}"
    else
        # Pythonで更新
        python3 -c "
import json
with open('.superclaude.json', 'r') as f:
    config = json.load(f)
config['startup_profile'] = '$COMMAND'
with open('.superclaude.json', 'w') as f:
    json.dump(config, f, indent=2)
"
        echo -e "${GREEN}✅ .superclaude.json 更新完了${NC}"
    fi
fi

# 推奨される起動スクリプトを表示
echo ""
echo -e "${CYAN}📋 次回起動時に使用されるスクリプト:${NC}"
if [ "$COMMAND" = "standard" ]; then
    echo -e "${GREEN}  ./scripts/unified_claude_startup_v5.sh${NC}"
    echo "  （UnifiedMCPManager統合版）"
elif [ "$COMMAND" = "advanced" ]; then
    echo -e "${GREEN}  ./scripts/unified_claude_startup_v6.sh${NC}"
    echo "  （RCA-Kaizen Loop完全統合版）"
fi

echo ""
echo -e "${YELLOW}💡 ヒント:${NC}"
echo "  • 現在稼働中のシステムは影響を受けません"
echo "  • 次回起動時から新しいプロファイルが適用されます"
echo "  • 今すぐ適用するには:"
echo "    1. ./scripts/stop_ai_collaboration.sh"
echo "    2. ./scripts/unified_claude_startup_v${COMMAND:0:1}.sh"
echo ""

exit 0

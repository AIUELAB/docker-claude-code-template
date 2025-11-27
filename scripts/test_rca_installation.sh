#!/bin/bash
# RCA-Kaizen Loop インストールテストスクリプト
# Phase 5: デプロイ準備

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "=========================================="
echo "RCA-Kaizen Loop インストールテスト"
echo "=========================================="
echo ""

# 色設定
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# テスト結果カウンター
PASSED=0
FAILED=0

# テスト関数
test_import() {
    local module=$1
    local description=$2

    echo -n "Testing: $description ... "

    if python3 -c "import $module" 2>/dev/null; then
        echo -e "${GREEN}✅ PASS${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}❌ FAIL${NC}"
        ((FAILED++))
        return 1
    fi
}

test_function() {
    local code=$1
    local description=$2

    echo -n "Testing: $description ... "

    if python3 -c "$code" 2>/dev/null; then
        echo -e "${GREEN}✅ PASS${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}❌ FAIL${NC}"
        ((FAILED++))
        return 1
    fi
}

# Core機能テスト
echo "=== Core機能テスト ==="
test_import "src.rca_kaizen" "Core module import"
test_import "src.rca_kaizen.failure_detector" "FailureDetector import"
test_function "from src.rca_kaizen import create_detector; d = create_detector()" "create_detector()"
test_function "from src.rca_kaizen import FailureCategory, FailureSeverity" "Enums import"
echo ""

# ML機能テスト（オプション）
echo "=== ML機能テスト（オプション） ==="
if python3 -c "import sentence_transformers" 2>/dev/null; then
    echo -e "${YELLOW}ML dependencies detected${NC}"
    test_import "sentence_transformers" "Sentence Transformers"
    test_import "sklearn" "scikit-learn"
    test_import "networkx" "NetworkX"
    test_import "streamlit" "Streamlit"
    test_import "plotly" "Plotly"

    test_function "from src.rca_kaizen import create_ml_analyzer; ml = create_ml_analyzer()" "create_ml_analyzer()"
    test_function "from src.rca_kaizen import create_knowledge_graph; kg = create_knowledge_graph()" "create_knowledge_graph()"
    test_function "from src.rca_kaizen.proactive_monitor import create_proactive_monitor" "ProactiveMonitor import"
else
    echo -e "${YELLOW}⚠️  ML dependencies not installed (Core版のみ)${NC}"
    echo "   インストール: pip install -e '.[rca-ml]'"
fi
echo ""

# Integration機能テスト
echo "=== Integration機能テスト ==="
test_import "src.rca_kaizen.integrations" "Integrations module"
test_import "src.rca_kaizen.integrations.codex_integration" "Codex integration"
test_import "src.rca_kaizen.integrations.serena_integration" "Serena integration"
test_import "src.rca_kaizen.integrations.pdca_integration" "PDCA integration"
echo ""

# ユーティリティテスト
echo "=== ユーティリティテスト ==="
test_function "from src.rca_kaizen import get_capabilities; c = get_capabilities()" "get_capabilities()"
test_function "from src.rca_kaizen import ML_AVAILABLE, PROACTIVE_AVAILABLE, KNOWLEDGE_GRAPH_AVAILABLE" "Feature flags"
echo ""

# CLIコマンドテスト
echo "=== CLIコマンドテスト ==="
if [[ -x "bin/new-postmortem" ]]; then
    echo -e "bin/new-postmortem ... ${GREEN}✅ Executable${NC}"
    ((PASSED++))
else
    echo -e "bin/new-postmortem ... ${RED}❌ Not executable${NC}"
    ((FAILED++))
fi

if [[ -x "bin/new-regression" ]]; then
    echo -e "bin/new-regression ... ${GREEN}✅ Executable${NC}"
    ((PASSED++))
else
    echo -e "bin/new-regression ... ${RED}❌ Not executable${NC}"
    ((FAILED++))
fi

if [[ -x "bin/rca-dashboard" ]]; then
    echo -e "bin/rca-dashboard ... ${GREEN}✅ Executable${NC}"
    ((PASSED++))
else
    echo -e "bin/rca-dashboard ... ${YELLOW}⚠️  Not found (ML版のみ)${NC}"
fi
echo ""

# ディレクトリ構造テスト
echo "=== ディレクトリ構造テスト ==="
for dir in "docs/postmortems" "tests/regressions" "templates/rca" ".rca_kaizen"; do
    if [[ -d "$dir" ]]; then
        echo -e "$dir ... ${GREEN}✅ EXISTS${NC}"
        ((PASSED++))
    else
        echo -e "$dir ... ${RED}❌ MISSING${NC}"
        ((FAILED++))
    fi
done
echo ""

# 統合システムテスト
echo "=== 統合システムテスト ==="
if python3 scripts/mcp-unified-manager.py status >/dev/null 2>&1; then
    echo -e "UnifiedMCPManager ... ${GREEN}✅ Available${NC}"
    ((PASSED++))
else
    echo -e "UnifiedMCPManager ... ${YELLOW}⚠️  Not running${NC}"
fi
echo ""

# 結果サマリー
echo "=========================================="
echo "テスト結果サマリー"
echo "=========================================="
echo -e "合格: ${GREEN}$PASSED${NC}"
echo -e "不合格: ${RED}$FAILED${NC}"
echo ""

if [[ $FAILED -eq 0 ]]; then
    echo -e "${GREEN}✅ すべてのテストに合格しました！${NC}"
    echo ""
    echo "次のステップ:"
    echo "  1. ML機能を有効化: pip install -e '.[rca-ml]'"
    echo "  2. 統合システム起動: python3 scripts/mcp-unified-manager.py start"
    echo "  3. ダッシュボード起動: ./bin/rca-dashboard"
    echo "  4. クイックスタート: docs/RCA_KAIZEN_QUICKSTART.md"
    exit 0
else
    echo -e "${RED}❌ いくつかのテストが失敗しました${NC}"
    echo ""
    echo "トラブルシューティング:"
    echo "  - docs/RCA_KAIZEN_TROUBLESHOOTING.md を参照"
    echo "  - 依存関係の再インストール: pip install -e ."
    echo "  - ML機能: pip install -e '.[rca-ml]'"
    exit 1
fi

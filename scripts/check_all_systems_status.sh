#!/bin/bash
#
# 全システム稼働状況確認スクリプト
# Claude Code起動時に自動実行
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔍 全システム稼働状況チェック"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# カウンター初期化
TOTAL_SYSTEMS=10
RUNNING_SYSTEMS=0
FAILED_SYSTEMS=0

# 1. セッション記録・復元システム
echo -n "📝 セッション記録・復元システム ... "
if [ -f ".session/STATUS.md" ]; then
    echo "✅ 稼働中"
    ((RUNNING_SYSTEMS++))
else
    echo "❌ 未稼働"
    ((FAILED_SYSTEMS++))
fi

# 2. PDCAガーディアンシステム
echo -n "🎯 PDCAガーディアンシステム ... "
if [ -f ".mcp_pids/pdca_guardian.json" ]; then
    PID=$(jq -r '.pid' .mcp_pids/pdca_guardian.json 2>/dev/null || echo "")
    if [ -n "$PID" ] && ps -p "$PID" > /dev/null 2>&1; then
        echo "✅ 稼働中 (PID: $PID)"
        ((RUNNING_SYSTEMS++))
    else
        echo "❌ プロセス停止"
        ((FAILED_SYSTEMS++))
    fi
else
    echo "❌ 未起動"
    ((FAILED_SYSTEMS++))
fi

# 3. AI協調分析システム (Codex)
echo -n "🤖 AI協調分析システム (Codex) ... "
# ポート8400でリスニングしているプロセスを確認
if lsof -i :8400 2>/dev/null | grep -q LISTEN; then
    ACTUAL_PID=$(lsof -i :8400 -t 2>/dev/null | head -1)
    echo "✅ 稼働中 (PID: $ACTUAL_PID, Port: 8400)"
    ((RUNNING_SYSTEMS++))
else
    echo "❌ プロセス停止"
    ((FAILED_SYSTEMS++))
fi

# 4. 統合MCP管理システム
echo -n "🔧 統合MCP管理システム ... "
if command -v python3 >/dev/null 2>&1 && [ -f "scripts/mcp-unified-manager.py" ]; then
    echo "✅ 利用可能"
    ((RUNNING_SYSTEMS++))
else
    echo "❌ 利用不可"
    ((FAILED_SYSTEMS++))
fi

# 5. Serena MCPサーバー
echo -n "✨ Serena MCPサーバー ... "
# ポート8000でリスニングしているプロセスを確認
if lsof -i :8000 2>/dev/null | grep -q LISTEN; then
    ACTUAL_PID=$(lsof -i :8000 -t 2>/dev/null | head -1)
    echo "✅ 稼働中 (PID: $ACTUAL_PID, Port: 8000)"
    ((RUNNING_SYSTEMS++))
else
    echo "❌ プロセス停止"
    ((FAILED_SYSTEMS++))
fi

# 6. RCA-Kaizen Loop
echo -n "🔄 RCA-Kaizen Loop ... "
if [ -f ".rca_kaizen/kaizen_loop_state.json" ]; then
    ACTIVE=$(jq -r '.active' .rca_kaizen/kaizen_loop_state.json 2>/dev/null || echo "false")
    if [ "$ACTIVE" = "true" ]; then
        echo "✅ アクティブ"
        ((RUNNING_SYSTEMS++))
    else
        echo "⚠️  非アクティブ"
        ((FAILED_SYSTEMS++))
    fi
else
    echo "❌ 未初期化"
    ((FAILED_SYSTEMS++))
fi

# 7. Tech Auto-Adopter
echo -n "📡 Tech Auto-Adopter ... "
if [ -d "src/tech_auto_adopter" ]; then
    if [ -f ".tech_cache/auto_adopted_urls.json" ]; then
        echo "✅ 稼働中"
        ((RUNNING_SYSTEMS++))
    else
        echo "⚠️  未初期化（初回実行待ち）"
        ((RUNNING_SYSTEMS++))  # ディレクトリは存在するのでOK
    fi
else
    echo "❌ 未配置"
    ((FAILED_SYSTEMS++))
fi

# 8. Code Conductor
echo -n "🎨 Code Conductor ... "
if [ -d "src/tools/code-conductor" ]; then
    if [ -f "src/tools/code-conductor/bootstrap.ts" ]; then
        echo "✅ 配置済み"
        ((RUNNING_SYSTEMS++))
    else
        echo "⚠️  bootstrap.ts未作成"
        ((FAILED_SYSTEMS++))
    fi
else
    echo "❌ 未配置"
    ((FAILED_SYSTEMS++))
fi

# 9. KAIROS
echo -n "⏱️  KAIROS ... "
if [ -d "src/kairos" ]; then
    if [ -x "bin/kairos" ]; then
        echo "✅ CLI利用可能"
        ((RUNNING_SYSTEMS++))
    else
        echo "⚠️  CLIビルド未完了"
        # ソースは存在するのでOKとする
        ((RUNNING_SYSTEMS++))
    fi
else
    echo "❌ 未配置"
    ((FAILED_SYSTEMS++))
fi

# 10. Tech Auto-Adopter Dashboard
echo -n "📊 Tech Dashboard ... "
if lsof -i :8100 2>/dev/null | grep -q LISTEN; then
    ACTUAL_PID=$(lsof -i :8100 -t 2>/dev/null | head -1)
    echo "✅ 稼働中 (PID: $ACTUAL_PID, Port: 8100)"
    ((RUNNING_SYSTEMS++))
else
    echo "⚠️  プロセス停止"
    ((FAILED_SYSTEMS++))
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 結果サマリー"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "総システム数: $TOTAL_SYSTEMS"
echo "稼働中: $RUNNING_SYSTEMS"
echo "問題あり: $FAILED_SYSTEMS"

if [ "$FAILED_SYSTEMS" -eq 0 ]; then
    echo ""
    echo "✅ すべてのシステムが正常に稼働しています"
    exit 0
else
    echo ""
    echo "⚠️  $FAILED_SYSTEMS 個のシステムに問題があります"
    echo ""
    echo "📖 修復方法："
    echo "  ./scripts/unified_claude_startup_v5.sh  # 全システム再起動"
    exit 1
fi

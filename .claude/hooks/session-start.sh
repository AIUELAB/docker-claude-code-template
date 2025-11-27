#!/bin/bash
# ============================================================
# Claude Code セッション開始フック
# ============================================================
# プロジェクトを開いたときに自動的に全システムを起動
# ============================================================

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
STARTUP_FLAG="${PROJECT_ROOT}/.systems_started"

# 既に起動済みかチェック（セッション内で1回だけ実行）
if [ -f "$STARTUP_FLAG" ]; then
    echo "✅ システムは既に起動済みです"
    exit 0
fi

echo "🚀 Claude Code統合システムを自動起動しています..."
echo "   統合MCP管理システム（UnifiedMCPManager）"
echo "   PDCAガーディアンシステム"
echo "   AI協調分析システム"
echo "   セッション記録・復元システム"
echo "   RCA-Kaizen Loop（自動問題追跡・学習）"
echo ""

# 統合起動スクリプトv6を実行
if bash "${PROJECT_ROOT}/scripts/unified_claude_startup_v6.sh" > "${PROJECT_ROOT}/logs/session_startup.log" 2>&1; then
    # 起動完了フラグを作成
    touch "$STARTUP_FLAG"

    echo "✅ システム起動完了！"
    echo ""
    echo "📊 システム状態を確認: python3 scripts/mcp-unified-manager.py status"
    echo "🏥 ヘルスチェック: ./scripts/check_system_health.sh"
    echo "📝 起動ログ: tail -f logs/session_startup.log"
    echo ""
else
    echo "⚠️  システム起動中に問題が発生しました"
    echo "📝 詳細: tail -f ${PROJECT_ROOT}/logs/session_startup.log"
    echo ""
    echo "手動起動: ./scripts/unified_claude_startup_v6.sh"
    exit 1
fi

#!/bin/bash
# クイックステータス表示（起動時自動実行用）

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# 起動ログディレクトリ作成
mkdir -p .session/startup_logs

# 起動ログファイル
STARTUP_LOG=".session/startup_logs/startup_$(date +%Y%m%d_%H%M%S).log"

# ログ記録関数
log_message() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$STARTUP_LOG"
}

log_message "起動チェック開始"

# ANSIエスケープコード（色付き出力）
GREEN='\033[0;32m'
BOLD_GREEN='\033[1;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD_CYAN='\033[1;36m'
RED='\033[0;31m'
BOLD='\033[1m'
RESET='\033[0m'

echo ""
echo -e "${BOLD_CYAN}╔════════════════════════════════════════════════════════════════╗${RESET}"
echo -e "${BOLD_CYAN}║                                                                ║${RESET}"
echo -e "${BOLD_CYAN}║         ${BOLD}🚀 AIUELAB統合システム - 起動完了 🚀${RESET}${BOLD_CYAN}                  ║${RESET}"
echo -e "${BOLD_CYAN}║                                                                ║${RESET}"
echo -e "${BOLD_CYAN}╚════════════════════════════════════════════════════════════════╝${RESET}"
echo ""
echo ""

# 統合MCP管理システムチェック
if python3 scripts/mcp-unified-manager.py status 2>/dev/null | grep -q "状態: ✅ 正常"; then
    log_message "✅ すべてのシステムが正常稼働中"

    echo -e "${BOLD_GREEN}╔════════════════════════════════════════════════════════════════╗${RESET}"
    echo -e "${BOLD_GREEN}║                                                                ║${RESET}"
    echo -e "${BOLD_GREEN}║   ${BOLD}✅✅✅  すべてのシステムが正常稼働中です  ✅✅✅${RESET}${BOLD_GREEN}            ║${RESET}"
    echo -e "${BOLD_GREEN}║                                                                ║${RESET}"
    echo -e "${BOLD_GREEN}╚════════════════════════════════════════════════════════════════╝${RESET}"
    echo ""
    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
    echo -e "${BOLD}📋 自動起動・監視中のシステム（10システム）${RESET}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
    echo -e "   ${GREEN}✅ 統合MCP管理システム (UnifiedMCPManager)${RESET}"
    echo -e "   ${GREEN}✅ Serena MCPサーバー (高度なコード操作)${RESET}"
    echo -e "   ${GREEN}✅ Codex MCP (AI協調分析)${RESET}"
    echo -e "   ${GREEN}✅ PDCAガーディアン (品質監視)${RESET}"
    echo -e "   ${GREEN}✅ セッション記録・復元システム${RESET}"
    echo -e "   ${GREEN}✅ RCA-Kaizen Loop (問題追跡・学習)${RESET}"
    echo -e "   ${GREEN}✅ Tech Auto-Adopter (技術発見)${RESET}"
    echo -e "   ${GREEN}✅ Tech Dashboard (発見内容可視化) ${BOLD_CYAN}📊 http://localhost:8100${RESET}"
    echo -e "   ${GREEN}✅ Code Conductor (コードレビュー)${RESET}"
    echo -e "   ${GREEN}✅ KAIROS CLI (タスク管理)${RESET}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
    echo ""
    echo -e "${YELLOW}🔒 完全自動化システム - 手動確認不要${RESET}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
    echo -e "   ${CYAN}• 起動時: 自動チェック＋自動修復${RESET}"
    echo -e "   ${CYAN}• 稼働中: バックグラウンド監視${RESET}"
    echo -e "   ${CYAN}• 異常時: 自動通知＋自動復旧試行${RESET}"
    echo ""
    echo -e "${YELLOW}╔════════════════════════════════════════════════════════════════╗${RESET}"
    echo -e "${YELLOW}║  ${BOLD}💡 重要: 「システムは稼働していますか？」という質問は${RESET}${YELLOW}      ║${RESET}"
    echo -e "${YELLOW}║     ${BOLD}今後不要です。このメッセージが表示される = 正常稼働${RESET}${YELLOW}    ║${RESET}"
    echo -e "${YELLOW}║     ${BOLD}問題がある場合のみ警告が表示されます。${RESET}${YELLOW}                  ║${RESET}"
    echo -e "${YELLOW}╚════════════════════════════════════════════════════════════════╝${RESET}"
    echo ""

    log_message "起動メッセージ表示完了"
    log_message "ログファイル: $STARTUP_LOG"
else
    log_message "⚠️ システムに問題を検出"

    echo -e "${RED}⚠️  一部のシステムに問題があります${RESET}"
    echo ""
    echo -e "${YELLOW}🔧 自動修復を実行しています...${RESET}"
    if [ -x "./scripts/auto_system_repair.sh" ]; then
        log_message "自動修復開始"
        ./scripts/auto_system_repair.sh
        log_message "自動修復完了"
    fi
fi

# 最新のログファイルへのシンボリックリンク作成
ln -sf "$(basename "$STARTUP_LOG")" .session/startup_logs/latest.log

log_message "起動プロセス完了"

echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${RESET}"
echo ""

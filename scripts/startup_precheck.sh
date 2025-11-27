#!/bin/bash
# ============================================================
# 🔍 起動前プレチェック・クリーンアップスクリプト
# ============================================================
# Claude Code起動前に実行し、既存プロセスの競合を自動解決
# ============================================================

set -e

# カラー定義
readonly RED='\033[0;31m'
readonly GREEN='\033[0;32m'
readonly YELLOW='\033[1;33m'
readonly CYAN='\033[0;36m'
readonly NC='\033[0m'

# プロジェクトルート
readonly PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
readonly PID_DIR="${PROJECT_ROOT}/.pids"

echo -e "${CYAN}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║   🔍 起動前プレチェック・クリーンアップ                   ║${NC}"
echo -e "${CYAN}╚══════════════════════════════════════════════════════════════╝${NC}\n"

# ============================================================
# Phase 1: 既存プロセスの検出
# ============================================================
echo -e "${YELLOW}Phase 1: 既存プロセスの検出${NC}"

# PIDディレクトリが存在しない場合は作成
if [ ! -d "$PID_DIR" ]; then
    mkdir -p "$PID_DIR"
    echo -e "${GREEN}✅ PIDディレクトリ作成${NC}\n"
    exit 0
fi

# PIDファイルが存在するか確認
pid_files=$(find "$PID_DIR" -name "*.pid" 2>/dev/null | wc -l)

if [ "$pid_files" -eq 0 ]; then
    echo -e "${GREEN}✅ 既存プロセスなし - クリーンな状態${NC}\n"
    exit 0
fi

echo -e "${CYAN}📋 検出されたPIDファイル: ${pid_files}件${NC}\n"

# ============================================================
# Phase 2: プロセス状態の確認
# ============================================================
echo -e "${YELLOW}Phase 2: プロセス状態の確認${NC}"

dead_processes=0
running_processes=0

for pid_file in "$PID_DIR"/*.pid; do
    [ ! -f "$pid_file" ] && continue

    service_name=$(basename "$pid_file" .pid)
    pid=$(cat "$pid_file" 2>/dev/null || echo "")

    if [ -z "$pid" ]; then
        echo -e "${RED}❌ $service_name${NC} - PIDファイルが空"
        rm -f "$pid_file"
        ((dead_processes++))
        continue
    fi

    # プロセスが実行中か確認
    if ps -p "$pid" > /dev/null 2>&1; then
        echo -e "${YELLOW}⚠️  $service_name${NC} - 実行中 (PID: $pid)"
        ((running_processes++))
    else
        echo -e "${RED}❌ $service_name${NC} - プロセス停止済み (PID: $pid)"
        rm -f "$pid_file"
        ((dead_processes++))
    fi
done

echo ""
echo -e "${CYAN}実行中: ${running_processes}件 | 停止済み: ${dead_processes}件${NC}\n"

# ============================================================
# Phase 3: 実行中プロセスの処理
# ============================================================
if [ "$running_processes" -gt 0 ]; then
    echo -e "${YELLOW}Phase 3: 実行中プロセスの停止${NC}"
    echo -e "${YELLOW}既存プロセスを停止して再起動します...${NC}\n"

    # UnifiedMCPManagerで停止
    if [ -f "${PROJECT_ROOT}/scripts/mcp-unified-manager.py" ]; then
        python3 "${PROJECT_ROOT}/scripts/mcp-unified-manager.py" stop
        echo -e "${GREEN}✅ 全サービス停止完了${NC}"
    else
        # フォールバック: 個別停止
        for pid_file in "$PID_DIR"/*.pid; do
            [ ! -f "$pid_file" ] && continue

            service_name=$(basename "$pid_file" .pid)
            pid=$(cat "$pid_file" 2>/dev/null || echo "")

            if [ -n "$pid" ] && ps -p "$pid" > /dev/null 2>&1; then
                echo -e "${CYAN}⏹️  停止中: $service_name (PID: $pid)${NC}"
                kill "$pid" 2>/dev/null || true

                # グレースフルシャットダウン待機
                for i in {1..5}; do
                    if ! ps -p "$pid" > /dev/null 2>&1; then
                        break
                    fi
                    sleep 1
                done

                # 強制終了（まだ動いている場合）
                if ps -p "$pid" > /dev/null 2>&1; then
                    echo -e "${RED}⚡ 強制終了: $service_name${NC}"
                    kill -9 "$pid" 2>/dev/null || true
                fi

                rm -f "$pid_file"
            fi
        done
        echo -e "${GREEN}✅ プロセス停止完了${NC}"
    fi

    # クリーンアップ確認
    sleep 2
    remaining=$(ps aux | grep -E "(serena|codex|pdca_guardian|session_recorder|consultation)" | grep -v grep | wc -l)

    if [ "$remaining" -gt 0 ]; then
        echo -e "${YELLOW}⚠️  残存プロセス: ${remaining}件${NC}"
        echo -e "${YELLOW}   手動確認が必要な場合があります${NC}"
    else
        echo -e "${GREEN}✅ 全プロセス完全停止${NC}"
    fi
fi

echo ""

# ============================================================
# Phase 4: ポートレジストリのクリーンアップ
# ============================================================
echo -e "${YELLOW}Phase 4: ポートレジストリのクリーンアップ${NC}"

if [ -f "${PROJECT_ROOT}/scripts/mcp-unified-manager.py" ]; then
    python3 "${PROJECT_ROOT}/scripts/mcp-unified-manager.py" cleanup
    echo -e "${GREEN}✅ ポートレジストリクリーンアップ完了${NC}"
else
    echo -e "${YELLOW}⚠️  UnifiedMCPManager未検出 - スキップ${NC}"
fi

echo ""

# ============================================================
# Phase 5: RCA-Kaizen自動復旧チェック（NEW）
# ============================================================
echo -e "${YELLOW}Phase 5: RCA-Kaizen自動復旧チェック${NC}"

if [ -f "${PROJECT_ROOT}/scripts/auto_recovery_system.py" ]; then
    echo -e "${CYAN}🔄 クラッシュ復旧状態を確認中...${NC}"

    # クラッシュ状態チェック
    if python3 "${PROJECT_ROOT}/scripts/auto_recovery_system.py" --check; then
        echo -e "${GREEN}✅ 復旧チェック完了${NC}"

        # 中断タスクが検出された場合は自動復旧を実行
        crash_detected=$(python3 -c "
import json
import sys
sys.path.insert(0, '${PROJECT_ROOT}/scripts')
from auto_recovery_system import AutoRecoverySystem
recovery = AutoRecoverySystem()
state = recovery.check_crash_state()
print('true' if state.get('crash_detected') else 'false')
" 2>/dev/null || echo "false")

        if [ "$crash_detected" = "true" ]; then
            echo -e "${YELLOW}⚠️  中断されたタスクを検出しました${NC}"
            echo -e "${CYAN}📋 復旧メッセージを生成中...${NC}"

            # 復旧メッセージを表示
            python3 "${PROJECT_ROOT}/scripts/auto_recovery_system.py" --message

            echo ""
            echo -e "${CYAN}💡 ヒント: Claude Code起動後に自動的に復旧を提案します${NC}"
        else
            echo -e "${GREEN}✅ 中断タスクなし - 通常起動${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  復旧チェック失敗 - スキップ${NC}"
    fi
else
    echo -e "${YELLOW}⚠️  auto_recovery_system.py未検出 - スキップ${NC}"
fi

echo ""

# ============================================================
# 完了
# ============================================================
echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   ✅ プレチェック完了 - クリーンな状態で起動準備完了     ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${NC}\n"

exit 0

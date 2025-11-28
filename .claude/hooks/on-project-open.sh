#!/bin/bash
#
# Claude Code プロジェクト起動時フック V4
# - venv自動セットアップ（初回のみ）
# - コンテキスト最適化（プロジェクトサマリー表示）
# - 全システムの稼働状況を自動チェック + 自動修復機能
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

cd "$PROJECT_ROOT"

# Silent check モード（問題がある場合のみ出力）
SILENT_MODE="${SILENT_CHECK:-false}"

# ========================================
# Phase 0: venv自動セットアップ（初回のみ）
# ========================================
# 【説明】
# venvディレクトリが存在しない場合（=複製直後のプロジェクト）、
# 自動的に開発環境をセットアップします。
# 既にvenvがある場合は何もせずスキップします。

if [ ! -d "$PROJECT_ROOT/venv" ]; then
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "📦 初回セットアップを開始します（venvが見つかりません）"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""

    if [ -x "$PROJECT_ROOT/scripts/init-project.sh" ]; then
        # --dev オプションで開発用ツールも自動インストール
        "$PROJECT_ROOT/scripts/init-project.sh" --dev

        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "✅ 初回セットアップ完了！"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo ""
        echo "💡 次回以降、このセットアップは自動的にスキップされます"
        echo ""
    else
        echo "⚠️  scripts/init-project.sh が見つかりません"
        echo "    手動でセットアップしてください："
        echo "    python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
        echo ""
    fi
fi

# ========================================
# Phase 0.5: コンテキスト最適化
# ========================================
# 【説明】
# Claude Codeが即座にプロジェクトを理解できるよう、
# 最適化されたコンテキスト情報を生成・表示します。
# - プロジェクトサマリーの表示
# - セッションディレクトリの初期化
# - コンテキストキャッシュの更新

if [ -x "$PROJECT_ROOT/scripts/init-context.sh" ]; then
    "$PROJECT_ROOT/scripts/init-context.sh" --quiet
fi

# セッション復元チェック（クラッシュ検出）
if [ -x "./scripts/restore_session_on_crash.sh" ]; then
    ./scripts/restore_session_on_crash.sh
fi

# 1. サイレントチェック実行
if [ -x "./scripts/check_all_systems_status.sh" ]; then
    check_output=$(./scripts/check_all_systems_status.sh 2>&1)
    check_result=$?

    if [ "$check_result" -eq 0 ]; then
        # すべて正常 - クイックステータスを表示
        if [ "$SILENT_MODE" != "true" ]; then
            if [ -x "./scripts/quick-status.sh" ]; then
                ./scripts/quick-status.sh
            else
                echo ""
                echo "✅ 全システム正常稼働中"
                echo ""
            fi
        fi
        exit 0
    else
        # 問題検出 - 自動修復を試みる
        echo ""
        echo "⚠️  システムの問題を検出しました"
        echo ""

        # 自動修復実行
        if [ -x "./scripts/auto_system_repair.sh" ]; then
            echo "🔧 自動修復を実行しています..."
            echo ""
            ./scripts/auto_system_repair.sh

            # 修復後の再チェック
            echo ""
            echo "🔍 修復後の状態確認中..."
            if ./scripts/check_all_systems_status.sh > /dev/null 2>&1; then
                echo ""
                echo "✅ 自動修復成功！すべてのシステムが正常稼働しています"
                echo ""
                exit 0
            else
                echo ""
                echo "⚠️  一部の問題が残っています"
                echo ""
            fi
        fi

        # 修復できなかった場合の詳細情報
        echo "$check_output"
        echo ""
        echo "📝 手動修復コマンド："
        echo "  python3 scripts/mcp-unified-manager.py status   - 詳細状態確認"
        echo "  python3 scripts/mcp-unified-manager.py restart  - サービス再起動"
        echo "  ./scripts/auto_system_repair.sh                - 自動修復再実行"
        echo ""

        exit 1
    fi
else
    echo "⚠️  ステータスチェックスクリプトが見つかりません"
    exit 1
fi

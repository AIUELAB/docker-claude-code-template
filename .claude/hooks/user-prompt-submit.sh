#!/bin/bash
# ============================================================
# Claude Code Hook - AIUELAB Crash Resilience V2 自動起動
# ============================================================
# このフックはClaude Code起動時に自動的に実行されます
# V2のクラッシュ検出・復旧チェックを行います
# ============================================================

# プロジェクトルート（このスクリプトからの相対パス）
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# startup_precheck.shの存在確認
if [ -f "$PROJECT_ROOT/scripts/startup_precheck.sh" ]; then
    # V2起動前チェックを実行（静かに実行し、エラーのみ表示）
    bash "$PROJECT_ROOT/scripts/startup_precheck.sh" 2>&1 | grep -E "(⚠️|❌|クラッシュ|中断)" || true
else
    # startup_precheck.shが存在しない場合は何もしない
    :
fi

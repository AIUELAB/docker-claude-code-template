#!/bin/bash
# クラッシュ後のセッション復元スクリプト

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
RECOVERY_FILE="$PROJECT_ROOT/.session/recovery/last_stable.json"

cd "$PROJECT_ROOT"

# 復元ポイントが存在するかチェック
if [ ! -f "$RECOVERY_FILE" ]; then
    exit 0  # 復元ポイントなし - 正常終了
fi

# 復元ポイントの最終更新時刻を取得
if [ "$(uname)" = "Darwin" ]; then
    # macOS
    last_update=$(stat -f "%m" "$RECOVERY_FILE")
else
    # Linux
    last_update=$(stat -c "%Y" "$RECOVERY_FILE")
fi

current_time=$(date +%s)
time_diff=$((current_time - last_update))

# 10分以上前の復元ポイントは無視（クリーンな起動とみなす）
if [ "$time_diff" -gt 600 ]; then
    exit 0
fi

# クラッシュから5分以内の場合のみ復元メッセージを表示
if [ "$time_diff" -lt 300 ]; then
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "🔄 セッション復元"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "前回のセッションが正常に終了していない可能性があります。"
    echo "最後の復元ポイント: $(python3 -c "import json; print(json.load(open('$RECOVERY_FILE'))['timestamp'][:19].replace('T', ' '))")"
    echo ""
    echo "📝 セッションログ: .session/SESSION_LOG.md"
    echo "📊 ステータス: .session/STATUS.md"
    echo "💾 復元ポイント: .session/recovery/last_stable.json"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
fi

exit 0

#!/bin/bash
#
# 古いPIDファイルの自動クリーンアップスクリプト
# プロセスが存在しないPIDファイルを検出・削除し、実プロセスで更新
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_DIR="$PROJECT_ROOT/.mcp_pids"

cd "$PROJECT_ROOT"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧹 PIDファイル自動クリーンアップ"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ ! -d "$PID_DIR" ]; then
    echo "⚠️  .mcp_pidsディレクトリが存在しません"
    exit 0
fi

CLEANED=0
UPDATED=0
VALID=0

# JSONファイルをチェック
for pid_file in "$PID_DIR"/*.json; do
    [ -e "$pid_file" ] || continue

    SERVICE_NAME=$(basename "$pid_file" .json)
    echo "🔍 チェック中: $SERVICE_NAME"

    # PIDとポート情報を取得
    RECORDED_PID=$(jq -r '.pid // empty' "$pid_file" 2>/dev/null || echo "")
    PORT=$(jq -r '.port // empty' "$pid_file" 2>/dev/null || echo "")

    if [ -z "$RECORDED_PID" ]; then
        echo "   ⚠️  PID情報なし - スキップ"
        continue
    fi

    # プロセスの存在確認
    if ps -p "$RECORDED_PID" > /dev/null 2>&1; then
        echo "   ✅ PID $RECORDED_PID は有効"
        ((VALID++))
        continue
    fi

    echo "   ❌ PID $RECORDED_PID は無効"

    # ポートからプロセスを探す
    if [ -n "$PORT" ] && [ "$PORT" != "null" ]; then
        ACTUAL_PID=$(lsof -i ":$PORT" -t 2>/dev/null | head -1 || echo "")

        if [ -n "$ACTUAL_PID" ]; then
            echo "   🔄 ポート $PORT から実プロセス検出 (PID: $ACTUAL_PID)"

            # JSONファイルを更新
            jq --arg pid "$ACTUAL_PID" \
               --arg timestamp "$(date -u +"%Y-%m-%dT%H:%M:%S")" \
               '.pid = ($pid | tonumber) | .started_at = $timestamp | .status = "running"' \
               "$pid_file" > "$pid_file.tmp"
            mv "$pid_file.tmp" "$pid_file"

            # .pidファイルも更新
            echo "$ACTUAL_PID" > "$PID_DIR/$SERVICE_NAME.pid"

            echo "   ✅ PIDファイルを更新しました"
            ((UPDATED++))
            continue
        fi
    fi

    # サービス名から既知のポートマッピングで再試行
    case "$SERVICE_NAME" in
        serena)
            FALLBACK_PORT=8000
            ;;
        codex)
            FALLBACK_PORT=8400
            ;;
        consultation_api)
            FALLBACK_PORT=8002
            ;;
        *)
            FALLBACK_PORT=""
            ;;
    esac

    if [ -n "$FALLBACK_PORT" ] && [ "$FALLBACK_PORT" != "$PORT" ]; then
        echo "   🔍 既知ポート $FALLBACK_PORT でも確認中..."
        ACTUAL_PID=$(lsof -i ":$FALLBACK_PORT" -t 2>/dev/null | head -1 || echo "")

        if [ -n "$ACTUAL_PID" ]; then
            echo "   🔄 ポート $FALLBACK_PORT から実プロセス検出 (PID: $ACTUAL_PID)"

            # JSONファイルを更新（ポート番号も修正）
            jq --arg pid "$ACTUAL_PID" \
               --arg port "$FALLBACK_PORT" \
               --arg timestamp "$(date -u +"%Y-%m-%dT%H:%M:%S")" \
               '.pid = ($pid | tonumber) | .port = ($port | tonumber) | .started_at = $timestamp | .status = "running"' \
               "$pid_file" > "$pid_file.tmp"
            mv "$pid_file.tmp" "$pid_file"

            # .pidファイルも更新
            echo "$ACTUAL_PID" > "$PID_DIR/$SERVICE_NAME.pid"

            echo "   ✅ PIDファイルを更新しました（ポート情報も修正）"
            ((UPDATED++))
            continue
        fi
    fi

    # プロセスが見つからない場合は削除
    echo "   🗑️  古いPIDファイルを削除"
    rm -f "$pid_file"
    rm -f "$PID_DIR/$SERVICE_NAME.pid"
    ((CLEANED++))
done

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 クリーンアップ結果"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ 有効なPIDファイル: $VALID"
echo "🔄 更新されたPIDファイル: $UPDATED"
echo "🗑️  削除されたPIDファイル: $CLEANED"
echo ""

if [ $UPDATED -gt 0 ] || [ $CLEANED -gt 0 ]; then
    echo "✨ クリーンアップが完了しました"
else
    echo "✅ すべてのPIDファイルは最新です"
fi

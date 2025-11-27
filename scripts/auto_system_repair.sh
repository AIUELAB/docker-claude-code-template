#!/bin/bash
#
# 自動システム修復スクリプト
# 問題を検出して自動的に修復を試みます
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

# ログファイル
REPAIR_LOG=".logs/auto_repair.log"
mkdir -p "$(dirname "$REPAIR_LOG")"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$REPAIR_LOG"
}

# 1. unified_rules.json 検証・修復
repair_unified_rules() {
    log "🔍 unified_rules.json 検証中..."

    if [ ! -f "unified_rules.json" ]; then
        log "❌ unified_rules.json が見つかりません。生成します..."
        if [ -f "scripts/init_pdca_rules_v2.py" ]; then
            python3 scripts/init_pdca_rules_v2.py >> "$REPAIR_LOG" 2>&1
            log "✅ unified_rules.json を生成しました"
            return 0
        else
            log "⚠️  ルール生成スクリプトが見つかりません"
            return 1
        fi
    fi

    # JSONバリデーション
    if ! python3 -m json.tool unified_rules.json > /dev/null 2>&1; then
        log "❌ unified_rules.json のJSONが不正です。再生成します..."
        python3 scripts/init_pdca_rules_v2.py >> "$REPAIR_LOG" 2>&1
        log "✅ unified_rules.json を再生成しました"
        return 0
    fi

    # ルール数チェック
    rule_count=$(python3 -c "import json; print(json.load(open('unified_rules.json'))['metadata']['total_rules'])" 2>/dev/null || echo "0")
    if [ "$rule_count" -eq 0 ]; then
        log "⚠️  ルールが空です。再生成します..."
        python3 scripts/init_pdca_rules_v2.py >> "$REPAIR_LOG" 2>&1
        log "✅ ルールを再生成しました (${rule_count}個)"
    else
        log "✅ unified_rules.json 正常 (${rule_count}個のルール)"
    fi
}

# 2. Tech Auto-Adopter キャッシュ初期化
repair_tech_auto_adopter() {
    log "🔍 Tech Auto-Adopter 検証中..."

    if [ ! -f ".tech_cache/auto_adopted_urls.json" ]; then
        log "⚠️  Tech Auto-Adopter キャッシュが見つかりません。初期化します..."
        mkdir -p .tech_cache
        echo "[]" > .tech_cache/auto_adopted_urls.json
        log "✅ Tech Auto-Adopter キャッシュを初期化しました"
    else
        log "✅ Tech Auto-Adopter 正常"
    fi
}

# 3. PDCAガーディアン プロセス確認・再起動
repair_pdca_guardian() {
    log "🔍 PDCAガーディアン 検証中..."

    # PIDファイル確認
    if [ -f ".mcp_pids/pdca_guardian.json" ]; then
        pid=$(jq -r '.pid' .mcp_pids/pdca_guardian.json 2>/dev/null || echo "0")
        if ! ps -p "$pid" > /dev/null 2>&1; then
            log "⚠️  PDCAガーディアン プロセスが停止しています。再起動します..."
            python3 scripts/mcp-unified-manager.py restart pdca_guardian >> "$REPAIR_LOG" 2>&1
            log "✅ PDCAガーディアンを再起動しました"
        else
            log "✅ PDCAガーディアン 稼働中 (PID: $pid)"
        fi
    else
        log "⚠️  PDCAガーディアン PIDファイルなし。起動します..."
        python3 scripts/mcp-unified-manager.py start pdca_guardian >> "$REPAIR_LOG" 2>&1
        log "✅ PDCAガーディアンを起動しました"
    fi
}

# 4. .pdca/rules.json 同期
repair_pdca_rules_sync() {
    log "🔍 .pdca/rules.json 同期確認中..."

    if [ ! -f ".pdca/rules.json" ] || [ "unified_rules.json" -nt ".pdca/rules.json" ]; then
        log "⚠️  .pdca/rules.json が古いか存在しません。同期します..."
        mkdir -p .pdca
        cp unified_rules.json .pdca/rules.json
        log "✅ .pdca/rules.json を同期しました"
    else
        log "✅ .pdca/rules.json 最新"
    fi
}

# メイン処理
main() {
    log "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log "🔧 自動システム修復開始"
    log "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    repair_unified_rules
    repair_tech_auto_adopter
    repair_pdca_rules_sync
    repair_pdca_guardian

    log "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    log "✅ 自動修復完了"
    log "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

main

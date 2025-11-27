#!/bin/bash
################################################################################
# YouTube Data Synchronization Script
# YouTube発見 → キャッシュ → データベース → 翻訳 の全フローを自動化
#
# 使用方法:
#   - 増分取得（デフォルト）: ./scripts/youtube-sync.sh
#   - 全履歴バックフィル: FULL_HISTORY=true ./scripts/youtube-sync.sh
#   - 件数制限付き: FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=1000 ./scripts/youtube-sync.sh
#
# 自動実行内容:
#   1. YouTube Discovery（新着動画取得）
#   2. キャッシュファイル確認
#   3. データベースインポート
#   4. 翻訳実行（説明文・要約を日本語化）← NEW
#   5. AI評価
#   6. 結果確認
################################################################################

set -euo pipefail

# プロジェクトルート
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

# ログ設定
LOG_DIR="$PROJECT_ROOT/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/youtube-sync-$(date +%Y%m%d).log"

# カラー出力
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}❌ $1${NC}" | tee -a "$LOG_FILE"
}

################################################################################
# Step 1: YouTube Discovery実行
################################################################################
log_info "Step 1/4: YouTube Discovery実行中..."

# バックフィルモード判定（環境変数 FULL_HISTORY=true で全履歴取得）
if [ "${FULL_HISTORY:-false}" = "true" ]; then
    log_info "🔄 全履歴バックフィルモードで実行"

    # バックフィル用のPythonスクリプトを直接実行
    if [ -f "$PROJECT_ROOT/src/tech_auto_adopter/discovery/youtube_monitor.py" ]; then
        # 最大件数制限（デフォルト: チャンネルあたり500件、環境変数で調整可能）
        MAX_VIDEOS="${MAX_VIDEOS_PER_CHANNEL:-500}"
        log_info "📊 チャンネルあたり最大 ${MAX_VIDEOS} 件取得"

        # Pythonで backfill_all_channels() を呼び出し
        if python3 -c "
import asyncio
from pathlib import Path
from src.tech_auto_adopter.discovery.youtube_monitor import YouTubeMonitor

async def main():
    monitor = YouTubeMonitor(project_root=Path.cwd())
    discoveries = await monitor.backfill_all_channels(max_videos_per_channel=${MAX_VIDEOS})
    print(f'✅ Backfill completed: {len(discoveries)} videos total')

asyncio.run(main())
" >> "$LOG_FILE" 2>&1; then
            log_success "YouTube 全履歴バックフィル完了"
        else
            log_error "YouTube 全履歴バックフィル失敗"
            exit 1
        fi
    else
        log_error "YouTube monitor スクリプトが見つかりません"
        exit 1
    fi
else
    # 通常モード（増分取得）
    log_info "📅 増分取得モードで実行（過去24時間）"

    if [ -f "$PROJECT_ROOT/scripts/youtube-discovery-wrapper.sh" ]; then
        log_info "YouTube discovery wrapper実行中..."

        if bash "$PROJECT_ROOT/scripts/youtube-discovery-wrapper.sh" >> "$LOG_FILE" 2>&1; then
            log_success "YouTube discovery完了"
        else
            log_error "YouTube discovery失敗 (エラーコード: $?)"
            log_warning "キャッシュデータが存在する場合は続行します"
        fi
    else
        log_warning "youtube-discovery-wrapper.sh が見つかりません"
        log_info "直接Python スクリプトを実行します"

        if [ -f "$PROJECT_ROOT/src/tech_auto_adopter/discovery/youtube_monitor.py" ]; then
            if python3 "$PROJECT_ROOT/src/tech_auto_adopter/discovery/youtube_monitor.py" >> "$LOG_FILE" 2>&1; then
                log_success "YouTube monitor実行完了"
            else
                log_error "YouTube monitor実行失敗"
            fi
        else
            log_error "YouTube monitor スクリプトが見つかりません"
            exit 1
        fi
    fi
fi

################################################################################
# Step 2: キャッシュファイル確認
################################################################################
log_info "Step 2/4: キャッシュファイル確認中..."

CACHE_FILE="$PROJECT_ROOT/.tech_cache/youtube_discoveries.jsonl"

if [ ! -f "$CACHE_FILE" ]; then
    log_error "キャッシュファイルが見つかりません: $CACHE_FILE"
    exit 1
fi

CACHE_COUNT=$(wc -l < "$CACHE_FILE" | tr -d ' ')
log_info "キャッシュデータ: ${CACHE_COUNT}件"

if [ "$CACHE_COUNT" -eq 0 ]; then
    log_warning "キャッシュファイルにデータがありません"
    exit 0
fi

log_success "キャッシュファイル確認完了"

################################################################################
# Step 3: データベースインポート
################################################################################
log_info "Step 3/4: データベースインポート実行中..."

IMPORT_SCRIPT="$PROJECT_ROOT/scripts/import_youtube_to_db.py"

if [ ! -f "$IMPORT_SCRIPT" ]; then
    log_error "インポートスクリプトが見つかりません: $IMPORT_SCRIPT"
    exit 1
fi

# データベースインポート実行
if python3 "$IMPORT_SCRIPT" >> "$LOG_FILE" 2>&1; then
    log_success "データベースインポート完了"
else
    log_error "データベースインポート失敗 (エラーコード: $?)"
    exit 1
fi

################################################################################
# Step 4: 翻訳実行
################################################################################
log_info "Step 4/5: 翻訳実行中..."

TRANSLATE_DESC_SCRIPT="$PROJECT_ROOT/scripts/batch_translate_descriptions.py"
TRANSLATE_SUMMARY_SCRIPT="$PROJECT_ROOT/scripts/batch_translate_missing_summaries.py"

# 説明文翻訳
if [ -f "$TRANSLATE_DESC_SCRIPT" ]; then
    log_info "📝 説明文翻訳を実行中..."
    if python3 "$TRANSLATE_DESC_SCRIPT" --source youtube --limit 100 >> "$LOG_FILE" 2>&1; then
        log_success "説明文翻訳完了"
    else
        log_warning "説明文翻訳で一部エラーが発生しましたが、続行します"
    fi
else
    log_warning "説明文翻訳スクリプトが見つかりません: $TRANSLATE_DESC_SCRIPT"
fi

# 要約生成
if [ -f "$TRANSLATE_SUMMARY_SCRIPT" ]; then
    log_info "📋 要約生成を実行中..."
    if python3 "$TRANSLATE_SUMMARY_SCRIPT" --source youtube --limit 100 >> "$LOG_FILE" 2>&1; then
        log_success "要約生成完了"
    else
        log_warning "要約生成で一部エラーが発生しましたが、続行します"
    fi
else
    log_warning "要約生成スクリプトが見つかりません: $TRANSLATE_SUMMARY_SCRIPT"
fi

################################################################################
# Step 5: AI評価
################################################################################
log_info "Step 5/5: AI評価実行中..."

EVAL_SCRIPT="$PROJECT_ROOT/scripts/evaluate_youtube_videos.py"

if [ ! -f "$EVAL_SCRIPT" ]; then
    log_warning "評価スクリプトが見つかりません: $EVAL_SCRIPT"
    log_info "評価ステップをスキップします"
else
    # 未評価の動画のみ評価（バッチサイズ5）
    if python3 "$EVAL_SCRIPT" --batch-size 5 >> "$LOG_FILE" 2>&1; then
        log_success "AI評価完了"
    else
        log_warning "AI評価で一部エラーが発生しましたが、続行します"
    fi
fi

################################################################################
# Step 6: 結果確認
################################################################################
log_info "結果確認中..."

# データベース確認（sqlite3がインストールされている場合）
if command -v sqlite3 &> /dev/null; then
    DB_FILE="$PROJECT_ROOT/tech_auto_adopter.db"

    if [ -f "$DB_FILE" ]; then
        YOUTUBE_COUNT=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube';" 2>/dev/null || echo "0")
        EVALUATED_COUNT=$(sqlite3 "$DB_FILE" "SELECT COUNT(*) FROM discoveries WHERE source='youtube' AND evaluated_at IS NOT NULL;" 2>/dev/null || echo "0")
        log_success "データベース内YouTube動画数: ${YOUTUBE_COUNT}件（評価済み: ${EVALUATED_COUNT}件）"
    else
        log_warning "データベースファイルが見つかりません: $DB_FILE"
    fi
else
    log_warning "sqlite3コマンドが見つかりません（結果確認スキップ）"
fi

################################################################################
# 完了
################################################################################
log_success "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_success "YouTube同期完了！"
log_success "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
log_info "ログファイル: $LOG_FILE"
log_info "ダッシュボードで確認: http://localhost:8100"
log_success "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

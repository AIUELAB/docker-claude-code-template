#!/bin/bash
#
# 新規リポジトリ発見スクリプト（月次実行）
#
# Phase 15: Continuous Update System
#

set -euo pipefail

# ========================
# 設定
# ========================
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="${PROJECT_ROOT}/logs"
CACHE_DIR="${PROJECT_ROOT}/.tech_cache"
LOG_FILE="${LOG_DIR}/discovery_$(date +%Y%m%d_%H%M%S).log"

# ========================
# ヘルパー関数
# ========================
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*" | tee -a "${LOG_FILE}"
}

error() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $*" | tee -a "${LOG_FILE}" >&2
}

# ========================
# 事前チェック
# ========================
log "======================================"
log "Tech Auto-Adopter: Repository Discovery"
log "======================================"
log "Log: ${LOG_FILE}"
log ""

# ディレクトリ確認
mkdir -p "${LOG_DIR}"
mkdir -p "${CACHE_DIR}"

# Python環境確認
if ! command -v python3 &> /dev/null; then
    error "python3 not found"
    exit 1
fi

# GitHub Token確認
if [ -f "/Users/admin/Documents/key/GITHUB_PAT_key.txt" ]; then
    log "✅ GitHub Token found"
else
    error "GitHub Token not found"
    exit 1
fi

# ========================
# メイン処理
# ========================
log "Starting repository discovery..."

cd "${PROJECT_ROOT}"

python3 - <<'EOF'
import asyncio
import logging
import os
import sys
from pathlib import Path

# プロジェクトルートをPYTHONPATHに追加
sys.path.insert(0, str(Path(__file__).parent))

from src.tech_auto_adopter.evaluator import RepositoryEvaluator
from src.tech_auto_adopter.updater.discovery_engine import DiscoveryEngine
from src.tech_auto_adopter.updater.notification_service import NotificationService

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)


async def main():
    """メイン処理"""
    # 設定読み込み
    token_file = Path("/Users/admin/Documents/key/GITHUB_PAT_key.txt")
    github_token = token_file.read_text().strip()

    slack_webhook_url = os.getenv("SLACK_WEBHOOK_URL")

    # ファイルパス
    existing_repos_file = Path(".tech_cache/phase12_high_quality_analysis.json")
    candidates_file = Path(".tech_cache/discovered_candidates.jsonl")
    approved_file = Path(".tech_cache/auto_approved.json")

    logger.info("=" * 50)
    logger.info("🔍 Repository Discovery Started")
    logger.info("=" * 50)

    try:
        # ========================================
        # 1. Discovery Engine
        # ========================================
        logger.info("\n🚀 Step 1: Discovering new repositories...")

        evaluator = RepositoryEvaluator()
        engine = DiscoveryEngine(
            github_token=github_token,
            evaluator=evaluator,
            existing_repos_file=existing_repos_file,
            candidates_file=candidates_file,
            approved_file=approved_file,
        )

        # 新規発見
        candidates = await engine.discover_new_repositories()

        if not candidates:
            logger.info("ℹ️  No new repositories discovered")
            return 0

        logger.info(f"✅ Discovered {len(candidates)} candidates")

        # ========================================
        # 2. Filter & Classify
        # ========================================
        logger.info("\n📊 Step 2: Filtering and classifying...")

        # スコアフィルタ（30点以上）
        filtered = engine.filter_by_score(candidates, min_score=30.0)

        # 分類（自動承認/レビュー待ち/却下）
        classified = engine.classify_candidates(filtered)

        # ========================================
        # 3. Save Results
        # ========================================
        logger.info("\n💾 Step 3: Saving results...")

        # すべての候補を保存
        engine.save_candidates(filtered)

        # 自動承認を保存
        if classified["auto_approved"]:
            engine.save_approved(classified["auto_approved"])

        # ========================================
        # 4. Notification
        # ========================================
        logger.info("\n📢 Step 4: Sending notifications...")

        notification_service = NotificationService(
            slack_webhook_url=slack_webhook_url,
        )

        # 発見候補を辞書に変換
        auto_approved_dict = [
            {
                "repository": c.repository,
                "score": c.score,
                "reason": c.reason,
                "discovered_at": c.discovered_at,
            }
            for c in classified["auto_approved"]
        ]

        review_needed_dict = [
            {
                "repository": c.repository,
                "score": c.score,
                "reason": c.reason,
                "discovered_at": c.discovered_at,
            }
            for c in classified["review_needed"]
        ]

        notification_service.notify_discoveries(auto_approved_dict, review_needed_dict)

        logger.info("\n" + "=" * 50)
        logger.info("✅ Repository Discovery Completed Successfully")
        logger.info("=" * 50)
        logger.info(f"📊 Summary:")
        logger.info(f"   - Total discovered: {len(candidates)}")
        logger.info(f"   - Score >= 30: {len(filtered)}")
        logger.info(f"   - Auto-approved: {len(classified['auto_approved'])}")
        logger.info(f"   - Review needed: {len(classified['review_needed'])}")
        logger.info(f"   - Rejected: {len(classified['rejected'])}")

        return 0

    except Exception as e:
        logger.error(f"\n❌ Discovery failed: {e}", exc_info=True)

        # エラー通知
        if slack_webhook_url:
            notification_service = NotificationService(slack_webhook_url=slack_webhook_url)
            notification_service.notify_error(f"Repository discovery failed: {e}")

        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
EOF

EXIT_CODE=$?

if [ ${EXIT_CODE} -eq 0 ]; then
    log ""
    log "✅ Discovery completed successfully"
else
    error "Discovery failed with exit code ${EXIT_CODE}"
fi

log "======================================"

exit ${EXIT_CODE}

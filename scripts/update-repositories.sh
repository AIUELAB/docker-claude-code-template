#!/bin/bash
#
# リポジトリ情報更新スクリプト（週次実行）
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
SCRIPT_NAME="update_repositories.py"
LOG_FILE="${LOG_DIR}/update_$(date +%Y%m%d_%H%M%S).log"

# デフォルト値
MODE="${1:-weekly}"
NOTIFY="${2:-slack}"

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
log "Tech Auto-Adopter: Repository Update"
log "======================================"
log "Mode: ${MODE}"
log "Notify: ${NOTIFY}"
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
log "Starting repository update..."

cd "${PROJECT_ROOT}"

python3 - <<'EOF'
import asyncio
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをPYTHONPATHに追加
sys.path.insert(0, str(Path(__file__).parent))

from src.tech_auto_adopter.updater.github_updater import GitHubUpdater
from src.tech_auto_adopter.updater.change_tracker import ChangeTracker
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
    cache_file = Path(".tech_cache/phase12_high_quality_analysis.json")
    history_file = Path(".tech_cache/update_history.jsonl")
    snapshot_file = Path(f".tech_cache/repositories_snapshot_{datetime.now().strftime('%Y%m%d')}.json")

    logger.info("=" * 50)
    logger.info("🚀 Repository Update Started")
    logger.info("=" * 50)

    try:
        # ========================================
        # 1. GitHub API Updater
        # ========================================
        logger.info("\n📡 Step 1: Fetching latest repository data...")

        updater = GitHubUpdater(github_token, max_concurrent=10)
        repositories = await updater.update_from_cache(cache_file)

        if not repositories:
            logger.error("❌ No repositories updated")
            return 1

        logger.info(f"✅ Updated {len(repositories)} repositories")

        # スナップショット保存
        updater.save_snapshot(repositories, snapshot_file)

        # ========================================
        # 2. Change Tracker
        # ========================================
        logger.info("\n🔍 Step 2: Detecting changes...")

        # 前回のスナップショットを読み込み
        import json
        from glob import glob

        previous_snapshots = sorted(glob(str(Path(".tech_cache/repositories_snapshot_*.json"))))

        if len(previous_snapshots) >= 2:
            # 前回スナップショット
            with open(previous_snapshots[-2], "r") as f:
                previous_data = json.load(f)
                old_repositories = previous_data.get("repositories", [])

            # 新しいスナップショット
            new_repositories = [
                {
                    "title": repo.title,
                    "stars": repo.stars,
                    "forks": repo.forks,
                    "updated_at": repo.updated_at,
                    "description": repo.description,
                    "language": repo.language,
                    "open_issues": repo.open_issues,
                    "watchers": repo.watchers,
                    "archived": repo.archived,
                }
                for repo in repositories
            ]

            tracker = ChangeTracker(history_file)
            repo_changes = tracker.track_batch(old_repositories, new_repositories)

            if repo_changes:
                logger.info(f"✅ Detected {len(repo_changes)} repository changes")
                tracker.save_history(repo_changes)
            else:
                logger.info("ℹ️  No changes detected")
        else:
            logger.info("ℹ️  First run, no previous snapshot to compare")
            repo_changes = []

        # ========================================
        # 3. Notification
        # ========================================
        if repo_changes:
            logger.info("\n📢 Step 3: Sending notifications...")

            notification_service = NotificationService(
                slack_webhook_url=slack_webhook_url,
            )

            # 変化を辞書に変換
            changes_dict = [
                {
                    "repository": rc.repository,
                    "total_severity": rc.total_severity,
                    "changes": [
                        {
                            "field": c.field,
                            "old_value": c.old_value,
                            "new_value": c.new_value,
                            "diff": c.diff,
                            "severity": c.severity,
                            "reason": c.reason,
                        }
                        for c in rc.changes
                    ],
                }
                for rc in repo_changes
            ]

            notification_service.notify_changes(changes_dict)
            logger.info("✅ Notifications sent")

        logger.info("\n" + "=" * 50)
        logger.info("✅ Repository Update Completed Successfully")
        logger.info("=" * 50)
        logger.info(f"📊 Summary:")
        logger.info(f"   - Repositories updated: {len(repositories)}")
        logger.info(f"   - Changes detected: {len(repo_changes)}")
        logger.info(f"   - Snapshot saved: {snapshot_file.name}")

        return 0

    except Exception as e:
        logger.error(f"\n❌ Update failed: {e}", exc_info=True)

        # エラー通知
        if slack_webhook_url:
            notification_service = NotificationService(slack_webhook_url=slack_webhook_url)
            notification_service.notify_error(f"Repository update failed: {e}")

        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
EOF

EXIT_CODE=$?

if [ ${EXIT_CODE} -eq 0 ]; then
    log ""
    log "✅ Update completed successfully"
else
    error "Update failed with exit code ${EXIT_CODE}"
fi

log "======================================"

exit ${EXIT_CODE}

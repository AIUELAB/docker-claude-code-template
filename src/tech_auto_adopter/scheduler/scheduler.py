#!/usr/bin/env python3
"""
Tech Auto-Adopter - APScheduler統合スケジューラー
毎日9:00 AMに技術発見を自動実行
"""

import asyncio
import logging
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent.parent
import sys

sys.path.insert(0, str(project_root))

from src.tech_auto_adopter.cli.discover import discover_daily

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class TechDiscoveryScheduler:
    """技術発見スケジューラー"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._setup_jobs()

    def _setup_jobs(self):
        """スケジュールジョブの設定"""

        # 毎日9:00 AMに実行
        self.scheduler.add_job(
            self._run_daily_discovery,
            trigger=CronTrigger(hour=9, minute=0),
            id="daily_discovery",
            name="Daily Tech Discovery",
            replace_existing=True,
        )

        logger.info("Scheduled job: Daily Discovery at 9:00 AM")

    async def _run_daily_discovery(self):
        """毎日の技術発見実行"""
        logger.info("=== Starting scheduled daily discovery ===")

        try:
            count = await discover_daily()
            logger.info(f"Daily discovery completed: {count} technologies saved")
        except Exception as e:
            logger.error(f"Daily discovery failed: {e}", exc_info=True)

    def start(self):
        """スケジューラー起動"""
        logger.info("Starting Tech Discovery Scheduler...")
        self.scheduler.start()
        logger.info("Scheduler started successfully")

        # Print next run times
        for job in self.scheduler.get_jobs():
            next_run = job.next_run_time
            logger.info(f"Next run: {job.name} at {next_run}")

    def shutdown(self):
        """スケジューラー停止"""
        logger.info("Shutting down scheduler...")
        self.scheduler.shutdown()


async def main():
    """メインエントリーポイント"""
    scheduler = TechDiscoveryScheduler()

    try:
        scheduler.start()

        # Keep running
        logger.info("Scheduler is running. Press Ctrl+C to exit.")
        while True:
            await asyncio.sleep(3600)  # 1時間ごとにチェック

    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
        scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())

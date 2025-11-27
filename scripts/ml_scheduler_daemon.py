#!/usr/bin/env python3
"""
ML Scheduler Daemon

ML自動再学習スケジューラーをデーモンとして実行

Usage:
    python3 scripts/ml_scheduler_daemon.py
    python3 scripts/ml_scheduler_daemon.py --config scheduler_config.json
"""

import argparse
import json
import logging
import signal
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.unified_analytics.ml.scheduler import MLScheduler, create_default_scheduler

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(project_root / 'logs' / 'ml_scheduler.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class SchedulerDaemon:
    """スケジューラーデーモン"""

    def __init__(self, scheduler: MLScheduler) -> None:
        self.scheduler = scheduler
        self.running = False

    def start(self, check_interval: int = 3600) -> None:
        """デーモン起動"""
        logger.info("Starting ML Scheduler Daemon")
        logger.info(f"Check interval: {check_interval} seconds")

        # シグナルハンドラー設定
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        self.running = True

        try:
            # 継続実行
            self.scheduler.run_continuously(check_interval_seconds=check_interval)
        except Exception as e:
            logger.error(f"Daemon error: {e}")
            raise
        finally:
            self.stop()

    def stop(self) -> None:
        """デーモン停止"""
        if self.running:
            logger.info("Stopping ML Scheduler Daemon")
            self.running = False

            # 統計表示
            stats = self.scheduler.get_statistics()
            logger.info(f"Final statistics: {json.dumps(stats, indent=2)}")

    def _signal_handler(self, signum, frame) -> None:
        """シグナルハンドラー"""
        logger.info(f"Received signal {signum}")
        self.stop()
        sys.exit(0)


def main() -> None:
    """メインエントリーポイント"""
    parser = argparse.ArgumentParser(description="ML Scheduler Daemon")
    parser.add_argument(
        "--project-root",
        type=str,
        default=".",
        help="Project root directory (default: current directory)"
    )
    parser.add_argument(
        "--check-interval",
        type=int,
        default=3600,
        help="Check interval in seconds (default: 3600)"
    )
    parser.add_argument(
        "--config",
        type=str,
        help="Configuration file path (JSON)"
    )

    args = parser.parse_args()

    # ログディレクトリ作成
    (Path(args.project_root) / 'logs').mkdir(parents=True, exist_ok=True)

    # スケジューラー作成
    scheduler = create_default_scheduler(project_root=args.project_root)

    # 設定ファイル読み込み（オプション）
    if args.config:
        try:
            with open(args.config) as f:
                json.load(f)
                logger.info(f"Loaded configuration from {args.config}")
                # TODO: 設定適用
        except Exception as e:
            logger.warning(f"Failed to load config: {e}")

    # デーモン起動
    daemon = SchedulerDaemon(scheduler)
    daemon.start(check_interval=args.check_interval)


if __name__ == "__main__":
    main()

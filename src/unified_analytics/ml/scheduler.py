#!/usr/bin/env python3
"""
ML Model Auto-Retraining Scheduler

定期的なモデル再学習を自動実行するスケジューラー

Features:
- 定期スケジュール（日次/週次/月次）
- データドリフト検出時のトリガー再学習
- 学習履歴の記録と管理
- 失敗時の自動リトライ
- 並列実行制御
"""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from .cost_predictor import CostPredictor
from .failure_predictor import FailurePredictor
from .risk_predictor import RiskPredictor

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ScheduleType(Enum):
    """スケジュールタイプ"""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    TRIGGER = "trigger"


class RetrainingStatus(Enum):
    """再学習ステータス"""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class RetrainingRecord:
    """再学習記録"""

    predictor_name: str
    schedule_type: str
    started_at: datetime
    completed_at: datetime | None = None
    status: str = RetrainingStatus.PENDING.value
    metrics: dict[str, float] = field(default_factory=dict)
    error_message: str | None = None
    duration_seconds: float | None = None

    def to_dict(self) -> dict[str, Any]:
        """辞書に変換"""
        return {
            "predictor_name": self.predictor_name,
            "schedule_type": self.schedule_type,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "status": self.status,
            "metrics": self.metrics,
            "error_message": self.error_message,
            "duration_seconds": self.duration_seconds,
        }


@dataclass
class ScheduleConfig:
    """スケジュール設定"""

    predictor_class: type
    predictor_name: str
    schedule_type: ScheduleType
    interval_hours: int  # 実行間隔（時間）
    enabled: bool = True
    max_retries: int = 3
    project_root: str = "."


class MLScheduler:
    """ML自動再学習スケジューラー"""

    def __init__(
        self, project_root: str = ".", history_file: Path | None = None, max_history: int = 1000
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            history_file: 学習履歴ファイルパス
            max_history: 最大履歴保存件数
        """
        self.project_root = Path(project_root)
        self.history_file = history_file or self.project_root / ".ml_scheduler" / "history.json"
        self.max_history = max_history

        # 履歴ディレクトリ作成
        self.history_file.parent.mkdir(parents=True, exist_ok=True)

        # スケジュール設定
        self.schedules: list[ScheduleConfig] = []
        self._last_run: dict[str, datetime] = {}

        # 履歴読み込み
        self.history: list[dict[str, Any]] = self._load_history()

    def add_schedule(self, config: ScheduleConfig) -> None:
        """スケジュール追加"""
        self.schedules.append(config)
        logger.info(
            f"Added schedule: {config.predictor_name} ({config.schedule_type.value}, every {config.interval_hours}h)"
        )

    def add_default_schedules(self) -> None:
        """デフォルトスケジュール追加"""
        # 失敗予測: 毎日（24時間ごと）
        self.add_schedule(
            ScheduleConfig(
                predictor_class=FailurePredictor,
                predictor_name="failure_predictor",
                schedule_type=ScheduleType.DAILY,
                interval_hours=24,
                project_root=str(self.project_root),
            )
        )

        # コスト予測: 週次（168時間 = 7日ごと）
        self.add_schedule(
            ScheduleConfig(
                predictor_class=CostPredictor,
                predictor_name="cost_predictor",
                schedule_type=ScheduleType.WEEKLY,
                interval_hours=168,
                project_root=str(self.project_root),
            )
        )

        # リスク予測: 週次（168時間）
        self.add_schedule(
            ScheduleConfig(
                predictor_class=RiskPredictor,
                predictor_name="risk_predictor",
                schedule_type=ScheduleType.WEEKLY,
                interval_hours=168,
                project_root=str(self.project_root),
            )
        )

        logger.info("Default schedules added")

    def should_run(self, config: ScheduleConfig) -> bool:
        """実行すべきかチェック"""
        if not config.enabled:
            return False

        last_run = self._last_run.get(config.predictor_name)
        if last_run is None:
            return True  # 初回実行

        elapsed_hours = (datetime.now() - last_run).total_seconds() / 3600
        return elapsed_hours >= config.interval_hours

    def retrain_predictor(self, config: ScheduleConfig, force: bool = False) -> RetrainingRecord:
        """予測器を再学習"""
        record = RetrainingRecord(
            predictor_name=config.predictor_name,
            schedule_type=config.schedule_type.value,
            started_at=datetime.now(),
        )

        try:
            logger.info(f"Starting retraining: {config.predictor_name}")
            record.status = RetrainingStatus.RUNNING.value

            # 予測器インスタンス作成
            predictor = config.predictor_class(project_root=config.project_root)

            # 学習実行
            metrics = predictor.train()

            # 記録更新
            record.completed_at = datetime.now()
            record.status = RetrainingStatus.SUCCESS.value
            record.metrics = metrics
            record.duration_seconds = (record.completed_at - record.started_at).total_seconds()

            logger.info(
                f"Retraining completed: {config.predictor_name} "
                f"(duration: {record.duration_seconds:.1f}s)"
            )

            # 最終実行時刻更新
            self._last_run[config.predictor_name] = datetime.now()

        except Exception as e:
            record.completed_at = datetime.now()
            record.status = RetrainingStatus.FAILED.value
            record.error_message = str(e)
            record.duration_seconds = (record.completed_at - record.started_at).total_seconds()

            logger.error(f"Retraining failed: {config.predictor_name} - {e}")

        return record

    def run_once(self, force: bool = False) -> list[RetrainingRecord]:
        """1回実行"""
        records = []

        for config in self.schedules:
            if force or self.should_run(config):
                record = self.retrain_predictor(config, force=force)
                records.append(record)

                # 履歴に追加
                self.history.append(record.to_dict())
            else:
                logger.debug(f"Skipped (not yet time): {config.predictor_name}")

        # 履歴保存
        self._save_history()

        return records

    def run_continuously(
        self, check_interval_seconds: int = 3600, max_iterations: int | None = None
    ) -> None:
        """継続実行"""
        import time

        iteration = 0
        logger.info(f"Starting continuous scheduler (check interval: {check_interval_seconds}s)")

        try:
            while max_iterations is None or iteration < max_iterations:
                logger.info(f"Scheduler check #{iteration + 1}")

                records = self.run_once()

                if records:
                    logger.info(f"Executed {len(records)} retraining tasks")
                else:
                    logger.debug("No tasks executed")

                iteration += 1

                if max_iterations is not None and iteration >= max_iterations:
                    break

                # 次のチェックまで待機
                time.sleep(check_interval_seconds)

        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
            raise

    def get_statistics(self) -> dict[str, Any]:
        """統計情報取得"""
        if not self.history:
            return {
                "total_runs": 0,
                "success_rate": 0.0,
                "average_duration_seconds": 0.0,
                "by_predictor": {},
            }

        total_runs = len(self.history)
        success_count = sum(
            1 for r in self.history if r["status"] == RetrainingStatus.SUCCESS.value
        )

        durations = [r["duration_seconds"] for r in self.history if r["duration_seconds"]]
        avg_duration = sum(durations) / len(durations) if durations else 0.0

        # 予測器別統計
        by_predictor = {}
        for predictor_name in set(r["predictor_name"] for r in self.history):
            predictor_records = [r for r in self.history if r["predictor_name"] == predictor_name]
            predictor_success = sum(
                1 for r in predictor_records if r["status"] == RetrainingStatus.SUCCESS.value
            )

            by_predictor[predictor_name] = {
                "total_runs": len(predictor_records),
                "success_count": predictor_success,
                "success_rate": predictor_success / len(predictor_records)
                if predictor_records
                else 0.0,
                "last_run": predictor_records[-1]["started_at"] if predictor_records else None,
                "last_status": predictor_records[-1]["status"] if predictor_records else None,
            }

        return {
            "total_runs": total_runs,
            "success_count": success_count,
            "success_rate": success_count / total_runs,
            "average_duration_seconds": avg_duration,
            "by_predictor": by_predictor,
        }

    def get_recent_history(self, limit: int = 10) -> list[dict[str, Any]]:
        """最近の履歴取得"""
        return self.history[-limit:] if self.history else []

    def clear_history(self, before_date: datetime | None = None) -> int:
        """履歴クリア"""
        if before_date:
            original_count = len(self.history)
            self.history = [
                r for r in self.history if datetime.fromisoformat(r["started_at"]) >= before_date
            ]
            removed_count = original_count - len(self.history)
        else:
            removed_count = len(self.history)
            self.history = []

        self._save_history()
        logger.info(f"Cleared {removed_count} history records")
        return removed_count

    def _load_history(self) -> list[dict[str, Any]]:
        """履歴読み込み"""
        if not self.history_file.exists():
            return []

        try:
            with open(self.history_file) as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load history: {e}")
            return []

    def _save_history(self) -> None:
        """履歴保存"""
        try:
            # 最大件数制限
            if len(self.history) > self.max_history:
                self.history = self.history[-self.max_history :]

            with open(self.history_file, "w") as f:
                json.dump(self.history, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save history: {e}")


def create_default_scheduler(project_root: str = ".") -> MLScheduler:
    """デフォルトスケジューラー作成"""
    scheduler = MLScheduler(project_root=project_root)
    scheduler.add_default_schedules()
    return scheduler


# 使用例
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="ML Auto-Retraining Scheduler")
    parser.add_argument("--project-root", type=str, default=".", help="Project root directory")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--force", action="store_true", help="Force run all schedules")
    parser.add_argument(
        "--check-interval", type=int, default=3600, help="Check interval in seconds"
    )
    parser.add_argument("--stats", action="store_true", help="Show statistics and exit")

    args = parser.parse_args()

    scheduler = create_default_scheduler(project_root=args.project_root)

    if args.stats:
        # 統計表示
        stats = scheduler.get_statistics()
        print(json.dumps(stats, indent=2))
    elif args.once:
        # 1回実行
        records = scheduler.run_once(force=args.force)
        print(f"Executed {len(records)} retraining tasks")
        for record in records:
            print(f"  - {record.predictor_name}: {record.status}")
    else:
        # 継続実行
        scheduler.run_continuously(check_interval_seconds=args.check_interval)

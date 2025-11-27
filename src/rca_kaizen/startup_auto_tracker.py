#!/usr/bin/env python3
"""
RCA-Kaizen Loop - 起動時自動追跡システム
Startup Auto Tracker for RCA-Kaizen Loop

起動時の問題を自動的に検出してRCA-Kaizenデータベースに記録
"""

import logging
from pathlib import Path

from .startup_issue_tracker import get_tracker

logger = logging.getLogger(__name__)


class StartupAutoTracker:
    """起動時自動追跡システム"""

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.tracker = get_tracker(str(project_root))

    def track_port_conflict(
        self,
        service_name: str,
        port: int,
        existing_pid: int | None = None,
        resolution: str | None = None,
    ) -> None:
        """
        ポート競合を記録

        Args:
            service_name: サービス名
            port: ポート番号
            existing_pid: 既存プロセスID
            resolution: 解決方法
        """
        description = f"Port {port} is already in use"
        if existing_pid:
            description += f" by process {existing_pid}"

        metadata = {"port": port, "existing_pid": existing_pid}

        self.tracker.record_issue(
            issue_type="port_conflict",
            service_name=service_name,
            description=description,
            severity="WARNING",
            resolution=resolution or "Automatic port re-allocation",
            metadata=metadata,
        )

        logger.info(f"Tracked port conflict for {service_name} on port {port}")

    def track_service_failure(
        self,
        service_name: str,
        error_message: str,
        exit_code: int | None = None,
        resolution: str | None = None,
    ) -> None:
        """
        サービス起動失敗を記録

        Args:
            service_name: サービス名
            error_message: エラーメッセージ
            exit_code: 終了コード
            resolution: 解決方法
        """
        description = f"Service failed to start: {error_message}"
        if exit_code is not None:
            description += f" (exit code: {exit_code})"

        metadata = {"error_message": error_message, "exit_code": exit_code}

        self.tracker.record_issue(
            issue_type="service_failure",
            service_name=service_name,
            description=description,
            severity="ERROR",
            resolution=resolution,
            metadata=metadata,
        )

        logger.error(f"Tracked service failure for {service_name}: {error_message}")

    def track_dependency_error(
        self,
        service_name: str,
        missing_dependencies: list[str],
        resolution: str | None = None,
    ) -> None:
        """
        依存関係エラーを記録

        Args:
            service_name: サービス名
            missing_dependencies: 不足している依存関係のリスト
            resolution: 解決方法
        """
        deps_str = ", ".join(missing_dependencies)
        description = f"Missing dependencies: {deps_str}"

        metadata = {"missing_dependencies": missing_dependencies}

        self.tracker.record_issue(
            issue_type="dependency_error",
            service_name=service_name,
            description=description,
            severity="ERROR",
            resolution=resolution or "Start dependencies first",
            metadata=metadata,
        )

        logger.error(f"Tracked dependency error for {service_name}: {deps_str}")

    def track_health_check_failure(
        self,
        service_name: str,
        check_type: str,
        reason: str,
        resolution: str | None = None,
    ) -> None:
        """
        ヘルスチェック失敗を記録

        Args:
            service_name: サービス名
            check_type: チェックタイプ (http, tcp, etc.)
            reason: 失敗理由
            resolution: 解決方法
        """
        description = f"Health check failed ({check_type}): {reason}"

        metadata = {"check_type": check_type, "reason": reason}

        self.tracker.record_issue(
            issue_type="health_check_failure",
            service_name=service_name,
            description=description,
            severity="WARNING",
            resolution=resolution or "Service restart with extended timeout",
            metadata=metadata,
        )

        logger.warning(f"Tracked health check failure for {service_name}: {reason}")

    def track_auto_recovery(
        self, service_name: str, issue_type: str, recovery_action: str, success: bool
    ) -> None:
        """
        自動復旧アクションを記録

        Args:
            service_name: サービス名
            issue_type: 問題タイプ
            recovery_action: 復旧アクション
            success: 成功したか
        """
        description = f"Auto-recovery action: {recovery_action}"
        severity = "INFO" if success else "WARNING"
        resolution = recovery_action if success else None

        metadata = {"recovery_action": recovery_action, "success": success}

        self.tracker.record_issue(
            issue_type=f"auto_recovery_{issue_type}",
            service_name=service_name,
            description=description,
            severity=severity,
            resolution=resolution,
            metadata=metadata,
        )

        status = "succeeded" if success else "failed"
        logger.info(f"Tracked auto-recovery for {service_name}: {status}")

    def check_for_recurring_issues(self, service_name: str) -> dict[str, bool]:
        """
        繰り返し発生する問題をチェック

        Args:
            service_name: サービス名

        Returns:
            問題タイプごとの繰り返し判定結果
        """
        issue_types = [
            "port_conflict",
            "service_failure",
            "dependency_error",
            "health_check_failure",
        ]

        results = {}
        for issue_type in issue_types:
            is_recurring = self.tracker.check_recurring_issue(issue_type, service_name, threshold=3)
            results[issue_type] = is_recurring

            if is_recurring:
                logger.warning(f"Recurring issue detected: {issue_type} for {service_name}")

        return results

    def get_suggested_actions(self, service_name: str, issue_type: str) -> list[str]:
        """
        推奨アクションを取得

        Args:
            service_name: サービス名
            issue_type: 問題タイプ

        Returns:
            推奨アクションのリスト
        """
        suggestions = self.tracker.get_suggested_resolutions(issue_type, service_name)

        if suggestions:
            logger.info(
                f"Found {len(suggestions)} suggested actions for " f"{issue_type} in {service_name}"
            )

        return suggestions

    def generate_report(self) -> str:
        """
        レポートを生成

        Returns:
            レポート文字列
        """
        return self.tracker.generate_startup_report()

    def cleanup_old_data(self, days: int = 30) -> None:
        """
        古いデータをクリーンアップ

        Args:
            days: 保持する日数
        """
        self.tracker.cleanup_old_issues(days)
        logger.info(f"Cleaned up startup issues older than {days} days")


# グローバルインスタンス
_auto_tracker = None


def get_auto_tracker(project_root: str = ".") -> StartupAutoTracker:
    """
    グローバル自動トラッカーインスタンスを取得

    Args:
        project_root: プロジェクトルート

    Returns:
        StartupAutoTracker
    """
    global _auto_tracker
    if _auto_tracker is None:
        _auto_tracker = StartupAutoTracker(project_root)
    return _auto_tracker

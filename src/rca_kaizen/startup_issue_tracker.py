#!/usr/bin/env python3
"""
RCA-Kaizen Loop - 起動時問題追跡システム
Startup Issue Tracker for RCA-Kaizen Loop

起動時に発生した問題を記録し、学習データベースに蓄積して再発を防止

UnifiedFailureDatabase統合版 - Phase 1 Week 2
"""

import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# UnifiedFailureDatabase統合
try:
    from ..unified_systems import (
        ResolutionStatus,
        create_rca_adapter,
        get_database,
    )

    UNIFIED_DB_AVAILABLE = True
except ImportError:
    logger.warning("UnifiedFailureDatabase not available - using local storage only")
    UNIFIED_DB_AVAILABLE = False


class StartupIssue:
    """起動時問題の記録"""

    def __init__(
        self,
        issue_type: str,
        service_name: str,
        description: str,
        severity: str = "WARNING",
        resolution: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        self.timestamp = datetime.now().isoformat()
        self.issue_type = issue_type  # "port_conflict", "service_failure", "dependency_error"
        self.service_name = service_name
        self.description = description
        self.severity = severity  # "INFO", "WARNING", "ERROR", "CRITICAL"
        self.resolution = resolution  # 解決方法
        self.metadata = metadata or {}

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            "timestamp": self.timestamp,
            "issue_type": self.issue_type,
            "service_name": self.service_name,
            "description": self.description,
            "severity": self.severity,
            "resolution": self.resolution,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StartupIssue":
        """辞書から復元"""
        issue = cls(
            issue_type=data["issue_type"],
            service_name=data["service_name"],
            description=data["description"],
            severity=data.get("severity", "WARNING"),
            resolution=data.get("resolution"),
            metadata=data.get("metadata", {}),
        )
        issue.timestamp = data.get("timestamp", datetime.now().isoformat())
        return issue


class StartupIssueTracker:
    """起動時問題追跡システム（UnifiedFailureDatabase統合版）"""

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.rca_dir = self.project_root / ".rca_kaizen"
        self.rca_dir.mkdir(exist_ok=True)

        self.issue_db_path = self.rca_dir / "startup_issues.json"
        self.pattern_db_path = self.rca_dir / "issue_patterns.json"
        self.resolution_db_path = self.rca_dir / "resolutions.json"

        # データベースを読み込み（後方互換性のため維持）
        self.issues = self._load_issues()
        self.patterns = self._load_patterns()
        self.resolutions = self._load_resolutions()

        # UnifiedFailureDatabase統合
        self.unified_db = None
        self.unified_adapter = None
        if UNIFIED_DB_AVAILABLE:
            try:
                self.unified_db = get_database(str(self.project_root / ".unified_db"))
                self.unified_adapter = create_rca_adapter(self.unified_db)
                logger.info("✅ UnifiedFailureDatabase integration enabled for RCA-Kaizen")
            except Exception as e:
                logger.warning(f"Failed to initialize UnifiedFailureDatabase: {e}")

    def _load_issues(self) -> list[StartupIssue]:
        """問題データベースを読み込み"""
        if not self.issue_db_path.exists():
            return []

        try:
            with open(self.issue_db_path, encoding="utf-8") as f:
                data = json.load(f)
                return [StartupIssue.from_dict(issue) for issue in data]
        except Exception as e:
            logger.error(f"Failed to load issue database: {e}")
            return []

    def _load_patterns(self) -> dict:
        """パターンデータベースを読み込み"""
        if not self.pattern_db_path.exists():
            return {}

        try:
            with open(self.pattern_db_path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load pattern database: {e}")
            return {}

    def _load_resolutions(self) -> dict:
        """解決策データベースを読み込み"""
        if not self.resolution_db_path.exists():
            return {
                "port_conflict": [
                    "既存プロセスを停止してから起動",
                    "代替ポートを自動割り当て",
                    "ポートレジストリをクリーンアップ",
                ],
                "service_failure": [
                    "依存関係を確認して順次起動",
                    "設定ファイルを検証",
                    "ログを確認してエラー原因を特定",
                ],
                "dependency_error": [
                    "依存サービスを先に起動",
                    "依存関係グラフを確認",
                    "循環依存をチェック",
                ],
            }

        try:
            with open(self.resolution_db_path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load resolution database: {e}")
            return {}

    def _save_issues(self) -> None:
        """問題データベースを保存"""
        try:
            with open(self.issue_db_path, "w", encoding="utf-8") as f:
                data = [issue.to_dict() for issue in self.issues]
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save issue database: {e}")

    def _save_patterns(self) -> None:
        """パターンデータベースを保存"""
        try:
            with open(self.pattern_db_path, "w", encoding="utf-8") as f:
                json.dump(self.patterns, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save pattern database: {e}")

    def record_issue(
        self,
        issue_type: str,
        service_name: str,
        description: str,
        severity: str = "WARNING",
        resolution: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        """
        問題を記録（UnifiedFailureDatabase統合版）

        Dual-write strategy:
        1. Write to legacy startup_issues.json (existing functionality)
        2. Write to UnifiedFailureDatabase (new functionality)

        Args:
            issue_type: 問題タイプ
            service_name: サービス名
            description: 説明
            severity: 重要度
            resolution: 解決方法
            metadata: メタデータ
        """
        # Phase 1: Existing functionality (maintained for backward compatibility)
        issue = StartupIssue(
            issue_type=issue_type,
            service_name=service_name,
            description=description,
            severity=severity,
            resolution=resolution,
            metadata=metadata,
        )

        self.issues.append(issue)
        self._save_issues()

        # パターン学習
        self._learn_pattern(issue)

        logger.info(
            f"Recorded startup issue: {issue_type} for {service_name} " f"(severity: {severity})"
        )

        # Phase 2: NEW - Write to UnifiedFailureDatabase via adapter
        if self.unified_adapter:
            try:
                failure_id = self.unified_adapter.record_startup_issue(
                    issue_type=issue_type,
                    service_name=service_name,
                    description=description,
                    severity=severity,
                    resolution=resolution,
                    metadata=metadata or {},
                )
                logger.debug(f"📊 Recorded in UnifiedFailureDatabase: {failure_id}")

            except Exception as e:
                logger.warning(f"Failed to record in UnifiedFailureDatabase: {e}")
                # Continue execution - UnifiedDB failure should not break existing functionality

    def _learn_pattern(self, issue: StartupIssue) -> None:
        """
        問題パターンを学習

        Args:
            issue: 問題
        """
        pattern_key = f"{issue.issue_type}:{issue.service_name}"

        if pattern_key not in self.patterns:
            self.patterns[pattern_key] = {
                "count": 0,
                "last_seen": None,
                "resolutions": [],
            }

        self.patterns[pattern_key]["count"] += 1
        self.patterns[pattern_key]["last_seen"] = issue.timestamp

        if issue.resolution:
            if issue.resolution not in self.patterns[pattern_key]["resolutions"]:
                self.patterns[pattern_key]["resolutions"].append(issue.resolution)

        self._save_patterns()

    def get_suggested_resolutions(
        self, issue_type: str, service_name: str | None = None
    ) -> list[str]:
        """
        推奨される解決策を取得（UnifiedFailureDatabase統合版）

        Queries both legacy patterns and UnifiedFailureDatabase
        for comprehensive cross-system resolution suggestions.

        Args:
            issue_type: 問題タイプ
            service_name: サービス名（オプション）

        Returns:
            解決策のリスト
        """
        suggestions = []

        # Phase 1: Legacy system suggestions
        # サービス固有のパターンから学習した解決策
        if service_name:
            pattern_key = f"{issue_type}:{service_name}"
            if pattern_key in self.patterns:
                suggestions.extend(self.patterns[pattern_key].get("resolutions", []))

        # 一般的な解決策
        if issue_type in self.resolutions:
            suggestions.extend(self.resolutions[issue_type])

        # Phase 2: Query UnifiedFailureDatabase for cross-system resolutions
        if self.unified_db:
            try:
                # Query failures of this type from all systems
                from datetime import timedelta

                recent_failures = self.unified_db.query_failures(
                    failure_type=issue_type,
                    resolution_status=ResolutionStatus.RESOLVED,
                    start_time=datetime.now() - timedelta(days=90),
                    limit=20,
                )

                for failure in recent_failures:
                    if failure.resolution_details:
                        resolution_text = f"[{failure.source.value}] {failure.resolution_details}"
                        if resolution_text not in suggestions:
                            suggestions.append(resolution_text)

                # Service-specific failures
                if service_name:
                    service_failures = self.unified_db.query_failures(
                        tags=[f"service:{service_name}"],
                        resolution_status=ResolutionStatus.RESOLVED,
                        limit=10,
                    )

                    for failure in service_failures:
                        if failure.resolution_details:
                            resolution_text = (
                                f"[{failure.source.value}] {failure.resolution_details}"
                            )
                            if resolution_text not in suggestions:
                                suggestions.append(resolution_text)

            except Exception as e:
                logger.debug(f"UnifiedDB query failed (non-critical): {e}")

        # 重複を削除
        return list(dict.fromkeys(suggestions))

    def check_recurring_issue(self, issue_type: str, service_name: str, threshold: int = 3) -> bool:
        """
        繰り返し発生する問題かチェック

        Args:
            issue_type: 問題タイプ
            service_name: サービス名
            threshold: 繰り返し判定の閾値

        Returns:
            繰り返し発生している場合True
        """
        pattern_key = f"{issue_type}:{service_name}"

        if pattern_key in self.patterns:
            count = self.patterns[pattern_key]["count"]
            if count >= threshold:
                logger.warning(f"Recurring issue detected: {pattern_key} " f"(count: {count})")
                return True

        return False

    def generate_startup_report(self) -> str:
        """
        起動レポートを生成

        Returns:
            起動レポート
        """
        if not self.issues:
            return "✅ 起動時の問題はありません"

        # 最新10件の問題を表示
        recent_issues = sorted(self.issues, key=lambda x: x.timestamp, reverse=True)[:10]

        lines = [
            "=" * 70,
            "🚨 RCA-Kaizen Loop - 起動時問題レポート",
            "=" * 70,
            f"\n総問題数: {len(self.issues)}件",
            f"記録されたパターン: {len(self.patterns)}種類\n",
            "\n最近の問題 (最新10件):",
            "-" * 70,
        ]

        for i, issue in enumerate(recent_issues, 1):
            lines.append(f"\n{i}. [{issue.severity}] {issue.issue_type}")
            lines.append(f"   サービス: {issue.service_name}")
            lines.append(f"   説明: {issue.description}")
            lines.append(f"   時刻: {issue.timestamp}")

            if issue.resolution:
                lines.append(f"   解決: {issue.resolution}")

            # 繰り返し発生する問題かチェック
            if self.check_recurring_issue(issue.issue_type, issue.service_name):
                lines.append("   ⚠️  繰り返し発生している問題です")

                # 推奨解決策を表示
                suggestions = self.get_suggested_resolutions(issue.issue_type, issue.service_name)
                if suggestions:
                    lines.append("   💡 推奨解決策:")
                    for j, suggestion in enumerate(suggestions[:3], 1):
                        lines.append(f"      {j}. {suggestion}")

        lines.append("\n" + "=" * 70)
        return "\n".join(lines)

    def cleanup_old_issues(self, days: int = 30) -> None:
        """
        古い問題記録をクリーンアップ

        Args:
            days: 保持する日数
        """
        from datetime import timedelta

        cutoff_date = datetime.now() - timedelta(days=days)

        original_count = len(self.issues)

        self.issues = [
            issue for issue in self.issues if datetime.fromisoformat(issue.timestamp) > cutoff_date
        ]

        removed = original_count - len(self.issues)

        if removed > 0:
            self._save_issues()
            logger.info(f"Cleaned up {removed} old startup issues")


# グローバルインスタンス
_tracker = None


def get_tracker(project_root: str = ".") -> StartupIssueTracker:
    """
    グローバルトラッカーインスタンスを取得

    Args:
        project_root: プロジェクトルート

    Returns:
        StartupIssueTracker
    """
    global _tracker
    if _tracker is None:
        _tracker = StartupIssueTracker(project_root)
    return _tracker

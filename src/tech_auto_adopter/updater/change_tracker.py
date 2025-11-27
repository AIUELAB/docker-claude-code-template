#!/usr/bin/env python3
"""
Change Tracker - リポジトリ変化検出システム

Phase 15: Continuous Update System
"""

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


@dataclass
class Change:
    """変化情報"""

    field: str  # 変化したフィールド名
    old_value: Any  # 前回の値
    new_value: Any  # 新しい値
    diff: Optional[Any] = None  # 差分（数値の場合）
    severity: str = "low"  # 重要度: "high", "medium", "low"
    reason: Optional[str] = None  # 変化の理由・説明


@dataclass
class RepositoryChange:
    """リポジトリ変化記録"""

    repository: str
    timestamp: str
    changes: List[Change]
    total_severity: str  # 全体の重要度


class ChangeTracker:
    """
    リポジトリ変化トラッキングシステム

    Features:
    - 前回データとの差分検出
    - 変化の重要度判定
    - 変化履歴の保存
    """

    # 重要度判定閾値
    STAR_INCREASE_HIGH = 100  # 週あたり+100以上
    STAR_INCREASE_MEDIUM = 10  # 週あたり+10以上
    INACTIVE_DAYS_MEDIUM = 180  # 6ヶ月以上更新なし

    def __init__(self, history_file: Path):
        """
        Args:
            history_file: 変化履歴ファイルパス (.jsonl)
        """
        self.history_file = history_file
        self.history_file.parent.mkdir(parents=True, exist_ok=True)

    def detect_changes(
        self, old_data: Dict[str, Any], new_data: Dict[str, Any]
    ) -> List[Change]:
        """
        2つのリポジトリデータを比較して変化を検出

        Args:
            old_data: 前回のデータ
            new_data: 新しいデータ

        Returns:
            List[Change]: 検出された変化リスト
        """
        changes = []

        # 比較対象フィールド
        fields_to_compare = [
            "stars",
            "forks",
            "description",
            "language",
            "open_issues",
            "watchers",
            "archived",
            "updated_at",
        ]

        for field in fields_to_compare:
            old_value = old_data.get(field)
            new_value = new_data.get(field)

            if old_value != new_value:
                change = self._create_change(field, old_value, new_value, old_data, new_data)
                if change:
                    changes.append(change)

        return changes

    def _create_change(
        self,
        field: str,
        old_value: Any,
        new_value: Any,
        old_data: Dict,
        new_data: Dict,
    ) -> Optional[Change]:
        """
        変化オブジェクトを作成し、重要度を判定

        Args:
            field: フィールド名
            old_value: 前回の値
            new_value: 新しい値
            old_data: 前回のデータ全体
            new_data: 新しいデータ全体

        Returns:
            Change: 変化オブジェクト
        """
        change = Change(field=field, old_value=old_value, new_value=new_value)

        # 数値フィールドの差分計算
        if isinstance(old_value, (int, float)) and isinstance(new_value, (int, float)):
            change.diff = new_value - old_value

        # フィールド別重要度判定
        if field == "stars":
            change.severity, change.reason = self._judge_star_change(
                old_value, new_value, old_data, new_data
            )

        elif field == "archived":
            if new_value is True:
                change.severity = "high"
                change.reason = "リポジトリがアーカイブされました"

        elif field == "updated_at":
            change.severity, change.reason = self._judge_update_change(old_value, new_value)

        elif field == "forks":
            if change.diff and change.diff >= 10:
                change.severity = "medium"
                change.reason = f"フォーク数が{change.diff}増加"

        elif field == "description":
            change.severity = "low"
            change.reason = "説明文が変更されました"

        elif field == "language":
            change.severity = "low"
            change.reason = f"主要言語が{old_value}から{new_value}に変更"

        return change

    def _judge_star_change(
        self, old_stars: int, new_stars: int, old_data: Dict, new_data: Dict
    ) -> tuple[str, str]:
        """
        スター数変化の重要度判定

        Args:
            old_stars: 前回のスター数
            new_stars: 新しいスター数
            old_data: 前回のデータ
            new_data: 新しいデータ

        Returns:
            tuple: (severity, reason)
        """
        diff = new_stars - old_stars

        if diff <= 0:
            return "low", f"スター数が{abs(diff)}減少"

        # 週あたりの増加数を推定（前回更新からの経過日数で計算）
        try:
            old_updated = datetime.fromisoformat(old_data.get("updated_at", "").replace("Z", "+00:00"))
            new_updated = datetime.fromisoformat(new_data.get("updated_at", "").replace("Z", "+00:00"))
            days_diff = (new_updated - old_updated).days
            if days_diff > 0:
                weekly_increase = (diff / days_diff) * 7
            else:
                weekly_increase = diff
        except (ValueError, KeyError):
            weekly_increase = diff

        if weekly_increase >= self.STAR_INCREASE_HIGH:
            return (
                "high",
                f"スター急増: {diff}増加（週あたり約{weekly_increase:.0f}）",
            )
        elif weekly_increase >= self.STAR_INCREASE_MEDIUM:
            return (
                "medium",
                f"スター増加: {diff}増加（週あたり約{weekly_increase:.0f}）",
            )
        else:
            return "low", f"スター数が{diff}増加"

    def _judge_update_change(self, old_updated: str, new_updated: str) -> tuple[str, str]:
        """
        更新日変化の重要度判定

        Args:
            old_updated: 前回の更新日
            new_updated: 新しい更新日

        Returns:
            tuple: (severity, reason)
        """
        try:
            new_date = datetime.fromisoformat(new_updated.replace("Z", "+00:00"))
            now = datetime.now(new_date.tzinfo)
            days_since_update = (now - new_date).days

            if days_since_update >= self.INACTIVE_DAYS_MEDIUM:
                return (
                    "medium",
                    f"更新停止: 最終更新から{days_since_update}日経過",
                )
            else:
                return "low", "更新日が変更されました"

        except (ValueError, AttributeError):
            return "low", "更新日が変更されました"

    def calculate_total_severity(self, changes: List[Change]) -> str:
        """
        変化リスト全体の重要度を計算

        Args:
            changes: 変化リスト

        Returns:
            str: 全体の重要度 ("high", "medium", "low")
        """
        if not changes:
            return "low"

        severities = [change.severity for change in changes]

        if "high" in severities:
            return "high"
        elif "medium" in severities:
            return "medium"
        else:
            return "low"

    def track_batch(
        self, old_repositories: List[Dict], new_repositories: List[Dict]
    ) -> List[RepositoryChange]:
        """
        複数リポジトリの変化を一括トラッキング

        Args:
            old_repositories: 前回のリポジトリリスト
            new_repositories: 新しいリポジトリリスト

        Returns:
            List[RepositoryChange]: 検出された変化リスト
        """
        # リポジトリ名でマッピング
        old_map = {repo["title"]: repo for repo in old_repositories}
        new_map = {repo["title"]: repo for repo in new_repositories}

        repo_changes = []

        for repo_name, new_data in new_map.items():
            old_data = old_map.get(repo_name)

            if not old_data:
                logger.info(f"🆕 New repository: {repo_name}")
                continue

            changes = self.detect_changes(old_data, new_data)

            if changes:
                total_severity = self.calculate_total_severity(changes)

                repo_change = RepositoryChange(
                    repository=repo_name,
                    timestamp=datetime.now().isoformat(),
                    changes=changes,
                    total_severity=total_severity,
                )

                repo_changes.append(repo_change)

                severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
                logger.info(
                    f"{severity_emoji[total_severity]} {repo_name}: {len(changes)} changes detected"
                )

        return repo_changes

    def save_history(self, repo_changes: List[RepositoryChange]) -> None:
        """
        変化履歴をファイルに保存（追記型）

        Args:
            repo_changes: リポジトリ変化リスト
        """
        with open(self.history_file, "a", encoding="utf-8") as f:
            for repo_change in repo_changes:
                # Change オブジェクトを辞書に変換
                changes_dict = [asdict(change) for change in repo_change.changes]

                record = {
                    "repository": repo_change.repository,
                    "timestamp": repo_change.timestamp,
                    "total_severity": repo_change.total_severity,
                    "changes": changes_dict,
                }

                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        logger.info(f"💾 Saved {len(repo_changes)} change records to {self.history_file}")

    def get_recent_changes(
        self, days: int = 7, severity: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        最近の変化を取得

        Args:
            days: 過去何日分を取得するか
            severity: フィルタする重要度（"high", "medium", "low"）

        Returns:
            List[Dict]: 変化レコードリスト
        """
        if not self.history_file.exists():
            return []

        cutoff_date = datetime.now() - timedelta(days=days)
        recent_changes = []

        with open(self.history_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    timestamp = datetime.fromisoformat(record["timestamp"])

                    if timestamp >= cutoff_date:
                        if severity is None or record["total_severity"] == severity:
                            recent_changes.append(record)

                except (json.JSONDecodeError, KeyError, ValueError):
                    continue

        return recent_changes


def main():
    """デモ実行"""
    import sys
    from pathlib import Path

    # テストデータ
    old_repo = {
        "title": "anthropics/anthropic-sdk-python",
        "stars": 1000,
        "forks": 100,
        "description": "Python SDK for Anthropic API",
        "language": "Python",
        "open_issues": 10,
        "watchers": 50,
        "archived": False,
        "updated_at": "2025-10-01T00:00:00Z",
    }

    new_repo = {
        "title": "anthropics/anthropic-sdk-python",
        "stars": 1150,  # +150 (高重要度)
        "forks": 120,  # +20 (中重要度)
        "description": "Python SDK for Anthropic API - Updated",
        "language": "Python",
        "open_issues": 5,
        "watchers": 60,
        "archived": False,
        "updated_at": "2025-11-07T00:00:00Z",
    }

    # Change Tracker初期化
    history_file = Path(".tech_cache/update_history.jsonl")
    tracker = ChangeTracker(history_file)

    # 変化検出
    changes = tracker.detect_changes(old_repo, new_repo)

    print(f"\n✅ Detected {len(changes)} changes:")
    for change in changes:
        print(f"  {change.severity.upper()}: {change.field}")
        print(f"    {change.old_value} → {change.new_value}")
        if change.reason:
            print(f"    Reason: {change.reason}")
        print()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    main()

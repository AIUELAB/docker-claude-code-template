#!/usr/bin/env python3
"""
Phase 18 Test Data Generator

リポジトリ更新履歴・貢献管理テスト用のデータ生成ヘルパー
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List
from pathlib import Path
import json
import tempfile


class UpdateDataGenerator:
    """リポジトリ更新データジェネレーター"""

    @staticmethod
    def create_update(
        repository: str = "test/repo",
        days_ago: int = 1,
        severity: str = "medium",
        stars_diff: int = 50,
    ) -> Dict[str, Any]:
        """単一の更新データを生成"""
        timestamp = datetime.now() - timedelta(days=days_ago)
        return {
            "repository": repository,
            "timestamp": timestamp.isoformat(),
            "changes": [
                {
                    "field": "stars",
                    "old_value": 1000,
                    "new_value": 1000 + stars_diff,
                    "diff": stars_diff,
                    "severity": severity,
                    "reason": f"Star count changed by {stars_diff}",
                }
            ],
            "total_severity": severity,
            "stars_before": 1000,
            "stars_after": 1000 + stars_diff,
            "stars_diff": stars_diff,
        }

    @staticmethod
    def create_update_list(count: int = 5) -> List[Dict[str, Any]]:
        """複数の更新データリストを生成"""
        repos = ["anthropics/claude", "openai/gpt-4", "cursor/editor"]
        severities = ["high", "medium", "low"]
        updates = []

        for i in range(count):
            repo = repos[i % len(repos)]
            severity = severities[i % len(severities)]
            stars_diff = 100 - (i * 20)

            updates.append(
                UpdateDataGenerator.create_update(
                    repository=repo,
                    days_ago=i + 1,
                    severity=severity,
                    stars_diff=stars_diff,
                )
            )

        return updates

    @staticmethod
    def create_trending_repos(count: int = 3) -> List[Dict[str, Any]]:
        """トレンドリポジトリデータを生成"""
        repos = [
            {
                "repository": "anthropics/claude-code",
                "stars_diff": 200,
                "trending_score": 95.0,
                "total_severity": "high",
            },
            {
                "repository": "openai/gpt-4",
                "stars_diff": 150,
                "trending_score": 85.0,
                "total_severity": "medium",
            },
            {
                "repository": "cursor/cursor",
                "stars_diff": 100,
                "trending_score": 75.0,
                "total_severity": "medium",
            },
        ]
        return repos[:count]


class ContributionDataGenerator:
    """貢献データジェネレーター"""

    @staticmethod
    def create_contribution(
        contribution_id: str = "contrib-001",
        contribution_type: str = "pull_request",
        status: str = "merged",
        repository: str = "test/repo",
        days_ago: int = 1,
        number: int = 123,
    ) -> Dict[str, Any]:
        """単一の貢献データを生成"""
        created_at = datetime.now() - timedelta(days=days_ago)
        updated_at = created_at + timedelta(hours=6)
        closed_at = created_at + timedelta(hours=12) if status in ["closed", "merged"] else None
        merged_at = created_at + timedelta(hours=12) if status == "merged" else None

        return {
            "contribution_id": contribution_id,
            "type": contribution_type,
            "status": status,
            "repository": repository,
            "number": number,
            "title": f"Test {contribution_type} for {repository}",
            "url": f"https://github.com/{repository}/{contribution_type.split('_')[0]}s/{number}",
            "created_at": created_at.isoformat(),
            "updated_at": updated_at.isoformat(),
            "closed_at": closed_at.isoformat() if closed_at else None,
            "merged_at": merged_at.isoformat() if merged_at else None,
            "labels": ["test", "automation"],
            "metadata": {"milestone": "v1.0.0"},
        }

    @staticmethod
    def create_contribution_list(
        count: int = 5,
        include_issues: bool = True,
        include_prs: bool = True,
    ) -> List[Dict[str, Any]]:
        """複数の貢献データリストを生成"""
        repos = ["anthropics/claude", "openai/gpt-4", "cursor/editor"]
        statuses = ["merged", "open", "closed"]
        contributions = []

        for i in range(count):
            repo = repos[i % len(repos)]
            status = statuses[i % len(statuses)]

            # typeを交互に変更
            if include_issues and include_prs:
                contrib_type = "issue" if i % 2 == 0 else "pull_request"
            elif include_issues:
                contrib_type = "issue"
            else:
                contrib_type = "pull_request"

            contributions.append(
                ContributionDataGenerator.create_contribution(
                    contribution_id=f"contrib-{i:03d}",
                    contribution_type=contrib_type,
                    status=status,
                    repository=repo,
                    days_ago=i + 1,
                    number=100 + i,
                )
            )

        return contributions

    @staticmethod
    def calculate_stats(contributions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """貢献データから統計を計算"""
        total = len(contributions)
        issues = sum(1 for c in contributions if c["type"] == "issue")
        prs = sum(1 for c in contributions if c["type"] == "pull_request")

        merged_prs = sum(
            1 for c in contributions if c["type"] == "pull_request" and c["status"] == "merged"
        )
        total_prs = sum(1 for c in contributions if c["type"] == "pull_request")

        merge_rate = merged_prs / total_prs if total_prs > 0 else 0.0

        closed_count = sum(
            1 for c in contributions if c["status"] in ["merged", "closed"]
        )
        success_rate = closed_count / total if total > 0 else 0.0

        return {
            "total_contributions": total,
            "issues": issues,
            "pull_requests": prs,
            "merge_rate": merge_rate,
            "success_rate": success_rate,
            "by_repository": {},
            "recent_activity": [],
        }


class TestFileGenerator:
    """テスト用ファイル生成ヘルパー"""

    @staticmethod
    def create_temp_jsonl(
        data: List[Dict[str, Any]],
        prefix: str = "test_updates",
    ) -> str:
        """一時的なJSONLファイルを作成"""
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".jsonl",
            prefix=prefix,
            delete=False,
        ) as f:
            for item in data:
                f.write(json.dumps(item) + "\n")
            return f.name

    @staticmethod
    def cleanup_temp_file(filepath: str):
        """一時ファイルを削除"""
        try:
            Path(filepath).unlink()
        except FileNotFoundError:
            pass


def get_sample_updates_data() -> Dict[str, Any]:
    """サンプル更新データセット（統計計算用）"""
    updates = UpdateDataGenerator.create_update_list(count=10)

    # 重要度別カウント
    high_severity = sum(1 for u in updates if u["total_severity"] == "high")
    medium_severity = sum(1 for u in updates if u["total_severity"] == "medium")
    low_severity = sum(1 for u in updates if u["total_severity"] == "low")

    # トレンドリポジトリ数（stars_diff > 100）
    trending_repos = sum(1 for u in updates if u["stars_diff"] > 100)

    return {
        "updates": updates,
        "stats": {
            "total_updates": len(updates),
            "high_severity": high_severity,
            "medium_severity": medium_severity,
            "low_severity": low_severity,
            "trending_repos": trending_repos,
            "last_update": updates[0]["timestamp"] if updates else None,
        },
    }


def get_sample_contributions_data() -> Dict[str, Any]:
    """サンプル貢献データセット（統計計算用）"""
    contributions = ContributionDataGenerator.create_contribution_list(count=15)
    stats = ContributionDataGenerator.calculate_stats(contributions)

    return {
        "contributions": contributions,
        "stats": stats,
    }

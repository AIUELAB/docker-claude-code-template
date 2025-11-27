#!/usr/bin/env python3
"""
Contribution Tracker - GitHub貢献追跡システム

Phase 16: GitHub Integration Enhancement
"""

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from .client import GitHubAPIClient

logger = logging.getLogger(__name__)


@dataclass
class Contribution:
    """貢献記録"""

    contribution_id: str  # 一意ID
    type: str  # "issue" or "pull_request"
    repository: str  # リポジトリ名
    number: int  # Issue/PR番号
    title: str  # タイトル
    url: str  # GitHub URL
    status: str  # "open", "closed", "merged"
    created_at: str  # 作成日時
    updated_at: str  # 更新日時
    closed_at: Optional[str] = None  # クローズ日時
    merged_at: Optional[str] = None  # マージ日時
    labels: List[str] = None  # ラベル
    metadata: Dict = None  # メタデータ

    def __post_init__(self):
        if self.labels is None:
            self.labels = []
        if self.metadata is None:
            self.metadata = {}


class ContributionTracker:
    """
    GitHub貢献追跡システム

    Features:
    - 作成したIssue/PRの状態追跡
    - ステータス更新（open/closed/merged）
    - 統計レポート生成
    """

    def __init__(
        self,
        github_client: GitHubAPIClient,
        contributions_file: Path,
        stats_file: Path,
    ):
        """
        Args:
            github_client: GitHub APIクライアント
            contributions_file: 貢献履歴ファイル (.jsonl)
            stats_file: 統計ファイル (.json)
        """
        self.github_client = github_client
        self.contributions_file = contributions_file
        self.stats_file = stats_file

        self.contributions_file.parent.mkdir(parents=True, exist_ok=True)
        self.stats_file.parent.mkdir(parents=True, exist_ok=True)

    def _generate_contribution_id(
        self, contribution_type: str, repository: str, number: int
    ) -> str:
        """貢献IDを生成"""
        return f"{contribution_type}:{repository}:{number}"

    def record_contribution(self, contribution: Contribution) -> None:
        """
        貢献を記録

        Args:
            contribution: 貢献レコード
        """
        with open(self.contributions_file, "a", encoding="utf-8") as f:
            record = asdict(contribution)
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

        logger.info(
            f"💾 Recorded contribution: {contribution.type} {contribution.repository}#{contribution.number}"
        )

    def load_all_contributions(self) -> List[Contribution]:
        """
        全貢献を読み込み

        Returns:
            List[Contribution]: 貢献リスト
        """
        if not self.contributions_file.exists():
            return []

        contributions = []

        with open(self.contributions_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    contribution = Contribution(**record)
                    contributions.append(contribution)
                except Exception as e:
                    logger.error(f"Error loading contribution: {e}")
                    continue

        return contributions

    async def update_contribution_status(self, contribution: Contribution) -> bool:
        """
        貢献のステータスを更新

        Args:
            contribution: 貢献レコード

        Returns:
            bool: 更新があったかどうか
        """
        owner, repo = contribution.repository.split("/")

        # 現在のステータスを取得
        if contribution.type == "issue":
            status_data = await self.github_client.get_issue_status(
                owner, repo, contribution.number
            )
        elif contribution.type == "pull_request":
            status_data = await self.github_client.get_pr_status(
                owner, repo, contribution.number
            )
        else:
            logger.error(f"Unknown contribution type: {contribution.type}")
            return False

        if not status_data:
            logger.warning(
                f"Failed to get status for {contribution.type} {contribution.repository}#{contribution.number}"
            )
            return False

        # 変化を検出
        changed = False

        new_status = status_data.get("state", "open")
        if new_status != contribution.status:
            logger.info(
                f"Status changed: {contribution.status} → {new_status} "
                f"({contribution.repository}#{contribution.number})"
            )
            contribution.status = new_status
            changed = True

        if status_data.get("closed_at") and not contribution.closed_at:
            contribution.closed_at = status_data["closed_at"]
            changed = True

        if status_data.get("merged_at") and not contribution.merged_at:
            contribution.merged_at = status_data["merged_at"]
            contribution.status = "merged"
            changed = True

        if changed:
            contribution.updated_at = datetime.now().isoformat()

        return changed

    async def update_all_open_contributions(self) -> Dict:
        """
        全オープン貢献のステータスを更新

        Returns:
            Dict: 更新サマリー
        """
        logger.info("🔄 Updating all open contributions...")

        contributions = self.load_all_contributions()
        open_contributions = [c for c in contributions if c.status == "open"]

        logger.info(f"Found {len(open_contributions)} open contributions")

        updated = []
        closed = []
        merged = []

        for contribution in open_contributions:
            changed = await self.update_contribution_status(contribution)

            if changed:
                updated.append(contribution)

                if contribution.status == "closed":
                    closed.append(contribution)
                elif contribution.status == "merged":
                    merged.append(contribution)

                # 更新を記録
                self.record_contribution(contribution)

        logger.info(
            f"✅ Update completed: {len(updated)} changes "
            f"({len(closed)} closed, {len(merged)} merged)"
        )

        return {
            "total_checked": len(open_contributions),
            "total_updated": len(updated),
            "closed": len(closed),
            "merged": len(merged),
            "updated_contributions": updated,
        }

    def generate_stats(self) -> Dict:
        """
        統計レポートを生成

        Returns:
            Dict: 統計データ
        """
        contributions = self.load_all_contributions()

        # 基本統計
        total = len(contributions)
        issues = [c for c in contributions if c.type == "issue"]
        prs = [c for c in contributions if c.type == "pull_request"]

        # ステータス別
        open_count = len([c for c in contributions if c.status == "open"])
        closed_count = len([c for c in contributions if c.status == "closed"])
        merged_count = len([c for c in contributions if c.status == "merged"])

        # マージ率（PRのみ）
        merge_rate = (
            (merged_count / len(prs) * 100) if prs else 0.0
        )

        # リポジトリ別
        by_repository = {}
        for contribution in contributions:
            repo = contribution.repository
            if repo not in by_repository:
                by_repository[repo] = {"total": 0, "issues": 0, "prs": 0, "merged": 0}

            by_repository[repo]["total"] += 1
            if contribution.type == "issue":
                by_repository[repo]["issues"] += 1
            elif contribution.type == "pull_request":
                by_repository[repo]["prs"] += 1
                if contribution.status == "merged":
                    by_repository[repo]["merged"] += 1

        stats = {
            "generated_at": datetime.now().isoformat(),
            "total_contributions": total,
            "by_type": {"issues": len(issues), "pull_requests": len(prs)},
            "by_status": {
                "open": open_count,
                "closed": closed_count,
                "merged": merged_count,
            },
            "merge_rate": f"{merge_rate:.1f}%",
            "by_repository": by_repository,
        }

        # 保存
        with open(self.stats_file, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)

        logger.info(f"📊 Generated stats: {stats['total_contributions']} contributions")

        return stats


async def main():
    """デモ実行"""
    import os
    from pathlib import Path

    # GitHub Token読み込み
    token_file = Path("/Users/admin/Documents/key/GITHUB_PAT_key.txt")
    if token_file.exists():
        github_token = token_file.read_text().strip()
    else:
        github_token = os.getenv("GITHUB_TOKEN", "")

    if not github_token:
        logger.error("GitHub token not found")
        return

    # Client初期化
    github_client = GitHubAPIClient(github_token)

    # Tracker初期化
    tracker = ContributionTracker(
        github_client,
        contributions_file=Path(".tech_cache/contributions.jsonl"),
        stats_file=Path(".tech_cache/contribution_stats.json"),
    )

    # 統計生成
    stats = tracker.generate_stats()
    print(f"\n📊 Stats:")
    print(f"   Total: {stats['total_contributions']}")
    print(f"   Issues: {stats['by_type']['issues']}")
    print(f"   PRs: {stats['by_type']['pull_requests']}")
    print(f"   Merge Rate: {stats['merge_rate']}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    import asyncio

    asyncio.run(main())

#!/usr/bin/env python3
"""
Discovery Engine - 新規リポジトリ発見システム

Phase 15: Continuous Update System
"""

import asyncio
import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

import aiohttp

from ..evaluator import RepositoryEvaluator

logger = logging.getLogger(__name__)


@dataclass
class DiscoveredCandidate:
    """発見候補リポジトリ"""

    repository: str
    discovered_at: str
    score: float
    reason: str  # 発見理由（検索クエリ）
    status: str = "pending"  # pending/approved/rejected
    review_notes: Optional[str] = None
    metadata: Optional[Dict] = None


class DiscoveryEngine:
    """
    新規リポジトリ発見エンジン

    Features:
    - GitHub Search APIで新規リポジトリ検索
    - 既存リポジトリとの重複チェック
    - 自動評価（Phase 12アルゴリズム）
    - 候補管理（承認待ち/自動承認）
    """

    # Phase 11で使用した検索クエリ
    SEARCH_QUERIES = [
        "claude anthropic in:name,description stars:>10",
        "mcp server in:name,description stars:>5",
        "claude code in:name,description stars:>5",
        "anthropic api in:name,description stars:>10",
        "model context protocol stars:>5",
        "claude mcp language:typescript stars:>5",
        "claude sdk language:python stars:>10",
        "anthropic sdk stars:>10",
    ]

    # 自動承認スコア閾値
    AUTO_APPROVE_THRESHOLD = 42.0

    def __init__(
        self,
        github_token: str,
        evaluator: RepositoryEvaluator,
        existing_repos_file: Path,
        candidates_file: Path,
        approved_file: Path,
    ):
        """
        Args:
            github_token: GitHub Personal Access Token
            evaluator: Phase 12評価エンジン
            existing_repos_file: 既存リポジトリファイル (phase12_high_quality_analysis.json)
            candidates_file: 発見候補ファイル (.jsonl)
            approved_file: 自動承認済みファイル (.json)
        """
        self.github_token = github_token
        self.evaluator = evaluator
        self.existing_repos_file = existing_repos_file
        self.candidates_file = candidates_file
        self.approved_file = approved_file

        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"token {github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Tech-Auto-Adopter/1.0",
        }

        # 既存リポジトリのセット（重複チェック用）
        self.existing_repos: Set[str] = set()
        self._load_existing_repos()

    def _load_existing_repos(self) -> None:
        """既存リポジトリをロード"""
        if not self.existing_repos_file.exists():
            logger.warning(f"Existing repos file not found: {self.existing_repos_file}")
            return

        try:
            with open(self.existing_repos_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                repositories = data.get("repositories", [])
                self.existing_repos = {
                    repo.get("title", "") for repo in repositories if "title" in repo
                }
                logger.info(f"📂 Loaded {len(self.existing_repos)} existing repositories")
        except Exception as e:
            logger.error(f"Error loading existing repos: {e}")

    async def search_repositories(
        self, session: aiohttp.ClientSession, query: str, max_results: int = 30
    ) -> List[Dict]:
        """
        GitHub Search APIでリポジトリ検索

        Args:
            session: aiohttp ClientSession
            query: 検索クエリ
            max_results: 最大取得件数

        Returns:
            List[Dict]: 検索結果リポジトリリスト
        """
        url = f"{self.base_url}/search/repositories"
        params = {"q": query, "sort": "stars", "order": "desc", "per_page": max_results}

        try:
            async with session.get(url, headers=self.headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    items = data.get("items", [])
                    logger.info(f"🔍 Query '{query}': {len(items)} results")
                    return items
                else:
                    logger.error(f"Search failed for '{query}': {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Error searching '{query}': {e}")
            return []

    def is_duplicate(self, repo_name: str) -> bool:
        """
        既存リポジトリとの重複チェック

        Args:
            repo_name: リポジトリ名（例: "anthropics/anthropic-sdk-python"）

        Returns:
            bool: 重複していればTrue
        """
        return repo_name in self.existing_repos

    async def evaluate_repository(self, repo_data: Dict) -> Optional[DiscoveredCandidate]:
        """
        リポジトリを評価

        Args:
            repo_data: GitHub API返却データ

        Returns:
            DiscoveredCandidate: 評価済み候補（評価失敗時はNone）
        """
        repo_name = repo_data.get("full_name", "")

        # Phase 12評価アルゴリズムを使用
        try:
            evaluation = self.evaluator.evaluate_repository(
                {
                    "title": repo_name,
                    "url": repo_data.get("html_url", ""),
                    "stars": repo_data.get("stargazers_count", 0),
                    "description": repo_data.get("description", ""),
                    "language": repo_data.get("language", ""),
                    "updated_at": repo_data.get("updated_at", ""),
                }
            )

            score = evaluation.get("score", 0.0)
            logger.info(f"⭐ {repo_name}: Score {score:.1f}")

            return DiscoveredCandidate(
                repository=repo_name,
                discovered_at=datetime.now().isoformat(),
                score=score,
                reason="",  # 後でセット
                status="pending",
                metadata={
                    "stars": repo_data.get("stargazers_count", 0),
                    "forks": repo_data.get("forks_count", 0),
                    "language": repo_data.get("language", ""),
                    "description": repo_data.get("description", ""),
                    "evaluation": evaluation,
                },
            )

        except Exception as e:
            logger.error(f"Error evaluating {repo_name}: {e}")
            return None

    async def discover_new_repositories(self) -> List[DiscoveredCandidate]:
        """
        新規リポジトリを発見

        Returns:
            List[DiscoveredCandidate]: 発見された候補リスト
        """
        logger.info("🚀 Starting repository discovery...")
        logger.info(f"   Queries: {len(self.SEARCH_QUERIES)}")
        logger.info(f"   Existing repos: {len(self.existing_repos)}")

        discovered = []

        async with aiohttp.ClientSession() as session:
            for query in self.SEARCH_QUERIES:
                # 検索実行
                search_results = await self.search_repositories(session, query)

                # 重複除外 + 評価
                for repo_data in search_results:
                    repo_name = repo_data.get("full_name", "")

                    if self.is_duplicate(repo_name):
                        logger.debug(f"⏭️  Skip (duplicate): {repo_name}")
                        continue

                    # 評価
                    candidate = await self.evaluate_repository(repo_data)

                    if candidate:
                        candidate.reason = query  # 発見クエリを記録
                        discovered.append(candidate)

                        # 重複防止のため既存リストに追加
                        self.existing_repos.add(repo_name)

        logger.info(f"✅ Discovery completed: {len(discovered)} new candidates")
        return discovered

    def filter_by_score(
        self, candidates: List[DiscoveredCandidate], min_score: float = 30.0
    ) -> List[DiscoveredCandidate]:
        """
        スコアでフィルタリング

        Args:
            candidates: 候補リスト
            min_score: 最小スコア（デフォルト30.0）

        Returns:
            List[DiscoveredCandidate]: フィルタされた候補
        """
        filtered = [c for c in candidates if c.score >= min_score]
        logger.info(f"📊 Filtered: {len(filtered)}/{len(candidates)} (score >= {min_score})")
        return filtered

    def classify_candidates(
        self, candidates: List[DiscoveredCandidate]
    ) -> Dict[str, List[DiscoveredCandidate]]:
        """
        候補を分類

        Args:
            candidates: 候補リスト

        Returns:
            Dict: {"auto_approved": [...], "review_needed": [...], "rejected": [...]}
        """
        auto_approved = []
        review_needed = []
        rejected = []

        for candidate in candidates:
            if candidate.score >= self.AUTO_APPROVE_THRESHOLD:
                candidate.status = "approved"
                candidate.review_notes = "Auto-approved (high score)"
                auto_approved.append(candidate)
            elif candidate.score >= 30.0:
                candidate.status = "pending"
                review_needed.append(candidate)
            else:
                candidate.status = "rejected"
                candidate.review_notes = "Low score (< 30.0)"
                rejected.append(candidate)

        logger.info(
            f"📋 Classification:\n"
            f"   Auto-approved (>= {self.AUTO_APPROVE_THRESHOLD}): {len(auto_approved)}\n"
            f"   Review needed (30-{self.AUTO_APPROVE_THRESHOLD}): {len(review_needed)}\n"
            f"   Rejected (< 30): {len(rejected)}"
        )

        return {
            "auto_approved": auto_approved,
            "review_needed": review_needed,
            "rejected": rejected,
        }

    def save_candidates(self, candidates: List[DiscoveredCandidate]) -> None:
        """
        候補を保存（追記型）

        Args:
            candidates: 候補リスト
        """
        self.candidates_file.parent.mkdir(parents=True, exist_ok=True)

        with open(self.candidates_file, "a", encoding="utf-8") as f:
            for candidate in candidates:
                record = asdict(candidate)
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        logger.info(f"💾 Saved {len(candidates)} candidates to {self.candidates_file}")

    def save_approved(self, approved: List[DiscoveredCandidate]) -> None:
        """
        自動承認済みを保存

        Args:
            approved: 承認済みリスト
        """
        self.approved_file.parent.mkdir(parents=True, exist_ok=True)

        # 既存の承認済みをロード
        existing_approved = []
        if self.approved_file.exists():
            with open(self.approved_file, "r", encoding="utf-8") as f:
                existing_approved = json.load(f)

        # 新規追加
        existing_approved.extend([asdict(c) for c in approved])

        # 保存
        with open(self.approved_file, "w", encoding="utf-8") as f:
            json.dump(existing_approved, f, ensure_ascii=False, indent=2)

        logger.info(f"💾 Saved {len(approved)} auto-approved to {self.approved_file}")

    def get_recent_candidates(
        self, days: int = 30, status: Optional[str] = None
    ) -> List[Dict]:
        """
        最近の候補を取得

        Args:
            days: 過去何日分
            status: フィルタするステータス（pending/approved/rejected）

        Returns:
            List[Dict]: 候補レコードリスト
        """
        if not self.candidates_file.exists():
            return []

        from datetime import timedelta

        cutoff = datetime.now() - timedelta(days=days)
        recent = []

        with open(self.candidates_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    record = json.loads(line.strip())
                    discovered_at = datetime.fromisoformat(record["discovered_at"])

                    if discovered_at >= cutoff:
                        if status is None or record["status"] == status:
                            recent.append(record)
                except Exception:
                    continue

        return recent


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

    # Evaluator初期化
    evaluator = RepositoryEvaluator()

    # Discovery Engine初期化
    engine = DiscoveryEngine(
        github_token=github_token,
        evaluator=evaluator,
        existing_repos_file=Path(".tech_cache/phase12_high_quality_analysis.json"),
        candidates_file=Path(".tech_cache/discovered_candidates.jsonl"),
        approved_file=Path(".tech_cache/auto_approved.json"),
    )

    # 新規発見
    candidates = await engine.discover_new_repositories()

    # スコアフィルタ
    filtered = engine.filter_by_score(candidates, min_score=30.0)

    # 分類
    classified = engine.classify_candidates(filtered)

    # 保存
    engine.save_candidates(filtered)
    engine.save_approved(classified["auto_approved"])

    # サマリー表示
    print(f"\n✅ Discovery completed:")
    print(f"   Total discovered: {len(candidates)}")
    print(f"   Score >= 30: {len(filtered)}")
    print(f"   Auto-approved: {len(classified['auto_approved'])}")
    print(f"   Review needed: {len(classified['review_needed'])}")
    print(f"   Rejected: {len(classified['rejected'])}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    asyncio.run(main())

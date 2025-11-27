#!/usr/bin/env python3
"""
GitHub API Updater - リポジトリ情報更新システム

Phase 15: Continuous Update System
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import aiohttp

logger = logging.getLogger(__name__)


@dataclass
class RepositoryInfo:
    """リポジトリ情報"""

    title: str
    url: str
    stars: int
    forks: int
    updated_at: str
    description: Optional[str] = None
    language: Optional[str] = None
    open_issues: int = 0
    watchers: int = 0
    archived: bool = False
    last_fetched: Optional[str] = None


class RateLimitError(Exception):
    """Rate Limit超過エラー"""

    pass


class GitHubUpdater:
    """
    GitHub APIからリポジトリ情報を更新

    Features:
    - 既存リポジトリ情報の取得
    - Rate Limit管理（5000 req/hour）
    - バッチ処理（並列実行）
    - エラーハンドリング
    """

    def __init__(self, github_token: str, max_concurrent: int = 10):
        """
        Args:
            github_token: GitHub Personal Access Token
            max_concurrent: 最大並列実行数
        """
        self.github_token = github_token
        self.max_concurrent = max_concurrent
        self.base_url = "https://api.github.com"
        self.rate_limit_remaining = 5000
        self.rate_limit_reset = None

        # セッション設定
        self.headers = {
            "Authorization": f"token {github_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Tech-Auto-Adopter/1.0",
        }

    async def check_rate_limit(self, session: aiohttp.ClientSession) -> Dict:
        """
        Rate Limit状況を確認

        Returns:
            Dict: Rate Limit情報
        """
        url = f"{self.base_url}/rate_limit"

        try:
            async with session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    core = data["resources"]["core"]
                    self.rate_limit_remaining = core["remaining"]
                    self.rate_limit_reset = core["reset"]

                    logger.info(
                        f"Rate Limit: {self.rate_limit_remaining}/5000 remaining, "
                        f"reset at {datetime.fromtimestamp(self.rate_limit_reset)}"
                    )

                    return core

                logger.warning(f"Failed to check rate limit: {response.status}")
                return {}

        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return {}

    async def update_repository(
        self, session: aiohttp.ClientSession, repo_name: str
    ) -> Optional[RepositoryInfo]:
        """
        単一リポジトリの情報を更新

        Args:
            session: aiohttp ClientSession
            repo_name: リポジトリ名（例: "anthropics/anthropic-sdk-python"）

        Returns:
            RepositoryInfo: 更新されたリポジトリ情報
        """
        # Rate Limit確認
        if self.rate_limit_remaining < 100:
            logger.warning(f"Rate limit low: {self.rate_limit_remaining} remaining")
            if self.rate_limit_reset:
                wait_time = self.rate_limit_reset - datetime.now().timestamp()
                if wait_time > 0:
                    logger.info(f"Waiting {wait_time:.0f}s for rate limit reset...")
                    await asyncio.sleep(wait_time + 1)

        url = f"{self.base_url}/repos/{repo_name}"

        try:
            async with session.get(url, headers=self.headers) as response:
                # Rate Limit更新
                if "X-RateLimit-Remaining" in response.headers:
                    self.rate_limit_remaining = int(response.headers["X-RateLimit-Remaining"])

                if response.status == 200:
                    data = await response.json()

                    repo_info = RepositoryInfo(
                        title=data["full_name"],
                        url=data["html_url"],
                        stars=data["stargazers_count"],
                        forks=data["forks_count"],
                        updated_at=data["updated_at"],
                        description=data.get("description"),
                        language=data.get("language"),
                        open_issues=data.get("open_issues_count", 0),
                        watchers=data.get("watchers_count", 0),
                        archived=data.get("archived", False),
                        last_fetched=datetime.now().isoformat(),
                    )

                    logger.info(f"✅ Updated: {repo_name} (⭐{repo_info.stars})")
                    return repo_info

                elif response.status == 404:
                    logger.warning(f"❌ Repository not found: {repo_name}")
                    return None

                elif response.status == 403:
                    logger.error(f"🚫 Rate limit exceeded or forbidden: {repo_name}")
                    raise RateLimitError("Rate limit exceeded")

                else:
                    logger.error(f"❌ Failed to fetch {repo_name}: {response.status}")
                    return None

        except RateLimitError:
            raise
        except Exception as e:
            logger.error(f"Error updating {repo_name}: {e}")
            return None

    async def update_batch(self, repo_names: List[str]) -> List[RepositoryInfo]:
        """
        複数リポジトリを並列更新

        Args:
            repo_names: リポジトリ名リスト

        Returns:
            List[RepositoryInfo]: 更新されたリポジトリ情報リスト
        """
        logger.info(f"🚀 Starting batch update for {len(repo_names)} repositories...")
        logger.info(f"   Max concurrent: {self.max_concurrent}")

        results = []

        async with aiohttp.ClientSession() as session:
            # Rate Limit確認
            await self.check_rate_limit(session)

            # セマフォで並列数を制限
            semaphore = asyncio.Semaphore(self.max_concurrent)

            async def update_with_semaphore(repo_name: str):
                async with semaphore:
                    return await self.update_repository(session, repo_name)

            # 並列実行
            tasks = [update_with_semaphore(repo_name) for repo_name in repo_names]

            try:
                completed = await asyncio.gather(*tasks, return_exceptions=True)

                for repo_name, result in zip(repo_names, completed):
                    if isinstance(result, Exception):
                        logger.error(f"Error updating {repo_name}: {result}")
                    elif result is not None:
                        results.append(result)

            except Exception as e:
                logger.error(f"Batch update failed: {e}")

        logger.info(f"✅ Batch update completed: {len(results)}/{len(repo_names)} successful")
        return results

    async def update_from_cache(self, cache_file: Path) -> List[RepositoryInfo]:
        """
        キャッシュファイルからリポジトリリストを読み込んで更新

        Args:
            cache_file: phase12_high_quality_analysis.json のパス

        Returns:
            List[RepositoryInfo]: 更新されたリポジトリ情報リスト
        """
        import json

        if not cache_file.exists():
            logger.error(f"Cache file not found: {cache_file}")
            return []

        with open(cache_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        repositories = data.get("repositories", [])
        repo_names = [repo["title"] for repo in repositories]

        logger.info(f"📂 Loaded {len(repo_names)} repositories from cache")

        return await self.update_batch(repo_names)

    def save_snapshot(self, repositories: List[RepositoryInfo], output_file: Path) -> None:
        """
        更新結果をスナップショットとして保存

        Args:
            repositories: リポジトリ情報リスト
            output_file: 出力ファイルパス
        """
        import json

        snapshot = {
            "timestamp": datetime.now().isoformat(),
            "total": len(repositories),
            "repositories": [
                {
                    "title": repo.title,
                    "url": repo.url,
                    "stars": repo.stars,
                    "forks": repo.forks,
                    "updated_at": repo.updated_at,
                    "description": repo.description,
                    "language": repo.language,
                    "open_issues": repo.open_issues,
                    "watchers": repo.watchers,
                    "archived": repo.archived,
                    "last_fetched": repo.last_fetched,
                }
                for repo in repositories
            ],
        }

        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)

        logger.info(f"💾 Snapshot saved: {output_file} ({len(repositories)} repositories)")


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

    # Updater初期化
    updater = GitHubUpdater(github_token, max_concurrent=10)

    # キャッシュから更新
    cache_file = Path(".tech_cache/phase12_high_quality_analysis.json")
    repositories = await updater.update_from_cache(cache_file)

    # スナップショット保存
    snapshot_file = Path(f".tech_cache/repositories_snapshot_{datetime.now().strftime('%Y%m%d')}.json")
    updater.save_snapshot(repositories, snapshot_file)

    logger.info(f"✅ Update completed: {len(repositories)} repositories")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    asyncio.run(main())

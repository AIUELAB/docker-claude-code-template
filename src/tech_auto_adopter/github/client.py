#!/usr/bin/env python3
"""
GitHub API Client - GitHub API統合クライアント

Phase 16: GitHub Integration Enhancement
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional

import aiohttp

logger = logging.getLogger(__name__)


class RateLimitError(Exception):
    """Rate Limit超過エラー"""

    pass


class GitHubAPIClient:
    """
    GitHub API統合クライアント

    Features:
    - REST API v3統合
    - GraphQL API v4統合
    - Rate Limit自動管理
    - エラーハンドリング
    """

    def __init__(self, token: str):
        """
        Args:
            token: GitHub Personal Access Token
        """
        self.token = token
        self.rest_endpoint = "https://api.github.com"
        self.graphql_endpoint = "https://api.github.com/graphql"

        self.headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "Tech-Auto-Adopter/1.0",
        }

        self.rate_limit_remaining = 5000
        self.rate_limit_reset = None

    async def check_rate_limit(self, session: aiohttp.ClientSession) -> Dict:
        """
        Rate Limit状況を確認

        Returns:
            Dict: Rate Limit情報
        """
        url = f"{self.rest_endpoint}/rate_limit"

        try:
            async with session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    data = await response.json()
                    core = data["resources"]["core"]
                    self.rate_limit_remaining = core["remaining"]
                    self.rate_limit_reset = core["reset"]

                    logger.info(
                        f"Rate Limit: {self.rate_limit_remaining}/5000 remaining"
                    )

                    return core

                logger.warning(f"Failed to check rate limit: {response.status}")
                return {}

        except Exception as e:
            logger.error(f"Error checking rate limit: {e}")
            return {}

    async def _check_and_wait_rate_limit(self) -> None:
        """Rate Limit確認と待機"""
        if self.rate_limit_remaining < 100:
            logger.warning(f"Rate limit low: {self.rate_limit_remaining} remaining")

            if self.rate_limit_reset:
                wait_time = self.rate_limit_reset - datetime.now().timestamp()
                if wait_time > 0:
                    logger.info(f"Waiting {wait_time:.0f}s for rate limit reset...")
                    await asyncio.sleep(wait_time + 1)

    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        labels: Optional[List[str]] = None,
    ) -> Optional[Dict]:
        """
        Issueを作成

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名
            title: Issueタイトル
            body: Issue本文
            labels: ラベルリスト

        Returns:
            Dict: 作成されたIssue情報
        """
        await self._check_and_wait_rate_limit()

        url = f"{self.rest_endpoint}/repos/{owner}/{repo}/issues"
        payload = {"title": title, "body": body}

        if labels:
            payload["labels"] = labels

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    url, headers=self.headers, json=payload
                ) as response:
                    # Rate Limit更新
                    if "X-RateLimit-Remaining" in response.headers:
                        self.rate_limit_remaining = int(
                            response.headers["X-RateLimit-Remaining"]
                        )

                    if response.status == 201:
                        data = await response.json()
                        logger.info(
                            f"✅ Created issue: {owner}/{repo}#{data['number']}"
                        )
                        return data

                    elif response.status == 403:
                        logger.error(f"🚫 Rate limit exceeded or forbidden")
                        raise RateLimitError("Rate limit exceeded")

                    else:
                        error_text = await response.text()
                        logger.error(
                            f"❌ Failed to create issue: {response.status} {error_text}"
                        )
                        return None

            except RateLimitError:
                raise
            except Exception as e:
                logger.error(f"Error creating issue: {e}")
                return None

    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str,
        head: str,
        base: str = "main",
    ) -> Optional[Dict]:
        """
        Pull Requestを作成

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名
            title: PRタイトル
            body: PR本文
            head: ソースブランチ
            base: ターゲットブランチ（デフォルト: main）

        Returns:
            Dict: 作成されたPR情報
        """
        await self._check_and_wait_rate_limit()

        url = f"{self.rest_endpoint}/repos/{owner}/{repo}/pulls"
        payload = {"title": title, "body": body, "head": head, "base": base}

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(
                    url, headers=self.headers, json=payload
                ) as response:
                    # Rate Limit更新
                    if "X-RateLimit-Remaining" in response.headers:
                        self.rate_limit_remaining = int(
                            response.headers["X-RateLimit-Remaining"]
                        )

                    if response.status == 201:
                        data = await response.json()
                        logger.info(f"✅ Created PR: {owner}/{repo}#{data['number']}")
                        return data

                    elif response.status == 403:
                        logger.error(f"🚫 Rate limit exceeded or forbidden")
                        raise RateLimitError("Rate limit exceeded")

                    else:
                        error_text = await response.text()
                        logger.error(
                            f"❌ Failed to create PR: {response.status} {error_text}"
                        )
                        return None

            except RateLimitError:
                raise
            except Exception as e:
                logger.error(f"Error creating PR: {e}")
                return None

    async def get_issue_status(
        self, owner: str, repo: str, issue_number: int
    ) -> Optional[Dict]:
        """
        Issue状態を取得

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名
            issue_number: Issue番号

        Returns:
            Dict: Issue情報
        """
        url = f"{self.rest_endpoint}/repos/{owner}/{repo}/issues/{issue_number}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            "number": data["number"],
                            "state": data["state"],
                            "title": data["title"],
                            "labels": [label["name"] for label in data.get("labels", [])],
                            "created_at": data["created_at"],
                            "updated_at": data["updated_at"],
                            "closed_at": data.get("closed_at"),
                        }

                    logger.warning(
                        f"Failed to get issue status: {response.status}"
                    )
                    return None

            except Exception as e:
                logger.error(f"Error getting issue status: {e}")
                return None

    async def get_pr_status(
        self, owner: str, repo: str, pr_number: int
    ) -> Optional[Dict]:
        """
        PR状態を取得

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名
            pr_number: PR番号

        Returns:
            Dict: PR情報
        """
        url = f"{self.rest_endpoint}/repos/{owner}/{repo}/pulls/{pr_number}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            "number": data["number"],
                            "state": data["state"],
                            "title": data["title"],
                            "merged": data.get("merged", False),
                            "created_at": data["created_at"],
                            "updated_at": data["updated_at"],
                            "closed_at": data.get("closed_at"),
                            "merged_at": data.get("merged_at"),
                        }

                    logger.warning(f"Failed to get PR status: {response.status}")
                    return None

            except Exception as e:
                logger.error(f"Error getting PR status: {e}")
                return None

    async def get_repository_info(self, owner: str, repo: str) -> Optional[Dict]:
        """
        リポジトリ情報を取得

        Args:
            owner: リポジトリオーナー
            repo: リポジトリ名

        Returns:
            Dict: リポジトリ情報
        """
        url = f"{self.rest_endpoint}/repos/{owner}/{repo}"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url, headers=self.headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            "name": data["full_name"],
                            "description": data.get("description"),
                            "stars": data["stargazers_count"],
                            "forks": data["forks_count"],
                            "language": data.get("language"),
                            "default_branch": data["default_branch"],
                            "has_issues": data.get("has_issues", True),
                            "archived": data.get("archived", False),
                        }

                    logger.warning(
                        f"Failed to get repository info: {response.status}"
                    )
                    return None

            except Exception as e:
                logger.error(f"Error getting repository info: {e}")
                return None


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
    client = GitHubAPIClient(github_token)

    # Rate Limit確認
    async with aiohttp.ClientSession() as session:
        rate_limit = await client.check_rate_limit(session)
        print(f"\n✅ Rate Limit: {rate_limit}")

    # テスト: リポジトリ情報取得
    repo_info = await client.get_repository_info("anthropics", "anthropic-sdk-python")
    if repo_info:
        print(f"\n✅ Repository Info:")
        print(f"   Name: {repo_info['name']}")
        print(f"   Stars: {repo_info['stars']}")
        print(f"   Language: {repo_info['language']}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    asyncio.run(main())

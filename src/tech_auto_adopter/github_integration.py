#!/usr/bin/env python3
"""
GitHub Integration - PR作成と管理
"""

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import aiohttp

logger = logging.getLogger(__name__)


@dataclass
class GitHubConfig:
    """GitHub API設定"""

    token: str
    owner: str
    repo: str
    base_url: str = "https://api.github.com"

    @classmethod
    def from_env(cls) -> "GitHubConfig":
        """環境変数から設定を読み込み"""
        # GitHub PATキーファイルから読み込み
        key_file = Path("/Users/admin/Documents/key/GITHUB_PAT_key.txt")
        if key_file.exists():
            token = key_file.read_text().strip()
        else:
            token = os.getenv("GITHUB_TOKEN", "")

        if not token:
            raise ValueError("GitHub token not found. Set GITHUB_TOKEN or create key file.")

        owner = os.getenv("GITHUB_OWNER", "")
        repo = os.getenv("GITHUB_REPO", "")

        if not owner or not repo:
            raise ValueError("GITHUB_OWNER and GITHUB_REPO must be set")

        return cls(token=token, owner=owner, repo=repo)


class GitHubPRManager:
    """GitHub PR管理"""

    def __init__(self, config: GitHubConfig):
        self.config = config
        self.headers = {
            "Authorization": f"Bearer {config.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def create_branch(self, branch_name: str, base_branch: str = "main") -> dict[str, Any]:
        """新しいブランチを作成

        Args:
            branch_name: 作成するブランチ名
            base_branch: ベースブランチ名

        Returns:
            dict: ブランチ情報
        """
        async with aiohttp.ClientSession() as session:
            # ベースブランチの最新コミットSHAを取得
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/git/refs/heads/{base_branch}"
            async with session.get(url, headers=self.headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Failed to get base branch: {error_text}")
                base_ref = await response.json()
                base_sha = base_ref["object"]["sha"]

            # 新しいブランチを作成
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/git/refs"
            data = {"ref": f"refs/heads/{branch_name}", "sha": base_sha}

            async with session.post(url, headers=self.headers, json=data) as response:
                if response.status not in [201, 422]:  # 422 = already exists
                    error_text = await response.text()
                    raise Exception(f"Failed to create branch: {error_text}")
                return await response.json()

    async def create_file(
        self, branch_name: str, file_path: str, content: str, message: str
    ) -> dict[str, Any]:
        """ファイルを作成・更新

        Args:
            branch_name: ブランチ名
            file_path: ファイルパス
            content: ファイル内容
            message: コミットメッセージ

        Returns:
            dict: ファイル作成結果
        """
        import base64

        async with aiohttp.ClientSession() as session:
            # 既存ファイルのSHAを取得（存在する場合）
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/contents/{file_path}"
            params = {"ref": branch_name}

            file_sha = None
            async with session.get(url, headers=self.headers, params=params) as response:
                if response.status == 200:
                    existing_file = await response.json()
                    file_sha = existing_file["sha"]

            # ファイルを作成・更新
            encoded_content = base64.b64encode(content.encode()).decode()
            data = {
                "message": message,
                "content": encoded_content,
                "branch": branch_name,
            }
            if file_sha:
                data["sha"] = file_sha

            async with session.put(url, headers=self.headers, json=data) as response:
                if response.status not in [200, 201]:
                    error_text = await response.text()
                    raise Exception(f"Failed to create file: {error_text}")
                return await response.json()

    async def create_pull_request(
        self, title: str, body: str, head_branch: str, base_branch: str = "main"
    ) -> dict[str, Any]:
        """PRを作成

        Args:
            title: PRタイトル
            body: PR本文
            head_branch: ヘッドブランチ
            base_branch: ベースブランチ

        Returns:
            dict: PR情報
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls"
            data = {
                "title": title,
                "body": body,
                "head": head_branch,
                "base": base_branch,
            }

            async with session.post(url, headers=self.headers, json=data) as response:
                if response.status not in [200, 201]:
                    error_text = await response.text()
                    raise Exception(f"Failed to create PR: {error_text}")
                return await response.json()

    async def get_pull_requests(
        self, state: str = "open", per_page: int = 30
    ) -> list[dict[str, Any]]:
        """PRリストを取得

        Args:
            state: PR状態 (open/closed/all)
            per_page: 1ページあたりの件数

        Returns:
            list: PRリスト
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls"
            params = {"state": state, "per_page": per_page}

            async with session.get(url, headers=self.headers, params=params) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Failed to get PRs: {error_text}")
                return await response.json()

    async def get_pull_request(self, pr_number: int) -> dict[str, Any]:
        """PR詳細を取得

        Args:
            pr_number: PR番号

        Returns:
            dict: PR詳細情報
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls/{pr_number}"

            async with session.get(url, headers=self.headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Failed to get PR: {error_text}")
                return await response.json()

    async def get_pr_commits(self, pr_number: int) -> list[dict[str, Any]]:
        """PRのコミット一覧を取得

        Args:
            pr_number: PR番号

        Returns:
            list: コミットリスト
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls/{pr_number}/commits"

            async with session.get(url, headers=self.headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Failed to get PR commits: {error_text}")
                return await response.json()

    async def get_pr_files(self, pr_number: int) -> list[dict[str, Any]]:
        """PRの変更ファイル一覧を取得

        Args:
            pr_number: PR番号

        Returns:
            list: 変更ファイルリスト
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls/{pr_number}/files"

            async with session.get(url, headers=self.headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Failed to get PR files: {error_text}")
                return await response.json()

    async def merge_pull_request(
        self, pr_number: int, merge_method: str = "merge", commit_title: str | None = None
    ) -> dict[str, Any]:
        """PRをマージ

        Args:
            pr_number: PR番号
            merge_method: マージ方法 (merge/squash/rebase)
            commit_title: コミットタイトル（オプション）

        Returns:
            dict: マージ結果
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls/{pr_number}/merge"
            data: dict[str, Any] = {"merge_method": merge_method}

            if commit_title:
                data["commit_title"] = commit_title

            async with session.put(url, headers=self.headers, json=data) as response:
                if response.status not in [200, 201]:
                    error_text = await response.text()
                    raise Exception(f"Failed to merge PR: {error_text}")
                return await response.json()

    async def close_pull_request(self, pr_number: int) -> dict[str, Any]:
        """PRをクローズ

        Args:
            pr_number: PR番号

        Returns:
            dict: PR情報
        """
        async with aiohttp.ClientSession() as session:
            url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/pulls/{pr_number}"
            data = {"state": "closed"}

            async with session.patch(url, headers=self.headers, json=data) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Failed to close PR: {error_text}")
                return await response.json()


def generate_pr_template(article: dict[str, Any]) -> tuple[str, str]:
    """記事からPRタイトルと本文を生成

    Args:
        article: 記事データ

    Returns:
        tuple: (title, body)
    """
    title = f"tech: Add article - {article['title'][:80]}"

    body = f"""## 📰 記事情報

- **タイトル**: {article['title']}
- **サイト**: {article['site']}
- **公開日**: {article.get('published_at', 'N/A')}
- **URL**: {article['canonical_url']}

## 📊 評価スコア

- **総合スコア**: {article.get('total_score', 0):.1f}/100
- **品質スコア**: {article.get('quality_score', 0):.1f}/100
- **セキュリティスコア**: {article.get('security_score', 0):.1f}/100
- **互換性スコア**: {article.get('compatibility_score', 0):.1f}/100

## 📝 サマリー

{article.get('summary', 'N/A')}

## ✅ チェックリスト

- [ ] 記事の内容を確認した
- [ ] プロジェクトに関連性がある
- [ ] セキュリティリスクがない
- [ ] 採用する価値がある

---

🤖 このPRはTech Auto-Adopter Dashboardによって自動生成されました。
"""
    return title, body

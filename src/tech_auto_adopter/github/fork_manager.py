#!/usr/bin/env python3
"""
Fork Manager - GitHubリポジトリフォーク管理システム

Phase 17: PR Generator Complete Implementation
"""

import asyncio
import logging
from typing import Dict, Optional

from .client import GitHubAPIClient

logger = logging.getLogger(__name__)


class ForkManager:
    """
    GitHubリポジトリフォーク管理システム

    Features:
    - リポジトリフォーク作成
    - 既存フォーク検出
    - フォーク完了待機（ポーリング）
    - エラーハンドリング
    """

    def __init__(self, github_client: GitHubAPIClient):
        """
        Args:
            github_client: GitHub APIクライアント
        """
        self.github_client = github_client

    async def get_fork_info(
        self, owner: str, repo: str, username: str
    ) -> Optional[Dict]:
        """
        既存フォーク情報を取得

        Args:
            owner: オリジナルリポジトリのオーナー
            repo: オリジナルリポジトリ名
            username: フォーク先ユーザー名

        Returns:
            Dict: フォーク情報（存在する場合）
            None: フォークが存在しない場合
        """
        try:
            # ユーザーのリポジトリ一覧から検索
            url = f"{self.github_client.rest_endpoint}/users/{username}/repos"

            async with self.github_client._get_session() as session:
                async with session.get(
                    url,
                    headers=self.github_client._get_headers(),
                    params={"type": "owner", "per_page": 100},
                ) as response:
                    if response.status == 200:
                        repos = await response.json()

                        # フォークを探す
                        for r in repos:
                            if (
                                r.get("fork")
                                and r.get("parent", {}).get("full_name")
                                == f"{owner}/{repo}"
                            ):
                                logger.info(
                                    f"✅ Found existing fork: {r['full_name']}"
                                )
                                return {
                                    "clone_url": r["clone_url"],
                                    "ssh_url": r["ssh_url"],
                                    "owner": r["owner"]["login"],
                                    "name": r["name"],
                                    "full_name": r["full_name"],
                                    "html_url": r["html_url"],
                                }

                        logger.info(f"ℹ️  No existing fork found for {owner}/{repo}")
                        return None
                    else:
                        logger.warning(
                            f"Failed to get user repos: {response.status}"
                        )
                        return None

        except Exception as e:
            logger.error(f"Error checking for existing fork: {e}")
            return None

    async def create_fork(self, owner: str, repo: str) -> Optional[Dict]:
        """
        リポジトリをフォーク

        Args:
            owner: オリジナルリポジトリのオーナー
            repo: オリジナルリポジトリ名

        Returns:
            Dict: フォーク情報（成功時）
            None: 失敗時
        """
        logger.info(f"🔀 Creating fork: {owner}/{repo}")

        try:
            url = f"{self.github_client.rest_endpoint}/repos/{owner}/{repo}/forks"

            async with self.github_client._get_session() as session:
                async with session.post(
                    url, headers=self.github_client._get_headers()
                ) as response:
                    if response.status in [200, 202]:
                        fork_data = await response.json()

                        logger.info(
                            f"✅ Fork created: {fork_data['full_name']} (status: {response.status})"
                        )

                        return {
                            "clone_url": fork_data["clone_url"],
                            "ssh_url": fork_data["ssh_url"],
                            "owner": fork_data["owner"]["login"],
                            "name": fork_data["name"],
                            "full_name": fork_data["full_name"],
                            "html_url": fork_data["html_url"],
                        }
                    else:
                        error_data = await response.json()
                        logger.error(
                            f"❌ Fork creation failed: {response.status} - {error_data.get('message', 'Unknown error')}"
                        )
                        return None

        except Exception as e:
            logger.error(f"❌ Error creating fork: {e}")
            return None

    async def wait_for_fork_ready(
        self, owner: str, repo: str, timeout: int = 60
    ) -> bool:
        """
        フォーク完了を待機

        Args:
            owner: フォークのオーナー（通常は認証ユーザー）
            repo: フォークのリポジトリ名
            timeout: タイムアウト秒数（デフォルト: 60秒）

        Returns:
            bool: フォークが利用可能になったらTrue、タイムアウトならFalse
        """
        logger.info(f"⏳ Waiting for fork to be ready: {owner}/{repo}")

        start_time = asyncio.get_event_loop().time()
        poll_interval = 5  # 5秒ごとにポーリング

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time

            if elapsed > timeout:
                logger.warning(f"⏱️  Timeout waiting for fork: {owner}/{repo}")
                return False

            try:
                # フォークの存在確認
                url = (
                    f"{self.github_client.rest_endpoint}/repos/{owner}/{repo}"
                )

                async with self.github_client._get_session() as session:
                    async with session.get(
                        url, headers=self.github_client._get_headers()
                    ) as response:
                        if response.status == 200:
                            logger.info(
                                f"✅ Fork is ready: {owner}/{repo} (after {elapsed:.1f}s)"
                            )
                            return True
                        elif response.status == 404:
                            logger.debug(
                                f"Fork not yet available, retrying in {poll_interval}s..."
                            )
                        else:
                            logger.warning(
                                f"Unexpected status {response.status}, retrying..."
                            )

            except Exception as e:
                logger.warning(f"Error checking fork status: {e}, retrying...")

            # 次のポーリングまで待機
            await asyncio.sleep(poll_interval)

    async def fork_repository(
        self, owner: str, repo: str, wait_for_ready: bool = True
    ) -> Optional[Dict]:
        """
        リポジトリをフォーク（既存確認付き）

        Args:
            owner: オリジナルリポジトリのオーナー
            repo: オリジナルリポジトリ名
            wait_for_ready: フォーク完了を待機するか（デフォルト: True）

        Returns:
            Dict: フォーク情報
            None: 失敗時

        Flow:
            1. 認証ユーザー名を取得
            2. 既存フォークを確認
            3. 既存あり → 既存フォーク情報を返す
            4. 既存なし → 新規フォークを作成
            5. wait_for_ready=True → フォーク完了を待機
        """
        logger.info(f"🚀 Fork repository: {owner}/{repo}")

        # 1. 認証ユーザー名を取得
        try:
            url = f"{self.github_client.rest_endpoint}/user"

            async with self.github_client._get_session() as session:
                async with session.get(
                    url, headers=self.github_client._get_headers()
                ) as response:
                    if response.status == 200:
                        user_data = await response.json()
                        username = user_data["login"]
                        logger.info(f"✅ Authenticated as: {username}")
                    else:
                        logger.error(
                            f"Failed to get authenticated user: {response.status}"
                        )
                        return None

        except Exception as e:
            logger.error(f"Error getting authenticated user: {e}")
            return None

        # 2. 既存フォークを確認
        existing_fork = await self.get_fork_info(owner, repo, username)

        if existing_fork:
            logger.info(
                f"✅ Using existing fork: {existing_fork['full_name']}"
            )
            return existing_fork

        # 3. 新規フォークを作成
        fork_info = await self.create_fork(owner, repo)

        if not fork_info:
            return None

        # 4. フォーク完了を待機（オプション）
        if wait_for_ready:
            ready = await self.wait_for_fork_ready(
                fork_info["owner"], fork_info["name"], timeout=60
            )

            if not ready:
                logger.warning(
                    f"⚠️  Fork created but not yet ready: {fork_info['full_name']}"
                )
                # フォークは作成されたが、まだ利用できない可能性がある

        logger.info(f"🎉 Fork repository completed: {fork_info['full_name']}")

        return fork_info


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

    # Fork Manager初期化
    fork_manager = ForkManager(github_client)

    # テスト: 小さいリポジトリをフォーク（例）
    test_owner = "anthropics"
    test_repo = "anthropic-quickstarts"  # 小さいリポジトリ

    print(f"\n🔀 Testing fork: {test_owner}/{test_repo}")

    # フォーク実行
    fork_info = await fork_manager.fork_repository(
        test_owner, test_repo, wait_for_ready=True
    )

    if fork_info:
        print("\n✅ Fork successful!")
        print(f"   Full name: {fork_info['full_name']}")
        print(f"   Clone URL: {fork_info['clone_url']}")
        print(f"   HTML URL: {fork_info['html_url']}")
    else:
        print("\n❌ Fork failed")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    asyncio.run(main())

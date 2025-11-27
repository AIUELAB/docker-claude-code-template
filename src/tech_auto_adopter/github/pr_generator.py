#!/usr/bin/env python3
"""
PR Generator - GitHub PR自動生成システム

Phase 17: PR Generator Complete Implementation
"""

import logging
from pathlib import Path
from typing import Dict, Optional

from .client import GitHubAPIClient
from .fork_manager import ForkManager
from .git_operations import GitOperations
from .mcp_pr_creator import MCPPRCreator
from .readme_pr_creator import READMEPRCreator

logger = logging.getLogger(__name__)


class PRGenerator:
    """
    GitHub PR自動生成システム（完全版）

    Features:
    - MCP統合提案PR作成（完全実装）
    - README改善PR作成（完全実装）
    - フォーク→クローン→変更→コミット→プッシュ→PR の完全自動化
    """

    def __init__(
        self,
        github_client: GitHubAPIClient,
        templates_dir: Optional[Path] = None,
        github_token: Optional[str] = None,
    ):
        """
        Args:
            github_client: GitHub APIクライアント
            templates_dir: テンプレートディレクトリ
            github_token: GitHub Token（Git認証用）
        """
        self.github_client = github_client
        self.templates_dir = templates_dir or Path("templates/github")
        self.github_token = github_token

        # 実行制限
        self.max_prs_per_week = 5
        self.prs_created_this_week = 0

        # サブコンポーネント初期化
        self.fork_manager = ForkManager(github_client)
        self.git_ops = GitOperations()

        self.mcp_pr_creator = MCPPRCreator(
            github_client,
            self.fork_manager,
            self.git_ops,
            templates_dir,
            github_token,
        )

        self.readme_pr_creator = READMEPRCreator(
            github_client,
            self.fork_manager,
            self.git_ops,
            templates_dir,
            github_token,
        )

    async def create_mcp_integration_pr(
        self, owner: str, repo: str, server_info: Dict
    ) -> Optional[Dict]:
        """
        MCP統合提案PRを作成（完全実装）

        Args:
            owner: オリジナルリポジトリオーナー
            repo: オリジナルリポジトリ名
            server_info: MCPサーバー情報
                - name: サーバー名
                - command: 実行コマンド
                - args: 引数リスト
                - env: 環境変数辞書（オプション）
                - description: 説明（オプション）

        Returns:
            Dict: 作成されたPR情報
        """
        logger.info(f"🔌 Creating MCP integration PR for {owner}/{repo}")

        # 週次制限チェック
        if self.prs_created_this_week >= self.max_prs_per_week:
            logger.warning(
                f"⚠️  Weekly PR limit reached: {self.prs_created_this_week}/{self.max_prs_per_week}"
            )
            return None

        # MCP PR Creator呼び出し
        pr_result = await self.mcp_pr_creator.create_mcp_integration_pr(
            owner, repo, server_info
        )

        if pr_result:
            self.prs_created_this_week += 1
            logger.info(f"✅ PR created successfully ({self.prs_created_this_week}/{self.max_prs_per_week} this week)")

        return pr_result

    async def create_readme_improvement_pr(
        self, owner: str, repo: str
    ) -> Optional[Dict]:
        """
        README改善PRを作成（完全実装）

        Args:
            owner: オリジナルリポジトリオーナー
            repo: オリジナルリポジトリ名

        Returns:
            Dict: 作成されたPR情報
        """
        logger.info(f"📚 Creating README improvement PR for {owner}/{repo}")

        # 週次制限チェック
        if self.prs_created_this_week >= self.max_prs_per_week:
            logger.warning(
                f"⚠️  Weekly PR limit reached: {self.prs_created_this_week}/{self.max_prs_per_week}"
            )
            return None

        # README PR Creator呼び出し
        pr_result = await self.readme_pr_creator.create_readme_improvement_pr(
            owner, repo
        )

        if pr_result:
            self.prs_created_this_week += 1
            logger.info(f"✅ PR created successfully ({self.prs_created_this_week}/{self.max_prs_per_week} this week)")

        return pr_result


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

    # PR Generator初期化
    pr_generator = PRGenerator(github_client, templates_dir=Path("templates/github"))

    print("\n✅ PR Generator initialized (design phase)")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    import asyncio

    asyncio.run(main())

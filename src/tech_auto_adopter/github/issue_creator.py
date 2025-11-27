#!/usr/bin/env python3
"""
Issue Creator - GitHub Issue自動作成システム

Phase 16: GitHub Integration Enhancement
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .client import GitHubAPIClient

logger = logging.getLogger(__name__)


class IssueCreator:
    """
    GitHub Issue自動作成システム

    Features:
    - 発見候補レビュー依頼Issue作成
    - ドキュメント改善Issue作成
    - テンプレート管理
    - バッチ作成
    """

    def __init__(
        self, github_client: GitHubAPIClient, templates_dir: Optional[Path] = None
    ):
        """
        Args:
            github_client: GitHub APIクライアント
            templates_dir: テンプレートディレクトリ
        """
        self.github_client = github_client
        self.templates_dir = templates_dir or Path("templates/github")

        # 実行制限
        self.max_issues_per_day = 10
        self.issues_created_today = 0
        self.last_creation_date = None

    def _load_template(self, template_name: str) -> str:
        """
        テンプレートを読み込み

        Args:
            template_name: テンプレートファイル名

        Returns:
            str: テンプレート内容
        """
        template_file = self.templates_dir / template_name

        if not template_file.exists():
            logger.error(f"Template not found: {template_file}")
            return ""

        try:
            return template_file.read_text(encoding="utf-8")
        except Exception as e:
            logger.error(f"Error loading template: {e}")
            return ""

    def _format_template(self, template: str, variables: Dict) -> str:
        """
        テンプレートに変数を埋め込み

        Args:
            template: テンプレート文字列
            variables: 変数辞書

        Returns:
            str: フォーマット済みテンプレート
        """
        try:
            return template.format(**variables)
        except KeyError as e:
            logger.error(f"Missing template variable: {e}")
            return template

    def _check_daily_limit(self) -> bool:
        """
        日次制限をチェック

        Returns:
            bool: 作成可能ならTrue
        """
        today = datetime.now().date()

        if self.last_creation_date != today:
            # 日付が変わったのでリセット
            self.issues_created_today = 0
            self.last_creation_date = today

        if self.issues_created_today >= self.max_issues_per_day:
            logger.warning(
                f"⚠️  Daily issue limit reached: {self.issues_created_today}/{self.max_issues_per_day}"
            )
            return False

        return True

    async def create_review_request_issue(
        self, target_repo: str, candidate: Dict
    ) -> Optional[Dict]:
        """
        発見候補レビュー依頼Issueを作成

        Args:
            target_repo: Issue作成先リポジトリ（例: "owner/repo"）
            candidate: 発見候補データ

        Returns:
            Dict: 作成されたIssue情報
        """
        if not self._check_daily_limit():
            return None

        # テンプレート読み込み
        template = self._load_template("issue_review_request.md")

        if not template:
            logger.error("Failed to load review request template")
            return None

        # 変数準備
        repository_name = candidate.get("repository", "Unknown")
        metadata = candidate.get("metadata", {})
        evaluation = metadata.get("evaluation", {})

        categories = evaluation.get("categories", [])
        use_cases = evaluation.get("use_cases", [])

        categories_text = "\n".join([f"- {cat}" for cat in categories])
        use_cases_text = "\n".join([f"- {uc}" for uc in use_cases])

        variables = {
            "repository_name": repository_name,
            "score": candidate.get("score", 0.0),
            "discovered_at": candidate.get("discovered_at", "Unknown"),
            "stars": metadata.get("stars", 0),
            "forks": metadata.get("forks", 0),
            "language": metadata.get("language", "Unknown"),
            "updated_at": metadata.get("updated_at", "Unknown"),
            "categories": categories_text or "- Not categorized",
            "use_cases": use_cases_text or "- Not specified",
            "search_query": candidate.get("reason", "Unknown"),
            "additional_notes": f"Repository URL: https://github.com/{repository_name}",
        }

        # テンプレート適用
        body = self._format_template(template, variables)

        # Issue作成
        owner, repo = target_repo.split("/")
        title = f"🔍 Review: {repository_name} (Score: {variables['score']:.1f})"
        labels = ["discovery", "review-needed", "auto-generated"]

        issue = await self.github_client.create_issue(
            owner=owner, repo=repo, title=title, body=body, labels=labels
        )

        if issue:
            self.issues_created_today += 1
            logger.info(
                f"✅ Created review request issue: {target_repo}#{issue['number']}"
            )

        return issue

    async def create_doc_improvement_issue(
        self, target_repo: str, repository_name: str, analysis: Dict
    ) -> Optional[Dict]:
        """
        ドキュメント改善Issueを作成

        Args:
            target_repo: Issue作成先リポジトリ（通常は対象リポジトリ自体）
            repository_name: 対象リポジトリ名
            analysis: ドキュメント分析結果

        Returns:
            Dict: 作成されたIssue情報
        """
        if not self._check_daily_limit():
            return None

        # テンプレート読み込み
        template = self._load_template("issue_doc_improvement.md")

        if not template:
            logger.error("Failed to load doc improvement template")
            return None

        # 変数準備
        missing_sections = analysis.get("missing_sections", [])
        enhancement_opportunities = analysis.get("enhancement_opportunities", [])

        missing_sections_text = "\n".join(
            [f"- {section}" for section in missing_sections]
        )
        enhancement_text = "\n".join(
            [f"- {opp}" for opp in enhancement_opportunities]
        )

        variables = {
            "repository_name": repository_name,
            "category": analysis.get("category", "General"),
            "readme_score": analysis.get("readme_score", 5),
            "doc_coverage": analysis.get("doc_coverage", 50),
            "missing_count": len(missing_sections),
            "missing_sections": missing_sections_text
            or "- All standard sections present",
            "enhancement_opportunities": enhancement_text
            or "- Consider adding more code examples",
            "mcp_integration_suggestion": analysis.get(
                "mcp_suggestion",
                "Consider adding MCP server configuration for Claude Code integration.",
            ),
            "examples": analysis.get("examples", "See similar projects for reference."),
            "implementation_guide": analysis.get(
                "guide", "Follow standard documentation best practices."
            ),
        }

        # テンプレート適用
        body = self._format_template(template, variables)

        # Issue作成
        owner, repo = target_repo.split("/")
        title = f"📚 Documentation Improvement Suggestions"
        labels = ["documentation", "enhancement", "auto-generated"]

        issue = await self.github_client.create_issue(
            owner=owner, repo=repo, title=title, body=body, labels=labels
        )

        if issue:
            self.issues_created_today += 1
            logger.info(
                f"✅ Created doc improvement issue: {target_repo}#{issue['number']}"
            )

        return issue

    async def create_batch_review_issues(
        self, target_repo: str, candidates: List[Dict], max_count: int = 5
    ) -> List[Dict]:
        """
        複数の発見候補に対して一括でレビュー依頼Issueを作成

        Args:
            target_repo: Issue作成先リポジトリ
            candidates: 発見候補リスト
            max_count: 最大作成数

        Returns:
            List[Dict]: 作成されたIssueリスト
        """
        logger.info(
            f"🚀 Creating batch review issues: {len(candidates)} candidates, max {max_count}"
        )

        issues = []
        created_count = 0

        for candidate in candidates:
            if created_count >= max_count:
                logger.info(f"⏸️  Reached max count: {max_count}")
                break

            if not self._check_daily_limit():
                logger.warning("⏸️  Reached daily limit")
                break

            issue = await self.create_review_request_issue(target_repo, candidate)

            if issue:
                issues.append(issue)
                created_count += 1

        logger.info(
            f"✅ Batch creation completed: {len(issues)}/{len(candidates)} issues created"
        )

        return issues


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

    # Issue Creator初期化
    issue_creator = IssueCreator(
        github_client, templates_dir=Path("templates/github")
    )

    # テスト候補データ
    test_candidate = {
        "repository": "test-org/test-repo",
        "score": 45.0,
        "discovered_at": "2025-11-07T10:00:00Z",
        "reason": "claude anthropic in:name,description",
        "metadata": {
            "stars": 150,
            "forks": 25,
            "language": "Python",
            "updated_at": "2025-11-01T10:00:00Z",
            "evaluation": {
                "categories": ["MCP Server", "Claude Integration"],
                "use_cases": ["AI Development", "Code Assistance"],
            },
        },
    }

    # デモ: テンプレート確認のみ（実際のIssue作成はコメントアウト）
    template = issue_creator._load_template("issue_review_request.md")
    print("\n✅ Loaded template:")
    print(template[:200] + "...")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    import asyncio

    asyncio.run(main())

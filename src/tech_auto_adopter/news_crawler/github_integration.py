"""
GitHub Integration - GitHub自動連携システム

採用記事のIssueとPRを自動作成します。
"""

import base64
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..models import TechEvaluation
from .models import NewsArticle

logger = logging.getLogger(__name__)

# Note: GitHub MCP toolsは実行時にClaude Codeから呼び出されます
# このモジュールでは、MCP toolsの呼び出し準備のみを行います


class GitHubIntegration:
    """GitHub連携システム"""

    def __init__(
        self,
        repo_owner: Optional[str] = None,
        repo_name: Optional[str] = None,
        enable_pr: bool = True,
        enable_issue: bool = True
    ):
        """
        初期化

        Args:
            repo_owner: リポジトリオーナー（環境変数GITHUB_OWNER優先）
            repo_name: リポジトリ名（環境変数GITHUB_REPO優先）
            enable_pr: PR作成を有効化
            enable_issue: Issue作成を有効化
        """
        self.repo_owner = repo_owner or os.getenv('GITHUB_OWNER', '')
        self.repo_name = repo_name or os.getenv('GITHUB_REPO', '')
        self.enable_pr = enable_pr
        self.enable_issue = enable_issue

        # リポジトリ情報が設定されていない場合は警告
        if not self.repo_owner or not self.repo_name:
            logger.warning(
                "⚠️  GitHub repository not configured. "
                "Set GITHUB_OWNER and GITHUB_REPO environment variables."
            )

        logger.info(f"✅ GitHub integration initialized: {self.repo_owner}/{self.repo_name}")

    def create_issue(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation
    ) -> Optional[str]:
        """
        記事のIssueを作成

        Args:
            article: ニュース記事
            evaluation: 評価結果

        Returns:
            Issue URL or None
        """
        if not self.enable_issue:
            logger.info("ℹ️  Issue creation disabled")
            return None

        if not self.repo_owner or not self.repo_name:
            logger.warning("⚠️  GitHub repository not configured")
            return None

        # Issueタイトル
        title = f"[Tech Article] {article.title}"

        # Issue本文
        body = self._generate_issue_body(article, evaluation)

        # ラベル
        labels = self._determine_labels(article, evaluation)

        logger.info(f"📝 Creating GitHub Issue: {title[:50]}...")
        logger.info(f"   Repository: {self.repo_owner}/{self.repo_name}")
        logger.info(f"   Labels: {', '.join(labels)}")

        # TODO: GitHub MCP toolsを使用してIssue作成
        # Claude Codeが実行時に mcp__github__issue_write を呼び出します
        #
        # 使用例:
        # mcp__github__issue_write(
        #     method='create',
        #     owner=self.repo_owner,
        #     repo=self.repo_name,
        #     title=title,
        #     body=body,
        #     labels=labels
        # )
        #
        # 現在はプレースホルダー（Phase 6.1で実装予定）
        issue_url = f"https://github.com/{self.repo_owner}/{self.repo_name}/issues/XXX"

        logger.info(f"ℹ️  Issue作成準備完了（Claude Code実行時にMCP toolsを使用）")
        logger.info(f"   Placeholder URL: {issue_url}")
        return None

    def create_pr(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation,
        document_path: str,
        branch_name: Optional[str] = None
    ) -> Optional[str]:
        """
        ドキュメント追加のPRを作成

        Args:
            article: ニュース記事
            evaluation: 評価結果
            document_path: ドキュメントファイルパス
            branch_name: ブランチ名（自動生成も可能）

        Returns:
            PR URL or None
        """
        if not self.enable_pr:
            logger.info("ℹ️  PR creation disabled")
            return None

        if not self.repo_owner or not self.repo_name:
            logger.warning("⚠️  GitHub repository not configured")
            return None

        # ブランチ名生成
        if not branch_name:
            date_str = datetime.now().strftime("%Y%m%d")
            safe_title = self._sanitize_branch_name(article.title)
            branch_name = f"tech-article/{article.site}/{date_str}/{safe_title}"

        # PRタイトル
        pr_title = f"Add tech article: {article.title}"

        # PR本文
        pr_body = self._generate_pr_body(article, evaluation, document_path)

        logger.info(f"📝 Creating GitHub PR: {pr_title[:50]}...")
        logger.info(f"   Repository: {self.repo_owner}/{self.repo_name}")
        logger.info(f"   Branch: {branch_name}")

        # GitHub MCP toolsを使用してPR作成
        # 注意: この関数は準備のみを行い、実際のMCP tool呼び出しは
        #       Claude Codeが実行時にインタラクティブに行います

        logger.info("📋 PR作成準備:")
        logger.info(f"   Step 1: ブランチ作成 ({branch_name})")
        logger.info(f"   Step 2: ファイルコミット ({document_path})")
        logger.info(f"   Step 3: PR作成")
        logger.info("")
        logger.info("⚠️  Claude CodeがMCP toolsを呼び出します：")
        logger.info("")
        logger.info("   # Step 1: ブランチ作成")
        logger.info(f"   mcp__github__create_branch(")
        logger.info(f"       owner='{self.repo_owner}',")
        logger.info(f"       repo='{self.repo_name}',")
        logger.info(f"       branch='{branch_name}'")
        logger.info("   )")
        logger.info("")
        logger.info("   # Step 2: ファイルコミット")
        logger.info("   with open(document_path, 'r', encoding='utf-8') as f:")
        logger.info("       file_content = f.read()")
        logger.info("")
        logger.info(f"   mcp__github__create_or_update_file(")
        logger.info(f"       owner='{self.repo_owner}',")
        logger.info(f"       repo='{self.repo_name}',")
        logger.info(f"       path='{document_path}',")
        logger.info("       content=file_content,")
        logger.info(f"       message='Add tech article: {article.title[:50]}...',")
        logger.info(f"       branch='{branch_name}'")
        logger.info("   )")
        logger.info("")
        logger.info("   # Step 3: PR作成")
        logger.info(f"   mcp__github__create_pull_request(")
        logger.info(f"       owner='{self.repo_owner}',")
        logger.info(f"       repo='{self.repo_name}',")
        logger.info(f"       title='{pr_title}',")
        logger.info("       body='<上記のPR本文>',")
        logger.info(f"       head='{branch_name}',")
        logger.info("       base='main'")
        logger.info("   )")
        logger.info("")

        # Placeholder URL（実際のPR作成はClaude Codeが実行）
        pr_url = None
        logger.info("✅ PR作成準備完了（Claude Code実行時にMCP toolsを使用）")

        return pr_url

    def _generate_issue_body(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation
    ) -> str:
        """
        Issue本文を生成

        Args:
            article: ニュース記事
            evaluation: 評価結果

        Returns:
            Issue本文
        """
        body = f"## 記事情報\n\n"
        body += f"- **タイトル**: {article.title}\n"
        body += f"- **URL**: {article.canonical_url}\n"
        body += f"- **ソース**: {article.site}\n"

        if article.author:
            body += f"- **著者**: {article.author}\n"

        if article.published_at:
            body += f"- **公開日**: {article.published_at.strftime('%Y-%m-%d')}\n"

        body += f"\n## 評価スコア\n\n"
        body += f"- **総合スコア**: {evaluation.total_score:.1f}/100\n"
        body += f"- **採用推奨**: {'✅ Yes' if evaluation.should_adopt else '⏳ Review Required'}\n"

        body += f"\n### スコア内訳\n\n"
        body += f"- 人気度: {evaluation.popularity_score:.1f}/100\n"
        body += f"- 品質: {evaluation.quality_score:.1f}/100\n"
        body += f"- セキュリティ: {evaluation.security_score:.1f}/100\n"
        body += f"- 互換性: {evaluation.compatibility_score:.1f}/100\n"

        if article.summary:
            body += f"\n## 要約\n\n{article.summary}\n"

        if article.tags:
            body += f"\n## タグ\n\n{', '.join(article.tags)}\n"

        body += f"\n---\n"
        body += f"*自動生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        body += f"*Tech Auto-Adopter News Crawler System*\n"

        return body

    def _generate_pr_body(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation,
        document_path: str
    ) -> str:
        """
        PR本文を生成

        Args:
            article: ニュース記事
            evaluation: 評価結果
            document_path: ドキュメントファイルパス

        Returns:
            PR本文
        """
        body = f"## 変更内容\n\n"
        body += f"Tech Auto-Adopter News Crawlerシステムにより自動採用された記事のドキュメントを追加しました。\n\n"

        body += f"## 記事情報\n\n"
        body += f"- **タイトル**: {article.title}\n"
        body += f"- **URL**: {article.canonical_url}\n"
        body += f"- **ソース**: {article.site}\n"
        body += f"- **ドキュメント**: {document_path}\n"

        body += f"\n## 評価スコア\n\n"
        body += f"- **総合スコア**: {evaluation.total_score:.1f}/100\n"
        body += f"- **採用理由**: スコア{evaluation.total_score:.1f}が閾値70.0を上回りました\n"

        if article.summary:
            body += f"\n## 要約\n\n{article.summary}\n"

        body += f"\n## チェックリスト\n\n"
        body += f"- [x] ドキュメント生成完了\n"
        body += f"- [x] 評価スコア確認（{evaluation.total_score:.1f}/100）\n"
        body += f"- [ ] 内容レビュー\n"
        body += f"- [ ] マージ承認\n"

        body += f"\n---\n"
        body += f"*自動生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        body += f"*Tech Auto-Adopter News Crawler System*\n"

        return body

    def _determine_labels(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation
    ) -> list[str]:
        """
        Issue/PRラベルを決定

        Args:
            article: ニュース記事
            evaluation: 評価結果

        Returns:
            ラベルリスト
        """
        labels = ["tech-article", "auto-adopted"]

        # ソース別ラベル
        labels.append(f"source:{article.site}")

        # スコア別ラベル
        if evaluation.total_score >= 90:
            labels.append("high-priority")
        elif evaluation.total_score >= 80:
            labels.append("medium-priority")

        # カテゴリ別ラベル（タグから推測）
        if article.tags:
            for tag in article.tags:
                tag_lower = tag.lower()
                if 'mcp' in tag_lower or 'claude' in tag_lower:
                    labels.append("category:mcp")
                    break
                elif 'ai' in tag_lower or 'ml' in tag_lower:
                    labels.append("category:ai")
                    break

        return labels

    def _sanitize_branch_name(self, title: str, max_length: int = 40) -> str:
        """
        ブランチ名として安全な文字列に変換

        Args:
            title: 元のタイトル
            max_length: 最大文字数

        Returns:
            安全なブランチ名
        """
        # 使用可能文字のみ残す
        safe = "".join(c for c in title if c.isalnum() or c in (' ', '-'))
        # 空白をハイフンに置換
        safe = safe.replace(' ', '-')
        # 連続ハイフンを1つに
        while '--' in safe:
            safe = safe.replace('--', '-')
        # 最大長に制限
        safe = safe[:max_length]
        # 末尾のハイフンを除去
        safe = safe.strip('-')

        return safe.lower() if safe else "article"

    def is_configured(self) -> bool:
        """
        GitHub連携が設定されているか確認

        Returns:
            設定済みの場合True
        """
        return bool(self.repo_owner and self.repo_name)

    def get_stats(self) -> dict:
        """
        GitHub連携統計を取得

        Returns:
            統計情報
        """
        return {
            'configured': self.is_configured(),
            'repository': f"{self.repo_owner}/{self.repo_name}" if self.is_configured() else None,
            'pr_enabled': self.enable_pr,
            'issue_enabled': self.enable_issue,
        }

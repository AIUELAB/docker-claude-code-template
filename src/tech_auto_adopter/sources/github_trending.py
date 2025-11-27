#!/usr/bin/env python3
"""
GitHub Trending Crawler for Tech Auto-Adopter

GitHub Trendingリポジトリを収集して技術情報として保存
"""

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests
import yaml

from ..models import TechArticle, TechCategory, TechSource

logger = logging.getLogger(__name__)


class GitHubTrendingCrawler:
    """GitHub Trendingクローラー"""

    def __init__(self, config_path: str | Path = "config/sources.yaml"):
        """
        初期化

        Args:
            config_path: ソース設定ファイルのパス
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()

        # GitHub API token
        self.github_token = os.getenv("GITHUB_TOKEN") or os.getenv("GITHUB_PAT")
        if not self.github_token:
            logger.warning("GITHUB_TOKEN not set. API rate limit will be restricted.")

        self.headers = {
            "Accept": "application/vnd.github+json",
        }
        if self.github_token:
            self.headers["Authorization"] = f"Bearer {self.github_token}"

        self.api_base_url = "https://api.github.com"

    def _load_config(self) -> dict[str, Any]:
        """設定ファイルを読み込み"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _get_category_from_config(self, category_str: str) -> TechCategory:
        """カテゴリ文字列をTechCategoryに変換"""
        category_mapping = {
            "python": TechCategory.PYTHON_PACKAGE,
            "swift": TechCategory.LIBRARY,
            "dev_tool": TechCategory.DEV_TOOL,
            "mcp_server": TechCategory.MCP_SERVER,
        }
        return category_mapping.get(category_str, TechCategory.LIBRARY)

    def _search_repositories(
        self,
        language: str,
        min_stars: int = 0,
        topics: list[str] | None = None,
        max_age_days: int = 7
    ) -> list[dict[str, Any]]:
        """
        GitHub REST APIでリポジトリを検索

        Args:
            language: プログラミング言語
            min_stars: 最小スター数
            topics: トピック（タグ）リスト
            max_age_days: 最大経過日数

        Returns:
            リポジトリ情報のリスト
        """
        # 検索クエリの構築
        query_parts = [f"language:{language}"]

        if min_stars > 0:
            query_parts.append(f"stars:>={min_stars}")

        if topics:
            for topic in topics:
                query_parts.append(f"topic:{topic}")

        # 日付範囲
        since_date = (datetime.now(timezone.utc) - timedelta(days=max_age_days)).strftime("%Y-%m-%d")
        query_parts.append(f"created:>={since_date}")

        query = " ".join(query_parts)

        # API リクエスト
        url = f"{self.api_base_url}/search/repositories"
        params = {
            "q": query,
            "sort": "stars",
            "order": "desc",
            "per_page": 30,  # 最大30件
        }

        try:
            logger.info(f"Searching GitHub: {query}")
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            repositories = data.get("items", [])
            logger.info(f"Found {len(repositories)} repositories for {language}")
            return repositories

        except requests.exceptions.RequestException as e:
            logger.error(f"GitHub API request failed: {e}")
            return []

    def _filter_repository(self, repo: dict[str, Any], filters: dict[str, Any]) -> bool:
        """
        リポジトリがフィルタ条件を満たすか判定

        Args:
            repo: リポジトリ情報
            filters: フィルタ設定

        Returns:
            条件を満たす場合True
        """
        # アーカイブ済み除外
        if filters.get("exclude_archived", False) and repo.get("archived", False):
            logger.debug(f"Filtered (archived): {repo.get('full_name')}")
            return False

        # スター数フィルタ
        min_stars = filters.get("min_stars", 0)
        stars = repo.get("stargazers_count", 0)
        if stars < min_stars:
            logger.debug(f"Filtered (stars: {stars} < {min_stars}): {repo.get('full_name')}")
            return False

        # トピックフィルタ
        required_topics = filters.get("topics", [])
        if required_topics:
            repo_topics = repo.get("topics", [])
            if not any(topic in repo_topics for topic in required_topics):
                logger.debug(f"Filtered (topics): {repo.get('full_name')}")
                return False

        return True

    def _repo_to_article(self, repo: dict[str, Any], category: TechCategory) -> TechArticle:
        """
        GitHubリポジトリ情報をTechArticleに変換

        Args:
            repo: リポジトリ情報
            category: カテゴリ

        Returns:
            TechArticle
        """
        # 作成日時の取得
        created_at = repo.get("created_at")
        published_at = None
        if created_at:
            published_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))

        # 説明文の取得
        description = repo.get("description") or "No description provided."

        # タグ（トピック）の取得
        tags = repo.get("topics", [])

        # パッケージ名の取得（リポジトリ名を使用）
        package_name = repo.get("name", "")

        return TechArticle(
            title=repo.get("full_name", "Untitled"),
            url=repo.get("html_url", ""),
            source=TechSource.GITHUB,
            category=category,
            description=description[:500],
            author=repo.get("owner", {}).get("login", ""),
            published_at=published_at,
            discovered_at=datetime.now(timezone.utc),
            github_url=repo.get("html_url", ""),
            github_stars=repo.get("stargazers_count", 0),
            github_forks=repo.get("forks_count", 0),
            package_name=package_name,
            tags=tags,
            metadata={
                "language": repo.get("language"),
                "license": repo.get("license", {}).get("name") if repo.get("license") else None,
                "open_issues": repo.get("open_issues_count", 0),
                "watchers": repo.get("watchers_count", 0),
                "default_branch": repo.get("default_branch", "main"),
            }
        )

    def crawl_trending_source(self, source_config: dict[str, Any]) -> list[TechArticle]:
        """
        単一のGitHub Trendingソースをクロール

        Args:
            source_config: ソース設定

        Returns:
            取得した記事のリスト
        """
        language = source_config.get("language")
        if not language:
            logger.error(f"No language in source config: {source_config.get('name')}")
            return []

        filters = source_config.get("filters", {})
        category_str = source_config.get("category", "dev_tool")
        category = self._get_category_from_config(category_str)

        # GitHub検索
        repositories = self._search_repositories(
            language=language,
            min_stars=filters.get("min_stars", 0),
            topics=filters.get("topics", []),
            max_age_days=filters.get("max_age_days", 7)
        )

        # フィルタリングと変換
        articles = []
        for repo in repositories:
            if self._filter_repository(repo, filters):
                article = self._repo_to_article(repo, category)
                articles.append(article)
                logger.info(f"Crawled: {article.title} ({article.github_stars} stars)")

        logger.info(f"Crawled {len(articles)} repositories for {language}")
        return articles

    def crawl_all_trending(self) -> list[TechArticle]:
        """
        設定ファイル内のすべてのGitHub Trendingソースをクロール

        Returns:
            取得した全記事のリスト
        """
        trending_sources = self.config.get("sources", {}).get("github_trending", [])

        if not trending_sources:
            logger.warning("No GitHub trending sources configured")
            return []

        all_articles = []
        for source_config in trending_sources:
            try:
                articles = self.crawl_trending_source(source_config)
                all_articles.extend(articles)
            except Exception as e:
                logger.error(f"Failed to crawl {source_config.get('name')}: {e}")
                continue

        logger.info(f"Total repositories crawled: {len(all_articles)}")
        return all_articles

    def crawl_awesome_list(self, repo_name: str) -> list[TechArticle]:
        """
        Awesome Listリポジトリの変更を監視

        Args:
            repo_name: リポジトリ名（例: "awesome-claude/awesome-claude"）

        Returns:
            新規追加項目のリスト
        """
        # 最新のコミットを取得
        url = f"{self.api_base_url}/repos/{repo_name}/commits"
        params = {"per_page": 10}

        try:
            logger.info(f"Checking Awesome list: {repo_name}")
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            commits = response.json()

            # TODO: READMEの変更を解析して新規項目を抽出
            # 現在はプレースホルダー実装
            logger.info(f"Found {len(commits)} recent commits in {repo_name}")
            return []

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch Awesome list {repo_name}: {e}")
            return []

#!/usr/bin/env python3
"""
Tech Auto-Adopter データモデル
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class TechSource(str, Enum):
    """技術情報のソース"""

    ZENN = "zenn"
    QIITA = "qiita"
    DEVTO = "devto"
    GITHUB = "github"
    PYPI = "pypi"
    NPM = "npm"
    HACKERNEWS = "hackernews"
    REDDIT = "reddit"
    YOUTUBE = "youtube"


class TechCategory(str, Enum):
    """技術カテゴリ"""

    MCP_SERVER = "mcp_server"
    PYTHON_PACKAGE = "python_package"
    NPM_PACKAGE = "npm_package"
    DEV_TOOL = "dev_tool"
    BEST_PRACTICE = "best_practice"
    TUTORIAL = "tutorial"
    LIBRARY = "library"


@dataclass
class TechArticle:
    """技術記事・ツール情報"""

    title: str
    url: str
    source: TechSource
    category: TechCategory | None = None
    description: str = ""
    author: str = ""
    published_at: datetime | None = None
    discovered_at: datetime = field(default_factory=datetime.now)

    # メトリクス
    likes: int = 0
    comments: int = 0
    views: int = 0

    # コンテンツ
    content: str = ""
    tags: list[str] = field(default_factory=list)

    # GitHub情報（該当する場合）
    github_url: str | None = None
    github_stars: int = 0
    github_forks: int = 0

    # パッケージ情報（該当する場合）
    package_name: str | None = None
    package_version: str | None = None

    # メタデータ（YouTube統計情報など）
    metadata: dict = field(default_factory=dict)


@dataclass
class TechEvaluation:
    """技術評価結果"""

    article: TechArticle
    evaluated_at: datetime = field(default_factory=datetime.now)

    # 自動スコア (0-100)
    popularity_score: float = 0.0  # 人気度
    quality_score: float = 0.0  # 品質
    security_score: float = 0.0  # セキュリティ
    compatibility_score: float = 0.0  # 適合性

    # AI評価
    ai_evaluation: dict = field(default_factory=dict)
    ai_recommendation: str = ""

    # 総合スコア
    @property
    def total_score(self) -> float:
        """総合スコア計算"""
        return (
            self.popularity_score * 0.25
            + self.quality_score * 0.30
            + self.security_score * 0.20
            + self.compatibility_score * 0.25
        )

    @property
    def should_adopt(self) -> bool:
        """導入すべきか判定（閾値: 70）"""
        return self.total_score >= 70.0

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            "article": {
                "title": self.article.title,
                "url": self.article.url,
                "source": self.article.source.value,
                "category": self.article.category.value if self.article.category else None,
            },
            "scores": {
                "popularity": self.popularity_score,
                "quality": self.quality_score,
                "security": self.security_score,
                "compatibility": self.compatibility_score,
                "total": self.total_score,
            },
            "ai_evaluation": self.ai_evaluation,
            "ai_recommendation": self.ai_recommendation,
            "should_adopt": self.should_adopt,
            "evaluated_at": self.evaluated_at.isoformat(),
        }


@dataclass
class AdoptionResult:
    """導入結果"""

    evaluation: TechEvaluation
    adopted_at: datetime = field(default_factory=datetime.now)

    # 導入ステータス
    status: str = "pending"  # pending/testing/integrated/failed
    sandbox_test_passed: bool = False
    integration_completed: bool = False
    documentation_created: bool = False
    pr_created: bool = False

    # Pull Request情報
    pr_url: str | None = None
    pr_number: int | None = None

    # エラー情報
    error_message: str | None = None

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            "article_title": self.evaluation.article.title,
            "article_url": self.evaluation.article.url,
            "total_score": self.evaluation.total_score,
            "status": self.status,
            "sandbox_test_passed": self.sandbox_test_passed,
            "integration_completed": self.integration_completed,
            "documentation_created": self.documentation_created,
            "pr_created": self.pr_created,
            "pr_url": self.pr_url,
            "pr_number": self.pr_number,
            "error_message": self.error_message,
            "adopted_at": self.adopted_at.isoformat(),
        }

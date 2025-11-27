#!/usr/bin/env python3
"""
Web Dashboard用のPydanticモデル
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TechSourceType(str, Enum):
    """技術ソースタイプ"""

    ZENN = "zenn"
    QIITA = "qiita"
    GITHUB = "github"
    GITHUB_MCP = "github_mcp"  # GitHub MCP専用
    REDDIT = "reddit"
    REDDIT_CLAUDE = "reddit_claude"  # Reddit Claude専用
    HACKERNEWS = "hackernews"
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OPENAI_OFFICIAL = "openai_official"
    CURSOR = "cursor"
    GOOGLE_AI_OFFICIAL = "google_ai_official"
    YOUTUBE = "youtube"
    OTHER = "other"


class TechCategoryType(str, Enum):
    """技術カテゴリタイプ"""

    PYTHON = "python"
    TYPESCRIPT = "typescript"
    MCP = "mcp"
    MCP_SERVER = "mcp_server"  # MCPサーバー
    TOOL = "tool"
    BEST_PRACTICE = "best_practice"
    TUTORIAL = "tutorial"
    DEV_TOOL = "dev_tool"  # 開発ツール
    DEV_ARTICLE = "dev_article"  # 開発記事
    NPM_PACKAGE = "npm_package"  # NPMパッケージ
    LIBRARY = "library"  # ライブラリ
    FRAMEWORK = "framework"  # フレームワーク
    OTHER = "other"


class AdoptionStatus(str, Enum):
    """導入ステータス"""

    DISCOVERED = "discovered"
    EVALUATING = "evaluating"
    EVALUATED = "evaluated"
    TESTING = "testing"
    APPROVED = "approved"
    REJECTED = "rejected"
    ADOPTED = "adopted"


class DiscoveryResponse(BaseModel):
    """発見技術のレスポンス"""

    id: str = Field(..., description="Discovery ID")
    title: str = Field(..., description="タイトル")
    url: str = Field(..., description="ソースURL")
    source: TechSourceType = Field(..., description="ソース種別")
    category: TechCategoryType | None = Field(None, description="カテゴリ")
    description: str | None = Field(None, description="説明")
    package_name: str | None = Field(None, description="パッケージ名")
    package_version: str | None = Field(None, description="パッケージバージョン")
    github_url: str | None = Field(None, description="GitHub URL")
    github_stars: int = Field(0, description="GitHubスター数")
    documentation_url: str | None = Field(None, description="ドキュメントURL")
    discovered_at: datetime = Field(..., description="発見日時")
    evaluated_at: datetime | None = Field(None, description="評価日時")

    # 評価スコア
    popularity_score: float = Field(0.0, description="人気度スコア")
    quality_score: float = Field(0.0, description="品質スコア")
    security_score: float = Field(0.0, description="セキュリティスコア")
    compatibility_score: float = Field(0.0, description="適合性スコア")
    total_score: float = Field(0.0, description="総合スコア")

    # ステータス
    status: AdoptionStatus = Field(AdoptionStatus.DISCOVERED, description="導入ステータス")

    # 翻訳キャッシュ（Phase 1: コスト削減）
    title_ja: str | None = Field(None, description="タイトル（日本語）")
    description_ja: str | None = Field(None, description="説明（日本語）")
    description_summary_ja: str | None = Field(None, description="説明の要約（日本語、200文字前後）")
    translated_at: datetime | None = Field(None, description="翻訳日時")

    # 要約（Phase 2: UX改善）
    description_summary: str | None = Field(None, description="説明の要約（200文字前後）")


class CandidateResponse(BaseModel):
    """導入候補のレスポンス"""

    id: str = Field(..., description="Candidate ID")
    discovery: DiscoveryResponse = Field(..., description="発見技術情報")

    # テスト結果
    all_tests_passed: bool = Field(False, description="全テスト合格")
    test_summary: dict[str, Any] | None = Field(None, description="テストサマリー")

    # 推奨度
    adoption_recommended: bool = Field(False, description="導入推奨")
    confidence_score: float = Field(0.0, description="信頼度スコア")
    recommendation_reason: str | None = Field(None, description="推奨理由")

    # 日時
    tested_at: datetime | None = Field(None, description="テスト実施日時")


class PullRequestResponse(BaseModel):
    """Pull Requestのレスポンス"""

    id: str = Field(..., description="PR ID")
    candidate: CandidateResponse = Field(..., description="導入候補情報")

    # PR情報
    pr_number: int | None = Field(None, description="PR番号")
    pr_url: str | None = Field(None, description="PR URL")
    pr_title: str | None = Field(None, description="PRタイトル")
    pr_body: str | None = Field(None, description="PR本文")
    pr_status: str = Field("pending", description="PRステータス")

    # ブランチ情報
    branch_name: str | None = Field(None, description="ブランチ名")

    # 統合情報
    merged: bool = Field(False, description="マージ済み")

    # エラー情報
    error_message: str | None = Field(None, description="エラーメッセージ")

    # 日時
    created_at: datetime | None = Field(None, description="作成日時")
    merged_at: datetime | None = Field(None, description="マージ日時")


class StatsResponse(BaseModel):
    """統計情報のレスポンス"""

    # 発見統計
    total_discoveries: int = Field(0, description="総発見技術数")
    discoveries_today: int = Field(0, description="本日の発見数")
    discoveries_this_week: int = Field(0, description="今週の発見数")
    youtube_count: int = Field(0, description="YouTube由来の発見数")
    github_count: int = Field(0, description="GitHub由来の発見数")
    news_count: int = Field(0, description="ニュース由来の発見数")

    # 評価統計
    total_evaluations: int = Field(0, description="総評価数")
    high_score_count: int = Field(0, description="高評価数（80点以上）")
    average_score: float = Field(0.0, description="平均スコア")

    # テスト統計
    total_tests: int = Field(0, description="総テスト数")
    tests_passed: int = Field(0, description="テスト合格数")
    tests_failed: int = Field(0, description="テスト失敗数")
    test_pass_rate: float = Field(0.0, description="テスト合格率")

    # PR統計
    total_prs: int = Field(0, description="総PR数")
    prs_created: int = Field(0, description="作成されたPR数")
    prs_merged: int = Field(0, description="マージされたPR数")
    prs_pending: int = Field(0, description="承認待ちPR数")

    # 導入統計
    total_adoptions: int = Field(0, description="総導入数")
    successful_adoptions: int = Field(0, description="成功した導入数")
    failed_adoptions: int = Field(0, description="失敗した導入数")

    # 時系列データ
    recent_discoveries: list[dict[str, Any]] = Field(default_factory=list, description="最近の発見")
    score_distribution: dict[str, int] = Field(default_factory=dict, description="スコア分布")


class RealtimeEvent(BaseModel):
    """リアルタイムイベント"""

    event_type: str = Field(..., description="イベントタイプ")
    timestamp: datetime = Field(default_factory=datetime.now, description="イベント発生日時")
    data: dict[str, Any] = Field(default_factory=dict, description="イベントデータ")
    message: str | None = Field(None, description="メッセージ")


class PaginatedDiscoveryResponse(BaseModel):
    """ページネーション対応の発見技術一覧レスポンス"""

    items: list[DiscoveryResponse] = Field(..., description="発見技術のリスト")
    total: int = Field(..., description="全体の件数")
    skip: int = Field(0, description="スキップした件数")
    limit: int = Field(100, description="取得した件数")


class PaginatedCandidateResponse(BaseModel):
    """ページネーション対応の導入候補一覧レスポンス"""

    items: list[CandidateResponse] = Field(..., description="導入候補のリスト")
    total: int = Field(..., description="全体の件数")
    skip: int = Field(0, description="スキップした件数")
    limit: int = Field(100, description="取得した件数")


class HealthCheckResponse(BaseModel):
    """ヘルスチェックレスポンス"""

    status: str = Field("ok", description="ステータス")
    timestamp: datetime = Field(default_factory=datetime.now, description="チェック日時")
    version: str = Field("1.0.0", description="バージョン")
    uptime_seconds: float = Field(0.0, description="稼働時間（秒）")

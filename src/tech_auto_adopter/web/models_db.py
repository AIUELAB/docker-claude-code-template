#!/usr/bin/env python3
"""
SQLAlchemy データベースモデル

データベーステーブル定義とORM
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Discovery(Base):
    """
    発見技術モデル

    技術情報サイトから発見された技術の情報を保存
    """

    __tablename__ = "discoveries"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # 基本情報
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    package_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # 評価スコア
    total_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    popularity_score: Mapped[float] = mapped_column(Float, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    security_score: Mapped[float] = mapped_column(Float, nullable=False)
    compatibility_score: Mapped[float] = mapped_column(Float, nullable=False)

    # メタデータ
    github_stars: Mapped[int | None] = mapped_column(Integer, nullable=True)
    github_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    documentation_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ステータス
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="discovered", index=True
    )

    # タイムスタンプ
    discovered_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # 翻訳キャッシュ（Phase 1-3: DB永続化 + スキーマ改善）
    # Phase 3: title_ja NOT NULL制約 + インデックス追加（100%カバレッジ達成）
    title_ja: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    # Phase 3: description_ja インデックス追加（検索性能向上）
    description_ja: Mapped[str | None] = mapped_column(Text, nullable=True, index=True)
    description_summary_ja: Mapped[str | None] = mapped_column(Text, nullable=True)
    translated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # リレーション
    candidates: Mapped[list["Candidate"]] = relationship(
        "Candidate", back_populates="discovery", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        """文字列表現"""
        return f"<Discovery(id={self.id}, title={self.title}, score={self.total_score})>"

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "category": self.category,
            "package_name": self.package_name,
            "description": self.description,
            "total_score": self.total_score,
            "popularity_score": self.popularity_score,
            "quality_score": self.quality_score,
            "security_score": self.security_score,
            "compatibility_score": self.compatibility_score,
            "github_stars": self.github_stars,
            "github_url": self.github_url,
            "documentation_url": self.documentation_url,
            "status": self.status,
            "discovered_at": self.discovered_at,
            "evaluated_at": self.evaluated_at,
            "title_ja": self.title_ja,
            "description_ja": self.description_ja,
            "description_summary_ja": self.description_summary_ja,
            "translated_at": self.translated_at,
        }


class Candidate(Base):
    """
    導入候補モデル

    テスト済みで導入可能と判定された技術
    """

    __tablename__ = "candidates"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # 外部キー
    discovery_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("discoveries.id"), nullable=False, index=True
    )

    # テスト結果
    all_tests_passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    test_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # 評価結果
    adoption_recommended: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    recommendation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    # タイムスタンプ
    tested_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # リレーション
    discovery: Mapped["Discovery"] = relationship("Discovery", back_populates="candidates")
    pull_requests: Mapped[list["PullRequest"]] = relationship(
        "PullRequest", back_populates="candidate", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        """文字列表現"""
        return f"<Candidate(id={self.id}, recommended={self.adoption_recommended})>"

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "discovery_id": self.discovery_id,
            "all_tests_passed": self.all_tests_passed,
            "test_summary": self.test_summary,
            "adoption_recommended": self.adoption_recommended,
            "confidence_score": self.confidence_score,
            "recommendation_reason": self.recommendation_reason,
            "tested_at": self.tested_at,
            "discovery": self.discovery.to_dict() if self.discovery else None,
        }


class Tip(Base):
    """
    Tip モデル

    技術記事から抽出された実践的なTips
    """

    __tablename__ = "tips"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # 内容
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_ja: Mapped[str | None] = mapped_column(Text, nullable=True)

    # 分類
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    tip_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)

    # スコア
    practicality_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    reproducibility_score: Mapped[float] = mapped_column(Float, nullable=False, index=True)

    # メタデータ
    extracted_by: Mapped[str] = mapped_column(String(50), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_title: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def __repr__(self) -> str:
        """文字列表現"""
        return f"<Tip(id={self.id}, category={self.category}, type={self.tip_type})>"

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "content": self.content,
            "content_ja": self.content_ja,
            "category": self.category,
            "tip_type": self.tip_type,
            "practicality_score": self.practicality_score,
            "reproducibility_score": self.reproducibility_score,
            "extracted_by": self.extracted_by,
            "source_url": self.source_url,
            "source_title": self.source_title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class DiscoveryTip(Base):
    """
    Discovery-Tip 関連モデル

    DiscoveryとTipの多対多リレーション
    """

    __tablename__ = "discovery_tips"

    discovery_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("discoveries.id"), primary_key=True
    )
    tip_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("tips.id"), primary_key=True
    )


class PullRequest(Base):
    """
    Pull Request モデル

    導入候補から自動生成されたPR情報
    """

    __tablename__ = "pull_requests"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # 外部キー
    candidate_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("candidates.id"), nullable=False, index=True
    )

    # PR 情報
    pr_number: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    pr_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    pr_title: Mapped[str] = mapped_column(String(500), nullable=False)
    pr_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    branch_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # ステータス
    pr_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending", index=True
    )
    merged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    # エラー情報
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # タイムスタンプ
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    merged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # リレーション
    candidate: Mapped["Candidate"] = relationship("Candidate", back_populates="pull_requests")

    def __repr__(self) -> str:
        """文字列表現"""
        return f"<PullRequest(id={self.id}, number={self.pr_number}, status={self.pr_status})>"

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "candidate_id": self.candidate_id,
            "pr_number": self.pr_number,
            "pr_url": self.pr_url,
            "pr_title": self.pr_title,
            "pr_body": self.pr_body,
            "branch_name": self.branch_name,
            "pr_status": self.pr_status,
            "merged": self.merged,
            "error_message": self.error_message,
            "created_at": self.created_at,
            "merged_at": self.merged_at,
            "candidate": self.candidate.to_dict() if self.candidate else None,
        }


class Favorite(Base):
    """
    お気に入りモデル

    ユーザーがお気に入り登録したアイテム（Phase 8.1）
    """

    __tablename__ = "favorites"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # ユーザー識別（Phase 8では簡易実装: セッションID or IPアドレス）
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # お気に入りアイテム情報
    item_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # "discovery" | "tip" | "repository" | "extension"
    item_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # メタデータ
    note: Mapped[str | None] = mapped_column(Text, nullable=True)  # ユーザーメモ
    tags: Mapped[str | None] = mapped_column(Text, nullable=True)  # カンマ区切りタグ

    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    def __repr__(self) -> str:
        """文字列表現"""
        return f"<Favorite(id={self.id}, user={self.user_id}, type={self.item_type}, item={self.item_id})>"

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "item_type": self.item_type,
            "item_id": self.item_id,
            "note": self.note,
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

#!/usr/bin/env python3
"""
永続キャッシュデータベースモデル

MCPレスポンス、API応答、翻訳データを永続化
"""

import json
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, DateTime, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class PersistentCache(Base):
    """汎用永続キャッシュテーブル"""

    __tablename__ = "persistent_cache"

    # 主キー
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # キャッシュキー（一意）
    cache_key: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # キャッシュタイプ（mcp_response, api_response, page_snapshot等）
    cache_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)

    # キャッシュ値（JSON形式）
    cache_value: Mapped[dict] = mapped_column(JSON, nullable=False)

    # メタデータ（オプション） - 'metadata'は予約語のため'extra_metadata'を使用
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # TTL制御
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, nullable=False, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    # アクセス統計
    hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # 複合インデックス（キャッシュタイプと有効期限でクエリ最適化）
    __table_args__ = (
        Index("idx_cache_type_expires", "cache_type", "expires_at"),
        Index("idx_expires_at", "expires_at"),  # クリーンアップ用
    )

    def is_expired(self) -> bool:
        """キャッシュが期限切れかチェック"""
        return datetime.now() > self.expires_at

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "cache_key": self.cache_key,
            "cache_type": self.cache_type,
            "cache_value": self.cache_value,
            "extra_metadata": self.extra_metadata,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "hit_count": self.hit_count,
            "last_accessed_at": (
                self.last_accessed_at.isoformat() if self.last_accessed_at else None
            ),
        }


class TranslationCache(Base):
    """翻訳専用キャッシュテーブル"""

    __tablename__ = "translation_cache"

    # 主キー
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # ソーステキスト（ハッシュ化してインデックス）
    source_text_hash: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )  # SHA256ハッシュ

    # ソーステキスト（元のテキスト）
    source_text: Mapped[str] = mapped_column(Text, nullable=False)

    # ターゲット言語（ja, en, zh等）
    target_lang: Mapped[str] = mapped_column(String(10), index=True, nullable=False)

    # 翻訳結果
    translated_text: Mapped[str] = mapped_column(Text, nullable=False)

    # 翻訳エンジン（openai, anthropic, google等）
    translation_engine: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # メタデータ（品質スコア、モデル名等） - 'metadata'は予約語のため'extra_metadata'を使用
    extra_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # TTL制御
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, nullable=False, index=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    # アクセス統計
    hit_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # 複合インデックス（ハッシュとターゲット言語で高速検索）
    __table_args__ = (
        Index("idx_translation_lookup", "source_text_hash", "target_lang"),
        Index("idx_translation_expires", "expires_at"),  # クリーンアップ用
    )

    def is_expired(self) -> bool:
        """キャッシュが期限切れかチェック"""
        return datetime.now() > self.expires_at

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "id": self.id,
            "source_text": self.source_text,
            "target_lang": self.target_lang,
            "translated_text": self.translated_text,
            "translation_engine": self.translation_engine,
            "extra_metadata": self.extra_metadata,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "hit_count": self.hit_count,
            "last_accessed_at": (
                self.last_accessed_at.isoformat() if self.last_accessed_at else None
            ),
        }

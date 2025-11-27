#!/usr/bin/env python3
"""
永続キャッシュマネージャー

2層キャッシュシステム:
- L1: メモリキャッシュ（高速、TTL短い）
- L2: データベースキャッシュ（永続的、TTL長い）
"""

import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .cache import APICache, get_cache
from .models_cache import PersistentCache, TranslationCache

logger = logging.getLogger(__name__)


class PersistentCacheManager:
    """永続キャッシュマネージャー"""

    def __init__(self, db_session: AsyncSession):
        """
        Args:
            db_session: データベースセッション
        """
        self.db = db_session
        self.memory_cache = get_cache()  # L1キャッシュ

    @staticmethod
    def _make_cache_key(prefix: str, *args, **kwargs) -> str:
        """キャッシュキーを生成"""
        key_data = {"prefix": prefix, "args": args, "kwargs": sorted(kwargs.items())}
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.sha256(key_str.encode()).hexdigest()

    @staticmethod
    def _make_text_hash(text: str) -> str:
        """テキストのSHA256ハッシュを生成"""
        return hashlib.sha256(text.encode()).hexdigest()

    async def get(
        self, cache_key: str, cache_type: str = "generic"
    ) -> Optional[dict[str, Any]]:
        """
        キャッシュから値を取得（L1 → L2の順）

        Args:
            cache_key: キャッシュキー
            cache_type: キャッシュタイプ

        Returns:
            キャッシュされた値、または None
        """
        # L1キャッシュ（メモリ）をチェック
        memory_value = self.memory_cache.get(f"{cache_type}:{cache_key}")
        if memory_value is not None:
            logger.debug(f"✅ L1キャッシュヒット: {cache_key[:16]}...")
            return memory_value

        # L2キャッシュ（DB）をチェック
        stmt = select(PersistentCache).where(
            PersistentCache.cache_key == cache_key, PersistentCache.cache_type == cache_type
        )
        result = await self.db.execute(stmt)
        cache_entry = result.scalar_one_or_none()

        if cache_entry:
            # 期限チェック
            if cache_entry.is_expired():
                # 期限切れなら削除
                await self.db.delete(cache_entry)
                await self.db.commit()
                logger.debug(f"⏰ L2キャッシュ期限切れ: {cache_key[:16]}...")
                return None

            # ヒットカウントと最終アクセス時刻を更新
            cache_entry.hit_count += 1
            cache_entry.last_accessed_at = datetime.now()
            await self.db.commit()

            # L1キャッシュにも保存（次回は高速）
            self.memory_cache.set(
                f"{cache_type}:{cache_key}",
                cache_entry.cache_value,
                ttl=timedelta(minutes=5),  # L1はTTL短め
            )

            logger.debug(f"✅ L2キャッシュヒット: {cache_key[:16]}... (hits: {cache_entry.hit_count})")
            return cache_entry.cache_value

        logger.debug(f"❌ キャッシュミス: {cache_key[:16]}...")
        return None

    async def set(
        self,
        cache_key: str,
        cache_value: dict[str, Any],
        cache_type: str = "generic",
        ttl_hours: int = 24,
        extra_metadata: Optional[dict[str, Any]] = None,
    ):
        """
        キャッシュに値を保存（L1とL2両方）

        Args:
            cache_key: キャッシュキー
            cache_value: 保存する値
            cache_type: キャッシュタイプ
            ttl_hours: TTL（時間）
            extra_metadata: メタデータ
        """
        # L1キャッシュ（メモリ）に保存
        self.memory_cache.set(
            f"{cache_type}:{cache_key}",
            cache_value,
            ttl=timedelta(minutes=5),  # L1はTTL短め
        )

        # L2キャッシュ（DB）に保存
        expires_at = datetime.now() + timedelta(hours=ttl_hours)

        # 既存エントリがあれば更新、なければ新規作成
        stmt = select(PersistentCache).where(
            PersistentCache.cache_key == cache_key, PersistentCache.cache_type == cache_type
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            # 更新
            existing.cache_value = cache_value
            existing.extra_metadata = extra_metadata
            existing.expires_at = expires_at
            existing.created_at = datetime.now()  # 更新時刻をリセット
            logger.debug(f"🔄 L2キャッシュ更新: {cache_key[:16]}...")
        else:
            # 新規作成
            cache_entry = PersistentCache(
                cache_key=cache_key,
                cache_type=cache_type,
                cache_value=cache_value,
                extra_metadata=extra_metadata,
                expires_at=expires_at,
            )
            self.db.add(cache_entry)
            logger.debug(f"💾 L2キャッシュ新規作成: {cache_key[:16]}... (TTL: {ttl_hours}h)")

        await self.db.commit()

    async def get_translation(
        self, source_text: str, target_lang: str
    ) -> Optional[dict[str, Any]]:
        """
        翻訳キャッシュから取得

        Args:
            source_text: ソーステキスト
            target_lang: ターゲット言語

        Returns:
            翻訳結果、または None
        """
        text_hash = self._make_text_hash(source_text)

        # L1キャッシュ（メモリ）をチェック
        memory_key = f"translation:{text_hash}:{target_lang}"
        memory_value = self.memory_cache.get(memory_key)
        if memory_value is not None:
            logger.debug(f"✅ L1翻訳キャッシュヒット: {text_hash[:16]}...")
            return memory_value

        # L2キャッシュ（DB）をチェック
        stmt = select(TranslationCache).where(
            TranslationCache.source_text_hash == text_hash,
            TranslationCache.target_lang == target_lang,
        )
        result = await self.db.execute(stmt)
        translation = result.scalar_one_or_none()

        if translation:
            # 期限チェック
            if translation.is_expired():
                await self.db.delete(translation)
                await self.db.commit()
                logger.debug(f"⏰ L2翻訳キャッシュ期限切れ: {text_hash[:16]}...")
                return None

            # ヒットカウントと最終アクセス時刻を更新
            translation.hit_count += 1
            translation.last_accessed_at = datetime.now()
            await self.db.commit()

            # L1キャッシュにも保存
            translation_data = {
                "translated_text": translation.translated_text,
                "translation_engine": translation.translation_engine,
                "extra_metadata": translation.extra_metadata,
            }
            self.memory_cache.set(memory_key, translation_data, ttl=timedelta(minutes=10))

            logger.debug(
                f"✅ L2翻訳キャッシュヒット: {text_hash[:16]}... (hits: {translation.hit_count})"
            )
            return translation_data

        logger.debug(f"❌ 翻訳キャッシュミス: {text_hash[:16]}...")
        return None

    async def set_translation(
        self,
        source_text: str,
        target_lang: str,
        translated_text: str,
        translation_engine: Optional[str] = None,
        ttl_days: int = 30,
        extra_metadata: Optional[dict[str, Any]] = None,
    ):
        """
        翻訳キャッシュに保存

        Args:
            source_text: ソーステキスト
            target_lang: ターゲット言語
            translated_text: 翻訳結果
            translation_engine: 翻訳エンジン名
            ttl_days: TTL（日）
            extra_metadata: メタデータ
        """
        text_hash = self._make_text_hash(source_text)

        # L1キャッシュ（メモリ）に保存
        memory_key = f"translation:{text_hash}:{target_lang}"
        translation_data = {
            "translated_text": translated_text,
            "translation_engine": translation_engine,
            "extra_metadata": extra_metadata,
        }
        self.memory_cache.set(memory_key, translation_data, ttl=timedelta(minutes=10))

        # L2キャッシュ（DB）に保存
        expires_at = datetime.now() + timedelta(days=ttl_days)

        # 既存エントリがあれば更新、なければ新規作成
        stmt = select(TranslationCache).where(
            TranslationCache.source_text_hash == text_hash,
            TranslationCache.target_lang == target_lang,
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            # 更新
            existing.translated_text = translated_text
            existing.translation_engine = translation_engine
            existing.extra_metadata = extra_metadata
            existing.expires_at = expires_at
            existing.created_at = datetime.now()
            logger.debug(f"🔄 L2翻訳キャッシュ更新: {text_hash[:16]}...")
        else:
            # 新規作成
            translation = TranslationCache(
                source_text_hash=text_hash,
                source_text=source_text,
                target_lang=target_lang,
                translated_text=translated_text,
                translation_engine=translation_engine,
                extra_metadata=extra_metadata,
                expires_at=expires_at,
            )
            self.db.add(translation)
            logger.debug(f"💾 L2翻訳キャッシュ新規作成: {text_hash[:16]}... (TTL: {ttl_days}d)")

        await self.db.commit()

    async def invalidate(self, cache_type: Optional[str] = None, pattern: Optional[str] = None):
        """
        キャッシュを無効化（L1とL2両方）

        Args:
            cache_type: キャッシュタイプ（オプション）
            pattern: キャッシュキーのパターン（オプション）
        """
        # L1キャッシュ（メモリ）を無効化
        if pattern:
            self.memory_cache.invalidate(pattern=pattern)
        else:
            self.memory_cache.invalidate()

        # L2キャッシュ（DB）を無効化
        if cache_type:
            stmt = delete(PersistentCache).where(PersistentCache.cache_type == cache_type)
            if pattern:
                stmt = stmt.where(PersistentCache.cache_key.like(f"%{pattern}%"))
        else:
            stmt = delete(PersistentCache)
            if pattern:
                stmt = stmt.where(PersistentCache.cache_key.like(f"%{pattern}%"))

        result = await self.db.execute(stmt)
        await self.db.commit()

        deleted_count = result.rowcount
        logger.info(f"🗑️  L2キャッシュ削除: {deleted_count}件")

    async def cleanup_expired(self) -> int:
        """
        期限切れキャッシュをクリーンアップ

        Returns:
            削除されたエントリ数
        """
        now = datetime.now()

        # 汎用キャッシュ
        stmt = delete(PersistentCache).where(PersistentCache.expires_at < now)
        result = await self.db.execute(stmt)
        deleted_cache = result.rowcount

        # 翻訳キャッシュ
        stmt = delete(TranslationCache).where(TranslationCache.expires_at < now)
        result = await self.db.execute(stmt)
        deleted_translation = result.rowcount

        await self.db.commit()

        total_deleted = deleted_cache + deleted_translation
        if total_deleted > 0:
            logger.info(
                f"🧹 期限切れキャッシュをクリーンアップ: {total_deleted}件 "
                f"(cache: {deleted_cache}, translation: {deleted_translation})"
            )

        return total_deleted

    async def get_stats(self) -> dict[str, Any]:
        """
        キャッシュ統計情報を取得

        Returns:
            統計データ
        """
        # L1統計
        l1_stats = self.memory_cache.get_stats()

        # L2統計（汎用キャッシュ）
        cache_count_stmt = select(func.count(PersistentCache.id))
        cache_total_hits_stmt = select(func.sum(PersistentCache.hit_count))

        cache_count_result = await self.db.execute(cache_count_stmt)
        cache_total_hits_result = await self.db.execute(cache_total_hits_stmt)

        l2_cache_count = cache_count_result.scalar() or 0
        l2_cache_hits = cache_total_hits_result.scalar() or 0

        # L2統計（翻訳キャッシュ）
        translation_count_stmt = select(func.count(TranslationCache.id))
        translation_total_hits_stmt = select(func.sum(TranslationCache.hit_count))

        translation_count_result = await self.db.execute(translation_count_stmt)
        translation_total_hits_result = await self.db.execute(translation_total_hits_stmt)

        l2_translation_count = translation_count_result.scalar() or 0
        l2_translation_hits = translation_total_hits_result.scalar() or 0

        return {
            "l1_cache": l1_stats,
            "l2_cache": {
                "persistent_cache_entries": l2_cache_count,
                "persistent_cache_total_hits": l2_cache_hits,
                "translation_cache_entries": l2_translation_count,
                "translation_cache_total_hits": l2_translation_hits,
                "total_entries": l2_cache_count + l2_translation_count,
                "total_hits": l2_cache_hits + l2_translation_hits,
            },
        }


async def get_persistent_cache(db: AsyncSession) -> PersistentCacheManager:
    """
    永続キャッシュマネージャーを取得

    Args:
        db: データベースセッション

    Returns:
        PersistentCacheManager インスタンス
    """
    return PersistentCacheManager(db)

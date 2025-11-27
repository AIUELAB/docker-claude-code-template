#!/usr/bin/env python3
"""
APIレスポンスキャッシュシステム

このモジュールは以下の機能を提供します：
1. TTLベースのメモリキャッシュ
2. キャッシュヒット率の統計情報
3. キャッシュ無効化API
4. デコレータベースの簡単な適用
"""

import asyncio
import functools
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Optional, Tuple

logger = logging.getLogger(__name__)


class APICache:
    """TTLベースのAPIレスポンスキャッシュ"""

    def __init__(self, default_ttl_seconds: int = 300):
        """
        Args:
            default_ttl_seconds: デフォルトのTTL（秒）
        """
        self.cache: Dict[str, Tuple[Any, datetime]] = {}
        self.default_ttl = timedelta(seconds=default_ttl_seconds)

        # 統計情報
        self.hits = 0
        self.misses = 0
        self.evictions = 0

        # クリーンアップタスク
        self._cleanup_task: Optional[asyncio.Task] = None

    async def start(self):
        """バックグラウンドクリーンアップタスクを開始"""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("🚀 APIキャッシュシステムを起動しました")

    async def stop(self):
        """バックグラウンドクリーンアップタスクを停止"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            logger.info("⏹️  APIキャッシュシステムを停止しました")

    async def _cleanup_loop(self):
        """期限切れエントリを定期的にクリーンアップ"""
        while True:
            try:
                await asyncio.sleep(60)  # 1分ごとにクリーンアップ
                self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"キャッシュクリーンアップエラー: {e}")

    def _cleanup_expired(self):
        """期限切れエントリを削除"""
        now = datetime.now()
        expired_keys = [
            key for key, (_, expires_at) in self.cache.items()
            if now > expires_at
        ]

        for key in expired_keys:
            del self.cache[key]
            self.evictions += 1

        if expired_keys:
            logger.debug(f"🗑️  {len(expired_keys)}件の期限切れキャッシュを削除")

    def _make_key(self, *args, **kwargs) -> str:
        """引数からキャッシュキーを生成"""
        # 引数を正規化してハッシュ化
        key_data = {
            "args": args,
            "kwargs": sorted(kwargs.items())
        }
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_str.encode()).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """
        キャッシュから値を取得

        Args:
            key: キャッシュキー

        Returns:
            キャッシュされた値、または None
        """
        if key in self.cache:
            value, expires_at = self.cache[key]

            # 期限チェック
            if datetime.now() > expires_at:
                del self.cache[key]
                self.evictions += 1
                self.misses += 1
                return None

            self.hits += 1
            logger.debug(f"✅ キャッシュヒット: {key[:8]}...")
            return value

        self.misses += 1
        logger.debug(f"❌ キャッシュミス: {key[:8]}...")
        return None

    def set(self, key: str, value: Any, ttl: Optional[timedelta] = None):
        """
        キャッシュに値を保存

        Args:
            key: キャッシュキー
            value: 保存する値
            ttl: 有効期限（オプション）
        """
        if ttl is None:
            ttl = self.default_ttl

        expires_at = datetime.now() + ttl
        self.cache[key] = (value, expires_at)
        logger.debug(f"💾 キャッシュ保存: {key[:8]}... (TTL: {ttl.total_seconds()}s)")

    def invalidate(self, pattern: Optional[str] = None):
        """
        キャッシュを無効化

        Args:
            pattern: パターンに一致するキーのみ削除（オプション）
                    Noneの場合は全削除
        """
        if pattern is None:
            # 全削除
            count = len(self.cache)
            self.cache.clear()
            logger.info(f"🗑️  全キャッシュを削除: {count}件")
        else:
            # パターンマッチング削除
            keys_to_delete = [
                key for key in self.cache.keys()
                if pattern in key
            ]
            for key in keys_to_delete:
                del self.cache[key]
            logger.info(f"🗑️  パターン '{pattern}' に一致するキャッシュを削除: {len(keys_to_delete)}件")

    def append_to_cached_list(self, pattern: str, new_item: Any, prepend: bool = True) -> int:
        """
        キャッシュされたリストに新しいアイテムを追加（増分更新 - Phase 3）

        Args:
            pattern: 関数名パターン（例: "get_discoveries"）
            new_item: 追加する新しいアイテム
            prepend: True=先頭に追加（新しい順）、False=末尾に追加

        Returns:
            更新されたキャッシュ数

        Note:
            PaginatedResponse形式のキャッシュに対応
            キャッシュがリスト型でない場合は無効化される
        """
        updated_count = 0

        # パターンに一致するすべてのキャッシュキーを探す
        matching_keys = [key for key in self.cache.keys() if pattern in key]

        for cache_key in matching_keys:
            cached_value, expires_at = self.cache[cache_key]

            # PaginatedResponse形式チェック
            if hasattr(cached_value, 'items') and isinstance(cached_value.items, list):
                # アイテムを追加
                if prepend:
                    cached_value.items.insert(0, new_item)  # 先頭に追加（新しい順）
                else:
                    cached_value.items.append(new_item)  # 末尾に追加

                # total件数を更新
                if hasattr(cached_value, 'total'):
                    cached_value.total += 1

                # TTLをリセット（更新されたデータは新鮮）
                new_expires_at = datetime.now() + self.default_ttl
                self.cache[cache_key] = (cached_value, new_expires_at)

                updated_count += 1
                logger.info(
                    f"➕ キャッシュに追加: {cache_key[:30]}... "
                    f"(items: {len(cached_value.items)}, total: {getattr(cached_value, 'total', 'N/A')})"
                )
            else:
                # リスト型でない場合は無効化
                del self.cache[cache_key]
                logger.warning(f"⚠️  PaginatedResponse形式でないため無効化: {cache_key[:30]}...")

        if updated_count > 0:
            logger.info(f"✅ {updated_count}個のキャッシュを増分更新しました")

        return updated_count

    def update_cached_item(self, pattern: str, item_id: str, updated_item: Any) -> int:
        """
        キャッシュされたリスト内の特定アイテムを更新（Phase 3）

        Args:
            pattern: 関数名パターン（例: "get_discoveries"）
            item_id: 更新するアイテムのID
            updated_item: 更新後のアイテム

        Returns:
            更新されたキャッシュ数

        Note:
            スコア更新などで使用
        """
        updated_count = 0

        # パターンに一致するすべてのキャッシュキーを探す
        matching_keys = [key for key in self.cache.keys() if pattern in key]

        for cache_key in matching_keys:
            cached_value, expires_at = self.cache[cache_key]

            # PaginatedResponse形式チェック
            if hasattr(cached_value, 'items') and isinstance(cached_value.items, list):
                # アイテムを検索して更新
                for i, item in enumerate(cached_value.items):
                    if hasattr(item, 'id') and item.id == item_id:
                        cached_value.items[i] = updated_item

                        # TTLをリセット
                        new_expires_at = datetime.now() + self.default_ttl
                        self.cache[cache_key] = (cached_value, new_expires_at)

                        updated_count += 1
                        logger.info(f"🔄 キャッシュ内アイテム更新: {cache_key[:30]}... (ID: {item_id})")
                        break

        if updated_count > 0:
            logger.info(f"✅ {updated_count}個のキャッシュアイテムを更新しました")

        return updated_count

    def get_stats(self) -> Dict[str, Any]:
        """
        キャッシュ統計情報を取得

        Returns:
            統計データ
        """
        total_requests = self.hits + self.misses
        hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0.0

        return {
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "total_requests": total_requests,
            "hit_rate": f"{hit_rate:.2f}%",
            "cache_size": len(self.cache),
        }


# グローバルキャッシュインスタンス
_global_cache: Optional[APICache] = None


def get_cache() -> APICache:
    """グローバルキャッシュインスタンスを取得"""
    global _global_cache
    if _global_cache is None:
        _global_cache = APICache()
    return _global_cache


def cached(ttl_seconds: int = 300):
    """
    APIエンドポイント用キャッシュデコレータ

    Args:
        ttl_seconds: TTL（秒）

    Usage:
        @cached(ttl_seconds=300)
        async def get_articles(...):
            ...

    Note:
        FastAPIの依存性注入（db: AsyncSession等）を除外するため、
        プリミティブ型（int, str, bool, float, None, Enum）のみを
        キャッシュキー生成に使用します。
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            cache = get_cache()

            # キャッシュキー生成
            # プリミティブ型のみを抽出（依存性注入オブジェクトを除外）
            from enum import Enum
            cacheable_types = (int, str, bool, float, type(None))

            cache_key_data = {
                k: v for k, v in kwargs.items()
                if isinstance(v, cacheable_types) or isinstance(v, Enum)
            }
            cache_key = f"{func.__name__}:{cache._make_key(**cache_key_data)}"

            # キャッシュチェック
            cached_value = cache.get(cache_key)
            if cached_value is not None:
                return cached_value

            # キャッシュミス - 関数を実行
            result = await func(*args, **kwargs)

            # キャッシュに保存
            cache.set(cache_key, result, ttl=timedelta(seconds=ttl_seconds))

            return result

        return wrapper

    return decorator


async def init_cache():
    """キャッシュシステムを初期化"""
    cache = get_cache()
    await cache.start()


async def shutdown_cache():
    """キャッシュシステムをシャットダウン"""
    cache = get_cache()
    await cache.stop()

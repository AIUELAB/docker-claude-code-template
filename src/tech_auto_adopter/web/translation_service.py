#!/usr/bin/env python3
"""
統合翻訳サービス

Phase 1-2のバッチ翻訳ロジックを統合し、
リアルタイム翻訳とバッチ翻訳の両方に対応
"""

import asyncio
import logging
import os
from datetime import datetime, timedelta
from typing import Any, Optional

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class PersistentCache:
    """
    永続的な翻訳キャッシュ

    メモリベースの簡易キャッシュ
    将来的にはRedis等に置き換え可能
    """

    def __init__(self, ttl_days: int = 30):
        """
        Args:
            ttl_days: キャッシュの有効期限（日数）
        """
        self.cache: dict[str, tuple[str, datetime]] = {}
        self.ttl = timedelta(days=ttl_days)

    async def get(self, key: str) -> Optional[str]:
        """
        キャッシュから取得

        Args:
            key: キャッシュキー

        Returns:
            キャッシュされた値（存在しない or 期限切れの場合はNone）
        """
        if key not in self.cache:
            return None

        value, timestamp = self.cache[key]

        # TTLチェック
        if datetime.now() - timestamp > self.ttl:
            del self.cache[key]
            return None

        return value

    async def set(self, key: str, value: str) -> None:
        """
        キャッシュに保存

        Args:
            key: キャッシュキー
            value: 保存する値
        """
        self.cache[key] = (value, datetime.now())

    def clear(self) -> None:
        """キャッシュをクリア"""
        self.cache.clear()


class TranslationService:
    """
    統合翻訳サービス

    Phase 1-2のバッチ翻訳ロジックを統合し、
    リアルタイム翻訳にも対応
    """

    # システムプロンプト定義
    TITLE_TRANSLATION_PROMPT = (
        "あなたは技術記事のタイトル翻訳の専門家です。\n"
        "以下のルールに従ってください：\n"
        "1. 専門用語（API、Claude、Cursor、GPT等）は英語のまま\n"
        "2. 自然な日本語表現\n"
        "3. タイトルのみを返す（説明不要）\n"
        "4. 簡潔に（元のタイトルの長さを保つ）"
    )

    DESCRIPTION_TRANSLATION_PROMPT = (
        "あなたは技術記事の説明文翻訳の専門家です。\n"
        "以下のルールに従ってください：\n"
        "1. 専門用語（API、Claude、Cursor、GPT、MCP等）は英語のまま\n"
        "2. 自然で読みやすい日本語表現\n"
        "3. 説明文のみを返す（余計な説明不要）\n"
        "4. 元の意味を正確に伝える\n"
        "5. 箇条書きやリストは元の形式を保つ"
    )

    def __init__(self, api_key: Optional[str] = None, cache_ttl: int = 30):
        """
        Args:
            api_key: OpenAI APIキー（省略時は環境変数から取得）
            cache_ttl: キャッシュの有効期限（日数）
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY が設定されていません")

        self.client = AsyncOpenAI(api_key=self.api_key)
        self.cache = PersistentCache(ttl_days=cache_ttl)

    async def translate_title(self, title: str) -> str:
        """
        タイトル翻訳（同期・高速）

        Phase 1のロジックを再利用
        gpt-4o-miniを使用して高速・低コスト

        Args:
            title: 英語タイトル

        Returns:
            日本語タイトル
        """
        # キャッシュチェック
        cache_key = f"title:{title}"
        cached = await self.cache.get(cache_key)
        if cached:
            logger.debug(f"Cache hit for title: {title[:50]}...")
            return cached

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",  # 高速・低コスト
                messages=[
                    {"role": "system", "content": self.TITLE_TRANSLATION_PROMPT},
                    {
                        "role": "user",
                        "content": f"以下のタイトルを日本語に翻訳してください：\n\n{title}",
                    },
                ],
                temperature=0.3,
                max_tokens=100,
            )

            translated = response.choices[0].message.content.strip()

            # キャッシュに保存
            await self.cache.set(cache_key, translated)

            logger.info(f"✅ タイトル翻訳完了: {title[:50]}... → {translated[:50]}...")

            return translated

        except Exception as e:
            logger.error(f"❌ タイトル翻訳エラー: {e}")
            # フォールバック: 元のタイトルに [要翻訳] マーク
            return f"[要翻訳] {title}"

    async def translate_description(
        self, description: str, max_length: int = 1000
    ) -> str:
        """
        説明文翻訳（非同期・詳細）

        Phase 2のロジックを再利用
        gpt-4oを使用して高品質翻訳

        Args:
            description: 英語説明文
            max_length: 翻訳対象の最大文字数（長すぎる場合は切り詰め）

        Returns:
            日本語説明文
        """
        # 長すぎる場合は切り詰める（APIコスト削減）
        truncated = (
            description[:max_length] if len(description) > max_length else description
        )

        # キャッシュチェック
        cache_key = f"description:{truncated[:100]}"
        cached = await self.cache.get(cache_key)
        if cached:
            logger.debug(f"Cache hit for description: {truncated[:50]}...")
            return cached

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o",  # 高品質
                messages=[
                    {"role": "system", "content": self.DESCRIPTION_TRANSLATION_PROMPT},
                    {
                        "role": "user",
                        "content": f"以下の技術記事の説明文を日本語に翻訳してください：\n\n{truncated}",
                    },
                ],
                temperature=0.3,
                max_tokens=800,  # 説明文は長めなのでmax_tokensを増やす
            )

            translated = response.choices[0].message.content.strip()

            # キャッシュに保存
            await self.cache.set(cache_key, translated)

            logger.info(
                f"✅ 説明文翻訳完了: {truncated[:50]}... → {translated[:50]}..."
            )

            return translated

        except Exception as e:
            logger.error(f"❌ 説明文翻訳エラー: {e}")
            # フォールバック: 元のテキストに [要翻訳] マーク
            return f"[要翻訳] {truncated[:200]}..."

    async def summarize_description(
        self, description_ja: str, max_length: int = 150
    ) -> str:
        """
        説明文要約生成

        日本語説明文から簡潔な要約を生成

        Args:
            description_ja: 日本語説明文
            max_length: 要約の最大文字数

        Returns:
            要約文
        """
        # キャッシュチェック
        cache_key = f"summary:{description_ja[:100]}"
        cached = await self.cache.get(cache_key)
        if cached:
            logger.debug(f"Cache hit for summary: {description_ja[:50]}...")
            return cached

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",  # 要約は高速モデルで十分
                messages=[
                    {
                        "role": "system",
                        "content": (
                            f"以下の説明文を{max_length}文字以内で要約してください。\n"
                            "簡潔で分かりやすい日本語で、重要なポイントのみを抽出。"
                        ),
                    },
                    {"role": "user", "content": description_ja},
                ],
                temperature=0.3,
                max_tokens=200,
            )

            summary = response.choices[0].message.content.strip()

            # キャッシュに保存
            await self.cache.set(cache_key, summary)

            logger.info(f"✅ 要約生成完了: {summary[:50]}...")

            return summary

        except Exception as e:
            logger.error(f"❌ 要約生成エラー: {e}")
            # フォールバック: 先頭部分を切り出し
            return description_ja[:max_length] + "..."

    def translate_title_sync(self, title: str) -> str:
        """
        タイトル翻訳（同期版）

        SQLAlchemyイベントリスナーから呼び出すための同期ラッパー
        実行中のevent loopを利用する

        Args:
            title: 英語タイトル

        Returns:
            日本語タイトル
        """
        try:
            # 実行中のevent loopを取得
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # event loopが実行されていない場合は新規作成
            return asyncio.run(self.translate_title(title))
        else:
            # 実行中のevent loopから非同期関数を同期的に実行
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, self.translate_title(title))
                return future.result()

    def translate_description_sync(self, description: str) -> str:
        """
        説明文翻訳（同期版）

        Args:
            description: 英語説明文

        Returns:
            日本語説明文
        """
        try:
            # 実行中のevent loopを取得
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # event loopが実行されていない場合は新規作成
            return asyncio.run(self.translate_description(description))
        else:
            # 実行中のevent loopから非同期関数を同期的に実行
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, self.translate_description(description))
                return future.result()

    def summarize_description_sync(
        self, description_ja: str, max_length: int = 150
    ) -> str:
        """
        説明文要約生成（同期版）

        SQLAlchemyイベントリスナーから呼び出すための同期ラッパー
        実行中のevent loopを利用する

        Args:
            description_ja: 日本語説明文
            max_length: 要約の最大文字数

        Returns:
            要約文
        """
        try:
            # 実行中のevent loopを取得
            loop = asyncio.get_running_loop()
        except RuntimeError:
            # event loopが実行されていない場合は新規作成
            return asyncio.run(self.summarize_description(description_ja, max_length))
        else:
            # 実行中のevent loopから非同期関数を同期的に実行
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(
                    asyncio.run, self.summarize_description(description_ja, max_length)
                )
                return future.result()


# グローバルインスタンス（シングルトン）
_translator_instance: Optional[TranslationService] = None


def get_translator() -> TranslationService:
    """
    翻訳サービスのシングルトンインスタンスを取得

    Returns:
        TranslationServiceインスタンス
    """
    global _translator_instance
    if _translator_instance is None:
        _translator_instance = TranslationService()
    return _translator_instance

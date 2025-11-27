"""
タイトル翻訳API

LLMを使用して技術記事のタイトルを自然な日本語に翻訳
Phase 2: 永続キャッシュテーブル統合によるさらなるMCPコスト削減
"""
from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Final

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models_db import Discovery
from ..persistent_cache import get_persistent_cache

try:
    from anthropic import Anthropic
except ModuleNotFoundError:  # pragma: no cover - import guard
    Anthropic = None  # type: ignore[misc]

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/translate", tags=["translate"])

# メモリキャッシュ（高速アクセス用） - 後方互換性のため維持
translation_cache: dict[str, str] = {}

# 統計情報（コスト削減効果測定用）
translation_stats = {
    "persistent_cache_hits": 0,  # 永続キャッシュヒット数 (NEW)
    "db_hits": 0,          # DB翻訳キャッシュヒット数
    "memory_hits": 0,      # メモリキャッシュヒット数
    "api_calls": 0,        # APIコール数
    "total_requests": 0,   # 総リクエスト数
}

# モデル名は環境変数で上書き可能（Claude 3 Haikuは確実に利用可能）
DEFAULT_MODEL: Final[str] = os.getenv("ANTHROPIC_TRANSLATE_MODEL", "claude-3-haiku-20240307")

_anthropic_client: Anthropic | None = None


def _get_anthropic_client() -> Anthropic | None:
    """
    Anthropicクライアントを遅延初期化して返す。
    APIキー未設定や依存未インストール時はNone。
    """
    global _anthropic_client

    if _anthropic_client is not None:
        return _anthropic_client

    if Anthropic is None:
        logger.warning("Anthropic SDK is not installed; translation API will return original text.")
        return None

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        logger.warning("ANTHROPIC_API_KEY not configured; translation API will return original text.")
        return None

    _anthropic_client = Anthropic(api_key=api_key)
    return _anthropic_client


class TranslateRequest(BaseModel):
    """翻訳リクエスト"""

    text: str
    source_lang: str = "en"
    target_lang: str = "ja"


class TranslateResponse(BaseModel):
    """翻訳レスポンス"""

    original: str
    translated: str
    cached: bool = False
    fallback: bool = False


def _fallback_translation(request: TranslateRequest) -> TranslateResponse:
    """
    翻訳機能が利用できない場合のフォールバックレスポンス。
    単に原文を返し、fallback=Trueを設定する。
    """
    logger.debug("Returning fallback translation for text=%s", request.text)
    return TranslateResponse(
        original=request.text,
        translated=request.text,
        cached=False,
        fallback=True,
    )


@router.post("/text", response_model=TranslateResponse)
async def translate_text(request: TranslateRequest, db: AsyncSession = Depends(get_db)) -> TranslateResponse:
    """
    テキストを翻訳

    LLMを使用して技術記事のタイトルを自然な日本語に翻訳します。

    Phase 2実装: 永続キャッシュテーブル統合による4層キャッシュ戦略
    1. メモリキャッシュ（最速）
    2. 永続翻訳キャッシュテーブル（NEW - 全ての翻訳を保存）
    3. Discoveryテーブルキャッシュ（既存 - 後方互換性）
    4. Claude API（最終手段）

    期待効果: 90-95%のAPIコスト削減（Phase 2強化版）
    """
    translation_stats["total_requests"] += 1

    if not request.text.strip():
        return TranslateResponse(original=request.text, translated=request.text, cached=False, fallback=True)

    # 永続キャッシュマネージャーを取得
    persistent_cache = await get_persistent_cache(db)

    # 【Phase 2】レイヤー1: メモリキャッシュチェック（最速）
    if request.text in translation_cache:
        translation_stats["memory_hits"] += 1
        logger.debug(f"✅ L1 (Memory) cache HIT: {request.text[:50]}...")
        return TranslateResponse(
            original=request.text,
            translated=translation_cache[request.text],
            cached=True,
            fallback=False,
        )

    # 【Phase 2】レイヤー2: 永続翻訳キャッシュテーブルチェック（NEW）
    try:
        cached_translation = await persistent_cache.get_translation(
            source_text=request.text,
            target_lang=request.target_lang
        )

        if cached_translation:
            translation_stats["persistent_cache_hits"] += 1
            translated_text = cached_translation["translated_text"]
            logger.info(f"✅ L2 (Persistent Cache) HIT: {request.text[:50]}... (saved API call)")

            # メモリキャッシュにも保存（次回高速化）
            translation_cache[request.text] = translated_text

            return TranslateResponse(
                original=request.text,
                translated=translated_text,
                cached=True,
                fallback=False,
            )
    except Exception as cache_err:
        # キャッシュエラーは警告のみ（次のレイヤーに進む）
        logger.warning(f"Persistent cache lookup failed: {cache_err}")

    # 【Phase 2】レイヤー3: Discoveryテーブルキャッシュチェック（既存 - 後方互換性）
    discovery = None  # 変数を初期化
    try:
        result = await db.execute(
            select(Discovery).where(Discovery.title == request.text).limit(1)
        )
        discovery = result.scalar_one_or_none()

        if discovery and discovery.title_ja:
            # DB翻訳キャッシュHIT！
            translation_stats["db_hits"] += 1
            logger.info(f"✅ L3 (Discovery DB) cache HIT: {request.text[:50]}... (saved API call)")

            # メモリキャッシュにも保存（次回高速化）
            translation_cache[request.text] = discovery.title_ja

            # 永続キャッシュテーブルにも保存（次回はL2でヒット）
            try:
                await persistent_cache.set_translation(
                    source_text=request.text,
                    target_lang=request.target_lang,
                    translated_text=discovery.title_ja,
                    translation_engine="anthropic_discovery_fallback",
                    ttl_days=30,
                )
            except Exception as save_err:
                logger.warning(f"Failed to save to persistent cache: {save_err}")

            return TranslateResponse(
                original=request.text,
                translated=discovery.title_ja,
                cached=True,
                fallback=False,
            )
    except Exception as db_err:
        # DB検索エラーは警告のみ（フォールバック先に進む）
        logger.warning(f"Discovery DB cache lookup failed: {db_err}")

    # 【Phase 2】レイヤー4: Claude API呼び出し（最終手段）
    client = _get_anthropic_client()
    if client is None:
        return _fallback_translation(request)

    prompt = f"""以下の技術記事のタイトルを、日本人の技術者が読んで分かりやすい自然な日本語に翻訳してください。

翻訳のルール：
1. 技術用語は適切に日本語化（例：AI政策、開発者体験、レッドチーム活動）
2. 企業名・製品名は原文のまま（例：Anthropic, Claude, Google）
3. 簡潔で読みやすく、ニュース記事のタイトルのように
4. 翻訳結果のみを出力（説明不要）

タイトル：
{request.text}

日本語訳："""

    try:
        translation_stats["api_calls"] += 1
        logger.info(f"🌐 API call #{translation_stats['api_calls']} for: {request.text[:50]}...")

        message = client.messages.create(
            model=DEFAULT_MODEL,
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )

        if not message.content:
            raise ValueError("Claude response did not contain content")

        translated = message.content[0].text.strip()

        # メモリキャッシュに保存
        translation_cache[request.text] = translated

        # 【Phase 2】永続キャッシュに保存（最優先）
        try:
            await persistent_cache.set_translation(
                source_text=request.text,
                target_lang=request.target_lang,
                translated_text=translated,
                translation_engine="anthropic_claude",
                ttl_days=30,
            )
            logger.info(f"💾 Translation saved to persistent cache (TTL: 30 days)")
        except Exception as cache_save_err:
            # キャッシュ保存エラーは警告のみ（翻訳結果は返す）
            logger.warning(f"Failed to save translation to persistent cache: {cache_save_err}")

        # 【Phase 2】Discoveryテーブルにも保存（後方互換性）
        try:
            # discovery変数がNoneの場合、再度DB検索
            if discovery is None:
                result = await db.execute(
                    select(Discovery).where(Discovery.title == request.text).limit(1)
                )
                discovery = result.scalar_one_or_none()

            if discovery:
                # 既存Discoveryに翻訳を追加
                discovery.title_ja = translated
                discovery.translated_at = datetime.now()
                await db.commit()
                logger.info(f"💾 Translation saved to Discovery table (ID: {discovery.id})")
            else:
                # Discoveryが見つからない場合はログのみ（新規作成はしない）
                logger.debug(f"No matching discovery found for title: {request.text[:50]}...")
        except Exception as db_save_err:
            # DB保存エラーは警告のみ（翻訳結果は返す）
            logger.warning(f"Failed to save translation to Discovery table: {db_save_err}")

        return TranslateResponse(
            original=request.text,
            translated=translated,
            cached=False,
            fallback=False,
        )

    except Exception as exc:  # pragma: no cover - network errors
        logger.error("Translation failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=502, detail=f"Translation failed: {exc}") from exc


@router.post("/batch", response_model=list[TranslateResponse])
async def translate_batch(requests: list[TranslateRequest], db: AsyncSession = Depends(get_db)) -> list[TranslateResponse]:
    """
    複数テキストを一括翻訳

    効率化のため、最大20件まで一括で翻訳します。
    """
    if len(requests) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 texts allowed")

    results = []
    for req in requests:
        result = await translate_text(req, db)
        results.append(result)

    return results


@router.get("/stats")
async def get_translation_stats() -> dict:
    """
    翻訳統計情報を取得

    Phase 2: 永続キャッシュ統合による高度な可視化
    - L1 (Memory) キャッシュヒット率
    - L2 (Persistent Cache) キャッシュヒット率
    - L3 (Discovery Table) キャッシュヒット率
    - L4 (Claude API) 呼び出し数
    - 総合APIコール削減率
    """
    total = translation_stats["total_requests"]
    persistent_cache_hits = translation_stats["persistent_cache_hits"]
    db_hits = translation_stats["db_hits"]
    memory_hits = translation_stats["memory_hits"]
    api_calls = translation_stats["api_calls"]

    # キャッシュヒット率計算
    cache_hits = memory_hits + persistent_cache_hits + db_hits
    cache_hit_rate = (cache_hits / total * 100) if total > 0 else 0.0
    api_reduction_rate = (cache_hits / total * 100) if total > 0 else 0.0

    # 層別ヒット率計算
    l1_hit_rate = (memory_hits / total * 100) if total > 0 else 0.0
    l2_hit_rate = (persistent_cache_hits / total * 100) if total > 0 else 0.0
    l3_hit_rate = (db_hits / total * 100) if total > 0 else 0.0
    l4_rate = (api_calls / total * 100) if total > 0 else 0.0

    return {
        "total_requests": total,
        "cache_layers": {
            "l1_memory_hits": memory_hits,
            "l2_persistent_cache_hits": persistent_cache_hits,
            "l3_discovery_db_hits": db_hits,
            "l4_api_calls": api_calls,
        },
        "hit_rates": {
            "l1_memory": round(l1_hit_rate, 2),
            "l2_persistent_cache": round(l2_hit_rate, 2),
            "l3_discovery_db": round(l3_hit_rate, 2),
            "l4_api_rate": round(l4_rate, 2),
        },
        "total_cache_hits": cache_hits,
        "cache_hit_rate": round(cache_hit_rate, 2),
        "api_reduction_rate": round(api_reduction_rate, 2),
        "cost_savings": {
            "message": f"Saved {cache_hits} API calls out of {total} requests",
            "reduction_percentage": f"{round(api_reduction_rate, 2)}%",
            "breakdown": {
                "l1_memory_savings": memory_hits,
                "l2_persistent_cache_savings": persistent_cache_hits,
                "l3_discovery_db_savings": db_hits,
                "actual_api_calls": api_calls,
            },
        },
    }


# ==========================================
# Phase 3: 説明文の日本語翻訳・要約API
# ==========================================

# メモリキャッシュ（要約用）
summarize_cache: dict[str, str] = {}

# 統計情報（要約用）
summarize_stats = {
    "persistent_cache_hits": 0,
    "db_hits": 0,
    "memory_hits": 0,
    "api_calls": 0,
    "total_requests": 0,
}


class SummarizeRequest(BaseModel):
    """要約リクエスト"""

    text: str
    max_length: int = 200  # 日本語で約200文字


class SummarizeResponse(BaseModel):
    """要約レスポンス"""

    original: str
    summarized: str
    cached: bool = False
    fallback: bool = False


def _fallback_summarize(request: SummarizeRequest) -> SummarizeResponse:
    """
    要約機能が利用できない場合のフォールバックレスポンス。
    単に原文を返し、fallback=Trueを設定する。
    """
    logger.debug("Returning fallback summary for text=%s", request.text[:50])
    return SummarizeResponse(
        original=request.text,
        summarized=request.text[:request.max_length],  # 単純な文字数カット
        cached=False,
        fallback=True,
    )


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_text(request: SummarizeRequest, db: AsyncSession = Depends(get_db)) -> SummarizeResponse:
    """
    説明文を日本語に翻訳して要約

    Phase 3実装: 永続キャッシュテーブル統合による4層キャッシュ戦略
    1. メモリキャッシュ（最速）
    2. 永続翻訳キャッシュテーブル（summarize用キー）
    3. Discoveryテーブルキャッシュ（description_summary_ja）
    4. Claude API（翻訳+200字要約）

    期待効果: 90-95%のAPIコスト削減
    """
    summarize_stats["total_requests"] += 1

    if not request.text.strip():
        return SummarizeResponse(original=request.text, summarized="", cached=False, fallback=True)

    # 永続キャッシュマネージャーを取得
    persistent_cache = await get_persistent_cache(db)

    # キャッシュキー（要約用に "summarize:" プレフィックス）
    cache_key = f"summarize:{request.text}"

    # 【Phase 3】レイヤー1: メモリキャッシュチェック（最速）
    if cache_key in summarize_cache:
        summarize_stats["memory_hits"] += 1
        logger.debug(f"✅ L1 (Memory) cache HIT: {request.text[:50]}...")
        return SummarizeResponse(
            original=request.text,
            summarized=summarize_cache[cache_key],
            cached=True,
            fallback=False,
        )

    # 【Phase 3】レイヤー2: 永続翻訳キャッシュテーブルチェック
    try:
        # 要約キャッシュとして "summarize" キーで検索
        cached_summary = await persistent_cache.get_translation(
            source_text=cache_key,
            target_lang="ja"
        )

        if cached_summary:
            summarize_stats["persistent_cache_hits"] += 1
            summarized_text = cached_summary["translated_text"]
            logger.info(f"✅ L2 (Persistent Cache) HIT: {request.text[:50]}... (saved API call)")

            # メモリキャッシュにも保存（次回高速化）
            summarize_cache[cache_key] = summarized_text

            return SummarizeResponse(
                original=request.text,
                summarized=summarized_text,
                cached=True,
                fallback=False,
            )
    except Exception as cache_err:
        logger.warning(f"Persistent cache lookup failed: {cache_err}")

    # 【Phase 3】レイヤー3: Discoveryテーブルキャッシュチェック
    discovery = None
    try:
        result = await db.execute(
            select(Discovery).where(Discovery.description == request.text).limit(1)
        )
        discovery = result.scalar_one_or_none()

        if discovery and discovery.description_summary_ja:
            # DB要約キャッシュHIT！
            summarize_stats["db_hits"] += 1
            logger.info(f"✅ L3 (Discovery DB) cache HIT: {request.text[:50]}... (saved API call)")

            # メモリキャッシュにも保存（次回高速化）
            summarize_cache[cache_key] = discovery.description_summary_ja

            # 永続キャッシュテーブルにも保存（次回はL2でヒット）
            try:
                await persistent_cache.set_translation(
                    source_text=cache_key,
                    target_lang="ja",
                    translated_text=discovery.description_summary_ja,
                    translation_engine="anthropic_discovery_fallback",
                    ttl_days=30,
                )
            except Exception as save_err:
                logger.warning(f"Failed to save to persistent cache: {save_err}")

            return SummarizeResponse(
                original=request.text,
                summarized=discovery.description_summary_ja,
                cached=True,
                fallback=False,
            )
    except Exception as db_err:
        logger.warning(f"Discovery DB cache lookup failed: {db_err}")

    # 【Phase 3】レイヤー4: Claude API呼び出し（翻訳+要約）
    client = _get_anthropic_client()
    if client is None:
        return _fallback_summarize(request)

    # 英語判定（簡易版）
    is_english = any(ord(char) < 128 for char in request.text) and len(request.text) > 10

    if is_english:
        prompt = f"""以下の技術記事の説明文を、日本語に翻訳して約{request.max_length}文字に要約してください。

要約のルール：
1. 必ず日本語で出力
2. 重要な技術情報を優先的に含める
3. 簡潔で読みやすく
4. 約{request.max_length}文字（厳密でなくてOK）
5. 要約結果のみを出力（説明不要）

説明文：
{request.text}

日本語要約（約{request.max_length}文字）："""
    else:
        # 既に日本語の場合は要約のみ
        prompt = f"""以下の技術記事の説明文を約{request.max_length}文字に要約してください。

要約のルール：
1. 重要な技術情報を優先的に含める
2. 簡潔で読みやすく
3. 約{request.max_length}文字（厳密でなくてOK）
4. 要約結果のみを出力（説明不要）

説明文：
{request.text}

要約（約{request.max_length}文字）："""

    try:
        summarize_stats["api_calls"] += 1
        logger.info(f"🌐 API call #{summarize_stats['api_calls']} for summarize: {request.text[:50]}...")

        message = client.messages.create(
            model=DEFAULT_MODEL,
            max_tokens=300,  # 要約なので少し多めに
            messages=[{"role": "user", "content": prompt}],
        )

        if not message.content:
            raise ValueError("Claude response did not contain content")

        summarized = message.content[0].text.strip()

        # メモリキャッシュに保存
        summarize_cache[cache_key] = summarized

        # 【Phase 3】永続キャッシュに保存（最優先）
        try:
            await persistent_cache.set_translation(
                source_text=cache_key,
                target_lang="ja",
                translated_text=summarized,
                translation_engine="anthropic_claude_summarize",
                ttl_days=30,
            )
            logger.info(f"💾 Summary saved to persistent cache (TTL: 30 days)")
        except Exception as cache_save_err:
            logger.warning(f"Failed to save summary to persistent cache: {cache_save_err}")

        # 【Phase 3】Discoveryテーブルにも保存
        try:
            # discovery変数がNoneの場合、再度DB検索
            if discovery is None:
                result = await db.execute(
                    select(Discovery).where(Discovery.description == request.text).limit(1)
                )
                discovery = result.scalar_one_or_none()

            if discovery:
                # 既存Discoveryに要約を追加
                discovery.description_summary_ja = summarized
                discovery.translated_at = datetime.now()
                await db.commit()
                logger.info(f"💾 Summary saved to Discovery table (ID: {discovery.id})")
            else:
                logger.debug(f"No matching discovery found for description: {request.text[:50]}...")
        except Exception as db_save_err:
            logger.warning(f"Failed to save summary to Discovery table: {db_save_err}")

        return SummarizeResponse(
            original=request.text,
            summarized=summarized,
            cached=False,
            fallback=False,
        )

    except Exception as exc:  # pragma: no cover
        logger.error("Summarization failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=502, detail=f"Summarization failed: {exc}") from exc


@router.get("/summarize/stats")
async def get_summarize_stats() -> dict:
    """
    要約統計情報を取得

    Phase 3: 永続キャッシュ統合による高度な可視化
    """
    total = summarize_stats["total_requests"]
    persistent_cache_hits = summarize_stats["persistent_cache_hits"]
    db_hits = summarize_stats["db_hits"]
    memory_hits = summarize_stats["memory_hits"]
    api_calls = summarize_stats["api_calls"]

    cache_hits = memory_hits + persistent_cache_hits + db_hits
    cache_hit_rate = (cache_hits / total * 100) if total > 0 else 0.0
    api_reduction_rate = (cache_hits / total * 100) if total > 0 else 0.0

    return {
        "total_requests": total,
        "cache_layers": {
            "l1_memory_hits": memory_hits,
            "l2_persistent_cache_hits": persistent_cache_hits,
            "l3_discovery_db_hits": db_hits,
            "l4_api_calls": api_calls,
        },
        "hit_rates": {
            "l1_memory": round((memory_hits / total * 100) if total > 0 else 0.0, 2),
            "l2_persistent_cache": round((persistent_cache_hits / total * 100) if total > 0 else 0.0, 2),
            "l3_discovery_db": round((db_hits / total * 100) if total > 0 else 0.0, 2),
            "l4_api_rate": round((api_calls / total * 100) if total > 0 else 0.0, 2),
        },
        "total_cache_hits": cache_hits,
        "cache_hit_rate": round(cache_hit_rate, 2),
        "api_reduction_rate": round(api_reduction_rate, 2),
        "cost_savings": {
            "message": f"Saved {cache_hits} API calls out of {total} requests",
            "reduction_percentage": f"{round(api_reduction_rate, 2)}%",
        },
    }

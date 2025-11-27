#!/usr/bin/env python3
"""
実践的Tips API エンドポイント

技術記事から抽出した実践的なTipsの管理
"""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..cache import cached
from ..database import get_db
from ..models_db import Tip, DiscoveryTip

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================
# Pydanticモデル
# ============================================

class TipResponse(BaseModel):
    """Tipレスポンスモデル"""
    id: str = Field(..., description="Tip ID（SHA256ハッシュ）")
    content: str = Field(..., description="Tip内容（英語）")
    content_ja: str | None = Field(None, description="Tip内容（日本語訳）")
    category: str = Field(..., description="カテゴリ（setting/prompt/shortcut/workflow/command/config）")
    tip_type: str = Field(..., description="タイプ（quick_win/optimization/troubleshooting/best_practice）")
    practicality_score: float = Field(..., description="実用性スコア（0-100）")
    reproducibility_score: float = Field(..., description="再現性スコア（0-100）")
    extracted_by: str = Field(..., description="抽出方法（pattern/ai/hybrid）")
    source_url: str | None = Field(None, description="元記事URL")
    source_title: str | None = Field(None, description="元記事タイトル")
    created_at: datetime = Field(..., description="作成日時")
    updated_at: datetime = Field(..., description="更新日時")

    class Config:
        from_attributes = True


class PaginatedTipResponse(BaseModel):
    """ページネーション対応Tipレスポンス"""
    items: list[TipResponse] = Field(..., description="Tipsリスト")
    total: int = Field(..., description="総件数")
    skip: int = Field(..., description="スキップ件数")
    limit: int = Field(..., description="取得件数")


class TipStatsResponse(BaseModel):
    """Tips統計レスポンス"""
    total_tips: int = Field(..., description="総Tips数")
    by_category: dict[str, int] = Field(..., description="カテゴリ別件数")
    by_type: dict[str, int] = Field(..., description="タイプ別件数")
    by_extraction: dict[str, int] = Field(..., description="抽出方法別件数")
    avg_practicality_score: float = Field(..., description="平均実用性スコア")
    avg_reproducibility_score: float = Field(..., description="平均再現性スコア")
    high_quality_count: int = Field(..., description="高品質Tips数（両スコア70以上）")


# ============================================
# APIエンドポイント
# ============================================

@router.get("/tips", response_model=PaginatedTipResponse)
@cached(ttl_seconds=120)  # 2分間キャッシュ
async def get_tips(
    skip: int = Query(0, ge=0, description="スキップする件数"),
    limit: int = Query(50, ge=1, le=500, description="取得する件数"),
    # フィルター
    category: str | None = Query(None, description="カテゴリフィルタ"),
    tip_type: str | None = Query(None, description="タイプフィルタ"),
    extracted_by: str | None = Query(None, description="抽出方法フィルタ"),
    min_practicality: float | None = Query(None, ge=0, le=100, description="最小実用性スコア"),
    min_reproducibility: float | None = Query(None, ge=0, le=100, description="最小再現性スコア"),
    search: str | None = Query(None, description="全文検索（内容）"),
    # ソート
    sort_by: str = Query("created_at", description="ソート項目"),
    sort_order: str = Query("desc", description="ソート順序（asc/desc）"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedTipResponse:
    """
    実践的Tips一覧を取得

    Args:
        skip: スキップする件数
        limit: 取得する件数
        category: カテゴリフィルタ
        tip_type: タイプフィルタ
        extracted_by: 抽出方法フィルタ
        min_practicality: 最小実用性スコア
        min_reproducibility: 最小再現性スコア
        search: 全文検索クエリ
        sort_by: ソート項目
        sort_order: ソート順序
        db: データベースセッション

    Returns:
        PaginatedTipResponse: Tipsリスト（ページネーション付き）
    """
    # クエリ構築
    query = select(Tip)

    # カテゴリフィルター
    if category:
        query = query.where(Tip.category == category)

    # タイプフィルター
    if tip_type:
        query = query.where(Tip.tip_type == tip_type)

    # 抽出方法フィルター
    if extracted_by:
        query = query.where(Tip.extracted_by == extracted_by)

    # スコアフィルター
    if min_practicality is not None:
        query = query.where(Tip.practicality_score >= min_practicality)
    if min_reproducibility is not None:
        query = query.where(Tip.reproducibility_score >= min_reproducibility)

    # 全文検索
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            Tip.content.ilike(search_pattern) |
            (Tip.content_ja.ilike(search_pattern) if Tip.content_ja.isnot(None) else False)
        )

    # カウントクエリ
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # ソート
    valid_sort_columns = {
        "created_at": Tip.created_at,
        "updated_at": Tip.updated_at,
        "practicality_score": Tip.practicality_score,
        "reproducibility_score": Tip.reproducibility_score,
        "category": Tip.category,
        "tip_type": Tip.tip_type,
    }
    sort_column = valid_sort_columns.get(sort_by, Tip.created_at)

    if sort_order.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # ページング
    query = query.offset(skip).limit(limit)

    # 実行
    result = await db.execute(query)
    tips = result.scalars().all()

    # Pydanticモデルに変換
    items = [
        TipResponse(
            id=tip.id,
            content=tip.content,
            content_ja=tip.content_ja,
            category=tip.category,
            tip_type=tip.tip_type,
            practicality_score=tip.practicality_score,
            reproducibility_score=tip.reproducibility_score,
            extracted_by=tip.extracted_by,
            source_url=tip.source_url,
            source_title=tip.source_title,
            created_at=tip.created_at,
            updated_at=tip.updated_at,
        )
        for tip in tips
    ]

    return PaginatedTipResponse(
        items=items,
        total=total_count,
        skip=skip,
        limit=limit,
    )


@router.get("/tips/stats", response_model=TipStatsResponse)
@cached(ttl_seconds=300)  # 5分間キャッシュ
async def get_tips_stats(db: AsyncSession = Depends(get_db)) -> TipStatsResponse:
    """
    Tips統計情報を取得

    Args:
        db: データベースセッション

    Returns:
        TipStatsResponse: 統計情報
    """

    # 総Tips数
    total_result = await db.execute(select(func.count(Tip.id)))
    total_tips = total_result.scalar() or 0

    # カテゴリ別件数
    category_result = await db.execute(
        select(Tip.category, func.count(Tip.id))
        .group_by(Tip.category)
    )
    by_category = {row[0]: row[1] for row in category_result}

    # タイプ別件数
    type_result = await db.execute(
        select(Tip.tip_type, func.count(Tip.id))
        .group_by(Tip.tip_type)
    )
    by_type = {row[0]: row[1] for row in type_result}

    # 抽出方法別件数
    extraction_result = await db.execute(
        select(Tip.extracted_by, func.count(Tip.id))
        .group_by(Tip.extracted_by)
    )
    by_extraction = {row[0]: row[1] for row in extraction_result}

    # 平均スコア
    avg_practicality_result = await db.execute(
        select(func.avg(Tip.practicality_score))
    )
    avg_practicality_score = avg_practicality_result.scalar() or 0.0

    avg_reproducibility_result = await db.execute(
        select(func.avg(Tip.reproducibility_score))
    )
    avg_reproducibility_score = avg_reproducibility_result.scalar() or 0.0

    # 高品質Tips数（両スコア70以上）
    high_quality_result = await db.execute(
        select(func.count(Tip.id)).where(
            and_(
                Tip.practicality_score >= 70,
                Tip.reproducibility_score >= 70,
            )
        )
    )
    high_quality_count = high_quality_result.scalar() or 0

    return TipStatsResponse(
        total_tips=total_tips,
        by_category=by_category,
        by_type=by_type,
        by_extraction=by_extraction,
        avg_practicality_score=avg_practicality_score,
        avg_reproducibility_score=avg_reproducibility_score,
        high_quality_count=high_quality_count,
    )


@router.get("/tips/discovery/{discovery_id}", response_model=list[TipResponse])
async def get_tips_by_discovery(
    discovery_id: str,
    db: AsyncSession = Depends(get_db)
) -> list[TipResponse]:
    """
    特定のDiscoveryに関連するTipsを取得

    Args:
        discovery_id: Discovery ID
        db: データベースセッション

    Returns:
        list[TipResponse]: 関連Tipsリスト
    """

    # JOINクエリ
    query = (
        select(Tip)
        .select_from(
            Tip.join(
                DiscoveryTip,
                Tip.id == DiscoveryTip.tip_id
            )
        )
        .where(DiscoveryTip.discovery_id == discovery_id)
        .order_by(Tip.practicality_score.desc())
    )

    result = await db.execute(query)
    tips = result.scalars().all()

    return [
        TipResponse(
            id=tip.id,
            content=tip.content,
            content_ja=tip.content_ja,
            category=tip.category,
            tip_type=tip.tip_type,
            practicality_score=tip.practicality_score,
            reproducibility_score=tip.reproducibility_score,
            extracted_by=tip.extracted_by,
            source_url=tip.source_url,
            source_title=tip.source_title,
            created_at=tip.created_at,
            updated_at=tip.updated_at,
        )
        for tip in tips
    ]


@router.get("/tips/{tip_id}", response_model=TipResponse)
async def get_tip(tip_id: str, db: AsyncSession = Depends(get_db)) -> TipResponse:
    """
    特定のTipを取得

    Args:
        tip_id: Tip ID
        db: データベースセッション

    Returns:
        TipResponse: Tip

    Raises:
        HTTPException: 見つからない場合は404
    """

    # クエリ実行
    query = select(Tip).where(Tip.id == tip_id)
    result = await db.execute(query)
    tip = result.scalars().first()

    if not tip:
        raise HTTPException(status_code=404, detail=f"Tip {tip_id} not found")

    return TipResponse(
        id=tip.id,
        content=tip.content,
        content_ja=tip.content_ja,
        category=tip.category,
        tip_type=tip.tip_type,
        practicality_score=tip.practicality_score,
        reproducibility_score=tip.reproducibility_score,
        extracted_by=tip.extracted_by,
        source_url=tip.source_url,
        source_title=tip.source_title,
        created_at=tip.created_at,
        updated_at=tip.updated_at,
    )

#!/usr/bin/env python3
"""
Repositories API エンドポイント

GitHubリポジトリ情報を持つDiscoveriesを提供
"""

import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..cache import cached
from ..database import get_db
from ..models import DiscoveryResponse, PaginatedDiscoveryResponse, TechCategoryType, TechSourceType
from ..models_db import Discovery

logger = logging.getLogger(__name__)

router = APIRouter()

# 定数
HIGH_STARS_THRESHOLD = 1000  # 高スター数の閾値


def normalize_source(source: str) -> str:
    """
    ソース値を正規化（未知のソースはOTHERにフォールバック）

    Args:
        source: ソース文字列

    Returns:
        str: 正規化されたソース値
    """
    try:
        return TechSourceType(source).value
    except ValueError:
        logger.warning(f"Unknown source type: {source}, using OTHER")
        return TechSourceType.OTHER.value


def normalize_category(category: str | None) -> str | None:
    """
    カテゴリ値を正規化（未知のカテゴリはOTHERにフォールバック）

    Args:
        category: カテゴリ文字列

    Returns:
        str | None: 正規化されたカテゴリ値
    """
    if category is None:
        return None
    try:
        return TechCategoryType(category).value
    except ValueError:
        logger.warning(f"Unknown category type: {category}, using OTHER")
        return TechCategoryType.OTHER.value


@router.get("/repositories", response_model=PaginatedDiscoveryResponse)
@cached(ttl_seconds=60)
async def get_repositories(
    page: int = Query(1, ge=1, description="ページ番号"),
    page_size: int = Query(20, ge=1, le=100000, description="1ページあたりの件数"),
    # フィルター
    min_stars: int | None = Query(None, ge=0, description="最小スター数"),
    max_stars: int | None = Query(None, ge=0, description="最大スター数"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    max_score: float | None = Query(None, ge=0, le=100, description="最大スコア"),
    category: str | None = Query(None, description="カテゴリでフィルタ"),
    search: str | None = Query(None, description="全文検索（タイトル・説明）"),
    language: str | None = Query(None, description="プログラミング言語でフィルタ"),
    # ソート
    sort_by: str = Query("github_stars", description="ソート項目"),
    order: str = Query("desc", description="ソート順序（asc/desc）"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedDiscoveryResponse:
    """
    GitHubリポジトリ一覧を取得

    Args:
        page: ページ番号（1始まり）
        page_size: 1ページあたりの件数
        min_stars: 最小スター数
        max_stars: 最大スター数
        min_score: 最小スコア
        max_score: 最大スコア
        category: カテゴリフィルタ
        search: 全文検索クエリ
        language: プログラミング言語フィルタ
        sort_by: ソート項目
        order: ソート順序
        db: データベースセッション

    Returns:
        PaginatedDiscoveryResponse: リポジトリ一覧
    """
    # ページネーション計算
    skip = (page - 1) * page_size
    limit = page_size

    # クエリ構築（github_urlが存在するもののみ）
    query = select(Discovery).where(Discovery.github_url.isnot(None))

    # スター数フィルター
    if isinstance(min_stars, int):
        query = query.where(Discovery.github_stars >= min_stars)
    if isinstance(max_stars, int):
        query = query.where(Discovery.github_stars <= max_stars)

    # スコアフィルター
    if isinstance(min_score, (int, float)):
        query = query.where(Discovery.total_score >= min_score)
    if isinstance(max_score, (int, float)):
        query = query.where(Discovery.total_score <= max_score)

    # カテゴリフィルター
    if isinstance(category, str) and category:
        query = query.where(Discovery.category == category)

    # 全文検索
    if isinstance(search, str) and search:
        search_pattern = f"%{search}%"
        query = query.where(
            (Discovery.title.ilike(search_pattern))
            | (Discovery.description.ilike(search_pattern))
            | (Discovery.github_url.ilike(search_pattern))
        )

    # 言語フィルター（カテゴリまたはタイトル・説明で検索）
    if isinstance(language, str) and language:
        language_pattern = f"%{language}%"
        query = query.where(
            (Discovery.category.ilike(language_pattern))
            | (Discovery.title.ilike(language_pattern))
            | (Discovery.description.ilike(language_pattern))
        )

    # カウントクエリ
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # ソート
    sort_column = getattr(Discovery, sort_by, Discovery.github_stars)
    if order.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # ページング
    query = query.offset(skip).limit(limit)

    # 実行
    result = await db.execute(query)
    repositories = result.scalars().all()

    # Pydanticモデルに変換
    items = [
        DiscoveryResponse(
            id=r.id,
            title=r.title,
            url=r.url,
            source=normalize_source(r.source),  # type: ignore
            category=normalize_category(r.category),  # type: ignore
            package_name=r.package_name,
            description=r.description,
            total_score=r.total_score,
            popularity_score=r.popularity_score,
            quality_score=r.quality_score,
            security_score=r.security_score,
            compatibility_score=r.compatibility_score,
            github_stars=r.github_stars or 0,
            github_url=r.github_url,
            documentation_url=r.documentation_url,
            status=r.status,  # type: ignore
            discovered_at=r.discovered_at,
            evaluated_at=r.evaluated_at,
            # 翻訳フィールドを追加（Phase 1: コスト削減）
            title_ja=r.title_ja,
            description_ja=r.description_ja,
            translated_at=r.translated_at,
        )
        for r in repositories
    ]

    return PaginatedDiscoveryResponse(
        items=items,
        total=total_count,
        skip=skip,
        limit=limit,
    )


@router.get("/repositories/filters")
@cached(ttl_seconds=300)
async def get_repository_filters(db: AsyncSession = Depends(get_db)) -> dict:
    """
    リポジトリフィルター用の選択肢を取得

    Args:
        db: データベースセッション

    Returns:
        dict: フィルター選択肢
    """
    # カテゴリ一覧
    category_result = await db.execute(
        select(Discovery.category, func.count(Discovery.id).label("count"))
        .where(Discovery.github_url.isnot(None))
        .group_by(Discovery.category)
        .order_by(func.count(Discovery.id).desc())
    )
    categories = [
        {"value": row.category, "label": row.category, "count": row.count}
        for row in category_result.all()
        if row.category
    ]

    # スター数範囲
    stars_result = await db.execute(
        select(
            func.min(Discovery.github_stars).label("min_stars"),
            func.max(Discovery.github_stars).label("max_stars"),
            func.avg(Discovery.github_stars).label("avg_stars"),
        ).where(Discovery.github_url.isnot(None))
    )
    stars_row = stars_result.one()

    # スコア範囲
    score_result = await db.execute(
        select(
            func.min(Discovery.total_score).label("min_score"),
            func.max(Discovery.total_score).label("max_score"),
            func.avg(Discovery.total_score).label("avg_score"),
        ).where(Discovery.github_url.isnot(None))
    )
    score_row = score_result.one()

    # 高スターリポジトリ数
    high_stars_result = await db.execute(
        select(func.count(Discovery.id)).where(
            Discovery.github_url.isnot(None), Discovery.github_stars >= HIGH_STARS_THRESHOLD
        )
    )
    high_stars_count = high_stars_result.scalar() or 0

    return {
        "categories": categories,
        "stars": {
            "min": int(stars_row.min_stars or 0),
            "max": int(stars_row.max_stars or 0),
            "avg": round(float(stars_row.avg_stars or 0), 2),
        },
        "scores": {
            "min": float(score_row.min_score or 0),
            "max": float(score_row.max_score or 0),
            "avg": round(float(score_row.avg_score or 0), 2),
        },
        "high_stars_count": high_stars_count,
    }


@router.get("/repositories/stats")
@cached(ttl_seconds=300)
async def get_repository_stats(db: AsyncSession = Depends(get_db)) -> dict:
    """
    リポジトリ統計情報を取得

    Args:
        db: データベースセッション

    Returns:
        dict: 統計データ
    """
    # 総リポジトリ数
    total_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.github_url.isnot(None))
    )
    total_repositories = total_result.scalar() or 0

    # 高スターリポジトリ数
    high_stars_result = await db.execute(
        select(func.count(Discovery.id)).where(
            Discovery.github_url.isnot(None), Discovery.github_stars >= HIGH_STARS_THRESHOLD
        )
    )
    high_stars_count = high_stars_result.scalar() or 0

    # 平均スター数
    avg_stars_result = await db.execute(
        select(func.avg(Discovery.github_stars)).where(Discovery.github_url.isnot(None))
    )
    avg_stars = avg_stars_result.scalar() or 0.0

    # 平均スコア
    avg_score_result = await db.execute(
        select(func.avg(Discovery.total_score)).where(Discovery.github_url.isnot(None))
    )
    avg_score = avg_score_result.scalar() or 0.0

    # カテゴリ別リポジトリ数
    category_result = await db.execute(
        select(Discovery.category, func.count(Discovery.id).label("count"))
        .where(Discovery.github_url.isnot(None))
        .group_by(Discovery.category)
        .order_by(func.count(Discovery.id).desc())
        .limit(10)
    )
    repositories_by_category = {
        row.category: row.count for row in category_result.all() if row.category
    }

    # 今週の新規リポジトリ数
    week_ago = datetime.now() - timedelta(days=7)
    week_result = await db.execute(
        select(func.count(Discovery.id)).where(
            Discovery.github_url.isnot(None), Discovery.discovered_at >= week_ago
        )
    )
    repositories_this_week = week_result.scalar() or 0

    # トップリポジトリ（スター数上位5件）
    top_repos_result = await db.execute(
        select(Discovery)
        .where(Discovery.github_url.isnot(None))
        .order_by(Discovery.github_stars.desc())
        .limit(5)
    )
    top_repos = top_repos_result.scalars().all()

    top_repositories = [
        {
            "id": repo.id,
            "title": repo.title,
            "github_url": repo.github_url,
            "github_stars": repo.github_stars,
            "total_score": repo.total_score,
        }
        for repo in top_repos
    ]

    return {
        "total_repositories": total_repositories,
        "high_stars_count": high_stars_count,
        "average_stars": round(avg_stars, 2),
        "average_score": round(avg_score, 2),
        "repositories_by_category": repositories_by_category,
        "repositories_this_week": repositories_this_week,
        "top_repositories": top_repositories,
    }


@router.get("/repositories/{repository_id}", response_model=DiscoveryResponse)
async def get_repository(
    repository_id: str, db: AsyncSession = Depends(get_db)
) -> DiscoveryResponse:
    """
    特定のリポジトリを取得

    Args:
        repository_id: Repository ID
        db: データベースセッション

    Returns:
        DiscoveryResponse: リポジトリ情報

    Raises:
        HTTPException: 見つからない場合は404
    """
    result = await db.execute(
        select(Discovery).where(Discovery.id == repository_id, Discovery.github_url.isnot(None))
    )
    repository = result.scalar_one_or_none()

    if not repository:
        raise HTTPException(status_code=404, detail=f"Repository {repository_id} not found")

    return DiscoveryResponse(
        id=repository.id,
        title=repository.title,
        url=repository.url,
        source=normalize_source(repository.source),  # type: ignore
        category=normalize_category(repository.category),  # type: ignore
        package_name=repository.package_name,
        description=repository.description,
        total_score=repository.total_score,
        popularity_score=repository.popularity_score,
        quality_score=repository.quality_score,
        security_score=repository.security_score,
        compatibility_score=repository.compatibility_score,
        github_stars=repository.github_stars or 0,
        github_url=repository.github_url,
        documentation_url=repository.documentation_url,
        status=repository.status,  # type: ignore
        discovered_at=repository.discovered_at,
        evaluated_at=repository.evaluated_at,
        # 翻訳フィールドを追加（Phase 1: コスト削減）
        title_ja=repository.title_ja,
        description_ja=repository.description_ja,
        translated_at=repository.translated_at,
    )

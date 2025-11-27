#!/usr/bin/env python3
"""
導入済み技術API

マージ済みPRの技術一覧を管理
"""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from ..cache import cached
from ..database import get_db
from ..models import TechSourceType, TechCategoryType, DiscoveryResponse
from ..models_db import Discovery, Candidate, PullRequest

router = APIRouter(prefix="/api/adopted", tags=["adopted"])


class AdoptedTechResponse(BaseModel):
    """導入済み技術のレスポンス"""

    # Discovery情報
    id: str = Field(..., description="Discovery ID")
    title: str = Field(..., description="タイトル")
    url: str = Field(..., description="ソースURL")
    source: TechSourceType = Field(..., description="ソース種別")
    category: TechCategoryType | None = Field(None, description="カテゴリ")
    description: str | None = Field(None, description="説明")
    package_name: str | None = Field(None, description="パッケージ名")
    github_url: str | None = Field(None, description="GitHub URL")
    github_stars: int = Field(0, description="GitHubスター数")
    documentation_url: str | None = Field(None, description="ドキュメントURL")

    # 評価スコア
    total_score: float = Field(0.0, description="総合スコア")
    popularity_score: float = Field(0.0, description="人気度スコア")
    quality_score: float = Field(0.0, description="品質スコア")
    security_score: float = Field(0.0, description="セキュリティスコア")
    compatibility_score: float = Field(0.0, description="適合性スコア")

    # テスト結果
    all_tests_passed: bool = Field(False, description="全テスト合格")
    test_summary: dict[str, Any] | None = Field(None, description="テストサマリー")
    confidence_score: float = Field(0.0, description="信頼度スコア")

    # PR情報
    pr_id: str = Field(..., description="PR ID")
    pr_number: int | None = Field(None, description="PR番号")
    pr_url: str | None = Field(None, description="PR URL")
    pr_title: str = Field(..., description="PRタイトル")
    branch_name: str = Field(..., description="ブランチ名")
    merged_at: datetime | None = Field(None, description="マージ日時")
    created_at: datetime | None = Field(None, description="作成日時")

    # 利用状況（将来拡張用）
    days_since_adoption: int | None = Field(None, description="導入後経過日数")
    usage_count: int = Field(0, description="利用回数")


class PaginatedAdoptedResponse(BaseModel):
    """ページネーション対応の導入済み技術一覧レスポンス"""

    items: list[AdoptedTechResponse] = Field(..., description="導入済み技術のリスト")
    total: int = Field(..., description="全体の件数")
    skip: int = Field(0, description="スキップした件数")
    limit: int = Field(50, description="取得した件数")


class AdoptedStatsResponse(BaseModel):
    """導入済み統計"""

    total_adopted: int = Field(0, description="総導入数")
    adopted_this_week: int = Field(0, description="今週の導入数")
    adopted_this_month: int = Field(0, description="今月の導入数")
    average_score: float = Field(0.0, description="平均スコア")
    high_score_count: int = Field(0, description="高スコア数(80+)")
    by_source: dict[str, int] = Field(default_factory=dict, description="ソース別統計")
    by_category: dict[str, int] = Field(default_factory=dict, description="カテゴリ別統計")


@router.get("", response_model=PaginatedAdoptedResponse)
@cached(ttl_seconds=60)  # Phase 2: 1分間キャッシュ
async def get_adopted_technologies(
    skip: int = Query(0, ge=0, description="スキップ数"),
    limit: int = Query(50, ge=1, le=10000, description="取得数"),
    source: TechSourceType | None = Query(None, description="ソース絞り込み"),
    category: TechCategoryType | None = Query(None, description="カテゴリ絞り込み"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    sort_by: str = Query("merged_at", description="ソート項目: merged_at|total_score|github_stars"),
    order: str = Query("desc", description="ソート順: asc|desc"),
    search: str | None = Query(None, description="検索キーワード"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedAdoptedResponse:
    """
    導入済み技術一覧を取得

    マージ済みのPRとそれに紐づく技術情報を取得します。
    """
    # クエリ構築
    query = (
        select(PullRequest, Candidate, Discovery)
        .join(Candidate, PullRequest.candidate_id == Candidate.id)
        .join(Discovery, Candidate.discovery_id == Discovery.id)
        .where(PullRequest.merged == True)  # noqa: E712
    )

    # フィルタ適用
    filters = []
    if source:
        filters.append(Discovery.source == source)
    if category:
        filters.append(Discovery.category == category)
    if min_score is not None:
        filters.append(Discovery.total_score >= min_score)
    if search:
        search_pattern = f"%{search}%"
        filters.append(
            or_(
                Discovery.title.ilike(search_pattern),
                Discovery.description.ilike(search_pattern),
                Discovery.package_name.ilike(search_pattern),
            )
        )

    if filters:
        query = query.where(and_(*filters))

    # カウントクエリ（フィルター適用後の総件数を取得）
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # ソート
    order_direction = desc if order == "desc" else lambda x: x
    if sort_by == "merged_at":
        query = query.order_by(order_direction(PullRequest.merged_at))
    elif sort_by == "total_score":
        query = query.order_by(order_direction(Discovery.total_score))
    elif sort_by == "github_stars":
        query = query.order_by(order_direction(Discovery.github_stars))
    else:
        query = query.order_by(desc(PullRequest.merged_at))

    # ページネーション
    query = query.offset(skip).limit(limit)

    result = await db.execute(query)
    rows = result.all()

    # レスポンス構築
    adopted_list = []
    for pr, candidate, discovery in rows:
        # 導入後経過日数計算
        days_since = None
        if pr.merged_at:
            delta = datetime.now() - pr.merged_at
            days_since = delta.days

        adopted_list.append(
            AdoptedTechResponse(
                # Discovery情報
                id=discovery.id,
                title=discovery.title,
                url=discovery.url,
                source=discovery.source,
                category=discovery.category,
                description=discovery.description,
                package_name=discovery.package_name,
                github_url=discovery.github_url,
                github_stars=discovery.github_stars or 0,
                documentation_url=discovery.documentation_url,
                # スコア
                total_score=discovery.total_score,
                popularity_score=discovery.popularity_score,
                quality_score=discovery.quality_score,
                security_score=discovery.security_score,
                compatibility_score=discovery.compatibility_score,
                # テスト結果
                all_tests_passed=candidate.all_tests_passed,
                test_summary=candidate.test_summary,
                confidence_score=candidate.confidence_score,
                # PR情報
                pr_id=pr.id,
                pr_number=pr.pr_number,
                pr_url=pr.pr_url,
                pr_title=pr.pr_title,
                branch_name=pr.branch_name,
                merged_at=pr.merged_at,
                created_at=pr.created_at,
                # 利用状況
                days_since_adoption=days_since,
                usage_count=0,  # 将来実装
            )
        )

    # ページネーション対応のレスポンスを返す
    return PaginatedAdoptedResponse(
        items=adopted_list,
        total=total_count,
        skip=skip,
        limit=limit,
    )


@router.get("/stats", response_model=AdoptedStatsResponse)
@cached(ttl_seconds=120)  # Phase 2: 2分間キャッシュ（統計は変化が少ない）
async def get_adopted_stats(db: AsyncSession = Depends(get_db)) -> AdoptedStatsResponse:
    """
    導入済み技術の統計情報を取得
    """
    # 総導入数
    total_query = select(func.count(PullRequest.id)).where(PullRequest.merged == True)  # noqa: E712
    total_result = await db.execute(total_query)
    total_adopted = total_result.scalar() or 0

    # 今週の導入数（過去7日）
    from datetime import timedelta

    week_ago = datetime.now() - timedelta(days=7)
    week_query = select(func.count(PullRequest.id)).where(
        and_(PullRequest.merged == True, PullRequest.merged_at >= week_ago)  # noqa: E712
    )
    week_result = await db.execute(week_query)
    adopted_this_week = week_result.scalar() or 0

    # 今月の導入数（過去30日）
    month_ago = datetime.now() - timedelta(days=30)
    month_query = select(func.count(PullRequest.id)).where(
        and_(PullRequest.merged == True, PullRequest.merged_at >= month_ago)  # noqa: E712
    )
    month_result = await db.execute(month_query)
    adopted_this_month = month_result.scalar() or 0

    # 平均スコア・高スコア数
    stats_query = (
        select(Discovery)
        .join(Candidate, Discovery.id == Candidate.discovery_id)
        .join(PullRequest, Candidate.id == PullRequest.candidate_id)
        .where(PullRequest.merged == True)  # noqa: E712
    )
    stats_result = await db.execute(stats_query)
    discoveries = stats_result.scalars().all()

    total_score_sum = sum(d.total_score for d in discoveries)
    average_score = total_score_sum / len(discoveries) if discoveries else 0.0
    high_score_count = sum(1 for d in discoveries if d.total_score >= 80)

    # ソース別統計
    by_source: dict[str, int] = {}
    for discovery in discoveries:
        source_key = discovery.source
        by_source[source_key] = by_source.get(source_key, 0) + 1

    # カテゴリ別統計
    by_category: dict[str, int] = {}
    for discovery in discoveries:
        if discovery.category:
            cat_key = discovery.category
            by_category[cat_key] = by_category.get(cat_key, 0) + 1

    return AdoptedStatsResponse(
        total_adopted=total_adopted,
        adopted_this_week=adopted_this_week,
        adopted_this_month=adopted_this_month,
        average_score=average_score,
        high_score_count=high_score_count,
        by_source=by_source,
        by_category=by_category,
    )


@router.delete("/{pr_id}")
async def remove_adopted_technology(
    pr_id: str, db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    """
    導入済み技術を削除（アンインストール）

    注意: これはPRレコードを削除しますが、実際のコードのロールバックは行いません。
    """
    # PR取得
    pr_query = select(PullRequest).where(PullRequest.id == pr_id)
    pr_result = await db.execute(pr_query)
    pr = pr_result.scalar_one_or_none()

    if not pr:
        raise HTTPException(status_code=404, detail="PR not found")

    # merged=Falseに戻す（削除ではなくステータス変更）
    pr.merged = False
    await db.commit()

    return {"message": "Technology unmarked as adopted", "pr_id": pr_id}

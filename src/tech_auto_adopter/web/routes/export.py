#!/usr/bin/env python3
"""
エクスポートAPI

CSV/JSON形式でデータをエクスポート
"""

import csv
import io
import json
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import and_, desc, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import TechSourceType, TechCategoryType
from ..models_db import Discovery, Candidate, PullRequest

router = APIRouter(prefix="/api/export", tags=["export"])


async def get_adopted_data(
    db: AsyncSession,
    source: TechSourceType | None = None,
    category: TechCategoryType | None = None,
    min_score: float | None = None,
    search: str | None = None,
):
    """導入済みデータを取得"""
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

    query = query.order_by(desc(PullRequest.merged_at))
    result = await db.execute(query)
    return result.all()


async def get_discoveries_data(
    db: AsyncSession,
    source: TechSourceType | None = None,
    category: TechCategoryType | None = None,
    min_score: float | None = None,
    search: str | None = None,
):
    """発見技術データを取得"""
    query = select(Discovery)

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

    query = query.order_by(desc(Discovery.discovered_at))
    result = await db.execute(query)
    return result.scalars().all()


async def get_candidates_data(
    db: AsyncSession,
    source: TechSourceType | None = None,
    category: TechCategoryType | None = None,
    min_confidence: float | None = None,
    search: str | None = None,
):
    """導入候補データを取得"""
    query = (
        select(Candidate, Discovery)
        .join(Discovery, Candidate.discovery_id == Discovery.id)
    )

    # フィルタ適用
    filters = []
    if source:
        filters.append(Discovery.source == source)
    if category:
        filters.append(Discovery.category == category)
    if min_confidence is not None:
        filters.append(Candidate.confidence_score >= min_confidence)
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

    query = query.order_by(desc(Candidate.confidence_score))
    result = await db.execute(query)
    return result.all()


@router.get("/adopted")
async def export_adopted(
    format: Literal["csv", "json"] = Query("csv", description="エクスポート形式"),
    source: TechSourceType | None = Query(None, description="ソース絞り込み"),
    category: TechCategoryType | None = Query(None, description="カテゴリ絞り込み"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    search: str | None = Query(None, description="検索キーワード"),
    db: AsyncSession = Depends(get_db),
):
    """導入済み技術をエクスポート"""
    rows = await get_adopted_data(db, source, category, min_score, search)

    if format == "csv":
        # CSV生成
        output = io.StringIO()
        writer = csv.writer(output)

        # ヘッダー
        writer.writerow([
            "ID", "タイトル", "ソース", "カテゴリ", "パッケージ名",
            "総合スコア", "人気度", "品質", "セキュリティ", "適合性",
            "テスト合格", "PR番号", "マージ日時", "URL"
        ])

        # データ行
        for pr, candidate, discovery in rows:
            writer.writerow([
                discovery.id,
                discovery.title,
                discovery.source,
                discovery.category or "",
                discovery.package_name or "",
                discovery.total_score,
                discovery.popularity_score,
                discovery.quality_score,
                discovery.security_score,
                discovery.compatibility_score,
                "Yes" if candidate.all_tests_passed else "No",
                pr.pr_number or "",
                pr.merged_at.isoformat() if pr.merged_at else "",
                discovery.url,
            ])

        csv_content = output.getvalue()
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=adopted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
        )

    else:  # JSON
        data = []
        for pr, candidate, discovery in rows:
            data.append({
                "id": discovery.id,
                "title": discovery.title,
                "source": discovery.source,
                "category": discovery.category,
                "package_name": discovery.package_name,
                "url": discovery.url,
                "github_url": discovery.github_url,
                "github_stars": discovery.github_stars,
                "scores": {
                    "total": discovery.total_score,
                    "popularity": discovery.popularity_score,
                    "quality": discovery.quality_score,
                    "security": discovery.security_score,
                    "compatibility": discovery.compatibility_score,
                },
                "test": {
                    "all_passed": candidate.all_tests_passed,
                    "confidence_score": candidate.confidence_score,
                },
                "pr": {
                    "number": pr.pr_number,
                    "url": pr.pr_url,
                    "merged_at": pr.merged_at.isoformat() if pr.merged_at else None,
                },
            })

        json_content = json.dumps(data, indent=2, ensure_ascii=False)
        return Response(
            content=json_content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=adopted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"}
        )


@router.get("/discoveries")
async def export_discoveries(
    format: Literal["csv", "json"] = Query("csv", description="エクスポート形式"),
    source: TechSourceType | None = Query(None, description="ソース絞り込み"),
    category: TechCategoryType | None = Query(None, description="カテゴリ絞り込み"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    search: str | None = Query(None, description="検索キーワード"),
    db: AsyncSession = Depends(get_db),
):
    """発見技術をエクスポート"""
    discoveries = await get_discoveries_data(db, source, category, min_score, search)

    if format == "csv":
        # CSV生成
        output = io.StringIO()
        writer = csv.writer(output)

        # ヘッダー
        writer.writerow([
            "ID", "タイトル", "ソース", "カテゴリ", "パッケージ名",
            "総合スコア", "人気度", "品質", "セキュリティ", "適合性",
            "GitHubスター", "ステータス", "発見日時", "URL"
        ])

        # データ行
        for discovery in discoveries:
            writer.writerow([
                discovery.id,
                discovery.title,
                discovery.source,
                discovery.category or "",
                discovery.package_name or "",
                discovery.total_score,
                discovery.popularity_score,
                discovery.quality_score,
                discovery.security_score,
                discovery.compatibility_score,
                discovery.github_stars or 0,
                discovery.status,
                discovery.discovered_at.isoformat(),
                discovery.url,
            ])

        csv_content = output.getvalue()
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=discoveries_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
        )

    else:  # JSON
        data = []
        for discovery in discoveries:
            data.append({
                "id": discovery.id,
                "title": discovery.title,
                "source": discovery.source,
                "category": discovery.category,
                "package_name": discovery.package_name,
                "url": discovery.url,
                "github_url": discovery.github_url,
                "github_stars": discovery.github_stars,
                "status": discovery.status,
                "discovered_at": discovery.discovered_at.isoformat(),
                "scores": {
                    "total": discovery.total_score,
                    "popularity": discovery.popularity_score,
                    "quality": discovery.quality_score,
                    "security": discovery.security_score,
                    "compatibility": discovery.compatibility_score,
                },
            })

        json_content = json.dumps(data, indent=2, ensure_ascii=False)
        return Response(
            content=json_content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=discoveries_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"}
        )


@router.get("/candidates")
async def export_candidates(
    format: Literal["csv", "json"] = Query("csv", description="エクスポート形式"),
    source: TechSourceType | None = Query(None, description="ソース絞り込み"),
    category: TechCategoryType | None = Query(None, description="カテゴリ絞り込み"),
    min_confidence: float | None = Query(None, ge=0, le=100, description="最小信頼度"),
    search: str | None = Query(None, description="検索キーワード"),
    db: AsyncSession = Depends(get_db),
):
    """導入候補をエクスポート"""
    rows = await get_candidates_data(db, source, category, min_confidence, search)

    if format == "csv":
        # CSV生成
        output = io.StringIO()
        writer = csv.writer(output)

        # ヘッダー
        writer.writerow([
            "ID", "タイトル", "ソース", "カテゴリ", "パッケージ名",
            "総合スコア", "信頼度スコア", "テスト合格", "導入推奨",
            "テスト日時", "URL"
        ])

        # データ行
        for candidate, discovery in rows:
            writer.writerow([
                discovery.id,
                discovery.title,
                discovery.source,
                discovery.category or "",
                discovery.package_name or "",
                discovery.total_score,
                candidate.confidence_score,
                "Yes" if candidate.all_tests_passed else "No",
                "Yes" if candidate.adoption_recommended else "No",
                candidate.tested_at.isoformat() if candidate.tested_at else "",
                discovery.url,
            ])

        csv_content = output.getvalue()
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=candidates_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
        )

    else:  # JSON
        data = []
        for candidate, discovery in rows:
            data.append({
                "id": discovery.id,
                "title": discovery.title,
                "source": discovery.source,
                "category": discovery.category,
                "package_name": discovery.package_name,
                "url": discovery.url,
                "total_score": discovery.total_score,
                "test": {
                    "all_passed": candidate.all_tests_passed,
                    "confidence_score": candidate.confidence_score,
                    "recommended": candidate.adoption_recommended,
                    "tested_at": candidate.tested_at.isoformat() if candidate.tested_at else None,
                },
            })

        json_content = json.dumps(data, indent=2, ensure_ascii=False)
        return Response(
            content=json_content,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=candidates_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"}
        )

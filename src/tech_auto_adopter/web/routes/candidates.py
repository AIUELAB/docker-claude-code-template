#!/usr/bin/env python3
"""
導入候補（Candidates）API エンドポイント（DB統合版）
"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..cache import cached
from ..database import get_db
from ..models import CandidateResponse, PaginatedCandidateResponse
from ..models_db import Candidate
from ..websocket import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/candidates", response_model=PaginatedCandidateResponse)
@cached(ttl_seconds=60)  # Phase 2: 1分間キャッシュ
async def get_candidates(
    skip: int = Query(0, ge=0, description="スキップする件数"),
    limit: int = Query(100, ge=1, le=10000, description="取得する件数"),
    recommended_only: bool = Query(False, description="推奨のみ表示"),
    min_confidence: float | None = Query(None, ge=0, le=100, description="最小信頼度"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedCandidateResponse:
    """導入候補一覧を取得"""
    # クエリ構築（Discoveryもeager load）
    query = select(Candidate).options(selectinload(Candidate.discovery))

    # フィルタリング
    if recommended_only:
        query = query.where(Candidate.adoption_recommended.is_(True))
    if min_confidence is not None:
        query = query.where(Candidate.confidence_score >= min_confidence)

    # カウントクエリ（フィルター適用後の総件数を取得）
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # ソート（テスト実施日時降順）
    query = query.order_by(Candidate.tested_at.desc())

    # ページング
    query = query.offset(skip).limit(limit)

    # 実行
    result = await db.execute(query)
    candidates = result.scalars().all()

    # Pydanticモデルに変換（discovery情報も含む）
    items = [_candidate_to_response(c) for c in candidates]

    # ページネーション対応のレスポンスを返す
    return PaginatedCandidateResponse(
        items=items,
        total=total_count,
        skip=skip,
        limit=limit,
    )


@router.get("/candidates/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(candidate_id: str, db: AsyncSession = Depends(get_db)) -> CandidateResponse:
    """特定の導入候補を取得"""
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.discovery))
        .where(Candidate.id == candidate_id)
    )
    candidate = result.scalar_one_or_none()

    if not candidate:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")

    return _candidate_to_response(candidate)


@router.post("/candidates", response_model=CandidateResponse, status_code=201)
async def create_candidate(
    candidate: CandidateResponse, db: AsyncSession = Depends(get_db)
) -> CandidateResponse:
    """新しい導入候補を登録"""
    # 既存チェック
    result = await db.execute(select(Candidate).where(Candidate.id == candidate.id))
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(status_code=409, detail=f"Candidate {candidate.id} already exists")

    # DBモデルに変換
    db_candidate = Candidate(
        id=candidate.id,
        discovery_id=candidate.discovery.id,
        all_tests_passed=candidate.all_tests_passed,
        test_summary=candidate.test_summary,
        adoption_recommended=candidate.adoption_recommended,
        confidence_score=candidate.confidence_score,
        recommendation_reason=candidate.recommendation_reason,
        tested_at=candidate.tested_at,
    )

    db.add(db_candidate)
    await db.commit()
    await db.refresh(db_candidate)

    # WebSocketでブロードキャスト
    await ws_manager.broadcast_test_result(
        {
            "id": db_candidate.id,
            "package_name": candidate.discovery.package_name,
            "all_tests_passed": db_candidate.all_tests_passed,
            "adoption_recommended": db_candidate.adoption_recommended,
            "confidence_score": db_candidate.confidence_score,
        }
    )

    logger.info(
        f"New candidate created: {db_candidate.id} (recommended: {db_candidate.adoption_recommended})"
    )

    # 🚀 Phase 3: 増分更新 - キャッシュに新規Candidateを追加
    from ..cache import get_cache
    cache = get_cache()
    updated_count = cache.append_to_cached_list("get_candidates", candidate, prepend=True)
    if updated_count > 0:
        logger.info(f"✅ {updated_count}個のキャッシュに新規Candidateを追加しました")

    return candidate


@router.put("/candidates/{candidate_id}", response_model=CandidateResponse)
async def update_candidate(
    candidate_id: str, candidate: CandidateResponse, db: AsyncSession = Depends(get_db)
) -> CandidateResponse:
    """導入候補を更新"""
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    db_candidate = result.scalar_one_or_none()

    if not db_candidate:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")

    # 更新
    db_candidate.all_tests_passed = candidate.all_tests_passed
    db_candidate.test_summary = candidate.test_summary
    db_candidate.adoption_recommended = candidate.adoption_recommended
    db_candidate.confidence_score = candidate.confidence_score
    db_candidate.recommendation_reason = candidate.recommendation_reason
    db_candidate.tested_at = candidate.tested_at

    await db.commit()
    await db.refresh(db_candidate)

    logger.info(f"Candidate updated: {candidate_id}")

    return candidate


@router.delete("/candidates/{candidate_id}", status_code=204)
async def delete_candidate(candidate_id: str, db: AsyncSession = Depends(get_db)) -> None:
    """導入候補を削除"""
    result = await db.execute(select(Candidate).where(Candidate.id == candidate_id))
    db_candidate = result.scalar_one_or_none()

    if not db_candidate:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")

    await db.delete(db_candidate)
    await db.commit()

    logger.info(f"Candidate deleted: {candidate_id}")


@router.get("/candidates/stats/summary")
async def get_candidate_stats(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """導入候補の統計サマリーを取得"""
    # 総候補数
    total_result = await db.execute(select(func.count(Candidate.id)))
    total_candidates = total_result.scalar() or 0

    # 推奨候補数
    recommended_result = await db.execute(
        select(func.count(Candidate.id)).where(Candidate.adoption_recommended.is_(True))
    )
    recommended_count = recommended_result.scalar() or 0

    # テスト合格数
    passed_result = await db.execute(
        select(func.count(Candidate.id)).where(Candidate.all_tests_passed.is_(True))
    )
    all_tests_passed_count = passed_result.scalar() or 0

    # 平均信頼度
    avg_confidence_result = await db.execute(select(func.avg(Candidate.confidence_score)))
    average_confidence = avg_confidence_result.scalar() or 0.0

    return {
        "total_candidates": total_candidates,
        "recommended_count": recommended_count,
        "all_tests_passed_count": all_tests_passed_count,
        "average_confidence": average_confidence,
        "pass_rate": (
            all_tests_passed_count / total_candidates * 100 if total_candidates > 0 else 0.0
        ),
    }


def _candidate_to_response(candidate: Candidate) -> CandidateResponse:
    """CandidateモデルをCandidateResponseに変換"""
    from ..models import DiscoveryResponse

    return CandidateResponse(
        id=candidate.id,
        discovery=DiscoveryResponse(
            id=candidate.discovery.id,
            title=candidate.discovery.title,
            url=candidate.discovery.url,
            source=candidate.discovery.source,  # type: ignore
            category=candidate.discovery.category,  # type: ignore
            package_name=candidate.discovery.package_name,
            description=candidate.discovery.description,
            total_score=candidate.discovery.total_score,
            popularity_score=candidate.discovery.popularity_score,
            quality_score=candidate.discovery.quality_score,
            security_score=candidate.discovery.security_score,
            compatibility_score=candidate.discovery.compatibility_score,
            github_stars=candidate.discovery.github_stars,
            github_url=candidate.discovery.github_url,
            documentation_url=candidate.discovery.documentation_url,
            status=candidate.discovery.status,  # type: ignore
            discovered_at=candidate.discovery.discovered_at,
            evaluated_at=candidate.discovery.evaluated_at,
        ),
        all_tests_passed=candidate.all_tests_passed,
        test_summary=candidate.test_summary,
        adoption_recommended=candidate.adoption_recommended,
        confidence_score=candidate.confidence_score,
        recommendation_reason=candidate.recommendation_reason,
        tested_at=candidate.tested_at,
    )

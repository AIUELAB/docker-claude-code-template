#!/usr/bin/env python3
"""
Pull Requests API エンドポイント（DB統合版）
"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..database import get_db
from ..models import PullRequestResponse
from ..models_db import Candidate, PullRequest
from ..websocket import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/pull-requests", response_model=list[PullRequestResponse])
async def get_pull_requests(
    skip: int = Query(0, ge=0, description="スキップする件数"),
    limit: int = Query(100, ge=1, le=10000, description="取得する件数"),
    status: str | None = Query(None, description="PRステータスでフィルタ"),
    merged_only: bool = Query(False, description="マージ済みのみ表示"),
    db: AsyncSession = Depends(get_db),
) -> list[PullRequestResponse]:
    """Pull Request一覧を取得"""
    # クエリ構築（CandidateとDiscoveryもeager load）
    query = select(PullRequest).options(
        selectinload(PullRequest.candidate).selectinload(Candidate.discovery)
    )

    # フィルタリング
    if status:
        query = query.where(PullRequest.pr_status == status)
    if merged_only:
        query = query.where(PullRequest.merged.is_(True))

    # ソート（作成日時降順）
    query = query.order_by(PullRequest.created_at.desc())

    # ページング
    query = query.offset(skip).limit(limit)

    # 実行
    result = await db.execute(query)
    prs = result.scalars().all()

    # Pydanticモデルに変換
    return [_pr_to_response(pr) for pr in prs]


@router.get("/pull-requests/{pr_id}", response_model=PullRequestResponse)
async def get_pull_request(pr_id: str, db: AsyncSession = Depends(get_db)) -> PullRequestResponse:
    """特定のPull Requestを取得"""
    result = await db.execute(
        select(PullRequest)
        .options(selectinload(PullRequest.candidate).selectinload(Candidate.discovery))
        .where(PullRequest.id == pr_id)
    )
    pr = result.scalar_one_or_none()

    if not pr:
        raise HTTPException(status_code=404, detail=f"Pull request {pr_id} not found")

    return _pr_to_response(pr)


@router.post("/pull-requests", response_model=PullRequestResponse, status_code=201)
async def create_pull_request(
    pr: PullRequestResponse, db: AsyncSession = Depends(get_db)
) -> PullRequestResponse:
    """新しいPull Requestを登録"""
    # 既存チェック
    result = await db.execute(select(PullRequest).where(PullRequest.id == pr.id))
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(status_code=409, detail=f"Pull request {pr.id} already exists")

    # DBモデルに変換
    db_pr = PullRequest(
        id=pr.id,
        candidate_id=pr.candidate.id,
        pr_number=pr.pr_number,
        pr_url=pr.pr_url,
        pr_title=pr.pr_title,
        pr_body=pr.pr_body,
        branch_name=pr.branch_name,
        pr_status=pr.pr_status,
        merged=pr.merged,
        error_message=pr.error_message,
        created_at=pr.created_at,
        merged_at=pr.merged_at,
    )

    db.add(db_pr)
    await db.commit()
    await db.refresh(db_pr)

    # WebSocketでブロードキャスト
    await ws_manager.broadcast_pr_created(
        {
            "id": db_pr.id,
            "pr_number": db_pr.pr_number,
            "pr_url": db_pr.pr_url,
            "pr_title": db_pr.pr_title,
            "package_name": pr.candidate.discovery.package_name,
            "status": db_pr.pr_status,
        }
    )

    logger.info(f"New PR created: {db_pr.id} - {db_pr.pr_title} (#{db_pr.pr_number})")

    return pr


@router.put("/pull-requests/{pr_id}", response_model=PullRequestResponse)
async def update_pull_request(
    pr_id: str, pr: PullRequestResponse, db: AsyncSession = Depends(get_db)
) -> PullRequestResponse:
    """Pull Requestを更新"""
    result = await db.execute(select(PullRequest).where(PullRequest.id == pr_id))
    db_pr = result.scalar_one_or_none()

    if not db_pr:
        raise HTTPException(status_code=404, detail=f"Pull request {pr_id} not found")

    old_merged = db_pr.merged

    # 更新
    db_pr.pr_number = pr.pr_number
    db_pr.pr_url = pr.pr_url
    db_pr.pr_title = pr.pr_title
    db_pr.pr_body = pr.pr_body
    db_pr.branch_name = pr.branch_name
    db_pr.pr_status = pr.pr_status
    db_pr.merged = pr.merged
    db_pr.error_message = pr.error_message
    db_pr.created_at = pr.created_at
    db_pr.merged_at = pr.merged_at

    await db.commit()
    await db.refresh(db_pr)

    # マージされた場合はブロードキャスト
    if not old_merged and db_pr.merged:
        await ws_manager.broadcast_pr_merged(
            {
                "id": db_pr.id,
                "pr_number": db_pr.pr_number,
                "pr_url": db_pr.pr_url,
                "pr_title": db_pr.pr_title,
                "package_name": pr.candidate.discovery.package_name,
            }
        )

    logger.info(f"PR updated: {pr_id}")

    return pr


@router.delete("/pull-requests/{pr_id}", status_code=204)
async def delete_pull_request(pr_id: str, db: AsyncSession = Depends(get_db)) -> None:
    """Pull Requestを削除"""
    result = await db.execute(select(PullRequest).where(PullRequest.id == pr_id))
    db_pr = result.scalar_one_or_none()

    if not db_pr:
        raise HTTPException(status_code=404, detail=f"Pull request {pr_id} not found")

    await db.delete(db_pr)
    await db.commit()

    logger.info(f"PR deleted: {pr_id}")


@router.get("/pull-requests/stats/summary")
async def get_pr_stats(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Pull Request統計サマリーを取得"""
    # 総PR数
    total_result = await db.execute(select(func.count(PullRequest.id)))
    total_prs = total_result.scalar() or 0

    # マージ済み数
    merged_result = await db.execute(
        select(func.count(PullRequest.id)).where(PullRequest.merged.is_(True))
    )
    merged_count = merged_result.scalar() or 0

    # Pending数
    pending_result = await db.execute(
        select(func.count(PullRequest.id)).where(PullRequest.pr_status == "pending")
    )
    pending_count = pending_result.scalar() or 0

    # 失敗数
    failed_result = await db.execute(
        select(func.count(PullRequest.id)).where(PullRequest.error_message.is_not(None))
    )
    failed_count = failed_result.scalar() or 0

    return {
        "total_prs": total_prs,
        "merged_count": merged_count,
        "pending_count": pending_count,
        "failed_count": failed_count,
        "merge_rate": merged_count / total_prs * 100 if total_prs > 0 else 0.0,
        "success_rate": (total_prs - failed_count) / total_prs * 100 if total_prs > 0 else 0.0,
    }


@router.post("/pull-requests/{pr_id}/merge", response_model=PullRequestResponse)
async def merge_pull_request(pr_id: str, db: AsyncSession = Depends(get_db)) -> PullRequestResponse:
    """Pull Requestをマージ（シミュレーション）"""
    result = await db.execute(
        select(PullRequest)
        .options(selectinload(PullRequest.candidate).selectinload(Candidate.discovery))
        .where(PullRequest.id == pr_id)
    )
    db_pr = result.scalar_one_or_none()

    if not db_pr:
        raise HTTPException(status_code=404, detail=f"Pull request {pr_id} not found")

    db_pr.merged = True
    db_pr.pr_status = "merged"

    await db.commit()
    await db.refresh(db_pr)

    # WebSocketでブロードキャスト
    await ws_manager.broadcast_pr_merged(
        {
            "id": db_pr.id,
            "pr_number": db_pr.pr_number,
            "pr_url": db_pr.pr_url,
            "pr_title": db_pr.pr_title,
            "package_name": db_pr.candidate.discovery.package_name,
        }
    )

    logger.info(f"PR merged: {pr_id}")

    return _pr_to_response(db_pr)


def _pr_to_response(pr: PullRequest) -> PullRequestResponse:
    """PullRequestモデルをPullRequestResponseに変換"""
    from ..models import CandidateResponse, DiscoveryResponse

    return PullRequestResponse(
        id=pr.id,
        candidate=CandidateResponse(
            id=pr.candidate.id,
            discovery=DiscoveryResponse(
                id=pr.candidate.discovery.id,
                title=pr.candidate.discovery.title,
                url=pr.candidate.discovery.url,
                source=pr.candidate.discovery.source,  # type: ignore
                category=pr.candidate.discovery.category,  # type: ignore
                package_name=pr.candidate.discovery.package_name,
                description=pr.candidate.discovery.description,
                total_score=pr.candidate.discovery.total_score,
                popularity_score=pr.candidate.discovery.popularity_score,
                quality_score=pr.candidate.discovery.quality_score,
                security_score=pr.candidate.discovery.security_score,
                compatibility_score=pr.candidate.discovery.compatibility_score,
                github_stars=pr.candidate.discovery.github_stars,
                github_url=pr.candidate.discovery.github_url,
                documentation_url=pr.candidate.discovery.documentation_url,
                status=pr.candidate.discovery.status,  # type: ignore
                discovered_at=pr.candidate.discovery.discovered_at,
                evaluated_at=pr.candidate.discovery.evaluated_at,
            ),
            all_tests_passed=pr.candidate.all_tests_passed,
            test_summary=pr.candidate.test_summary,
            adoption_recommended=pr.candidate.adoption_recommended,
            confidence_score=pr.candidate.confidence_score,
            recommendation_reason=pr.candidate.recommendation_reason,
            tested_at=pr.candidate.tested_at,
        ),
        pr_number=pr.pr_number,
        pr_url=pr.pr_url,
        pr_title=pr.pr_title,
        pr_body=pr.pr_body,
        branch_name=pr.branch_name,
        pr_status=pr.pr_status,
        merged=pr.merged,
        error_message=pr.error_message,
        created_at=pr.created_at,
        merged_at=pr.merged_at,
    )

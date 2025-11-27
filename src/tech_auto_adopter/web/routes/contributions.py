#!/usr/bin/env python3
"""
Contributions API - GitHub貢献管理API

Phase 18: Dashboard Integration - Phase 16-17統合
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/contributions", tags=["contributions"])


# Pydanticモデル
class ContributionResponse(BaseModel):
    """貢献レスポンス"""

    contribution_id: str
    type: str  # "issue" or "pull_request"
    repository: str
    number: int
    title: str
    url: str
    status: str  # "open", "closed", "merged"
    created_at: str
    updated_at: str
    closed_at: Optional[str] = None
    merged_at: Optional[str] = None
    labels: List[str] = []
    metadata: Dict = {}


class ContributionStatsResponse(BaseModel):
    """貢献統計レスポンス"""

    total_contributions: int
    issues: int
    pull_requests: int
    open_count: int
    closed_count: int
    merged_count: int
    merge_rate: float  # 0.0-1.0
    success_rate: float  # 0.0-1.0
    by_repository: Dict[str, int]
    recent_activity: List[Dict]
    last_updated: Optional[str] = None


# データ読み込み
def load_contributions() -> List[Dict]:
    """貢献履歴を読み込み"""
    contributions_file = Path(".tech_cache/contributions.jsonl")

    if not contributions_file.exists():
        logger.warning("Contributions file not found, returning empty list")
        return []

    contributions = []
    try:
        with open(contributions_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    contributions.append(json.loads(line))
    except Exception as e:
        logger.error(f"Error loading contributions: {e}")
        return []

    return contributions


def load_contribution_stats() -> Dict:
    """貢献統計を読み込み"""
    stats_file = Path(".tech_cache/contribution_stats.json")

    if not stats_file.exists():
        logger.warning("Contribution stats file not found")
        return {}

    try:
        with open(stats_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading contribution stats: {e}")
        return {}


@router.get("/", response_model=List[ContributionResponse])
async def get_contributions(
    type: Optional[str] = Query(
        default=None, description="タイプフィルタ（issue/pull_request）"
    ),
    status: Optional[str] = Query(
        default=None, description="ステータスフィルタ（open/closed/merged）"
    ),
    repository: Optional[str] = Query(default=None, description="リポジトリフィルタ"),
    limit: int = Query(default=50, ge=1, le=100000, description="最大件数"),
    offset: int = Query(default=0, ge=0, description="オフセット"),
) -> List[ContributionResponse]:
    """
    貢献一覧を取得

    Args:
        type: タイプフィルタ
        status: ステータスフィルタ
        repository: リポジトリフィルタ
        limit: 最大件数
        offset: オフセット

    Returns:
        List[ContributionResponse]: 貢献一覧
    """
    contributions = load_contributions()

    # フィルタ適用
    filtered = []

    for contrib in contributions:
        # タイプフィルタ
        if type and contrib.get("type") != type:
            continue

        # ステータスフィルタ
        if status and contrib.get("status") != status:
            continue

        # リポジトリフィルタ
        if repository and contrib.get("repository") != repository:
            continue

        try:
            filtered.append(
                ContributionResponse(
                    contribution_id=contrib["contribution_id"],
                    type=contrib["type"],
                    repository=contrib["repository"],
                    number=contrib["number"],
                    title=contrib["title"],
                    url=contrib["url"],
                    status=contrib["status"],
                    created_at=contrib["created_at"],
                    updated_at=contrib["updated_at"],
                    closed_at=contrib.get("closed_at"),
                    merged_at=contrib.get("merged_at"),
                    labels=contrib.get("labels", []),
                    metadata=contrib.get("metadata", {}),
                )
            )
        except Exception as e:
            logger.error(f"Error processing contribution: {e}")
            continue

    # 最新順にソート
    filtered.sort(
        key=lambda x: datetime.fromisoformat(x.updated_at.replace("Z", "+00:00")),
        reverse=True,
    )

    # ページング
    return filtered[offset : offset + limit]


@router.get("/{contribution_id}", response_model=ContributionResponse)
async def get_contribution(contribution_id: str) -> ContributionResponse:
    """
    特定の貢献を取得

    Args:
        contribution_id: 貢献ID

    Returns:
        ContributionResponse: 貢献情報
    """
    contributions = load_contributions()

    for contrib in contributions:
        if contrib.get("contribution_id") == contribution_id:
            try:
                return ContributionResponse(
                    contribution_id=contrib["contribution_id"],
                    type=contrib["type"],
                    repository=contrib["repository"],
                    number=contrib["number"],
                    title=contrib["title"],
                    url=contrib["url"],
                    status=contrib["status"],
                    created_at=contrib["created_at"],
                    updated_at=contrib["updated_at"],
                    closed_at=contrib.get("closed_at"),
                    merged_at=contrib.get("merged_at"),
                    labels=contrib.get("labels", []),
                    metadata=contrib.get("metadata", {}),
                )
            except Exception as e:
                logger.error(f"Error processing contribution: {e}")
                raise HTTPException(status_code=500, detail="Internal server error")

    raise HTTPException(status_code=404, detail=f"Contribution {contribution_id} not found")


@router.get("/stats/summary", response_model=ContributionStatsResponse)
async def get_contribution_stats() -> ContributionStatsResponse:
    """
    貢献統計サマリーを取得

    Returns:
        ContributionStatsResponse: 統計情報
    """
    contributions = load_contributions()
    stats = load_contribution_stats()

    # 統計計算
    total = len(contributions)
    issues = sum(1 for c in contributions if c.get("type") == "issue")
    prs = sum(1 for c in contributions if c.get("type") == "pull_request")

    open_count = sum(1 for c in contributions if c.get("status") == "open")
    closed_count = sum(1 for c in contributions if c.get("status") == "closed")
    merged_count = sum(1 for c in contributions if c.get("status") == "merged")

    # マージ率（PRのみ）
    merge_rate = merged_count / prs if prs > 0 else 0.0

    # 成功率（merged + closed / total）
    success_rate = (merged_count + closed_count) / total if total > 0 else 0.0

    # リポジトリ別集計
    by_repo = {}
    for contrib in contributions:
        repo = contrib.get("repository", "unknown")
        by_repo[repo] = by_repo.get(repo, 0) + 1

    # 最近のアクティビティ（最新5件）
    recent = sorted(
        contributions,
        key=lambda x: datetime.fromisoformat(x["updated_at"].replace("Z", "+00:00")),
        reverse=True,
    )[:5]

    recent_activity = [
        {
            "type": c.get("type"),
            "repository": c.get("repository"),
            "number": c.get("number"),
            "title": c.get("title"),
            "status": c.get("status"),
            "updated_at": c.get("updated_at"),
        }
        for c in recent
    ]

    # 最終更新日時
    last_updated = stats.get("generated_at") or (
        recent[0]["updated_at"] if recent else None
    )

    return ContributionStatsResponse(
        total_contributions=total,
        issues=issues,
        pull_requests=prs,
        open_count=open_count,
        closed_count=closed_count,
        merged_count=merged_count,
        merge_rate=merge_rate,
        success_rate=success_rate,
        by_repository=by_repo,
        recent_activity=recent_activity,
        last_updated=last_updated,
    )


@router.get("/repositories/{repo:path}", response_model=List[ContributionResponse])
async def get_repository_contributions(
    repo: str,
    limit: int = Query(default=20, ge=1, le=100000, description="最大件数"),
) -> List[ContributionResponse]:
    """
    特定リポジトリへの貢献一覧を取得

    Args:
        repo: リポジトリ名（例: owner/repo）
        limit: 最大件数

    Returns:
        List[ContributionResponse]: 貢献一覧
    """
    contributions = load_contributions()

    # リポジトリでフィルタ
    repo_contributions = []

    for contrib in contributions:
        if contrib.get("repository") == repo:
            try:
                repo_contributions.append(
                    ContributionResponse(
                        contribution_id=contrib["contribution_id"],
                        type=contrib["type"],
                        repository=contrib["repository"],
                        number=contrib["number"],
                        title=contrib["title"],
                        url=contrib["url"],
                        status=contrib["status"],
                        created_at=contrib["created_at"],
                        updated_at=contrib["updated_at"],
                        closed_at=contrib.get("closed_at"),
                        merged_at=contrib.get("merged_at"),
                        labels=contrib.get("labels", []),
                        metadata=contrib.get("metadata", {}),
                    )
                )
            except Exception as e:
                logger.error(f"Error processing contribution: {e}")
                continue

    if not repo_contributions:
        raise HTTPException(
            status_code=404, detail=f"No contributions found for {repo}"
        )

    # 最新順にソート
    repo_contributions.sort(
        key=lambda x: datetime.fromisoformat(x.updated_at.replace("Z", "+00:00")),
        reverse=True,
    )

    return repo_contributions[:limit]

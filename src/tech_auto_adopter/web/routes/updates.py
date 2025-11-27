#!/usr/bin/env python3
"""
Updates API - リポジトリ更新履歴API

Phase 18: Dashboard Integration - Phase 15統合
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["updates"])


# Pydanticモデル
class ChangeDetail(BaseModel):
    """変化詳細"""

    field: str
    old_value: Optional[int | str] = None
    new_value: Optional[int | str] = None
    diff: Optional[int] = None
    severity: str  # "high", "medium", "low"
    reason: str


class RepositoryUpdate(BaseModel):
    """リポジトリ更新"""

    repository: str
    timestamp: str
    changes: List[ChangeDetail]
    total_severity: str


class TrendingRepository(BaseModel):
    """トレンドリポジトリ"""

    repository: str
    stars_increase: int
    period_days: int
    current_stars: int
    severity: str


class UpdateStats(BaseModel):
    """更新統計"""

    total_updates: int
    high_severity: int
    medium_severity: int
    low_severity: int
    trending_repos: int
    last_update: Optional[str] = None


# データ読み込み
def load_update_history() -> List[Dict]:
    """更新履歴を読み込み"""
    history_file = Path(".tech_cache/update_history.jsonl")

    if not history_file.exists():
        return []

    updates = []
    try:
        with open(history_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    updates.append(json.loads(line))
    except Exception as e:
        logger.error(f"Error loading update history: {e}")
        return []

    return updates


def load_repositories_snapshot() -> Dict:
    """最新のリポジトリスナップショットを読み込み"""
    cache_dir = Path(".tech_cache")

    # repositories_snapshot_*.json ファイルを探す
    snapshot_files = list(cache_dir.glob("repositories_snapshot_*.json"))

    if not snapshot_files:
        return {}

    # 最新のスナップショットを取得
    latest_snapshot = max(snapshot_files, key=lambda p: p.stat().st_mtime)

    try:
        with open(latest_snapshot, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading snapshot: {e}")
        return {}


@router.get("/repository-updates", response_model=List[RepositoryUpdate])
async def get_repository_updates(
    days: int = Query(default=7, ge=1, le=30, description="取得日数"),
    severity: Optional[str] = Query(
        default=None, description="重要度フィルタ（high/medium/low）"
    ),
    limit: int = Query(default=50, ge=1, le=100000, description="最大件数"),
) -> List[RepositoryUpdate]:
    """
    リポジトリ更新履歴を取得

    Args:
        days: 取得日数（デフォルト: 7日）
        severity: 重要度フィルタ
        limit: 最大件数

    Returns:
        List[RepositoryUpdate]: 更新履歴リスト
    """
    updates = load_update_history()

    # 日数フィルタ（タイムゾーンなしで比較）
    cutoff_date = datetime.now() - timedelta(days=days)
    filtered_updates = []

    for update in updates:
        try:
            # タイムスタンプを解析（タイムゾーン情報を削除して比較）
            timestamp_str = update["timestamp"].replace("Z", "")
            if "+" in timestamp_str:
                timestamp_str = timestamp_str.split("+")[0]
            update_time = datetime.fromisoformat(timestamp_str)
            if update_time >= cutoff_date:
                # 重要度フィルタ
                if severity and update.get("total_severity") != severity:
                    continue

                filtered_updates.append(
                    RepositoryUpdate(
                        repository=update["repository"],
                        timestamp=update["timestamp"],
                        changes=[ChangeDetail(**change) for change in update["changes"]],
                        total_severity=update.get("total_severity", "low"),
                    )
                )
        except Exception as e:
            logger.error(f"Error processing update: {e}")
            continue

    # 最新順にソート（タイムゾーン情報を削除して比較）
    def sort_key(x):
        timestamp_str = x.timestamp.replace("Z", "")
        if "+" in timestamp_str:
            timestamp_str = timestamp_str.split("+")[0]
        return datetime.fromisoformat(timestamp_str)

    filtered_updates.sort(key=sort_key, reverse=True)

    return filtered_updates[:limit]


@router.get("/repository-updates/stats", response_model=UpdateStats)
async def get_update_stats(
    days: int = Query(default=7, ge=1, le=30, description="集計日数")
) -> UpdateStats:
    """
    更新統計を取得

    Args:
        days: 集計日数

    Returns:
        UpdateStats: 統計情報
    """
    updates = load_update_history()

    # 日数フィルタ（タイムゾーンなしで比較）
    cutoff_date = datetime.now() - timedelta(days=days)

    high_count = 0
    medium_count = 0
    low_count = 0
    trending_count = 0
    last_update = None

    for update in updates:
        try:
            # タイムスタンプを解析（タイムゾーン情報を削除して比較）
            timestamp_str = update["timestamp"].replace("Z", "")
            if "+" in timestamp_str:
                timestamp_str = timestamp_str.split("+")[0]
            update_time = datetime.fromisoformat(timestamp_str)

            if update_time < cutoff_date:
                continue

            severity = update.get("total_severity", "low")

            if severity == "high":
                high_count += 1
                # スター急増をトレンドとしてカウント
                for change in update.get("changes", []):
                    if change.get("field") == "stars" and change.get("severity") == "high":
                        trending_count += 1
                        break
            elif severity == "medium":
                medium_count += 1
            else:
                low_count += 1

            # 最新の更新日時を記録
            if not last_update:
                last_update = update["timestamp"]
            else:
                last_update_time_str = last_update.replace("Z", "")
                if "+" in last_update_time_str:
                    last_update_time_str = last_update_time_str.split("+")[0]
                last_update_time = datetime.fromisoformat(last_update_time_str)
                if update_time > last_update_time:
                    last_update = update["timestamp"]

        except Exception as e:
            logger.error(f"Error processing update stats: {e}")
            continue

    return UpdateStats(
        total_updates=high_count + medium_count + low_count,
        high_severity=high_count,
        medium_severity=medium_count,
        low_severity=low_count,
        trending_repos=trending_count,
        last_update=last_update,
    )


@router.get("/repository-trending", response_model=List[TrendingRepository])
async def get_trending_repositories(
    days: int = Query(default=7, ge=1, le=30, description="集計日数"),
    min_increase: int = Query(default=10, ge=1, description="最小スター増加数"),
    limit: int = Query(default=20, ge=1, le=100000, description="最大件数"),
) -> List[TrendingRepository]:
    """
    トレンドリポジトリを取得（スター急増）

    Args:
        days: 集計日数
        min_increase: 最小スター増加数
        limit: 最大件数

    Returns:
        List[TrendingRepository]: トレンドリポジトリ
    """
    updates = load_update_history()
    snapshot = load_repositories_snapshot()

    # 日数フィルタ（タイムゾーンなしで比較）
    cutoff_date = datetime.now() - timedelta(days=days)

    trending_repos = []
    seen_repos = set()

    for update in updates:
        try:
            # タイムスタンプを解析（タイムゾーン情報を削除して比較）
            timestamp_str = update["timestamp"].replace("Z", "")
            if "+" in timestamp_str:
                timestamp_str = timestamp_str.split("+")[0]
            update_time = datetime.fromisoformat(timestamp_str)

            if update_time < cutoff_date:
                continue

            repo = update["repository"]

            if repo in seen_repos:
                continue

            # スター増加をチェック
            for change in update.get("changes", []):
                if change.get("field") == "stars":
                    diff = change.get("diff", 0)

                    if diff >= min_increase:
                        # 現在のスター数を取得
                        current_stars = change.get("new_value", 0)

                        # 重要度判定
                        if diff >= 100:
                            severity = "high"
                        elif diff >= 10:
                            severity = "medium"
                        else:
                            severity = "low"

                        trending_repos.append(
                            TrendingRepository(
                                repository=repo,
                                stars_increase=diff,
                                period_days=days,
                                current_stars=current_stars,
                                severity=severity,
                            )
                        )

                        seen_repos.add(repo)
                        break

        except Exception as e:
            logger.error(f"Error processing trending repo: {e}")
            continue

    # スター増加数でソート（降順）
    trending_repos.sort(key=lambda x: x.stars_increase, reverse=True)

    return trending_repos[:limit]
@router.get("/{repo:path}/changes", response_model=List[RepositoryUpdate])
async def get_repository_changes(
    repo: str,
    limit: int = Query(default=10, ge=1, le=50, description="最大件数"),
) -> List[RepositoryUpdate]:
    """
    特定リポジトリの変化履歴を取得

    Args:
        repo: リポジトリ名（例: owner/repo）
        limit: 最大件数

    Returns:
        List[RepositoryUpdate]: 変化履歴
    """
    updates = load_update_history()

    # リポジトリでフィルタ
    repo_updates = []

    for update in updates:
        if update["repository"] == repo:
            try:
                repo_updates.append(
                    RepositoryUpdate(
                        repository=update["repository"],
                        timestamp=update["timestamp"],
                        changes=[ChangeDetail(**change) for change in update["changes"]],
                        total_severity=update.get("total_severity", "low"),
                    )
                )
            except Exception as e:
                logger.error(f"Error processing repository change: {e}")
                continue

    # 最新順にソート
    repo_updates.sort(
        key=lambda x: datetime.fromisoformat(x.timestamp.replace("Z", "+00:00")),
        reverse=True,
    )

    if not repo_updates:
        raise HTTPException(status_code=404, detail=f"No changes found for {repo}")

    return repo_updates[:limit]



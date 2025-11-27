#!/usr/bin/env python3
"""
YouTube Discovery API Routes

YouTube監視システムのAPI エンドポイント
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter()

# プロジェクトルートとキャッシュディレクトリ
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent
CACHE_DIR = PROJECT_ROOT / ".tech_cache"


class YouTubeEvaluation(BaseModel):
    """YouTube評価データモデル"""

    title: str
    url: str
    source: str
    category: str
    total_score: float
    popularity_score: float
    quality_score: float
    security_score: float
    compatibility_score: float
    should_adopt: bool
    evaluated_at: str


class YouTubeCandidate(BaseModel):
    """YouTube高スコア候補モデル"""

    title: str
    url: str
    description: str
    channel: str
    category: str
    tags: list[str]
    total_score: float
    evaluated_at: str


class YouTubeStats(BaseModel):
    """YouTube統計情報モデル"""

    total_evaluations: int = Field(..., description="総評価数")
    high_score_count: int = Field(..., description="高スコア候補数")
    auto_adopted_count: int = Field(..., description="自動採用数")
    average_score: float = Field(..., description="平均スコア")
    last_evaluation_at: str | None = Field(None, description="最終評価日時")


class AdoptedURL(BaseModel):
    """自動採用済みURLモデル"""

    url: str
    adopted_at: float


class AdoptedURLsResponse(BaseModel):
    """自動採用済みURL一覧レスポンス"""

    count: int
    urls: list[str]
    last_updated: float


def _load_jsonl(file_path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    """
    JSONLファイルを読み込む

    Args:
        file_path: ファイルパス
        limit: 読み込む最大行数

    Returns:
        データのリスト
    """
    if not file_path.exists():
        return []

    data = []
    try:
        with open(file_path, encoding="utf-8") as f:
            for i, line in enumerate(f):
                if limit and i >= limit:
                    break
                try:
                    data.append(json.loads(line))
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse line {i + 1}: {e}")
    except Exception as e:
        logger.error(f"Failed to load {file_path}: {e}")

    return data


def _load_json(file_path: Path) -> dict[str, Any] | None:
    """
    JSONファイルを読み込む

    Args:
        file_path: ファイルパス

    Returns:
        JSONデータ、失敗時はNone
    """
    if not file_path.exists():
        return None

    try:
        with open(file_path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load {file_path}: {e}")
        return None


@router.get(
    "/youtube/evaluations",
    response_model=list[YouTubeEvaluation],
    summary="YouTube評価一覧",
    description="YouTube動画の評価結果一覧を取得",
)
async def get_youtube_evaluations(
    limit: int = Query(default=100, ge=1, le=10000, description="取得件数")
) -> list[YouTubeEvaluation]:
    """
    YouTube評価一覧を取得

    Args:
        limit: 取得件数（デフォルト: 100、最大: 1000）

    Returns:
        YouTube評価のリスト
    """
    eval_file = CACHE_DIR / "youtube_evaluations.jsonl"
    data = _load_jsonl(eval_file, limit=limit)

    # 新しい順にソート
    data.sort(key=lambda x: x.get("evaluated_at", ""), reverse=True)

    return [YouTubeEvaluation(**item) for item in data]


@router.get(
    "/youtube/candidates",
    response_model=list[YouTubeCandidate],
    summary="YouTube高スコア候補",
    description="高スコアのYouTube動画候補一覧を取得",
)
async def get_youtube_candidates(
    limit: int = Query(default=50, ge=1, le=500, description="取得件数")
) -> list[YouTubeCandidate]:
    """
    YouTube高スコア候補を取得

    Args:
        limit: 取得件数（デフォルト: 50、最大: 500）

    Returns:
        YouTube高スコア候補のリスト
    """
    candidate_file = CACHE_DIR / "youtube_high_score_candidates.jsonl"
    data = _load_jsonl(candidate_file, limit=limit)

    # スコア順にソート
    data.sort(key=lambda x: x.get("total_score", 0), reverse=True)

    return [YouTubeCandidate(**item) for item in data]


@router.get(
    "/youtube/adopted",
    response_model=AdoptedURLsResponse,
    summary="自動採用済みURL",
    description="自動採用されたYouTube動画URLの一覧を取得",
)
async def get_adopted_urls() -> AdoptedURLsResponse:
    """
    自動採用済みURLを取得

    Returns:
        自動採用済みURLのリスト
    """
    adopted_file = CACHE_DIR / "auto_adopted_urls.json"
    data = _load_json(adopted_file)

    if not data:
        return AdoptedURLsResponse(count=0, urls=[], last_updated=0.0)

    return AdoptedURLsResponse(
        count=data.get("count", 0),
        urls=data.get("urls", []),
        last_updated=data.get("last_updated", 0.0),
    )


@router.get(
    "/youtube/stats",
    response_model=YouTubeStats,
    summary="YouTube統計情報",
    description="YouTube監視システムの統計情報を取得",
)
async def get_youtube_stats() -> YouTubeStats:
    """
    YouTube統計情報を取得

    Returns:
        YouTube統計情報
    """
    eval_file = CACHE_DIR / "youtube_evaluations.jsonl"
    candidate_file = CACHE_DIR / "youtube_high_score_candidates.jsonl"
    adopted_file = CACHE_DIR / "auto_adopted_urls.json"

    # 評価データのロード
    evaluations = _load_jsonl(eval_file)
    candidates = _load_jsonl(candidate_file)
    adopted_data = _load_json(adopted_file)

    # 統計計算
    total_evaluations = len(evaluations)
    high_score_count = len(candidates)
    auto_adopted_count = adopted_data.get("count", 0) if adopted_data else 0

    # 平均スコア
    if evaluations:
        scores = [e.get("total_score", 0) for e in evaluations]
        average_score = sum(scores) / len(scores)
    else:
        average_score = 0.0

    # 最終評価日時
    last_evaluation_at = None
    if evaluations:
        latest = max(evaluations, key=lambda x: x.get("evaluated_at", ""))
        last_evaluation_at = latest.get("evaluated_at")

    return YouTubeStats(
        total_evaluations=total_evaluations,
        high_score_count=high_score_count,
        auto_adopted_count=auto_adopted_count,
        average_score=round(average_score, 2),
        last_evaluation_at=last_evaluation_at,
    )


@router.delete(
    "/youtube/cache",
    summary="キャッシュクリア",
    description="YouTube監視システムのキャッシュをクリア（開発用）",
)
async def clear_youtube_cache() -> dict[str, str]:
    """
    YouTube監視システムのキャッシュをクリア

    Returns:
        実行結果
    """
    files_to_clear = [
        CACHE_DIR / "youtube_evaluations.jsonl",
        CACHE_DIR / "youtube_high_score_candidates.jsonl",
    ]

    cleared = []
    for file_path in files_to_clear:
        if file_path.exists():
            try:
                file_path.unlink()
                cleared.append(str(file_path.name))
            except Exception as e:
                logger.error(f"Failed to delete {file_path}: {e}")

    return {"status": "success", "cleared_files": cleared}


@router.get(
    "/youtube/evaluation/{evaluation_id}",
    response_model=YouTubeEvaluation,
    summary="YouTube評価詳細",
    description="特定のYouTube評価の詳細を取得",
)
async def get_youtube_evaluation_detail(evaluation_id: str) -> YouTubeEvaluation:
    """
    YouTube評価詳細を取得

    Args:
        evaluation_id: 評価ID（URL）

    Returns:
        YouTube評価詳細

    Raises:
        HTTPException: 評価が見つからない場合
    """
    eval_file = CACHE_DIR / "youtube_evaluations.jsonl"
    data = _load_jsonl(eval_file)

    # URLで検索
    for item in data:
        if item.get("url") == evaluation_id:
            return YouTubeEvaluation(**item)

    raise HTTPException(status_code=404, detail="Evaluation not found")

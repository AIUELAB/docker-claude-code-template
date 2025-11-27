#!/usr/bin/env python3
"""
News API Routes - ニュース記事管理API
"""

import csv
import io
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import aiosqlite
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from ..cache import cached
from ..models import TechSourceType

logger = logging.getLogger(__name__)

router = APIRouter()

# データベースパス
DB_PATH = Path(".tech_cache/news_articles.db")


async def get_db_connection():
    """データベース接続を取得"""
    if not DB_PATH.exists():
        raise HTTPException(status_code=500, detail="Database not found")
    return aiosqlite.connect(str(DB_PATH))


@router.get("/news/articles")
@cached(ttl_seconds=300)  # 5分間キャッシュ
async def get_articles(
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(50, ge=1, le=100000, description="取得件数"),
    site: str | None = Query(None, description="サイトでフィルタ (openai/cursor/anthropic)"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    max_score: float | None = Query(None, ge=0, le=100, description="最大スコア"),
    search: str | None = Query(None, description="タイトル・サマリー検索"),
    sort_by: str = Query("published_at", description="ソート項目 (published_at/total_score)"),
    order: str = Query("desc", description="ソート順 (asc/desc)"),
    start_date: str | None = Query(None, description="開始日 (YYYY-MM-DD)"),
    end_date: str | None = Query(None, description="終了日 (YYYY-MM-DD)"),
    should_adopt: bool | None = Query(None, description="採用推奨フィルタ"),
    is_adopted: bool | None = Query(None, description="採用済みフィルタ"),
) -> dict[str, Any]:
    """
    記事一覧を取得

    Args:
        skip: スキップ件数
        limit: 取得件数
        site: サイトフィルタ
        min_score: 最小スコア
        max_score: 最大スコア
        search: 検索クエリ
        sort_by: ソート項目
        order: ソート順

    Returns:
        dict: 記事一覧と総件数
    """
    async with await get_db_connection() as db:
        # WHERE句構築
        where_clauses = []
        params = []

        if site:
            where_clauses.append("a.site = ?")
            params.append(site)

        if min_score is not None:
            where_clauses.append("e.total_score >= ?")
            params.append(min_score)

        if max_score is not None:
            where_clauses.append("e.total_score <= ?")
            params.append(max_score)

        if search:
            where_clauses.append("(a.title LIKE ? OR a.summary LIKE ?)")
            search_pattern = f"%{search}%"
            params.extend([search_pattern, search_pattern])

        if start_date:
            where_clauses.append("a.published_at >= ?")
            params.append(f"{start_date} 00:00:00")

        if end_date:
            where_clauses.append("a.published_at <= ?")
            params.append(f"{end_date} 23:59:59")

        if should_adopt is not None:
            where_clauses.append("e.should_adopt = ?")
            params.append(1 if should_adopt else 0)

        if is_adopted is not None:
            where_clauses.append("e.is_adopted = ?")
            params.append(1 if is_adopted else 0)

        where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # ORDER BY句
        order_direction = "DESC" if order.lower() == "desc" else "ASC"
        sort_column = "a.published_at" if sort_by == "published_at" else "e.total_score"
        order_clause = f"ORDER BY {sort_column} {order_direction}"

        # 総件数取得
        count_query = f"""
            SELECT COUNT(*)
            FROM articles a
            LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
            {where_clause}
        """
        async with db.execute(count_query, params) as cursor:
            row = await cursor.fetchone()
            total = row[0] if row else 0

        # 記事取得
        query = f"""
            SELECT
                a.canonical_url,
                a.site,
                a.lang,
                a.title,
                a.summary,
                a.published_at,
                a.fetched_at,
                a.reading_time,
                COALESCE(e.popularity_score, 0.0) as popularity_score,
                COALESCE(e.quality_score, 0.0) as quality_score,
                COALESCE(e.security_score, 0.0) as security_score,
                COALESCE(e.compatibility_score, 0.0) as compatibility_score,
                COALESCE(e.total_score, 0.0) as total_score,
                COALESCE(e.should_adopt, 0) as should_adopt,
                COALESCE(e.is_adopted, 0) as is_adopted
            FROM articles a
            LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
            {where_clause}
            {order_clause}
            LIMIT ? OFFSET ?
        """
        params.extend([limit, skip])

        async with db.execute(query, params) as cursor:
            columns = [description[0] for description in cursor.description]
            rows = await cursor.fetchall()

            articles = [dict(zip(columns, row)) for row in rows]

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "articles": articles,
    }


@router.get("/news/article/{url:path}")
async def get_article(url: str) -> dict[str, Any]:
    """
    記事詳細を取得

    Args:
        url: 記事URL

    Returns:
        dict: 記事詳細データ
    """
    async with await get_db_connection() as db:
        query = """
            SELECT
                a.*,
                COALESCE(e.popularity_score, 0.0) as popularity_score,
                COALESCE(e.quality_score, 0.0) as quality_score,
                COALESCE(e.security_score, 0.0) as security_score,
                COALESCE(e.compatibility_score, 0.0) as compatibility_score,
                COALESCE(e.total_score, 0.0) as total_score,
                COALESCE(e.should_adopt, 0) as should_adopt,
                COALESCE(e.is_adopted, 0) as is_adopted,
                e.ai_evaluation,
                e.ai_recommendation
            FROM articles a
            LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
            WHERE a.canonical_url = ?
        """

        async with db.execute(query, (url,)) as cursor:
            columns = [description[0] for description in cursor.description]
            row = await cursor.fetchone()

            if not row:
                raise HTTPException(status_code=404, detail="Article not found")

            return dict(zip(columns, row))


@router.get("/news/stats")
async def get_news_stats() -> dict[str, Any]:
    """
    ニュース統計情報を取得

    Returns:
        dict: 統計データ
    """
    async with await get_db_connection() as db:
        # 総記事数
        async with db.execute("SELECT COUNT(*) FROM articles") as cursor:
            row = await cursor.fetchone()
            total_articles = row[0] if row else 0

        # サイト別記事数
        async with db.execute(
            """
            SELECT site, COUNT(*) as count
            FROM articles
            GROUP BY site
            ORDER BY count DESC
            """
        ) as cursor:
            rows = await cursor.fetchall()
            articles_by_site = {row[0]: row[1] for row in rows}

        # 評価済み記事数
        async with db.execute(
            "SELECT COUNT(DISTINCT article_url) FROM article_evaluations"
        ) as cursor:
            row = await cursor.fetchone()
            total_evaluations = row[0] if row else 0

        # 平均スコア
        async with db.execute("SELECT AVG(total_score) FROM article_evaluations") as cursor:
            row = await cursor.fetchone()
            avg_score = round(row[0], 2) if row and row[0] else 0.0

        # 高スコア記事数 (70+)
        async with db.execute(
            "SELECT COUNT(*) FROM article_evaluations WHERE total_score >= 70.0"
        ) as cursor:
            row = await cursor.fetchone()
            high_score_count = row[0] if row else 0

        # 採用推奨記事数
        async with db.execute(
            "SELECT COUNT(*) FROM article_evaluations WHERE should_adopt = 1"
        ) as cursor:
            row = await cursor.fetchone()
            recommended_count = row[0] if row else 0

        # 採用済み記事数
        async with db.execute(
            "SELECT COUNT(*) FROM article_evaluations WHERE is_adopted = 1"
        ) as cursor:
            row = await cursor.fetchone()
            adopted_count = row[0] if row else 0

        # 今週の記事数 (過去7日)
        week_ago = (datetime.now() - timedelta(days=7)).isoformat()
        async with db.execute(
            """
            SELECT COUNT(*)
            FROM articles
            WHERE published_at >= ?
            """,
            (week_ago,),
        ) as cursor:
            row = await cursor.fetchone()
            articles_this_week = row[0] if row else 0

    return {
        "total_articles": total_articles,
        "total_evaluations": total_evaluations,
        "high_score_count": high_score_count,
        "recommended_count": recommended_count,
        "adopted_count": adopted_count,
        "articles_this_week": articles_this_week,
        "average_score": avg_score,
        "articles_by_site": articles_by_site,
    }


@router.get("/news/top-scored")
async def get_top_scored_articles(
    limit: int = Query(default=20, ge=1, le=100000, description="取得件数"),
    min_score: float = Query(70.0, ge=0, le=100, description="最小スコア"),
) -> list[dict[str, Any]]:
    """
    高スコア記事を取得

    Args:
        limit: 取得件数
        min_score: 最小スコア

    Returns:
        list: 高スコア記事一覧
    """
    async with await get_db_connection() as db:
        query = """
            SELECT
                a.canonical_url,
                a.site,
                a.title,
                a.summary,
                a.published_at,
                e.total_score,
                e.popularity_score,
                e.quality_score,
                e.security_score,
                e.compatibility_score,
                e.should_adopt,
                e.is_adopted
            FROM articles a
            INNER JOIN article_evaluations e ON a.canonical_url = e.article_url
            WHERE e.total_score >= ?
            ORDER BY e.total_score DESC
            LIMIT ?
        """

        async with db.execute(query, (min_score, limit)) as cursor:
            columns = [description[0] for description in cursor.description]
            rows = await cursor.fetchall()

            return [dict(zip(columns, row)) for row in rows]


@router.get("/news/timeline")
async def get_timeline(
    days: int = Query(30, ge=1, le=365, description="取得日数"),
) -> dict[str, Any]:
    """
    時系列データを取得（日別記事数）

    Args:
        days: 取得日数

    Returns:
        dict: 時系列データ
    """
    async with await get_db_connection() as db:
        start_date = (datetime.now() - timedelta(days=days)).isoformat()

        query = """
            SELECT
                DATE(published_at) as date,
                site,
                COUNT(*) as count
            FROM articles
            WHERE published_at >= ?
            GROUP BY DATE(published_at), site
            ORDER BY date DESC, site
        """

        async with db.execute(query, (start_date,)) as cursor:
            rows = await cursor.fetchall()

            # サイト別に整理
            timeline = {}
            for row in rows:
                date, site, count = row
                if date not in timeline:
                    timeline[date] = {}
                timeline[date][site] = count

    return {"timeline": timeline, "days": days}


@router.get("/news/sources")
async def get_sources_stats() -> list[dict[str, Any]]:
    """
    ソース統計を取得

    Returns:
        list: ソース統計一覧
    """
    async with await get_db_connection() as db:
        query = """
            SELECT
                a.site,
                COUNT(*) as article_count,
                COUNT(e.article_url) as evaluated_count,
                AVG(e.total_score) as avg_score,
                MAX(a.published_at) as latest_article_date
            FROM articles a
            LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
            GROUP BY a.site
            ORDER BY article_count DESC
        """

        async with db.execute(query) as cursor:
            columns = [description[0] for description in cursor.description]
            rows = await cursor.fetchall()

            sources = []
            for row in rows:
                data = dict(zip(columns, row))
                # avg_scoreを四捨五入
                if data["avg_score"]:
                    data["avg_score"] = round(data["avg_score"], 2)
                sources.append(data)

            return sources


@router.get("/news/export")
async def export_articles(
    format: str = Query("csv", description="エクスポート形式 (csv/json)"),
    skip: int = Query(0, ge=0, description="スキップ件数"),
    limit: int = Query(1000, ge=1, le=100000, description="取得件数"),
    site: str | None = Query(None, description="サイトでフィルタ"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    max_score: float | None = Query(None, ge=0, le=100, description="最大スコア"),
    search: str | None = Query(None, description="タイトル・サマリー検索"),
    sort_by: str = Query("published_at", description="ソート項目"),
    order: str = Query("desc", description="ソート順"),
    start_date: str | None = Query(None, description="開始日 (YYYY-MM-DD)"),
    end_date: str | None = Query(None, description="終了日 (YYYY-MM-DD)"),
    should_adopt: bool | None = Query(None, description="採用推奨フィルタ"),
    is_adopted: bool | None = Query(None, description="採用済みフィルタ"),
) -> StreamingResponse:
    """
    記事データをエクスポート

    Args:
        format: エクスポート形式 (csv/json)
        その他のパラメータはget_articlesと同じ

    Returns:
        StreamingResponse: CSVまたはJSONファイル
    """
    if format not in ["csv", "json"]:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'csv' or 'json'.")

    async with await get_db_connection() as db:
        # WHERE句構築（get_articlesと同じロジック）
        where_clauses = []
        params = []

        if site:
            where_clauses.append("a.site = ?")
            params.append(site)

        if min_score is not None:
            where_clauses.append("e.total_score >= ?")
            params.append(min_score)

        if max_score is not None:
            where_clauses.append("e.total_score <= ?")
            params.append(max_score)

        if search:
            where_clauses.append("(a.title LIKE ? OR a.summary LIKE ?)")
            search_pattern = f"%{search}%"
            params.extend([search_pattern, search_pattern])

        if start_date:
            where_clauses.append("a.published_at >= ?")
            params.append(f"{start_date} 00:00:00")

        if end_date:
            where_clauses.append("a.published_at <= ?")
            params.append(f"{end_date} 23:59:59")

        if should_adopt is not None:
            where_clauses.append("e.should_adopt = ?")
            params.append(1 if should_adopt else 0)

        if is_adopted is not None:
            where_clauses.append("e.is_adopted = ?")
            params.append(1 if is_adopted else 0)

        where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        # ORDER BY句
        order_direction = "DESC" if order.lower() == "desc" else "ASC"
        sort_column = "a.published_at" if sort_by == "published_at" else "e.total_score"
        order_clause = f"ORDER BY {sort_column} {order_direction}"

        # データ取得
        query = f"""
            SELECT
                a.canonical_url,
                a.site,
                a.lang,
                a.title,
                a.summary,
                a.published_at,
                a.fetched_at,
                a.reading_time,
                COALESCE(e.popularity_score, 0.0) as popularity_score,
                COALESCE(e.quality_score, 0.0) as quality_score,
                COALESCE(e.security_score, 0.0) as security_score,
                COALESCE(e.compatibility_score, 0.0) as compatibility_score,
                COALESCE(e.total_score, 0.0) as total_score,
                COALESCE(e.should_adopt, 0) as should_adopt,
                COALESCE(e.is_adopted, 0) as is_adopted
            FROM articles a
            LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
            {where_clause}
            {order_clause}
            LIMIT ? OFFSET ?
        """
        params.extend([limit, skip])

        async with db.execute(query, params) as cursor:
            columns = [description[0] for description in cursor.description]
            rows = await cursor.fetchall()
            articles = [dict(zip(columns, row)) for row in rows]

    # フォーマット変換
    if format == "csv":
        # CSV生成
        output = io.StringIO()
        if articles:
            writer = csv.DictWriter(output, fieldnames=columns)
            writer.writeheader()
            writer.writerows(articles)

        csv_data = output.getvalue()
        output.close()

        # ファイル名生成
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tech_articles_{timestamp}.csv"

        return StreamingResponse(
            iter([csv_data]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    else:  # json
        # JSON生成
        json_data = json.dumps(
            {
                "exported_at": datetime.now().isoformat(),
                "total": len(articles),
                "articles": articles,
            },
            indent=2,
            ensure_ascii=False,
        )

        # ファイル名生成
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"tech_articles_{timestamp}.json"

        return StreamingResponse(
            iter([json_data]),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

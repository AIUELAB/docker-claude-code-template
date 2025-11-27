#!/usr/bin/env python3
"""
GitHub API Routes - PR作成と管理API
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ...github_integration import GitHubConfig, GitHubPRManager, generate_pr_template
from ..cache import cached

logger = logging.getLogger(__name__)

router = APIRouter()

# データベースパス
DB_PATH = Path(".tech_cache/news_articles.db")


async def get_db_connection():
    """データベース接続を取得"""
    if not DB_PATH.exists():
        raise HTTPException(status_code=500, detail="Database not found")
    return aiosqlite.connect(str(DB_PATH))


class CreatePRRequest(BaseModel):
    """PR作成リクエスト"""

    article_url: str
    base_branch: str = "main"


class CreatePRResponse(BaseModel):
    """PR作成レスポンス"""

    pr_number: int
    pr_url: str
    branch_name: str
    title: str


@router.post("/github/create-pr")
async def create_pr_for_article(request: CreatePRRequest) -> CreatePRResponse:
    """
    記事からPRを作成

    Args:
        request: PR作成リクエスト

    Returns:
        CreatePRResponse: PR情報
    """
    try:
        # GitHub設定を読み込み
        try:
            config = GitHubConfig.from_env()
        except ValueError as e:
            raise HTTPException(
                status_code=500,
                detail=f"GitHub configuration error: {str(e)}. Please set GITHUB_OWNER and GITHUB_REPO environment variables.",
            )

        # 記事データを取得
        async with await get_db_connection() as db:
            query = """
                SELECT
                    a.canonical_url,
                    a.site,
                    a.title,
                    a.summary,
                    a.published_at,
                    COALESCE(e.total_score, 0.0) as total_score,
                    COALESCE(e.quality_score, 0.0) as quality_score,
                    COALESCE(e.security_score, 0.0) as security_score,
                    COALESCE(e.compatibility_score, 0.0) as compatibility_score
                FROM articles a
                LEFT JOIN article_evaluations e ON a.canonical_url = e.article_url
                WHERE a.canonical_url = ?
            """

            async with db.execute(query, (request.article_url,)) as cursor:
                columns = [description[0] for description in cursor.description]
                row = await cursor.fetchone()

                if not row:
                    raise HTTPException(status_code=404, detail="Article not found")

                article = dict(zip(columns, row))

        # PRテンプレート生成
        pr_title, pr_body = generate_pr_template(article)

        # GitHub PR作成
        manager = GitHubPRManager(config)

        # ブランチ名生成
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        safe_title = "".join(c if c.isalnum() else "-" for c in article["title"][:30])
        branch_name = f"tech-article/{safe_title}-{timestamp}"

        try:
            # ブランチ作成
            await manager.create_branch(branch_name, request.base_branch)

            # 記事情報ファイル作成
            article_content = f"""# {article['title']}

**URL**: {article['canonical_url']}
**Site**: {article['site']}
**Published**: {article.get('published_at', 'N/A')}

## Scores

- Total: {article.get('total_score', 0):.1f}/100
- Quality: {article.get('quality_score', 0):.1f}/100
- Security: {article.get('security_score', 0):.1f}/100
- Compatibility: {article.get('compatibility_score', 0):.1f}/100

## Summary

{article.get('summary', 'N/A')}
"""

            file_path = f"docs/tech_articles/{safe_title}.md"
            await manager.create_file(
                branch_name, file_path, article_content, f"Add article: {article['title'][:50]}"
            )

            # PR作成
            pr_data = await manager.create_pull_request(
                pr_title, pr_body, branch_name, request.base_branch
            )

            # データベースにPR情報を記録
            async with await get_db_connection() as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO article_prs
                    (article_url, pr_number, pr_url, branch_name, created_at, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request.article_url,
                        pr_data["number"],
                        pr_data["html_url"],
                        branch_name,
                        datetime.now().isoformat(),
                        "open",
                    ),
                )
                await db.commit()

            return CreatePRResponse(
                pr_number=pr_data["number"],
                pr_url=pr_data["html_url"],
                branch_name=branch_name,
                title=pr_title,
            )

        except Exception as e:
            logger.error(f"Failed to create PR: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to create PR: {str(e)}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/github/prs")
@cached(ttl_seconds=180)  # 3分間キャッシュ
async def get_article_prs(
    article_url: str | None = Query(None, description="記事URLでフィルタ"),
    status: str | None = Query(None, description="ステータスでフィルタ (open/closed/merged)"),
    limit: int = Query(default=20, ge=1, le=100000, description="取得件数"),
) -> list[dict[str, Any]]:
    """
    記事に紐づくPRリストを取得

    Args:
        article_url: 記事URL（オプション）
        status: ステータスフィルタ
        limit: 取得件数

    Returns:
        list: PRリスト
    """
    async with await get_db_connection() as db:
        # WHERE句構築
        where_clauses = []
        params = []

        if article_url:
            where_clauses.append("article_url = ?")
            params.append(article_url)

        if status:
            where_clauses.append("status = ?")
            params.append(status)

        where_clause = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        query = f"""
            SELECT
                article_url,
                pr_number,
                pr_url,
                branch_name,
                created_at,
                merged_at,
                status
            FROM article_prs
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ?
        """
        params.append(limit)

        async with db.execute(query, params) as cursor:
            columns = [description[0] for description in cursor.description]
            rows = await cursor.fetchall()

            return [dict(zip(columns, row)) for row in rows]


@router.get("/github/stats")
@cached(ttl_seconds=600)  # 10分間キャッシュ
async def get_pr_stats() -> dict[str, Any]:
    """
    PR統計情報を取得

    Returns:
        dict: 統計データ
    """
    async with await get_db_connection() as db:
        # 総PR数
        async with db.execute("SELECT COUNT(*) FROM article_prs") as cursor:
            row = await cursor.fetchone()
            total_prs = row[0] if row else 0

        # ステータス別PR数
        async with db.execute(
            """
            SELECT status, COUNT(*) as count
            FROM article_prs
            GROUP BY status
            """
        ) as cursor:
            rows = await cursor.fetchall()
            prs_by_status = {row[0]: row[1] for row in rows}

        # 最近のPR（7日以内）
        async with db.execute(
            """
            SELECT COUNT(*)
            FROM article_prs
            WHERE created_at >= datetime('now', '-7 days')
            """
        ) as cursor:
            row = await cursor.fetchone()
            recent_prs = row[0] if row else 0

    return {
        "total_prs": total_prs,
        "prs_by_status": prs_by_status,
        "recent_prs": recent_prs,
    }


@router.get("/github/pr-details/{pr_number}")
async def get_pr_details(pr_number: int) -> dict[str, Any]:
    """
    PR詳細情報を取得（コミット履歴、変更ファイルリスト）

    Args:
        pr_number: PR番号

    Returns:
        dict: PR詳細情報
    """
    try:
        # GitHub設定を読み込み
        try:
            config = GitHubConfig.from_env()
        except ValueError as e:
            raise HTTPException(
                status_code=500,
                detail=f"GitHub configuration error: {str(e)}",
            )

        manager = GitHubPRManager(config)

        # PR詳細を取得
        pr_data = await manager.get_pull_request(pr_number)

        # コミット一覧を取得
        commits_data = await manager.get_pr_commits(pr_number)

        # 変更ファイル一覧を取得
        files_data = await manager.get_pr_files(pr_number)

        # レスポンス構築
        return {
            "title": pr_data.get("title", ""),
            "body": pr_data.get("body", ""),
            "commits": [
                {
                    "sha": commit["sha"],
                    "message": commit["commit"]["message"],
                    "author": commit["commit"]["author"]["name"],
                    "date": commit["commit"]["author"]["date"],
                }
                for commit in commits_data
            ],
            "files": [
                {
                    "filename": file["filename"],
                    "status": file["status"],
                    "additions": file["additions"],
                    "deletions": file["deletions"],
                    "changes": file["changes"],
                }
                for file in files_data
            ],
            "additions": pr_data.get("additions", 0),
            "deletions": pr_data.get("deletions", 0),
            "changed_files": pr_data.get("changed_files", 0),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch PR details: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch PR details: {str(e)}")


class MergePRRequest(BaseModel):
    """PRマージリクエスト"""

    merge_method: str = "merge"  # merge/squash/rebase
    commit_title: str | None = None


@router.post("/github/merge-pr/{pr_number}")
async def merge_pr(pr_number: int, request: MergePRRequest) -> dict[str, Any]:
    """
    PRをマージ

    Args:
        pr_number: PR番号
        request: マージリクエスト

    Returns:
        dict: マージ結果
    """
    try:
        # GitHub設定を読み込み
        try:
            config = GitHubConfig.from_env()
        except ValueError as e:
            raise HTTPException(
                status_code=500,
                detail=f"GitHub configuration error: {str(e)}",
            )

        manager = GitHubPRManager(config)

        # PRをマージ
        merge_result = await manager.merge_pull_request(
            pr_number, request.merge_method, request.commit_title
        )

        # データベースのPR状態を更新
        async with await get_db_connection() as db:
            await db.execute(
                """
                UPDATE article_prs
                SET status = 'merged', merged_at = ?
                WHERE pr_number = ?
                """,
                (datetime.now().isoformat(), pr_number),
            )
            await db.commit()

        return {
            "success": True,
            "message": "PR successfully merged",
            "sha": merge_result.get("sha"),
            "merged": merge_result.get("merged", True),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to merge PR: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to merge PR: {str(e)}")


@router.post("/github/close-pr/{pr_number}")
async def close_pr(pr_number: int) -> dict[str, Any]:
    """
    PRをクローズ

    Args:
        pr_number: PR番号

    Returns:
        dict: クローズ結果
    """
    try:
        # GitHub設定を読み込み
        try:
            config = GitHubConfig.from_env()
        except ValueError as e:
            raise HTTPException(
                status_code=500,
                detail=f"GitHub configuration error: {str(e)}",
            )

        manager = GitHubPRManager(config)

        # PRをクローズ
        close_result = await manager.close_pull_request(pr_number)

        # データベースのPR状態を更新
        async with await get_db_connection() as db:
            await db.execute(
                """
                UPDATE article_prs
                SET status = 'closed'
                WHERE pr_number = ?
                """,
                (pr_number,),
            )
            await db.commit()

        return {
            "success": True,
            "message": "PR successfully closed",
            "state": close_result.get("state"),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to close PR: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to close PR: {str(e)}")

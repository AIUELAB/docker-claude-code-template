#!/usr/bin/env python3
"""
OpenAI Cost Tracking RESTful API

FastAPIベースのRESTful APIサーバー
コストデータの取得、プロジェクト管理、統計情報の提供
"""

import os
from datetime import datetime, timedelta
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .openai_cost_tracker import OpenAIModel, get_cost_tracker


# APIキー認証
def verify_api_key(x_api_key: str = Header(...)) -> str:
    """
    APIキー認証

    Args:
        x_api_key: X-API-Keyヘッダー

    Raises:
        HTTPException: APIキーが無効な場合
    """
    expected_key = os.getenv("OPENAI_COST_API_KEY")
    if not expected_key:
        raise HTTPException(status_code=500, detail="API key not configured on server")

    if x_api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return x_api_key


# Pydanticモデル
class UsageRecordCreate(BaseModel):
    """使用記録作成リクエスト"""

    model: str = Field(..., description="OpenAIモデル名")
    input_tokens: int = Field(..., ge=0, description="入力トークン数")
    output_tokens: int = Field(..., ge=0, description="出力トークン数")
    request_id: str = Field(..., description="リクエストID（一意）")
    purpose: str | None = Field("", description="使用目的")
    metadata: dict[str, Any] | None = Field(default_factory=dict, description="メタデータ")
    project_id: str | None = Field("default", description="プロジェクトID")


class UsageRecordResponse(BaseModel):
    """使用記録レスポンス"""

    id: int
    timestamp: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    input_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float
    total_cost_jpy: float
    request_id: str
    purpose: str
    project_id: str


class CostSummaryResponse(BaseModel):
    """コストサマリーレスポンス"""

    total_requests: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    total_cost_jpy: float
    average_cost_per_request_usd: float
    start_date: str | None = None
    end_date: str | None = None


class ProjectResponse(BaseModel):
    """プロジェクトレスポンス"""

    project_id: str
    total_requests: int
    total_tokens: int
    total_cost_usd: float
    total_cost_jpy: float
    first_request: str
    last_request: str


class ModelStatsResponse(BaseModel):
    """モデル統計レスポンス"""

    model: str
    total_requests: int
    total_tokens: int
    total_cost_usd: float
    average_tokens_per_request: float


class HealthResponse(BaseModel):
    """ヘルスチェックレスポンス"""

    status: str
    version: str
    database_path: str
    total_records: int


# FastAPIアプリケーション
app = FastAPI(
    title="OpenAI Cost Tracking API",
    description="OpenAI APIコスト追跡システムのRESTful API",
    version="1.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境では適切に制限
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    """ルートエンドポイント"""
    return {
        "message": "OpenAI Cost Tracking API",
        "version": "1.2.0",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """ヘルスチェック"""
    tracker = get_cost_tracker()

    # レコード数を取得
    import sqlite3

    with sqlite3.connect(str(tracker.db_path)) as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM usage")
        total_records = cursor.fetchone()[0]

    return HealthResponse(
        status="healthy",
        version="1.2.0",
        database_path=str(tracker.db_path),
        total_records=total_records,
    )


@app.post(
    "/usage",
    response_model=UsageRecordResponse,
    tags=["Usage"],
    dependencies=[Depends(verify_api_key)],
)
async def create_usage_record(record: UsageRecordCreate) -> UsageRecordResponse:
    """
    使用記録を作成

    Args:
        record: 使用記録作成リクエスト

    Returns:
        作成された使用記録
    """
    tracker = get_cost_tracker()

    try:
        usage = tracker.record_usage(
            model=OpenAIModel(record.model),
            input_tokens=record.input_tokens,
            output_tokens=record.output_tokens,
            request_id=record.request_id,
            purpose=record.purpose,
            metadata=record.metadata,
        )

        # project_idを手動でDBに更新
        import sqlite3

        with sqlite3.connect(str(tracker.db_path)) as conn:
            conn.execute(
                "UPDATE usage SET project_id = ? WHERE request_id = ?",
                (record.project_id or "default", record.request_id),
            )
            conn.commit()

        return UsageRecordResponse(
            id=0,  # DBから取得する場合は実装
            timestamp=usage.timestamp,
            model=usage.model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            total_tokens=usage.total_tokens,
            input_cost_usd=usage.input_cost_usd,
            output_cost_usd=usage.output_cost_usd,
            total_cost_usd=usage.total_cost_usd,
            total_cost_jpy=usage.total_cost_jpy,
            request_id=usage.request_id,
            purpose=usage.purpose,
            project_id=record.project_id or "default",
        )

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get(
    "/usage",
    response_model=list[UsageRecordResponse],
    tags=["Usage"],
    dependencies=[Depends(verify_api_key)],
)
async def list_usage_records(
    project_id: str | None = Query(None, description="プロジェクトID"),
    start_date: str | None = Query(None, description="開始日（YYYY-MM-DD）"),
    end_date: str | None = Query(None, description="終了日（YYYY-MM-DD）"),
    model: str | None = Query(None, description="モデル名"),
    limit: int = Query(100, ge=1, le=1000, description="取得件数"),
) -> list[UsageRecordResponse]:
    """
    使用記録一覧を取得

    Args:
        project_id: プロジェクトID（フィルタ）
        start_date: 開始日
        end_date: 終了日
        model: モデル名
        limit: 取得件数

    Returns:
        使用記録一覧
    """
    tracker = get_cost_tracker()

    # SQLクエリ構築
    import sqlite3

    query = "SELECT * FROM usage WHERE 1=1"
    params = []

    if project_id:
        query += " AND project_id = ?"
        params.append(project_id)

    if start_date:
        query += " AND timestamp >= ?"
        params.append(start_date)

    if end_date:
        end_datetime = datetime.fromisoformat(end_date) + timedelta(days=1)
        query += " AND timestamp < ?"
        params.append(end_datetime.isoformat())

    if model:
        query += " AND model = ?"
        params.append(model)

    query += f" ORDER BY timestamp DESC LIMIT {limit}"

    with sqlite3.connect(str(tracker.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()

    return [
        UsageRecordResponse(
            id=row["id"],
            timestamp=row["timestamp"],
            model=row["model"],
            input_tokens=row["input_tokens"],
            output_tokens=row["output_tokens"],
            total_tokens=row["total_tokens"],
            input_cost_usd=row["input_cost_usd"],
            output_cost_usd=row["output_cost_usd"],
            total_cost_usd=row["total_cost_usd"],
            total_cost_jpy=row["total_cost_usd"] * tracker.usd_to_jpy,
            request_id=row["request_id"],
            purpose=row["purpose"],
            project_id=row["project_id"],
        )
        for row in rows
    ]


@app.get(
    "/summary",
    response_model=CostSummaryResponse,
    tags=["Summary"],
    dependencies=[Depends(verify_api_key)],
)
async def get_summary(
    project_id: str | None = Query(None, description="プロジェクトID"),
    start_date: str | None = Query(None, description="開始日（YYYY-MM-DD）"),
    end_date: str | None = Query(None, description="終了日（YYYY-MM-DD）"),
) -> CostSummaryResponse:
    """
    コストサマリーを取得

    Args:
        project_id: プロジェクトID
        start_date: 開始日
        end_date: 終了日

    Returns:
        コストサマリー
    """
    tracker = get_cost_tracker()

    # プロジェクトIDフィルタがある場合は直接SQL
    import sqlite3

    query = "SELECT * FROM usage WHERE 1=1"
    params = []

    if project_id:
        query += " AND project_id = ?"
        params.append(project_id)

    if start_date:
        query += " AND timestamp >= ?"
        params.append(start_date)

    if end_date:
        end_datetime = datetime.fromisoformat(end_date) + timedelta(days=1)
        query += " AND timestamp < ?"
        params.append(end_datetime.isoformat())

    with sqlite3.connect(str(tracker.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()

    # サマリー計算
    total_requests = len(rows)
    total_tokens = sum(row["total_tokens"] for row in rows)
    total_input_tokens = sum(row["input_tokens"] for row in rows)
    total_output_tokens = sum(row["output_tokens"] for row in rows)
    total_cost_usd = sum(row["total_cost_usd"] for row in rows)
    average_cost_per_request_usd = total_cost_usd / total_requests if total_requests > 0 else 0.0

    return CostSummaryResponse(
        total_requests=total_requests,
        total_tokens=total_tokens,
        total_input_tokens=total_input_tokens,
        total_output_tokens=total_output_tokens,
        total_cost_usd=total_cost_usd,
        total_cost_jpy=total_cost_usd * tracker.usd_to_jpy,
        average_cost_per_request_usd=average_cost_per_request_usd,
        start_date=start_date,
        end_date=end_date,
    )


@app.get(
    "/projects",
    response_model=list[ProjectResponse],
    tags=["Projects"],
    dependencies=[Depends(verify_api_key)],
)
async def list_projects() -> list[ProjectResponse]:
    """
    プロジェクト一覧を取得

    Returns:
        プロジェクト一覧
    """
    tracker = get_cost_tracker()
    projects = tracker.list_projects()

    return [
        ProjectResponse(
            project_id=p["project_id"],
            total_requests=p["total_requests"],
            total_tokens=p["total_tokens"],
            total_cost_usd=p["total_cost_usd"],
            total_cost_jpy=p["total_cost_jpy"],
            first_request=p["first_request"],
            last_request=p["last_request"],
        )
        for p in projects
    ]


@app.get(
    "/stats/models",
    response_model=list[ModelStatsResponse],
    tags=["Statistics"],
    dependencies=[Depends(verify_api_key)],
)
async def get_model_stats(
    project_id: str | None = Query(None, description="プロジェクトID"),
) -> list[ModelStatsResponse]:
    """
    モデル別統計を取得

    Args:
        project_id: プロジェクトID

    Returns:
        モデル別統計
    """
    tracker = get_cost_tracker()

    import sqlite3

    query = """
        SELECT
            model,
            COUNT(*) as total_requests,
            SUM(total_tokens) as total_tokens,
            SUM(total_cost_usd) as total_cost_usd,
            AVG(total_tokens) as average_tokens_per_request
        FROM usage
        WHERE 1=1
    """
    params = []

    if project_id:
        query += " AND project_id = ?"
        params.append(project_id)

    query += " GROUP BY model ORDER BY total_cost_usd DESC"

    with sqlite3.connect(str(tracker.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()

    return [
        ModelStatsResponse(
            model=row["model"],
            total_requests=row["total_requests"],
            total_tokens=row["total_tokens"],
            total_cost_usd=row["total_cost_usd"],
            average_tokens_per_request=row["average_tokens_per_request"],
        )
        for row in rows
    ]


if __name__ == "__main__":
    import uvicorn

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("OPENAI_COST_API_HOST", "127.0.0.1")
    uvicorn.run(app, host=host, port=8100)

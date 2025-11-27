#!/usr/bin/env python3
"""
OpenAI Cost Tracking GraphQL API

Strawberry GraphQLベースのGraphQLサーバー
FastAPIと統合して柔軟なクエリ機能を提供
"""

import sqlite3
from datetime import datetime, timedelta

import strawberry
from strawberry.fastapi import GraphQLRouter

from .openai_cost_tracker import OpenAIModel, get_cost_tracker


# GraphQL Types
@strawberry.type
class UsageRecord:
    """使用記録型"""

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


@strawberry.type
class CostSummary:
    """コストサマリー型"""

    total_requests: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    total_cost_jpy: float
    average_cost_per_request_usd: float
    start_date: str | None = None
    end_date: str | None = None


@strawberry.type
class Project:
    """プロジェクト型"""

    project_id: str
    total_requests: int
    total_tokens: int
    total_cost_usd: float
    total_cost_jpy: float
    first_request: str
    last_request: str


@strawberry.type
class ModelStats:
    """モデル統計型"""

    model: str
    total_requests: int
    total_tokens: int
    total_cost_usd: float
    average_tokens_per_request: float


@strawberry.type
class DailyCostTrend:
    """日次コスト推移型"""

    date: str
    total_requests: int
    total_cost_usd: float
    total_tokens: int


@strawberry.type
class HourlyCostTrend:
    """時間別コスト推移型"""

    hour: int
    total_requests: int
    total_cost_usd: float
    average_cost_per_request: float


# Input Types
@strawberry.input
class UsageRecordInput:
    """使用記録作成入力"""

    model: str
    input_tokens: int
    output_tokens: int
    request_id: str
    purpose: str | None = ""
    project_id: str | None = "default"


@strawberry.input
class DateRangeFilter:
    """日付範囲フィルタ"""

    start_date: str | None = None
    end_date: str | None = None


# Query
@strawberry.type
class Query:
    """GraphQL クエリ"""

    @strawberry.field
    def usage_records(
        self,
        project_id: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        model: str | None = None,
        limit: int = 100,
    ) -> list[UsageRecord]:
        """使用記録一覧を取得"""
        tracker = get_cost_tracker()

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
            UsageRecord(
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

    @strawberry.field
    def cost_summary(
        self,
        project_id: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> CostSummary:
        """コストサマリーを取得"""
        tracker = get_cost_tracker()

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

        total_requests = len(rows)
        total_tokens = sum(row["total_tokens"] for row in rows)
        total_input_tokens = sum(row["input_tokens"] for row in rows)
        total_output_tokens = sum(row["output_tokens"] for row in rows)
        total_cost_usd = sum(row["total_cost_usd"] for row in rows)
        average_cost_per_request_usd = (
            total_cost_usd / total_requests if total_requests > 0 else 0.0
        )

        return CostSummary(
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

    @strawberry.field
    def projects(self) -> list[Project]:
        """プロジェクト一覧を取得"""
        tracker = get_cost_tracker()
        projects_data = tracker.list_projects()

        return [
            Project(
                project_id=p["project_id"],
                total_requests=p["total_requests"],
                total_tokens=p["total_tokens"],
                total_cost_usd=p["total_cost_usd"],
                total_cost_jpy=p["total_cost_jpy"],
                first_request=p["first_request"],
                last_request=p["last_request"],
            )
            for p in projects_data
        ]

    @strawberry.field
    def model_stats(self, project_id: str | None = None) -> list[ModelStats]:
        """モデル別統計を取得"""
        tracker = get_cost_tracker()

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
            ModelStats(
                model=row["model"],
                total_requests=row["total_requests"],
                total_tokens=row["total_tokens"],
                total_cost_usd=row["total_cost_usd"],
                average_tokens_per_request=row["average_tokens_per_request"],
            )
            for row in rows
        ]

    @strawberry.field
    def daily_cost_trend(
        self, project_id: str | None = None, days: int = 30
    ) -> list[DailyCostTrend]:
        """日次コスト推移を取得"""
        tracker = get_cost_tracker()

        # SQLインジェクション防止のため、パラメータ化クエリを使用
        cutoff_time = (datetime.now() - timedelta(days=days)).isoformat()

        query = """
            SELECT
                DATE(timestamp) as date,
                COUNT(*) as total_requests,
                SUM(total_cost_usd) as total_cost_usd,
                SUM(total_tokens) as total_tokens
            FROM usage
            WHERE timestamp >= ?
        """

        params = [cutoff_time]
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)

        query += " GROUP BY DATE(timestamp) ORDER BY date ASC"

        with sqlite3.connect(str(tracker.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

        return [
            DailyCostTrend(
                date=row["date"],
                total_requests=row["total_requests"],
                total_cost_usd=row["total_cost_usd"],
                total_tokens=row["total_tokens"],
            )
            for row in rows
        ]

    @strawberry.field
    def hourly_cost_trend(
        self, project_id: str | None = None, date: str | None = None
    ) -> list[HourlyCostTrend]:
        """時間別コスト推移を取得"""
        tracker = get_cost_tracker()

        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")

        query = """
            SELECT
                CAST(strftime('%H', timestamp) AS INTEGER) as hour,
                COUNT(*) as total_requests,
                SUM(total_cost_usd) as total_cost_usd,
                AVG(total_cost_usd) as average_cost_per_request
            FROM usage
            WHERE DATE(timestamp) = ?
        """

        params = [date]
        if project_id:
            query += " AND project_id = ?"
            params.append(project_id)

        query += " GROUP BY hour ORDER BY hour ASC"

        with sqlite3.connect(str(tracker.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

        return [
            HourlyCostTrend(
                hour=row["hour"],
                total_requests=row["total_requests"],
                total_cost_usd=row["total_cost_usd"],
                average_cost_per_request=row["average_cost_per_request"],
            )
            for row in rows
        ]


# Mutation
@strawberry.type
class Mutation:
    """GraphQL ミューテーション"""

    @strawberry.mutation
    def create_usage_record(self, input: UsageRecordInput) -> UsageRecord:
        """使用記録を作成"""
        tracker = get_cost_tracker()

        tracker.record_usage(
            model=OpenAIModel(input.model),
            input_tokens=input.input_tokens,
            output_tokens=input.output_tokens,
            request_id=input.request_id,
            purpose=input.purpose or "",
            metadata={},
        )

        # project_idを手動でDBに更新
        with sqlite3.connect(str(tracker.db_path)) as conn:
            conn.execute(
                "UPDATE usage SET project_id = ? WHERE request_id = ?",
                (input.project_id or "default", input.request_id),
            )
            conn.commit()

            # 最新のレコードを取得
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM usage WHERE request_id = ?", (input.request_id,))
            row = cursor.fetchone()

        return UsageRecord(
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


# Schema
schema = strawberry.Schema(query=Query, mutation=Mutation)


# GraphQL Router (FastAPI統合用)
def get_graphql_router() -> GraphQLRouter:
    """GraphQL Routerを取得"""
    return GraphQLRouter(schema)

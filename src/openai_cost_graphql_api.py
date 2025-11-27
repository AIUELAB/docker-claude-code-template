#!/usr/bin/env python3
"""
OpenAI Cost Tracking GraphQL API Server

FastAPI + Strawberry GraphQLの統合サーバー
RESTful APIとGraphQL APIを同時提供
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .openai_cost_graphql import get_graphql_router

# FastAPIアプリケーション
app = FastAPI(
    title="OpenAI Cost Tracking GraphQL API",
    description="OpenAI APIコスト追跡システムのGraphQL API",
    version="1.2.0",
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境では適切に制限
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """ルートエンドポイント"""
    return {
        "message": "OpenAI Cost Tracking GraphQL API",
        "version": "1.2.0",
        "graphql": "/graphql",
        "playground": "GraphQL Playground available at /graphql",
    }


# GraphQL Routerを追加
graphql_router = get_graphql_router()
app.include_router(graphql_router, prefix="/graphql")


if __name__ == "__main__":
    import os

    import uvicorn

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("OPENAI_GRAPHQL_API_HOST", "127.0.0.1")
    uvicorn.run(app, host=host, port=8101)

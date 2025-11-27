#!/usr/bin/env python3
"""
Example API Server - サンプルRESTAPIサーバー

Type: api_server
Author: Auto-generated
Created: 2025-01-01

このサンプルは統合MCP管理システムのプラグインアーキテクチャを
実演するための完全に動作するFastAPIサーバーです。
"""

import os
import logging
from typing import Dict, Any
from datetime import datetime

try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import JSONResponse
    import uvicorn
except ImportError:
    print("❌ FastAPI not installed. Install with: pip install fastapi uvicorn")
    exit(1)

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# FastAPIアプリケーション
app = FastAPI(
    title="Example MCP API Server",
    description="サンプルRESTAPIサーバー（統合MCP管理システム）",
    version="1.0.0"
)

# インメモリデータストア
data_store: Dict[str, Any] = {
    "items": [],
    "stats": {
        "total_requests": 0,
        "started_at": datetime.now().isoformat()
    }
}


@app.middleware("http")
async def log_requests(request, call_next):
    """リクエストロギングミドルウェア"""
    data_store["stats"]["total_requests"] += 1
    logger.info(f"Request: {request.method} {request.url.path}")
    response = await call_next(request)
    return response


@app.get("/")
async def root():
    """ルートエンドポイント"""
    return {
        "message": "Welcome to Example MCP API Server",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "items": "/items",
            "stats": "/stats"
        }
    }


@app.get("/health")
async def health_check():
    """ヘルスチェックエンドポイント"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "example_api",
        "version": "1.0.0"
    }


@app.get("/items")
async def list_items():
    """アイテム一覧取得"""
    return {
        "items": data_store["items"],
        "count": len(data_store["items"])
    }


@app.post("/items")
async def create_item(item: Dict[str, Any]):
    """アイテム作成"""
    if "name" not in item:
        raise HTTPException(status_code=400, detail="Field 'name' is required")

    new_item = {
        "id": len(data_store["items"]) + 1,
        "name": item["name"],
        "description": item.get("description", ""),
        "created_at": datetime.now().isoformat()
    }

    data_store["items"].append(new_item)
    logger.info(f"Created item: {new_item['id']}")

    return new_item


@app.get("/items/{item_id}")
async def get_item(item_id: int):
    """アイテム取得"""
    for item in data_store["items"]:
        if item["id"] == item_id:
            return item

    raise HTTPException(status_code=404, detail=f"Item {item_id} not found")


@app.delete("/items/{item_id}")
async def delete_item(item_id: int):
    """アイテム削除"""
    for i, item in enumerate(data_store["items"]):
        if item["id"] == item_id:
            deleted_item = data_store["items"].pop(i)
            logger.info(f"Deleted item: {item_id}")
            return {"message": "Item deleted", "item": deleted_item}

    raise HTTPException(status_code=404, detail=f"Item {item_id} not found")


@app.get("/stats")
async def get_stats():
    """統計情報取得"""
    return {
        "stats": data_store["stats"],
        "items_count": len(data_store["items"])
    }


def main():
    """メインエントリーポイント"""
    # 環境変数からポート番号を取得
    port = int(os.getenv("PORT", 8050))

    logger.info(f"Starting Example API Server on port {port}")
    logger.info("=" * 70)
    logger.info("Available endpoints:")
    logger.info(f"  GET    http://localhost:{port}/")
    logger.info(f"  GET    http://localhost:{port}/health")
    logger.info(f"  GET    http://localhost:{port}/items")
    logger.info(f"  POST   http://localhost:{port}/items")
    logger.info(f"  GET    http://localhost:{port}/items/{{id}}")
    logger.info(f"  DELETE http://localhost:{port}/items/{{id}}")
    logger.info(f"  GET    http://localhost:{port}/stats")
    logger.info("=" * 70)

    # サーバー起動
    try:
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=port,
            log_level="info"
        )
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down")
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise


if __name__ == "__main__":
    main()

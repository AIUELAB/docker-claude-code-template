#!/usr/bin/env python3
"""
協議システムRESTful APIサーバーとWebhook統合

このモジュールは協議システムを外部サービスから利用可能にするための
RESTful APIとWebhookエンドポイントを提供します。
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

# PYTHONPATH設定（srcディレクトリをパスに追加）
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv

# .envファイルをロード
load_dotenv()

import httpx
import uvicorn
from claude_code_auto_consultation import ComplexityAnalyzer, IntegratedConsultationSystem
from claude_codex_live_integration import LiveConsultationSystem, LiveTask, TaskType
from consultation_optimizer import CacheStrategy, OptimizedCache
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, Field

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 環境変数
SECRET_KEY = os.getenv("CONSULTATION_SECRET_KEY", "your-secret-key-change-in-production")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "webhook-secret-change-in-production")
API_VERSION = "v1"

# FastAPIアプリケーション
app = FastAPI(
    title="Claude Codex Consultation API",
    description="RESTful API for Claude Code + Codex MCP Consultation System",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境では適切に制限
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# セキュリティ
security = HTTPBearer()

# グローバルインスタンス
consultation_system = IntegratedConsultationSystem()
live_system = LiveConsultationSystem()
complexity_analyzer = ComplexityAnalyzer()
cache = OptimizedCache(strategy=CacheStrategy.ADAPTIVE)

# Webhook登録管理
webhook_registry: dict[str, dict[str, Any]] = {}

# ===========================================
# Pydantic Models
# ===========================================


class AnalysisRequest(BaseModel):
    """複雑度分析リクエスト"""

    task: str = Field(..., description="分析するタスクの説明")
    context: dict[str, Any] | None = Field(default=None, description="追加コンテキスト")
    quick: bool = Field(default=False, description="クイック分析モード")


class ConsultationApiRequest(BaseModel):
    """協議リクエスト"""

    task: str = Field(..., description="協議するタスクの説明")
    mode: str | None = Field(default="auto", description="分析モード")
    context: dict[str, Any] | None = Field(default=None, description="追加コンテキスト")
    webhook_url: str | None = Field(default=None, description="結果通知用Webhook URL")
    async_mode: bool = Field(default=False, description="非同期実行モード")


class WebhookRegistration(BaseModel):
    """Webhook登録"""

    url: str = Field(..., description="Webhook URL")
    events: list[str] = Field(..., description="購読するイベント")
    secret: str | None = Field(default=None, description="署名検証用シークレット")
    active: bool = Field(default=True, description="有効/無効")


class BatchRequest(BaseModel):
    """バッチ処理リクエスト"""

    tasks: list[dict[str, Any]] = Field(..., description="処理するタスクのリスト")
    parallel: bool = Field(default=True, description="並列処理")
    max_concurrent: int = Field(default=5, description="最大同時実行数")


# ===========================================
# 認証・認可
# ===========================================


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """JWTトークン生成"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=24)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")
    return encoded_jwt


async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict[str, Any]:
    """トークン検証"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")


def verify_webhook_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Webhook署名検証"""
    expected_signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected_signature, signature)


# ===========================================
# APIエンドポイント
# ===========================================


@app.get("/")
async def root() -> dict[str, Any]:
    """ルートエンドポイント"""
    return {
        "name": "Claude Codex Consultation API",
        "version": API_VERSION,
        "status": "operational",
        "docs": "/api/docs",
    }


@app.get("/health", response_model=None)
@app.get("/api/health", response_model=None)
async def health_check():
    """ヘルスチェック"""
    try:
        # システムステータス確認
        stats = consultation_system.get_stats()

        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "systems": {
                "consultation": "operational",
                "cache": f"{cache.get_hit_rate():.2%} hit rate",
                "webhooks": f"{len(webhook_registry)} registered",
            },
            "stats": stats,
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(status_code=503, content={"status": "unhealthy", "error": str(e)})


@app.post("/api/analyze/test")
async def analyze_task_test(request: AnalysisRequest) -> dict[str, Any]:
    """タスク複雑度分析（テスト用・認証不要）"""
    # 開発環境でのみ有効
    if os.getenv("ENVIRONMENT") != "development":
        raise HTTPException(status_code=404, detail="Not found")

    try:
        # キャッシュチェック
        cache_key = cache._generate_key(request.task, request.context)
        cached_result = cache.get(cache_key)
        if cached_result:
            return cached_result

        # 複雑度分析
        metrics = complexity_analyzer.analyze_task(request.task, request.context)

        # メトリクスをdict形式に変換
        complexity_data = {
            "cyclomatic_complexity": metrics.cyclomatic_complexity,
            "risk_level": metrics.risk_level,
            "uncertainty_indicators": metrics.uncertainty_indicators,
            "error_keywords": metrics.error_keywords,
            "lines_of_code": metrics.lines_of_code,
            "number_of_files": metrics.number_of_files,
        }

        result = {
            "task": request.task,
            "complexity": complexity_data,
            "timestamp": datetime.utcnow().isoformat(),
            "result": f"Complexity analysis completed: cyclomatic_complexity={metrics.cyclomatic_complexity}, risk={metrics.risk_level:.2f}",
        }

        # キャッシュ保存
        cache.set(cache_key, result)

        return result

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze")
async def analyze_task(
    request: AnalysisRequest, token_data: dict = Depends(verify_token)
) -> dict[str, Any]:
    """タスク複雑度分析"""
    try:
        # キャッシュチェック
        cache_key = cache._generate_key(request.task, request.context)
        cached_result = cache.get(cache_key)
        if cached_result:
            return cached_result

        # 複雑度分析
        metrics = complexity_analyzer.analyze_task(request.task, request.context)
        trigger = consultation_system.auto_trigger
        decision = trigger.should_consult(request.task, request.context)

        result = {
            "complexity_level": decision.complexity_level.name,
            "should_consult": decision.should_consult,
            "confidence": decision.confidence,
            "reasons": decision.reasons,
            "metrics": {
                "cyclomatic_complexity": metrics.cyclomatic_complexity,
                "lines_of_code": metrics.lines_of_code,
                "risk_level": metrics.risk_level,
            },
        }

        # キャッシュに保存
        cache.set(cache_key, result)

        return result

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/consult")
async def run_consultation(
    request: ConsultationApiRequest,
    background_tasks: BackgroundTasks,
    token_data: dict = Depends(verify_token),
) -> dict[str, Any]:
    """協議実行"""
    consultation_id = str(uuid.uuid4())

    try:
        if request.async_mode:
            # 非同期実行
            background_tasks.add_task(execute_consultation_async, consultation_id, request)

            return {
                "consultation_id": consultation_id,
                "status": "processing",
                "message": "Consultation started in background",
                "webhook_url": request.webhook_url,
            }
        else:
            # 同期実行
            result = await execute_consultation(consultation_id, request)
            return result

    except Exception as e:
        logger.error(f"Consultation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def execute_consultation(
    consultation_id: str, request: ConsultationApiRequest
) -> dict[str, Any]:
    """協議を実行"""
    # LiveTaskを作成
    task = LiveTask(
        id=consultation_id,
        type=determine_task_type(request.task),
        description=request.task,
        context=request.context,
    )

    # 協議実行
    result = await live_system.process_live_task(task)

    response = {
        "consultation_id": consultation_id,
        "consensus": result.consensus,
        "confidence": result.confidence,
        "execution_time": result.execution_time,
        "claude_insights": result.claude_insights,
        "codex_analysis": result.codex_analysis,
        "timestamp": datetime.utcnow().isoformat(),
    }

    # Webhook通知
    if request.webhook_url:
        await send_webhook_notification(request.webhook_url, "consultation.completed", response)

    return response


async def execute_consultation_async(consultation_id: str, request: ConsultationApiRequest) -> None:
    """非同期で協議を実行"""
    try:
        await execute_consultation(consultation_id, request)
        logger.info(f"Async consultation {consultation_id} completed")
    except Exception as e:
        logger.error(f"Async consultation {consultation_id} failed: {e}")
        if request.webhook_url:
            await send_webhook_notification(
                request.webhook_url,
                "consultation.failed",
                {"consultation_id": consultation_id, "error": str(e)},
            )


@app.post("/api/batch")
async def batch_process(
    request: BatchRequest,
    background_tasks: BackgroundTasks,
    token_data: dict = Depends(verify_token),
) -> dict[str, Any]:
    """バッチ処理"""
    batch_id = str(uuid.uuid4())

    if request.parallel:
        # 並列処理
        background_tasks.add_task(execute_batch_parallel, batch_id, request)
    else:
        # 順次処理
        background_tasks.add_task(execute_batch_sequential, batch_id, request)

    return {
        "batch_id": batch_id,
        "status": "processing",
        "task_count": len(request.tasks),
        "mode": "parallel" if request.parallel else "sequential",
    }


async def execute_batch_parallel(batch_id: str, request: BatchRequest) -> None:
    """並列バッチ処理"""
    semaphore = asyncio.Semaphore(request.max_concurrent)

    async def process_with_limit(task):
        async with semaphore:
            return await execute_consultation(
                f"{batch_id}_{task.get('id', uuid.uuid4())}", ConsultationApiRequest(**task)
            )

    tasks = [process_with_limit(task) for task in request.tasks]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 結果をWebhookで通知
    await send_webhook_notification(
        None,  # 登録されたすべてのWebhookに送信
        "batch.completed",
        {
            "batch_id": batch_id,
            "results": [r if not isinstance(r, Exception) else {"error": str(r)} for r in results],
        },
    )


async def execute_batch_sequential(batch_id: str, request: BatchRequest) -> None:
    """順次バッチ処理"""
    results = []
    for i, task in enumerate(request.tasks):
        try:
            result = await execute_consultation(f"{batch_id}_{i}", ConsultationApiRequest(**task))
            results.append(result)
        except Exception as e:
            results.append({"error": str(e)})

    # 結果をWebhookで通知
    await send_webhook_notification(
        None, "batch.completed", {"batch_id": batch_id, "results": results}
    )


# ===========================================
# Webhookエンドポイント
# ===========================================


@app.post("/api/webhooks/register")
async def register_webhook(
    registration: WebhookRegistration, token_data: dict = Depends(verify_token)
) -> dict[str, Any]:
    """Webhook登録"""
    webhook_id = str(uuid.uuid4())
    webhook_registry[webhook_id] = {
        "url": registration.url,
        "events": registration.events,
        "secret": registration.secret or WEBHOOK_SECRET,
        "active": registration.active,
        "created_at": datetime.utcnow().isoformat(),
    }

    return {"webhook_id": webhook_id, "status": "registered", "events": registration.events}


@app.delete("/api/webhooks/{webhook_id}")
async def unregister_webhook(
    webhook_id: str, token_data: dict = Depends(verify_token)
) -> dict[str, str]:
    """Webhook登録解除"""
    if webhook_id not in webhook_registry:
        raise HTTPException(status_code=404, detail="Webhook not found")

    del webhook_registry[webhook_id]
    return {"status": "unregistered"}


@app.post("/api/webhooks/github")
async def github_webhook(
    request: Request, x_hub_signature: str | None = Header(None)
) -> dict[str, str]:
    """GitHub Webhook受信"""
    body = await request.body()

    # 署名検証
    if x_hub_signature:
        signature = x_hub_signature.split("=")[1]
        if not verify_webhook_signature(body, signature, WEBHOOK_SECRET):
            raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    event_type = request.headers.get("X-GitHub-Event", "unknown")

    # イベント処理
    if event_type == "pull_request":
        await handle_github_pr_event(payload)
    elif event_type == "push":
        await handle_github_push_event(payload)

    return {"status": "received"}


async def handle_github_pr_event(payload: dict[str, Any]) -> None:
    """GitHub PR イベント処理"""
    action = payload.get("action")
    pr = payload.get("pull_request", {})

    if action in ["opened", "synchronize"]:
        # 自動協議をトリガー
        task = f"Review PR #{pr.get('number')}: {pr.get('title')}"
        consultation_request = ConsultationApiRequest(
            task=task,
            mode="detailed",
            context={
                "pr_number": pr.get("number"),
                "files_changed": pr.get("changed_files", 0),
                "additions": pr.get("additions", 0),
                "deletions": pr.get("deletions", 0),
            },
            async_mode=True,
        )

        await execute_consultation_async(f"github_pr_{pr.get('number')}", consultation_request)


async def handle_github_push_event(payload: dict[str, Any]) -> None:
    """GitHub Push イベント処理"""
    commits = payload.get("commits", [])
    if len(commits) > 5:  # 大量のコミットがある場合
        # 複雑度分析をトリガー
        analysis_request = AnalysisRequest(
            task=f"Analyze {len(commits)} commits", context={"commit_count": len(commits)}
        )

        # バックグラウンドで分析（タスク参照を保持）
        task = asyncio.create_task(analyze_task(analysis_request, {}))
        # Store task reference to prevent garbage collection
        if not hasattr(handle_github_push_event, "_background_tasks"):
            handle_github_push_event._background_tasks = set()
        handle_github_push_event._background_tasks.add(task)
        task.add_done_callback(handle_github_push_event._background_tasks.discard)


# ===========================================
# WebSocket & SSE
# ===========================================


@app.get("/api/stream/consultations")
async def stream_consultations(token_data: dict = Depends(verify_token)) -> StreamingResponse:
    """Server-Sent Events for real-time updates"""

    async def event_generator():
        while True:
            # Get latest consultation status
            stats = consultation_system.get_stats()

            data = json.dumps(
                {
                    "type": "status_update",
                    "timestamp": datetime.utcnow().isoformat(),
                    "stats": stats,
                }
            )

            yield f"data: {data}\n\n"
            await asyncio.sleep(1)  # Update every second

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ===========================================
# ユーティリティ関数
# ===========================================


def determine_task_type(description: str) -> TaskType:
    """タスクタイプを判定"""
    lower = description.lower()
    if "debug" in lower or "bug" in lower:
        return TaskType.DEBUGGING
    elif "review" in lower:
        return TaskType.CODE_REVIEW
    elif "optimize" in lower:
        return TaskType.OPTIMIZATION
    elif "test" in lower:
        return TaskType.TESTING
    elif "document" in lower:
        return TaskType.DOCUMENTATION
    elif "architect" in lower or "design" in lower:
        return TaskType.ARCHITECTURE
    else:
        return TaskType.CODE_GENERATION


async def send_webhook_notification(url: str | None, event: str, data: dict[str, Any]) -> None:
    """Webhook通知送信"""
    webhooks_to_notify = []

    if url:
        # 特定のURLに送信
        webhooks_to_notify.append({"url": url, "secret": WEBHOOK_SECRET})
    else:
        # 登録されたWebhookに送信
        for _webhook_id, webhook in webhook_registry.items():
            if webhook["active"] and event in webhook["events"]:
                webhooks_to_notify.append(webhook)

    async with httpx.AsyncClient() as client:
        for webhook in webhooks_to_notify:
            try:
                payload = json.dumps(
                    {"event": event, "data": data, "timestamp": datetime.utcnow().isoformat()}
                )

                signature = hmac.new(
                    webhook["secret"].encode(), payload.encode(), hashlib.sha256
                ).hexdigest()

                headers = {
                    "Content-Type": "application/json",
                    "X-Consultation-Event": event,
                    "X-Consultation-Signature": signature,
                }

                response = await client.post(
                    webhook["url"], content=payload, headers=headers, timeout=10
                )

                if response.status_code >= 400:
                    logger.error(f"Webhook delivery failed: {response.status_code}")

            except Exception as e:
                logger.error(f"Failed to send webhook: {e}")


# ===========================================
# メイン関数
# ===========================================


def run_api_server(host: str | None = None, port: int = 8002) -> None:
    """APIサーバー起動

    Args:
        host: バインドするホスト（デフォルト: 127.0.0.1、環境変数CONSULTATION_API_HOSTで変更可）
        port: ポート番号（デフォルト: 8002）
    """
    # 環境変数SERVICE_PORTを最優先、次にCONSULTATION_API_PORT、最後にデフォルト
    port = int(os.getenv("SERVICE_PORT", os.getenv("CONSULTATION_API_PORT", port)))

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    if host is None:
        host = os.getenv("CONSULTATION_API_HOST", "127.0.0.1")
    uvicorn.run(app, host=host, port=port, log_level="info", reload=False)


if __name__ == "__main__":
    run_api_server()

#!/usr/bin/env python3
"""
REST API Server for UnifiedFailureDatabase

FastAPI-based REST API providing:
- Failure CRUD operations
- Advanced search with filters
- Similar failure discovery
- ML-based clustering and classification
- Statistics and analytics
"""

import json
import logging
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Query, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError

from .alert_manager import (
    Alert,
    AlertManager,
    AlertRule,
)
from .anomaly_detector import AnomalyDetector
from .export_manager import ExportManager
from .failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
    get_database,
)
from .ml_classifier import FailurePatternClassifier
from .search_engine import SearchQuery, UnifiedSearchEngine
from .trend_predictor import TrendPredictor
from .websocket_manager import ConnectionManager, WebSocketManager

logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="UnifiedFailureDatabase API",
    description="Unified failure tracking and analysis across KAIROS, RCA-Kaizen, and PDCA Guardian",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
_database: UnifiedFailureDatabase | None = None
_search_engine: UnifiedSearchEngine | None = None
_classifier: FailurePatternClassifier | None = None
_connection_manager: ConnectionManager | None = None
_websocket_manager: WebSocketManager | None = None
_alert_manager: AlertManager | None = None


def get_db() -> UnifiedFailureDatabase:
    """Get database instance"""
    global _database
    if _database is None:
        _database = get_database()
    return _database


def get_search() -> UnifiedSearchEngine:
    """Get search engine instance"""
    global _search_engine
    if _search_engine is None:
        _search_engine = UnifiedSearchEngine(get_db())
    return _search_engine


def get_classifier() -> FailurePatternClassifier:
    """Get classifier instance"""
    global _classifier
    if _classifier is None:
        _classifier = FailurePatternClassifier(get_db())
        # Auto-fit if enough samples
        try:
            result = _classifier.fit()
            if result["status"] == "success":
                logger.info(f"Classifier fitted: {result}")
        except Exception as e:
            logger.warning(f"Failed to auto-fit classifier: {e}")
    return _classifier


def get_connection_manager() -> ConnectionManager:
    """Get connection manager instance"""
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = ConnectionManager()
    return _connection_manager


def get_websocket_manager() -> WebSocketManager:
    """Get WebSocket manager instance"""
    global _websocket_manager
    if _websocket_manager is None:
        _websocket_manager = WebSocketManager(
            database=get_db(),
            connection_manager=get_connection_manager(),
        )
    return _websocket_manager


def get_alert_manager() -> AlertManager:
    """Get AlertManager instance"""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager(get_db())
        logger.info("AlertManager initialized")
    return _alert_manager


# ============================================
# Pydantic Models
# ============================================


class FailureCreate(BaseModel):
    """失敗作成リクエスト"""

    source_system: str = Field(..., description="ソースシステム (KAIROS/RCA_KAIZEN/PDCA_GUARDIAN)")
    failure_type: str = Field(..., description="失敗タイプ")
    description: str = Field(..., description="失敗の説明")
    severity: str = Field(default="MEDIUM", description="重要度 (LOW/MEDIUM/HIGH/CRITICAL)")
    context: dict[str, Any] = Field(default_factory=dict, description="追加コンテキスト")
    tags: list[str] = Field(default_factory=list, description="タグリスト")


class FailureUpdate(BaseModel):
    """失敗更新リクエスト"""

    resolution_status: str | None = Field(None, description="解決状態")
    resolution_notes: str | None = Field(None, description="解決メモ")
    tags: list[str] | None = Field(None, description="タグ更新")


class FailureResponse(BaseModel):
    """失敗レスポンス"""

    id: str
    source: str
    failure_type: str
    description: str
    severity: str
    resolution_status: str
    timestamp: str
    resolved_at: str | None
    resolution_notes: str | None
    context: dict[str, Any]
    tags: list[str]


class SearchRequest(BaseModel):
    """検索リクエスト"""

    text: str | None = Field(None, description="全文検索テキスト")
    source: str | None = Field(None, description="ソースシステムフィルタ")
    failure_type: str | None = Field(None, description="失敗タイプフィルタ")
    severity: str | None = Field(None, description="重要度フィルタ")
    resolution_status: str | None = Field(None, description="解決状態フィルタ")
    tags: list[str] | None = Field(None, description="タグフィルタ")
    operator: str = Field(default="AND", description="演算子 (AND/OR)")
    min_score: float = Field(default=0.0, description="最小スコア")
    limit: int = Field(default=10, description="最大結果数")


class SearchResultResponse(BaseModel):
    """検索結果レスポンス"""

    entry: FailureResponse
    score: float
    matched_fields: list[str]
    highlights: dict[str, str]


class StatisticsResponse(BaseModel):
    """統計情報レスポンス"""

    total_failures: int
    by_source: dict[str, int]
    by_severity: dict[str, int]
    by_resolution_status: dict[str, int]
    by_failure_type: dict[str, int]
    top_failure_types: dict[str, int]
    recent_failures: int  # Last 24 hours


class ClusterSummaryResponse(BaseModel):
    """クラスタサマリーレスポンス"""

    cluster_id: int
    size: int
    common_keywords: list[str]
    suggested_tags: list[str]
    representative_failure: dict[str, Any] | None


# ============================================
# Alert System Models
# ============================================


class AlertRuleCreate(BaseModel):
    """アラートルール作成リクエスト"""

    name: str = Field(..., description="ルール名")
    description: str = Field(..., description="ルール説明")
    sources: list[str] | None = Field(None, description="ソースシステムフィルタ")
    severities: list[str] | None = Field(None, description="重要度フィルタ")
    failure_types: list[str] | None = Field(None, description="失敗タイプフィルタ")
    tag_patterns: list[str] | None = Field(None, description="タグパターン")
    channels: list[str] = Field(default_factory=list, description="送信先チャネル")
    priority: int = Field(default=0, description="優先度")
    enabled: bool = Field(default=True, description="有効/無効")
    cooldown_seconds: int | None = Field(None, description="クールダウン時間（秒）")


class AlertRuleUpdate(BaseModel):
    """アラートルール更新リクエスト"""

    name: str | None = Field(None, description="ルール名")
    description: str | None = Field(None, description="ルール説明")
    sources: list[str] | None = Field(None, description="ソースシステムフィルタ")
    severities: list[str] | None = Field(None, description="重要度フィルタ")
    failure_types: list[str] | None = Field(None, description="失敗タイプフィルタ")
    tag_patterns: list[str] | None = Field(None, description="タグパターン")
    channels: list[str] | None = Field(None, description="送信先チャネル")
    priority: int | None = Field(None, description="優先度")
    enabled: bool | None = Field(None, description="有効/無効")
    cooldown_seconds: int | None = Field(None, description="クールダウン時間（秒）")


class AlertRuleResponse(BaseModel):
    """アラートルールレスポンス"""

    id: str
    name: str
    description: str
    sources: list[str] | None
    severities: list[str] | None
    failure_types: list[str] | None
    tag_patterns: list[str] | None
    channels: list[str]
    priority: int
    enabled: bool
    cooldown_seconds: int | None


class AlertHistoryResponse(BaseModel):
    """アラート履歴レスポンス"""

    failure_id: str
    rule_id: str
    channels: list[str]
    timestamp: str
    results: list[dict[str, Any]]


class AlertStatisticsResponse(BaseModel):
    """アラート統計レスポンス"""

    total_alerts_sent: int
    success_rate: float
    by_channel: dict[str, int]
    by_severity: dict[str, int]
    recent_alerts: int


class ChannelConfigResponse(BaseModel):
    """チャネル設定レスポンス"""

    name: str
    type: str
    enabled: bool
    config: dict[str, Any]


class TestAlertRequest(BaseModel):
    """テストアラートリクエスト"""

    channel: str = Field(..., description="送信先チャネル")
    message: str = Field(
        default="Test alert from UnifiedFailureDatabase", description="テストメッセージ"
    )


# ============================================
# Helper Functions
# ============================================


def _entry_to_response(entry: UnifiedFailureEntry) -> FailureResponse:
    """Convert UnifiedFailureEntry to FailureResponse"""
    return FailureResponse(
        id=entry.id,
        source=entry.source.value,
        failure_type=entry.failure_type,
        description=entry.description,
        severity=entry.severity.value,
        resolution_status=entry.resolution_status.value,
        timestamp=entry.timestamp,  # Already a string (ISO format)
        resolved_at=entry.resolved_at,  # Already a string or None
        resolution_notes=getattr(
            entry, "resolution_details", None
        ),  # Map resolution_details to resolution_notes
        context=entry.context,
        tags=entry.tags,
    )


def _parse_source_system(source: str) -> SourceSystem:
    """Parse source system string"""
    try:
        return SourceSystem[source.upper()]
    except KeyError:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid source system: {source}. Must be one of: KAIROS, RCA_KAIZEN, PDCA_GUARDIAN",
        )


def _parse_severity(severity: str) -> FailureSeverity:
    """Parse severity string"""
    try:
        return FailureSeverity[severity.upper()]
    except KeyError:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid severity: {severity}. Must be one of: LOW, MEDIUM, HIGH, CRITICAL",
        )


def _parse_resolution_status(status: str) -> ResolutionStatus:
    """Parse resolution status string"""
    try:
        return ResolutionStatus[status.upper()]
    except KeyError:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid resolution status: {status}. Must be one of: UNRESOLVED, IN_PROGRESS, RESOLVED, WONT_FIX",
        )


def _rule_to_response(rule: AlertRule) -> AlertRuleResponse:
    """Convert AlertRule to AlertRuleResponse"""
    return AlertRuleResponse(
        id=rule.id,
        name=rule.name,
        description=rule.description,
        sources=[s.value.upper() if s else None for s in rule.sources] if rule.sources else None,
        severities=[s.value.upper() if s else None for s in rule.severities]
        if rule.severities
        else None,
        failure_types=rule.failure_types,
        tag_patterns=rule.tag_patterns,
        channels=rule.channels,
        priority=rule.priority,
        enabled=rule.enabled,
        cooldown_seconds=rule.cooldown_seconds,
    )


# ============================================
# API Endpoints
# ============================================


@app.get("/")
async def root() -> dict[str, Any]:
    """Root endpoint"""
    return {
        "name": "UnifiedFailureDatabase API",
        "version": "1.0.0",
        "endpoints": [
            "GET /api/failures - List/search failures",
            "POST /api/failures - Create failure",
            "GET /api/failures/{failure_id} - Get failure",
            "PUT /api/failures/{failure_id} - Update failure",
            "POST /api/search - Advanced search",
            "GET /api/similar/{failure_id} - Find similar failures",
            "GET /api/statistics - Get statistics",
            "GET /api/clusters - Get ML clusters",
            "POST /api/clusters/fit - Train classifier",
            "POST /api/clusters/predict/{failure_id} - Classify failure",
            "GET /api/alerts/rules - List alert rules",
            "POST /api/alerts/rules - Create alert rule",
            "PUT /api/alerts/rules/{rule_id} - Update alert rule",
            "DELETE /api/alerts/rules/{rule_id} - Delete alert rule",
            "PATCH /api/alerts/rules/{rule_id}/toggle - Toggle alert rule",
            "GET /api/alerts/history - Get alert history",
            "GET /api/alerts/statistics - Get alert statistics",
            "POST /api/alerts/test - Send test alert",
        ],
    }


@app.get("/health")
async def health() -> dict[str, Any]:
    """Health check"""
    db = get_db()
    db.query_failures(limit=1)

    return {
        "status": "healthy",
        "database": "connected",
        "total_failures": len(db.query_failures()),
    }


@app.post("/api/failures", response_model=FailureResponse)
async def create_failure(payload: dict = Body(...)) -> FailureResponse:
    """
    失敗を記録

    Args:
        payload: リクエストボディ

    Returns:
        FailureResponse: 作成された失敗
    """
    raw_payload = dict(payload)
    via_alias = False

    if "source_system" not in raw_payload and "source" in raw_payload:
        raw_payload["source_system"] = raw_payload.pop("source")
        via_alias = True

    try:
        failure = FailureCreate(**raw_payload)
    except ValidationError as err:
        raise HTTPException(status_code=422, detail=err.errors()) from err

    db = get_db()

    try:
        source_system = _parse_source_system(failure.source_system)
    except HTTPException as exc:
        if via_alias:
            raise HTTPException(status_code=422, detail=exc.detail)
        raise HTTPException(status_code=400, detail=exc.detail)
    severity = _parse_severity(failure.severity)

    failure_id = db.record_failure(
        source_system=source_system,
        failure_type=failure.failure_type,
        description=failure.description,
        severity=severity,
        context=failure.context,
        tags=failure.tags,
    )

    # Get created failure
    entry = db.get_failure(failure_id)
    if not entry:
        raise HTTPException(status_code=500, detail="Failed to create failure")

    # Rebuild search index
    search = get_search()
    search.rebuild_index()

    # Notify WebSocket clients
    ws_manager = get_websocket_manager()
    import asyncio

    # Store task reference to prevent garbage collection (RUF006 fix)
    task = asyncio.create_task(ws_manager.notify_new_failure(entry))
    if not hasattr(create_failure, "_notification_tasks"):
        create_failure._notification_tasks = set()
    create_failure._notification_tasks.add(task)
    task.add_done_callback(create_failure._notification_tasks.discard)

    logger.info(f"Created failure: {failure_id}")

    return _entry_to_response(entry)


@app.get("/api/failures/{failure_id}", response_model=FailureResponse)
async def get_failure(failure_id: str) -> FailureResponse:
    """
    失敗を取得

    Args:
        failure_id: 失敗ID

    Returns:
        FailureResponse: 失敗データ
    """
    db = get_db()
    entry = db.get_failure(failure_id)

    if not entry:
        raise HTTPException(status_code=404, detail=f"Failure {failure_id} not found")

    return _entry_to_response(entry)


@app.put("/api/failures/{failure_id}", response_model=FailureResponse)
async def update_failure(failure_id: str, update: FailureUpdate) -> FailureResponse:
    """
    失敗を更新

    Args:
        failure_id: 失敗ID
        update: 更新データ

    Returns:
        FailureResponse: 更新された失敗
    """
    db = get_db()
    entry = db.get_failure(failure_id)

    if not entry:
        raise HTTPException(status_code=404, detail=f"Failure {failure_id} not found")

    # Update resolution
    if update.resolution_status:
        resolution_status = _parse_resolution_status(update.resolution_status)
        db.update_resolution_status(
            failure_id=failure_id,
            status=resolution_status,
            resolution_details=update.resolution_notes,
        )

        # Notify WebSocket clients if resolved
        if resolution_status == ResolutionStatus.RESOLVED:
            ws_manager = get_websocket_manager()
            import asyncio

            # Store task reference to prevent garbage collection (RUF006 fix)
            task = asyncio.create_task(ws_manager.notify_failure_resolved(failure_id))
            if not hasattr(update_failure, "_notification_tasks"):
                update_failure._notification_tasks = set()
            update_failure._notification_tasks.add(task)
            task.add_done_callback(update_failure._notification_tasks.discard)

    # Update tags
    if update.tags is not None:
        # Directly update tags in the entry
        entry.tags = update.tags
        entry.updated_at = datetime.now().isoformat()
        # Save to database (private method access needed)
        db._save_database()

    # Get updated failure
    updated_entry = db.get_failure(failure_id)
    if not updated_entry:
        raise HTTPException(status_code=500, detail="Failed to update failure")

    logger.info(f"Updated failure: {failure_id}")

    return _entry_to_response(updated_entry)


@app.get("/api/failures", response_model=list[FailureResponse])
async def list_failures(
    source: str | None = Query(None, description="ソースシステムフィルタ"),
    failure_type: str | None = Query(None, description="失敗タイプフィルタ"),
    severity: str | None = Query(None, description="重要度フィルタ"),
    resolution_status: str | None = Query(None, description="解決状態フィルタ"),
    limit: int = Query(10, description="最大結果数"),
) -> list[FailureResponse]:
    """
    失敗を一覧表示

    Args:
        source: ソースシステムフィルタ
        failure_type: 失敗タイプフィルタ
        severity: 重要度フィルタ
        resolution_status: 解決状態フィルタ
        limit: 最大結果数

    Returns:
        List[FailureResponse]: 失敗リスト
    """
    db = get_db()

    source_system = _parse_source_system(source) if source else None
    severity_enum = _parse_severity(severity) if severity else None
    resolution_status_enum = (
        _parse_resolution_status(resolution_status) if resolution_status else None
    )

    entries = db.query_failures(
        source=source_system,
        failure_type=failure_type,
        severity=severity_enum,
        resolution_status=resolution_status_enum,
        limit=limit,
    )

    return [_entry_to_response(entry) for entry in entries]


@app.post("/api/search", response_model=list[SearchResultResponse])
async def search_failures(request: SearchRequest) -> list[SearchResultResponse]:
    """
    高度な検索

    Args:
        request: 検索リクエスト

    Returns:
        List[SearchResultResponse]: 検索結果
    """
    search = get_search()

    source_system = _parse_source_system(request.source) if request.source else None
    severity = _parse_severity(request.severity) if request.severity else None
    resolution_status = (
        _parse_resolution_status(request.resolution_status) if request.resolution_status else None
    )

    query = SearchQuery(
        text=request.text,
        source=source_system,
        failure_type=request.failure_type,
        severity=severity,
        resolution_status=resolution_status,
        tags=request.tags,
        operator=request.operator,
        min_score=request.min_score,
    )

    results = search.search(query, limit=request.limit)

    return [
        SearchResultResponse(
            entry=_entry_to_response(result.entry),
            score=result.score,
            matched_fields=result.matched_fields,
            highlights=result.highlights,
        )
        for result in results
    ]


@app.get("/api/similar/{failure_id}", response_model=list[SearchResultResponse])
async def find_similar_failures(
    failure_id: str,
    top_n: int = Query(5, description="返す類似失敗の数"),
    min_similarity: float = Query(0.3, description="最小類似度スコア"),
) -> list[SearchResultResponse]:
    """
    類似失敗を検索

    Args:
        failure_id: 基準となる失敗ID
        top_n: 返す類似失敗の最大数
        min_similarity: 最小類似度スコア

    Returns:
        List[SearchResultResponse]: 類似失敗リスト
    """
    db = get_db()
    entry = db.get_failure(failure_id)

    if not entry:
        raise HTTPException(status_code=404, detail=f"Failure {failure_id} not found")

    search = get_search()
    results = search.find_similar(failure_id, top_n=top_n, min_similarity=min_similarity)

    return [
        SearchResultResponse(
            entry=_entry_to_response(result.entry),
            score=result.score,
            matched_fields=result.matched_fields,
            highlights=result.highlights,
        )
        for result in results
    ]


@app.get("/api/statistics", response_model=StatisticsResponse)
async def get_statistics() -> StatisticsResponse:
    """
    統計情報を取得

    Returns:
        StatisticsResponse: 統計情報
    """
    db = get_db()
    stats = db.get_statistics()

    # Recent failures (last 24 hours)
    now = datetime.now()
    recent_start = now - timedelta(days=1)
    recent_failures = db.query_failures(start_time=recent_start)

    top_types = stats.get("top_failure_types", {})

    return StatisticsResponse(
        total_failures=stats.get("total_failures", 0),
        by_source=stats.get("by_source", {}),
        by_severity=stats.get("by_severity", {}),
        by_resolution_status=stats.get("by_status", {}),
        by_failure_type=top_types,
        top_failure_types=top_types,
        recent_failures=len(recent_failures),
    )


@app.get("/api/anomalies")
async def get_anomaly_insights(
    days: int = Query(7, ge=1, le=90, description="分析対象期間（日数）"),
    min_confidence: float = Query(
        0.0, ge=0.0, le=1.0, description="異常と判定する最小信頼度 (0.0-1.0)"
    ),
) -> dict[str, Any]:
    """
    異常検出結果を取得

    Returns:
        異常リストとサマリー
    """
    database = get_db()
    detector = AnomalyDetector(
        database,
        contamination=0.15,
        n_estimators=50,
        min_samples=10,
    )

    fit_result = detector.fit(lookback_days=max(30, days * 2))
    if fit_result.get("status") not in {"success", "cached"}:
        # フォールバック: 重要度が高い失敗を疑似的な異常として返す
        fallback_failures = database.query_failures(limit=10)
        critical = [
            failure
            for failure in fallback_failures
            if failure.severity in {FailureSeverity.HIGH, FailureSeverity.CRITICAL}
        ]
        anomalies = [
            {
                "failure_id": failure.id,
                "anomaly_score": -1.0,
                "is_anomaly": True,
                "confidence": 0.8 if failure.severity == FailureSeverity.CRITICAL else 0.6,
                "anomaly_reasons": ["High severity failure"],
                "similar_normal_failures": [],
            }
            for failure in critical or fallback_failures[:5]
        ]

        total_analyzed = len(fallback_failures)
        summary = {
            "status": fit_result.get("status", "unavailable"),
            "total_analyzed": total_analyzed,
            "anomalies_detected": len(anomalies),
            "anomaly_rate": (len(anomalies) / total_analyzed) if total_analyzed else 0.0,
            "by_source": {},
            "by_severity": {},
            "by_type": {},
            "avg_anomaly_score": -1.0 if anomalies else 0.0,
            "model": fit_result,
        }

        return {"anomalies": anomalies, "summary": summary}

    anomalies, stats = detector.analyze_recent_anomalies(
        days=days,
        min_confidence=min_confidence,
    )

    if not anomalies:
        # 信頼度によるフィルタで空になった場合はスコア順で上位を返す
        start_time = datetime.now() - timedelta(days=days)
        candidate_failures = database.query_failures(start_time=start_time)

        scored_results = []
        for failure in candidate_failures:
            result = detector.predict(failure.id)
            if result is not None:
                scored_results.append(result)

        scored_results.sort(key=lambda r: r.anomaly_score)
        anomalies = scored_results[: max(1, min(5, len(scored_results)))]

        stats_dict = asdict(stats)
        total_analyzed = stats_dict.get("total_analyzed", len(candidate_failures))
        stats_dict["anomalies_detected"] = len(anomalies)
        stats_dict["anomaly_rate"] = (
            len(anomalies) / total_analyzed if total_analyzed else 0.0
        )
    else:
        stats_dict = asdict(stats)

    summary = {
        **stats_dict,
        "status": fit_result.get("status", "success"),
        "model": {k: v for k, v in fit_result.items() if k != "status"},
    }

    return {
        "anomalies": [asdict(anomaly) for anomaly in anomalies],
        "summary": summary,
    }


@app.get("/api/export/csv")
async def export_failures_csv(
    limit: int = Query(20, ge=1, le=1000, description="エクスポートする最大件数"),
    include_context: bool = Query(False, description="コンテキスト情報を含めるかどうか"),
) -> Response:
    """
    失敗データをCSV形式でエクスポート
    """
    db = get_db()
    manager = ExportManager(db)
    failures = db.query_failures(limit=limit)

    csv_content = manager.export_to_csv(failures, include_context=include_context)
    return Response(content=csv_content, media_type="text/csv; charset=utf-8")


@app.get("/api/export/json")
async def export_failures_json(
    limit: int = Query(20, ge=1, le=1000, description="エクスポートする最大件数"),
) -> dict[str, Any]:
    """
    失敗データをJSON形式でエクスポート
    """
    db = get_db()
    manager = ExportManager(db)
    failures = db.query_failures(limit=limit)

    json_content = manager.export_to_json(failures)
    return json.loads(json_content)


@app.get("/api/export/markdown")
async def export_failures_markdown(
    limit: int = Query(20, ge=1, le=1000, description="エクスポートする最大件数"),
    title: str = Query("Failure Report", description="レポートタイトル"),
) -> Response:
    """
    失敗データをMarkdown形式でエクスポート
    """
    db = get_db()
    manager = ExportManager(db)
    failures = db.query_failures(limit=limit)

    markdown_content = manager.export_to_markdown(failures, title=title)
    return Response(content=markdown_content, media_type="text/markdown; charset=utf-8")


@app.get("/api/trends/analysis")
async def get_trend_analysis(
    source: str | None = Query(None, description="ソースシステムフィルタ"),
    severity: str | None = Query(None, description="重要度フィルタ"),
) -> dict[str, Any]:
    """
    トレンド分析結果を取得
    """
    db = get_db()
    predictor = TrendPredictor(db)

    source_enum = _parse_source_system(source) if source else None
    severity_enum = _parse_severity(severity) if severity else None

    analysis = predictor.analyze_trend(source=source_enum, severity=severity_enum)

    return {
        "trend_direction": analysis.trend_direction,
        "slope": analysis.slope,
        "confidence": analysis.confidence,
        "r_squared": analysis.r_squared,
        "p_value": analysis.p_value,
        "daily_change_rate": analysis.daily_change_rate,
    }


@app.get("/api/trends/forecast")
async def get_trend_forecast(
    days_ahead: int = Query(7, ge=1, le=30, description="予測する日数"),
    source: str | None = Query(None, description="ソースシステムフィルタ"),
    severity: str | None = Query(None, description="重要度フィルタ"),
) -> list[dict[str, Any]]:
    """
    失敗数の予測を取得
    """
    db = get_db()
    predictor = TrendPredictor(db)

    source_enum = _parse_source_system(source) if source else None
    severity_enum = _parse_severity(severity) if severity else None

    forecasts = predictor.forecast(
        days_ahead=days_ahead,
        source=source_enum,
        severity=severity_enum,
    )

    if not forecasts:
        # フォールバック: 現状の平均値を一定として返す
        total_failures = len(db.query_failures())
        avg_per_day = total_failures / max(1, predictor.lookback_days)
        base_date = datetime.now()
        return [
            {
                "date": (base_date + timedelta(days=day + 1)).isoformat(),
                "predicted_failures": max(0.0, avg_per_day),
                "lower_bound": max(0.0, avg_per_day * 0.8),
                "upper_bound": avg_per_day * 1.2,
                "confidence": 0.5,
            }
            for day in range(days_ahead)
        ]

    return [
        {
            "date": forecast.date.isoformat(),
            "predicted_failures": forecast.predicted_failures,
            "lower_bound": forecast.lower_bound,
            "upper_bound": forecast.upper_bound,
            "confidence": forecast.confidence,
        }
        for forecast in forecasts
    ]


@app.get("/api/trends/patterns")
async def get_trend_patterns(
    source: str | None = Query(None, description="ソースシステムフィルタ"),
    severity: str | None = Query(None, description="重要度フィルタ"),
) -> dict[str, Any]:
    """
    周期的パターンを取得
    """
    db = get_db()
    predictor = TrendPredictor(db)

    source_enum = _parse_source_system(source) if source else None
    severity_enum = _parse_severity(severity) if severity else None

    patterns = predictor.detect_patterns(source=source_enum, severity=severity_enum)
    return {
        "has_weekly_pattern": bool(patterns.has_weekly_pattern),
        "weekly_peak_day": patterns.weekly_peak_day,
        "has_daily_pattern": bool(patterns.has_daily_pattern),
        "daily_peak_hour": int(patterns.daily_peak_hour)
        if patterns.daily_peak_hour is not None
        else None,
        "pattern_strength": float(patterns.pattern_strength),
    }


@app.get("/api/clusters", response_model=list[ClusterSummaryResponse])
async def get_clusters() -> list[ClusterSummaryResponse]:
    """
    MLクラスタ情報を取得

    Returns:
        List[ClusterSummaryResponse]: クラスタリスト
    """
    classifier = get_classifier()

    if not classifier.clusters:
        raise HTTPException(
            status_code=400, detail="Classifier not trained. Call POST /api/clusters/fit first."
        )

    summaries = classifier.get_all_cluster_summaries()

    return [
        ClusterSummaryResponse(
            cluster_id=summary["cluster_id"],
            size=summary["size"],
            common_keywords=summary["common_keywords"],
            suggested_tags=summary["suggested_tags"],
            representative_failure=summary["representative_failure"],
        )
        for summary in summaries
    ]


@app.post("/api/clusters/fit")
async def train_classifier(
    min_samples: int = Query(10, description="最小サンプル数"),
) -> dict[str, Any]:
    """
    分類器を学習

    Args:
        min_samples: 最小サンプル数

    Returns:
        Dict: 学習結果
    """
    classifier = get_classifier()
    result = classifier.fit(min_samples=min_samples)

    if result["status"] == "insufficient_samples":
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient samples: {result['sample_count']} < {result['min_samples']}",
        )

    if result["status"] == "error":
        raise HTTPException(
            status_code=500, detail=f"Failed to train classifier: {result.get('error')}"
        )

    logger.info(f"Classifier trained: {result}")

    return result


@app.post("/api/clusters/predict/{failure_id}")
async def classify_failure(failure_id: str) -> dict[str, Any]:
    """
    失敗を分類

    Args:
        failure_id: 失敗ID

    Returns:
        Dict: 分類結果
    """
    db = get_db()
    entry = db.get_failure(failure_id)

    if not entry:
        raise HTTPException(status_code=404, detail=f"Failure {failure_id} not found")

    classifier = get_classifier()
    result = classifier.predict(failure_id)

    if not result:
        raise HTTPException(
            status_code=400, detail="Classifier not trained. Call POST /api/clusters/fit first."
        )

    return {
        "failure_id": result.failure_id,
        "cluster_id": result.cluster_id,
        "confidence": result.confidence,
        "similar_failures": result.similar_failures,
        "suggested_tags": result.suggested_tags,
    }


# ============================================
# Alert System Endpoints
# ============================================


@app.get("/api/alerts/rules", response_model=list[AlertRuleResponse])
async def list_alert_rules() -> list[AlertRuleResponse]:
    """
    アラートルール一覧取得

    Returns:
        List[AlertRuleResponse]: アラートルールリスト
    """
    alert_manager = get_alert_manager()
    rules = alert_manager.get_rules()

    return [_rule_to_response(rule) for rule in rules]


@app.post("/api/alerts/rules", response_model=AlertRuleResponse)
async def create_alert_rule(rule_create: AlertRuleCreate) -> AlertRuleResponse:
    """
    アラートルール作成

    Args:
        rule_create: アラートルール作成データ

    Returns:
        AlertRuleResponse: 作成されたアラートルール
    """
    from uuid import uuid4

    alert_manager = get_alert_manager()

    # Parse sources
    sources = None
    if rule_create.sources:
        try:
            sources = [SourceSystem[s.upper()] for s in rule_create.sources]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid source system: {e}")

    # Parse severities
    severities = None
    if rule_create.severities:
        try:
            severities = [FailureSeverity[s.upper()] for s in rule_create.severities]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid severity: {e}")

    # Create rule
    rule = AlertRule(
        id=str(uuid4()),
        name=rule_create.name,
        description=rule_create.description,
        sources=sources,
        severities=severities,
        failure_types=rule_create.failure_types,
        tag_patterns=rule_create.tag_patterns,
        channels=rule_create.channels,
        priority=rule_create.priority,
        enabled=rule_create.enabled,
        cooldown_seconds=rule_create.cooldown_seconds,
    )

    alert_manager.add_rule(rule)

    logger.info(f"Created alert rule: {rule.id}")

    return _rule_to_response(rule)


@app.put("/api/alerts/rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(rule_id: str, rule_update: AlertRuleUpdate) -> AlertRuleResponse:
    """
    アラートルール更新

    Args:
        rule_id: ルールID
        rule_update: 更新データ

    Returns:
        AlertRuleResponse: 更新されたアラートルール
    """
    alert_manager = get_alert_manager()

    # Find rule
    rule = None
    for r in alert_manager.rules:
        if r.id == rule_id:
            rule = r
            break

    if not rule:
        raise HTTPException(status_code=404, detail=f"Alert rule {rule_id} not found")

    # Update fields
    if rule_update.name is not None:
        rule.name = rule_update.name
    if rule_update.description is not None:
        rule.description = rule_update.description
    if rule_update.sources is not None:
        try:
            rule.sources = [SourceSystem[s.upper()] for s in rule_update.sources]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid source system: {e}")
    if rule_update.severities is not None:
        try:
            rule.severities = [FailureSeverity[s.upper()] for s in rule_update.severities]
        except KeyError as e:
            raise HTTPException(status_code=400, detail=f"Invalid severity: {e}")
    if rule_update.failure_types is not None:
        rule.failure_types = rule_update.failure_types
    if rule_update.tag_patterns is not None:
        rule.tag_patterns = rule_update.tag_patterns
    if rule_update.channels is not None:
        rule.channels = rule_update.channels
    if rule_update.priority is not None:
        rule.priority = rule_update.priority
    if rule_update.enabled is not None:
        rule.enabled = rule_update.enabled
    if rule_update.cooldown_seconds is not None:
        rule.cooldown_seconds = rule_update.cooldown_seconds

    logger.info(f"Updated alert rule: {rule_id}")

    return _rule_to_response(rule)


@app.delete("/api/alerts/rules/{rule_id}")
async def delete_alert_rule(rule_id: str) -> dict[str, Any]:
    """
    アラートルール削除

    Args:
        rule_id: ルールID

    Returns:
        Dict: 削除結果
    """
    alert_manager = get_alert_manager()

    success = alert_manager.remove_rule(rule_id)

    if not success:
        raise HTTPException(status_code=404, detail=f"Alert rule {rule_id} not found")

    logger.info(f"Deleted alert rule: {rule_id}")

    return {"message": "Alert rule deleted successfully", "rule_id": rule_id}


@app.patch("/api/alerts/rules/{rule_id}/toggle")
async def toggle_alert_rule(rule_id: str) -> AlertRuleResponse:
    """
    アラートルール有効/無効切り替え

    Args:
        rule_id: ルールID

    Returns:
        AlertRuleResponse: 更新されたアラートルール
    """
    alert_manager = get_alert_manager()

    # Find rule
    rule = None
    for r in alert_manager.rules:
        if r.id == rule_id:
            rule = r
            break

    if not rule:
        raise HTTPException(status_code=404, detail=f"Alert rule {rule_id} not found")

    # Toggle enabled
    rule.enabled = not rule.enabled

    logger.info(f"Toggled alert rule {rule_id}: enabled={rule.enabled}")

    return _rule_to_response(rule)


@app.get("/api/alerts/history", response_model=list[AlertHistoryResponse])
async def get_alert_history(
    limit: int = Query(100, description="最大結果数"),
    failure_id: str | None = Query(None, description="失敗IDフィルタ"),
) -> list[AlertHistoryResponse]:
    """
    アラート履歴取得

    Args:
        limit: 最大結果数
        failure_id: 失敗IDフィルタ

    Returns:
        List[AlertHistoryResponse]: アラート履歴リスト
    """
    alert_manager = get_alert_manager()

    # Get history using the correct method
    history = alert_manager.get_history(limit=limit)

    # Filter by failure_id if provided
    if failure_id:
        history = [h for h in history if h.failure_id == failure_id]

    # Group by failure_id and rule_id for aggregation
    # Convert AlertHistoryEntry objects to API response format
    grouped_history = {}
    for entry in history:
        key = (entry.failure_id, entry.rule_id)
        if key not in grouped_history:
            grouped_history[key] = {
                "failure_id": entry.failure_id,
                "rule_id": entry.rule_id,
                "channels": [],
                "timestamp": entry.sent_at.isoformat(),
                "results": [],
            }

        grouped_history[key]["channels"].append(entry.channel)
        grouped_history[key]["results"].append(
            {
                "channel": entry.channel,
                "success": entry.status.value == "success",
                "error_message": entry.error_message,
                "retry_count": entry.retry_count,
            }
        )

    return [AlertHistoryResponse(**h) for h in grouped_history.values()]


@app.get("/api/alerts/statistics", response_model=AlertStatisticsResponse)
async def get_alert_statistics() -> AlertStatisticsResponse:
    """
    アラート統計取得

    Returns:
        AlertStatisticsResponse: アラート統計
    """
    alert_manager = get_alert_manager()

    # Get all history
    history = alert_manager.history

    # Calculate statistics
    total_alerts = len(history)

    by_channel = {}
    by_severity = {}
    success_count = 0

    # Track processed failures to avoid duplicates
    processed_failures = set()

    for entry in history:
        # Count by channel
        channel = entry.channel
        by_channel[channel] = by_channel.get(channel, 0) + 1

        # Count successes
        if entry.status.value == "success":
            success_count += 1

        # Get severity from failure (only once per failure)
        if entry.failure_id not in processed_failures:
            db = get_db()
            failure = db.get_failure(entry.failure_id)
            if failure:
                sev = failure.severity.value.upper()
                by_severity[sev] = by_severity.get(sev, 0) + 1
                processed_failures.add(entry.failure_id)

    success_rate = (success_count / total_alerts * 100) if total_alerts > 0 else 0.0

    # Recent alerts (last 24 hours)
    from datetime import timedelta

    now = datetime.now()
    recent_start = now - timedelta(days=1)
    recent_alerts = [h for h in history if h.sent_at >= recent_start]

    return AlertStatisticsResponse(
        total_alerts_sent=total_alerts,
        success_rate=success_rate,
        by_channel=by_channel,
        by_severity=by_severity,
        recent_alerts=len(recent_alerts),
    )


@app.post("/api/alerts/test")
async def send_test_alert(request: TestAlertRequest) -> dict[str, Any]:
    """
    テストアラート送信

    Args:
        request: テストアラートリクエスト

    Returns:
        Dict: 送信結果
    """
    alert_manager = get_alert_manager()

    # Check if channel exists
    if request.channel not in alert_manager.channels:
        raise HTTPException(
            status_code=404,
            detail=f"Channel '{request.channel}' not found. Available channels: {list(alert_manager.channels.keys())}",
        )

    # Create test failure
    db = get_db()
    test_failure_id = db.record_failure(
        source_system=SourceSystem.UNIFIED_MCP,
        failure_type="test_alert",
        description=request.message,
        severity=FailureSeverity.INFO,
        tags=["test"],
    )

    # Get failure
    test_failure = db.get_failure(test_failure_id)
    if not test_failure:
        raise HTTPException(status_code=500, detail="Failed to create test failure")

    # Create test alert
    from uuid import uuid4

    test_alert = Alert(
        id=str(uuid4()),
        failure=test_failure,
        rule=AlertRule(
            id="test-rule",
            name="Test Alert",
            description="Test alert from API",
            channels=[request.channel],
        ),
        severity=FailureSeverity.INFO,
        title="🧪 Test Alert",
        message=request.message,
        timestamp=datetime.now(),
    )

    # Send alert
    try:
        channel = alert_manager.channels[request.channel]
        success = await channel.send(test_alert)

        if success:
            logger.info(f"Test alert sent successfully to {request.channel}")
            return {
                "success": True,
                "message": f"Test alert sent to {request.channel}",
                "channel": request.channel,
            }
        else:
            logger.error(f"Failed to send test alert to {request.channel}")
            raise HTTPException(
                status_code=500, detail=f"Failed to send test alert to {request.channel}"
            )

    except Exception as e:
        logger.error(f"Error sending test alert: {e}")
        raise HTTPException(status_code=500, detail=f"Error sending test alert: {e!s}")


# ============================================
# WebSocket Endpoints
# ============================================


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, client_id: str | None = None) -> None:
    """
    WebSocketエンドポイント

    Args:
        websocket: WebSocketインスタンス
        client_id: クライアント識別子（オプション）
    """
    connection_manager = get_connection_manager()
    ws_manager = get_websocket_manager()

    await connection_manager.connect(websocket, client_id)

    try:
        # Start monitoring if not already started
        if ws_manager._monitoring_task is None or ws_manager._monitoring_task.done():
            await ws_manager.start_monitoring(interval=30)

        # Handle messages
        while True:
            data = await websocket.receive_json()
            await ws_manager.handle_client_message(websocket, data)

    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
        logger.info("Client disconnected from WebSocket")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        connection_manager.disconnect(websocket)


@app.get("/ws/stats")
async def websocket_stats() -> dict[str, Any]:
    """
    WebSocket接続統計を取得

    Returns:
        Dict: 接続統計
    """
    connection_manager = get_connection_manager()
    return connection_manager.get_connection_stats()


# ============================================
# Startup/Shutdown Events
# ============================================


@app.on_event("startup")
async def startup_event() -> None:
    """アプリケーション起動時の処理"""
    logger.info("API Server starting up...")

    # Initialize database
    get_db()
    logger.info("Database initialized")

    # Initialize search engine
    get_search()
    logger.info("Search engine initialized")

    # Initialize WebSocket manager
    get_websocket_manager()
    logger.info("WebSocket manager initialized")

    # Initialize AlertManager
    get_alert_manager()
    logger.info("AlertManager initialized")


@app.on_event("shutdown")
async def shutdown_event() -> None:
    """アプリケーション終了時の処理"""
    logger.info("API Server shutting down...")

    # Stop WebSocket monitoring
    ws_manager = get_websocket_manager()
    await ws_manager.stop_monitoring()

    logger.info("API Server shutdown complete")


# ============================================
# Main
# ============================================

if __name__ == "__main__":
    import os

    import uvicorn

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("UNIFIED_SYSTEMS_API_HOST", "127.0.0.1")
    uvicorn.run(
        "api_server:app",
        host=host,
        port=8100,
        reload=True,
    )

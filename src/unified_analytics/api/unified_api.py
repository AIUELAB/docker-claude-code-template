#!/usr/bin/env python3
"""
Unified Analytics RESTful API

FastAPI server providing programmatic access to unified analytics data

起動方法:
    python -m uvicorn src.unified_analytics.api.unified_api:app --host 0.0.0.0 --port 8500

エンドポイント:
    GET  /health                 - ヘルスチェック
    GET  /api/v1/metrics/summary - 統合メトリクスサマリー
    GET  /api/v1/metrics/rca     - RCA-Kaizenメトリクス
    GET  /api/v1/metrics/kairos  - KAIROSメトリクス
    GET  /api/v1/metrics/openai  - OpenAIコストメトリクス
    GET  /api/v1/analytics/correlation - クロスシステム相関分析
    POST /api/v1/reports/generate - 統合レポート生成
    GET  /api/v1/dashboards       - ダッシュボードステータス
    GET  /api/v1/predictions/failures  - 失敗パターン予測
    GET  /api/v1/predictions/costs     - コスト予測
    GET  /api/v1/predictions/risks     - リスク予測
    GET  /api/v1/predictions/anomalies - 異常検知結果
"""

import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

# プロジェクトルートをsys.pathに追加
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from src.unified_analytics import UnifiedDashboardManager
from src.unified_analytics.ml import (
    AnomalyDetector,
    CostPredictor,
    FailurePredictor,
    RiskPredictor,
)

# FastAPIアプリケーション初期化
app = FastAPI(
    title="Unified Analytics API",
    description="RCA-Kaizen × KAIROS × OpenAI Cost 統合分析API",
    version="1.0.0",
)

# CORS設定（クロスオリジンリクエスト許可）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境では適切に制限すること
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ダッシュボードマネージャーのグローバルインスタンス
dashboard_manager: UnifiedDashboardManager | None = None


def get_dashboard_manager(project_root: str = ".") -> UnifiedDashboardManager:
    """ダッシュボードマネージャーの取得（シングルトン）"""
    global dashboard_manager
    if dashboard_manager is None:
        dashboard_manager = UnifiedDashboardManager(project_root)
    return dashboard_manager


# ========================================
# Pydanticモデル定義
# ========================================


class HealthResponse(BaseModel):
    """ヘルスチェックレスポンス"""

    status: str = Field(..., description="API status")
    timestamp: str = Field(..., description="ISO timestamp")
    systems: dict[str, str] = Field(..., description="System health status")
    overall_health: str = Field(..., description="Overall health")


class MetricsSummaryResponse(BaseModel):
    """統合メトリクスサマリーレスポンス"""

    timestamp: str = Field(..., description="ISO timestamp")
    totals: dict[str, Any] = Field(..., description="Total metrics")
    health: dict[str, str] = Field(..., description="System health")
    overall_health: str = Field(..., description="Overall health")


class RCAKaizenMetricsResponse(BaseModel):
    """RCA-Kaizenメトリクスレスポンス"""

    available: bool = Field(..., description="Data availability")
    total_postmortems: int = Field(..., description="Total postmortems")
    total_regressions: int = Field(..., description="Total regression tests")
    ml_accuracy: float = Field(..., description="ML detection accuracy")
    failure_categories: dict[str, int] = Field(..., description="Failure categories")


class KairosMetricsResponse(BaseModel):
    """KAIROSメトリクスレスポンス"""

    available: bool = Field(..., description="Data availability")
    total_sessions: int = Field(..., description="Total sessions")
    total_tasks: int = Field(..., description="Total tasks")
    duplicates_detected: int = Field(..., description="Duplicates detected")
    duplicate_rate: float = Field(..., description="Duplicate rate")
    risk_assessments: dict[str, int] = Field(..., description="Risk assessments")


class OpenAICostMetricsResponse(BaseModel):
    """OpenAIコストメトリクスレスポンス"""

    available: bool = Field(..., description="Data availability")
    total_requests: int = Field(..., description="Total requests")
    total_cost_usd: float = Field(..., description="Total cost in USD")
    total_cost_jpy: float = Field(..., description="Total cost in JPY")
    models: dict[str, dict[str, Any]] = Field(..., description="Model statistics")
    projects: dict[str, dict[str, Any]] = Field(..., description="Project statistics")


class CorrelationAnalysisResponse(BaseModel):
    """相関分析レスポンス"""

    insights: list[dict[str, Any]] = Field(..., description="Generated insights")
    metrics: dict[str, Any] = Field(..., description="Correlation metrics")


class ReportGenerateRequest(BaseModel):
    """レポート生成リクエスト"""

    format: str = Field("markdown", description="Report format (markdown or html)")


class DashboardStatusResponse(BaseModel):
    """ダッシュボードステータスレスポンス"""

    dashboards: dict[str, dict[str, Any]] = Field(..., description="Dashboard status info")


class PredictionResultResponse(BaseModel):
    """予測結果共通レスポンス"""

    predictions: list[float] = Field(..., description="Predicted values")
    timestamps: list[str] = Field(..., description="ISO timestamps")
    confidence_lower: list[float] | None = Field(None, description="Lower confidence interval")
    confidence_upper: list[float] | None = Field(None, description="Upper confidence interval")
    model_name: str = Field(..., description="Model name")
    metrics: dict[str, float] | None = Field(None, description="Training metrics")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")


class FailurePredictionResponse(BaseModel):
    """失敗パターン予測レスポンス"""

    prediction: PredictionResultResponse = Field(..., description="Prediction result")
    total_predicted_failures: int = Field(..., description="Total predicted failures")
    average_daily_failures: float = Field(..., description="Average daily failure count")


class CostPredictionResponse(BaseModel):
    """コスト予測レスポンス"""

    prediction: PredictionResultResponse = Field(..., description="Prediction result")
    total_predicted_cost_usd: float = Field(..., description="Total predicted cost (USD)")
    average_daily_cost_usd: float = Field(..., description="Average daily cost (USD)")
    confidence_range_usd: dict[str, float] = Field(
        ..., description="Confidence range (lower/upper)"
    )


class RiskPredictionResponse(BaseModel):
    """リスク予測レスポンス"""

    prediction: PredictionResultResponse = Field(..., description="Risk distribution")
    risk_levels: list[str] = Field(..., description="Risk level names")
    individual_task_risk: dict[str, Any] | None = Field(
        None, description="Individual task risk assessment"
    )


class AnomalyDetectionResponse(BaseModel):
    """異常検知レスポンス"""

    method: str = Field(..., description="Detection method")
    anomaly_scores: list[float] = Field(..., description="Anomaly scores (0-1)")
    anomaly_count: int = Field(..., description="Number of anomalies detected")
    anomaly_rate: float = Field(..., description="Anomaly rate")
    top_anomalies: list[dict[str, Any]] = Field(..., description="Top anomalies with details")


# ========================================
# エンドポイント実装
# ========================================


@app.get("/", response_class=HTMLResponse)
async def root() -> str:
    """APIルート - ドキュメントへのリダイレクト"""
    return """
    <html>
        <head>
            <title>Unified Analytics API</title>
        </head>
        <body>
            <h1>🌐 Unified Analytics API</h1>
            <p>RCA-Kaizen × KAIROS × OpenAI Cost 統合分析API</p>
            <ul>
                <li><a href="/docs">📚 API Documentation (Swagger UI)</a></li>
                <li><a href="/redoc">📖 API Documentation (ReDoc)</a></li>
                <li><a href="/health">🏥 Health Check</a></li>
            </ul>
        </body>
    </html>
    """


@app.get("/health", response_model=HealthResponse)
async def health_check(
    project_root: str = Query(".", description="Project root path"),
) -> HealthResponse:
    """
    ヘルスチェック

    全システムの稼働状態を確認

    Returns:
        HealthResponse: システムヘルスステータス
    """
    try:
        manager = get_dashboard_manager(project_root)
        summary = manager.get_unified_summary()

        return HealthResponse(
            status="ok",
            timestamp=datetime.now().isoformat(),
            systems=summary["health"],
            overall_health=summary["overall_health"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {e!s}")


@app.get("/api/v1/metrics/summary", response_model=MetricsSummaryResponse)
async def get_metrics_summary(
    project_root: str = Query(".", description="Project root path"),
) -> MetricsSummaryResponse:
    """
    統合メトリクスサマリー

    全システムの統合KPIを取得

    Returns:
        MetricsSummaryResponse: 統合メトリクス
    """
    try:
        manager = get_dashboard_manager(project_root)
        summary = manager.get_unified_summary()

        return MetricsSummaryResponse(
            timestamp=summary["timestamp"],
            totals=summary["totals"],
            health=summary["health"],
            overall_health=summary["overall_health"],
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get metrics summary: {e!s}")


@app.get("/api/v1/metrics/rca", response_model=RCAKaizenMetricsResponse)
async def get_rca_kaizen_metrics(
    project_root: str = Query(".", description="Project root path"),
) -> RCAKaizenMetricsResponse:
    """
    RCA-Kaizenメトリクス

    失敗パターン分析メトリクスを取得

    Returns:
        RCAKaizenMetricsResponse: RCA-Kaizenメトリクス
    """
    try:
        manager = get_dashboard_manager(project_root)
        metrics = manager.get_rca_kaizen_metrics()

        return RCAKaizenMetricsResponse(**metrics)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get RCA-Kaizen metrics: {e!s}")


@app.get("/api/v1/metrics/kairos", response_model=KairosMetricsResponse)
async def get_kairos_metrics(
    project_root: str = Query(".", description="Project root path"),
) -> KairosMetricsResponse:
    """
    KAIROSメトリクス

    タスク複雑度分析メトリクスを取得

    Returns:
        KairosMetricsResponse: KAIROSメトリクス
    """
    try:
        manager = get_dashboard_manager(project_root)
        metrics = manager.get_kairos_metrics()

        return KairosMetricsResponse(**metrics)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get KAIROS metrics: {e!s}")


@app.get("/api/v1/metrics/openai", response_model=OpenAICostMetricsResponse)
async def get_openai_cost_metrics(
    project_root: str = Query(".", description="Project root path"),
) -> OpenAICostMetricsResponse:
    """
    OpenAIコストメトリクス

    API使用状況とコスト追跡メトリクスを取得

    Returns:
        OpenAICostMetricsResponse: OpenAIコストメトリクス
    """
    try:
        manager = get_dashboard_manager(project_root)
        metrics = manager.get_openai_cost_metrics()

        return OpenAICostMetricsResponse(**metrics)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get OpenAI cost metrics: {e!s}")


@app.get("/api/v1/analytics/correlation", response_model=CorrelationAnalysisResponse)
async def get_correlation_analysis(
    project_root: str = Query(".", description="Project root path"),
) -> CorrelationAnalysisResponse:
    """
    クロスシステム相関分析

    失敗パターン × タスク複雑度 × コストの相関を分析

    Returns:
        CorrelationAnalysisResponse: 相関分析結果
    """
    try:
        manager = get_dashboard_manager(project_root)
        correlation = manager.get_correlation_analysis()

        return CorrelationAnalysisResponse(
            insights=correlation["insights"],
            metrics={
                "total_insights": len(correlation["insights"]),
                "insight_types": list(set(insight["type"] for insight in correlation["insights"])),
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get correlation analysis: {e!s}")


@app.post(
    "/api/v1/reports/generate",
    response_class=PlainTextResponse,
    responses={
        200: {
            "content": {"text/markdown": {}, "text/html": {}},
            "description": "Generated report in requested format",
        }
    },
)
async def generate_report(
    request: ReportGenerateRequest,
    project_root: str = Query(".", description="Project root path"),
) -> PlainTextResponse:
    """
    統合レポート生成

    3システムのデータを統合したレポートを生成

    Args:
        request: レポート生成リクエスト
        project_root: プロジェクトルートパス

    Returns:
        str: Markdown or HTML formatted report
    """
    try:
        if request.format not in ["markdown", "html"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid format. Must be 'markdown' or 'html'",
            )

        manager = get_dashboard_manager(project_root)
        report = manager.generate_unified_report(format=request.format)

        # Content-Typeを設定
        media_type = "text/html" if request.format == "html" else "text/markdown"

        return PlainTextResponse(content=report, media_type=media_type)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {e!s}")


@app.get("/api/v1/dashboards", response_model=DashboardStatusResponse)
async def get_dashboard_status(
    project_root: str = Query(".", description="Project root path"),
) -> DashboardStatusResponse:
    """
    ダッシュボードステータス

    各ダッシュボードの稼働状態を取得

    Returns:
        DashboardStatusResponse: ダッシュボードステータス
    """
    try:
        manager = get_dashboard_manager(project_root)
        dashboards = manager.get_all_dashboards_status()

        return DashboardStatusResponse(dashboards=dashboards)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard status: {e!s}")


@app.get("/api/v1/predictions/failures", response_model=FailurePredictionResponse)
async def get_failure_prediction(
    project_root: str = Query(".", description="Project root path"),
    steps: int = Query(7, ge=1, le=90, description="Prediction days"),
) -> FailurePredictionResponse:
    """
    失敗パターン予測

    RCA-Kaizenデータから将来の失敗発生を予測

    Args:
        project_root: プロジェクトルートパス
        steps: 予測日数（1-90日）

    Returns:
        FailurePredictionResponse: 失敗予測結果
    """
    try:
        predictor = FailurePredictor(project_root=project_root)

        # モデル学習
        metrics = predictor.train()

        # 予測実行
        result = predictor.predict(steps=steps)

        # レスポンス構築
        prediction_response = PredictionResultResponse(
            predictions=result.predictions,
            timestamps=[ts.isoformat() for ts in result.timestamps],
            confidence_lower=result.confidence_lower,
            confidence_upper=result.confidence_upper,
            model_name=result.model_name,
            metrics=metrics,
            metadata=result.metadata,
        )

        total_failures = sum(result.predictions)
        avg_daily_failures = total_failures / steps if steps > 0 else 0

        return FailurePredictionResponse(
            prediction=prediction_response,
            total_predicted_failures=round(total_failures),
            average_daily_failures=avg_daily_failures,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to predict failures: {e!s}")


@app.get("/api/v1/predictions/costs", response_model=CostPredictionResponse)
async def get_cost_prediction(
    project_root: str = Query(".", description="Project root path"),
    steps: int = Query(7, ge=1, le=90, description="Prediction days"),
) -> CostPredictionResponse:
    """
    コスト予測

    OpenAI APIコストを予測

    Args:
        project_root: プロジェクトルートパス
        steps: 予測日数（1-90日）

    Returns:
        CostPredictionResponse: コスト予測結果
    """
    try:
        predictor = CostPredictor(project_root=project_root)

        # モデル学習
        metrics = predictor.train()

        # 予測実行
        result = predictor.predict(steps=steps)
        total_cost_result = predictor.predict_total_cost(steps=steps)

        # レスポンス構築
        prediction_response = PredictionResultResponse(
            predictions=result.predictions,
            timestamps=[ts.isoformat() for ts in result.timestamps],
            confidence_lower=result.confidence_lower,
            confidence_upper=result.confidence_upper,
            model_name=result.model_name,
            metrics=metrics,
            metadata=result.metadata,
        )

        total_cost = total_cost_result["total_predicted_cost_usd"]
        avg_daily_cost = total_cost / steps if steps > 0 else 0

        return CostPredictionResponse(
            prediction=prediction_response,
            total_predicted_cost_usd=total_cost,
            average_daily_cost_usd=avg_daily_cost,
            confidence_range_usd={
                "lower": total_cost_result["confidence_lower_usd"],
                "upper": total_cost_result["confidence_upper_usd"],
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to predict costs: {e!s}")


@app.get("/api/v1/predictions/risks", response_model=RiskPredictionResponse)
async def get_risk_prediction(
    project_root: str = Query(".", description="Project root path"),
    steps: int = Query(5, ge=1, le=30, description="Prediction steps"),
    file_count: int | None = Query(None, ge=1, description="File count for task risk"),
    dir_count: int | None = Query(None, ge=1, description="Directory count for task risk"),
    is_duplicate: bool = Query(False, description="Is duplicate task"),
) -> RiskPredictionResponse:
    """
    リスク予測

    KAIROSデータからタスクリスクを予測

    Args:
        project_root: プロジェクトルートパス
        steps: 予測ステップ数
        file_count: タスクのファイル数（個別予測用）
        dir_count: タスクのディレクトリ数（個別予測用）
        is_duplicate: 二度手間フラグ（個別予測用）

    Returns:
        RiskPredictionResponse: リスク予測結果
    """
    try:
        predictor = RiskPredictor(project_root=project_root)

        # モデル学習
        metrics = predictor.train()

        # リスク分布予測
        result = predictor.predict(steps=steps)

        # レスポンス構築
        prediction_response = PredictionResultResponse(
            predictions=result.predictions,
            timestamps=[ts.isoformat() for ts in result.timestamps],
            model_name=result.model_name,
            metrics=metrics,
            metadata=result.metadata,
        )

        # 個別タスクリスク予測（パラメータが指定されている場合）
        task_risk = None
        if file_count is not None and dir_count is not None:
            task_risk = predictor.predict_task_risk(
                file_count=file_count,
                dir_count=dir_count,
                is_duplicate=is_duplicate,
            )

        return RiskPredictionResponse(
            prediction=prediction_response,
            risk_levels=predictor.risk_levels,
            individual_task_risk=task_risk,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to predict risks: {e!s}")


@app.get("/api/v1/predictions/anomalies", response_model=AnomalyDetectionResponse)
async def get_anomaly_detection(
    project_root: str = Query(".", description="Project root path"),
    method: str = Query(
        "iqr", regex="^(iqr|zscore|isolation_forest)$", description="Detection method"
    ),
    top_n: int = Query(5, ge=1, le=20, description="Top N anomalies to return"),
) -> AnomalyDetectionResponse:
    """
    異常検知

    統計的手法で異常値を検出

    Args:
        project_root: プロジェクトルートパス
        method: 検知手法（iqr/zscore/isolation_forest）
        top_n: 返却する異常上位件数

    Returns:
        AnomalyDetectionResponse: 異常検知結果
    """
    try:
        detector = AnomalyDetector(project_root=project_root, method=method)

        # OpenAIコストデータを使用して異常検知
        cost_predictor = CostPredictor(project_root=project_root)
        cost_data = cost_predictor.load_cost_data(days=30)

        # モデル学習
        detector.train(cost_data)

        # 異常検知実行
        anomaly_scores = detector.detect_anomalies(cost_data)
        alerts = detector.get_anomaly_alerts(cost_data, top_n=top_n)

        return AnomalyDetectionResponse(
            method=method,
            anomaly_scores=anomaly_scores.tolist(),
            anomaly_count=int(sum(anomaly_scores > 0.5)),
            anomaly_rate=float(sum(anomaly_scores > 0.5) / len(anomaly_scores))
            if len(anomaly_scores) > 0
            else 0.0,
            top_anomalies=alerts,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to detect anomalies: {e!s}")


# ========================================
# アプリケーション起動
# ========================================

if __name__ == "__main__":
    import os

    import uvicorn

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("UNIFIED_API_HOST", "127.0.0.1")
    uvicorn.run(
        "unified_api:app",
        host=host,
        port=8500,
        reload=True,
        log_level="info",
    )

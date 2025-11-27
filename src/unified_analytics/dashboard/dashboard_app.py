#!/usr/bin/env python3
"""
ML Predictions Dashboard Application

FastAPIベースのWebダッシュボード
- リアルタイム予測表示
- モデル監視ダッシュボード
- アラート管理UI
- レポート生成機能
"""

import json
import logging

# プロジェクトルートをパスに追加
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from src.unified_analytics.ml.alerts import create_default_alert_manager
from src.unified_analytics.ml.anomaly_detector import AnomalyDetector
from src.unified_analytics.ml.cost_predictor import CostPredictor
from src.unified_analytics.ml.failure_predictor import FailurePredictor
from src.unified_analytics.ml.monitor import MLMonitor
from src.unified_analytics.ml.risk_predictor import RiskPredictor

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPIアプリケーション
app = FastAPI(
    title="ML Predictions Dashboard",
    description="ML予測システムのWebダッシュボード",
    version="1.0.0",
)

# テンプレートと静的ファイル
templates_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"
templates = Jinja2Templates(directory=str(templates_dir))

# 静的ファイルマウント
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# WebSocket接続管理
class ConnectionManager:
    """WebSocket接続マネージャー"""

    def __init__(self) -> None:
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """接続追加"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket) -> None:
        """接続削除"""
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: str) -> None:
        """全接続にメッセージ送信"""
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Failed to send message: {e}")


manager = ConnectionManager()


# ============================================
# ルート: ホームページ
# ============================================
@app.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    """ホームページ"""
    return templates.TemplateResponse("index.html", {"request": request})


# ============================================
# API: 予測データ取得
# ============================================
@app.get("/api/predictions/failures")
async def get_failure_predictions(steps: int = 7, project_root: str = ".") -> dict[str, Any]:
    """失敗予測データ取得"""
    try:
        predictor = FailurePredictor(project_root=project_root)

        # 学習データ確認
        if not predictor.has_sufficient_data():
            predictor.train()

        # 予測実行
        predictions = predictor.predict(steps=steps)

        return {
            "predictions": predictions.tolist(),
            "steps": steps,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Failure prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/predictions/costs")
async def get_cost_predictions(steps: int = 14, project_root: str = ".") -> dict[str, Any]:
    """コスト予測データ取得"""
    try:
        predictor = CostPredictor(project_root=project_root)

        if not predictor.has_sufficient_data():
            predictor.train()

        predictions = predictor.predict(steps=steps)

        return {
            "predictions": predictions.tolist(),
            "steps": steps,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"Cost prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/predictions/risks")
async def get_risk_predictions(
    steps: int = 5, project_root: str = ".", file_count: int = 10, dir_count: int = 3
) -> dict[str, Any]:
    """リスク評価データ取得"""
    try:
        predictor = RiskPredictor(project_root=project_root)
        risks = predictor.predict_risks(steps=steps, file_count=file_count, dir_count=dir_count)

        return {"risks": risks, "steps": steps, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        logger.error(f"Risk prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/predictions/anomalies")
async def get_anomaly_detections(
    method: str = "iqr", top_n: int = 5, project_root: str = "."
) -> dict[str, Any]:
    """異常検知データ取得"""
    try:
        detector = AnomalyDetector(project_root=project_root, method=method)
        anomalies = detector.detect(top_n=top_n)

        return {"anomalies": anomalies, "method": method, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        logger.error(f"Anomaly detection error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# API: 監視メトリクス取得
# ============================================
@app.get("/api/monitoring/health")
async def get_health_metrics(
    predictor_name: str = "failure_predictor",
    project_root: str = ".",
    baseline_mae: float | None = None,
) -> dict[str, Any]:
    """ヘルスメトリクス取得"""
    try:
        monitor = MLMonitor(project_root=project_root)
        health = monitor.health_check(predictor_name=predictor_name, baseline_mae=baseline_mae)

        return health
    except Exception as e:
        logger.error(f"Health check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/monitoring/summary")
async def get_monitoring_summary(
    predictor_name: str = "failure_predictor", project_root: str = "."
) -> dict[str, Any]:
    """監視サマリー取得"""
    try:
        monitor = MLMonitor(project_root=project_root)
        summary = monitor.get_summary(predictor_name=predictor_name)

        return summary
    except Exception as e:
        logger.error(f"Monitoring summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# API: アラート管理
# ============================================
@app.get("/api/alerts/summary")
async def get_alert_summary(hours: int = 24, project_root: str = ".") -> dict[str, Any]:
    """アラートサマリー取得"""
    try:
        alert_manager = create_default_alert_manager(project_root=project_root)
        summary = alert_manager.get_alert_summary(hours=hours)

        return summary
    except Exception as e:
        logger.error(f"Alert summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# WebSocket: リアルタイム更新
# ============================================
@app.websocket("/ws/predictions")
async def websocket_predictions(websocket: WebSocket) -> None:
    """予測データのリアルタイム更新"""
    await manager.connect(websocket)

    try:
        while True:
            # クライアントからのメッセージ受信（キープアライブ）
            await websocket.receive_text()

            # 予測データ更新を送信
            predictions = {
                "failures": await get_failure_predictions(),
                "costs": await get_cost_predictions(),
                "timestamp": datetime.now().isoformat(),
            }

            await websocket.send_json(predictions)

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============================================
# ルート: ダッシュボードページ
# ============================================
@app.get("/predictions", response_class=HTMLResponse)
async def predictions_page(request: Request) -> HTMLResponse:
    """予測ダッシュボードページ"""
    return templates.TemplateResponse("predictions.html", {"request": request})


@app.get("/monitoring", response_class=HTMLResponse)
async def monitoring_page(request: Request) -> HTMLResponse:
    """監視ダッシュボードページ"""
    return templates.TemplateResponse("monitoring.html", {"request": request})


@app.get("/alerts", response_class=HTMLResponse)
async def alerts_page(request: Request) -> HTMLResponse:
    """アラート管理ページ"""
    return templates.TemplateResponse("alerts.html", {"request": request})


# ============================================
# API: レポート生成
# ============================================
@app.get("/api/reports/generate")
async def generate_report(format: str = "html", project_root: str = ".") -> dict[str, Any]:
    """レポート生成"""
    try:
        # レポートデータ収集
        failures = await get_failure_predictions(project_root=project_root)
        costs = await get_cost_predictions(project_root=project_root)
        risks = await get_risk_predictions(project_root=project_root)

        report_data = {
            "generated_at": datetime.now().isoformat(),
            "failures": failures,
            "costs": costs,
            "risks": risks,
        }

        # レポートファイル保存
        reports_dir = Path(project_root) / "reports"
        reports_dir.mkdir(exist_ok=True)

        report_file = reports_dir / f"ml_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{format}"

        if format == "json":
            report_file.write_text(json.dumps(report_data, indent=2))
        elif format == "html":
            # HTML レポート生成（簡易版）
            html_content = f"""
            <html>
            <head><title>ML Predictions Report</title></head>
            <body>
                <h1>ML Predictions Report</h1>
                <p>Generated: {report_data['generated_at']}</p>
                <h2>Failure Predictions</h2>
                <pre>{json.dumps(failures, indent=2)}</pre>
                <h2>Cost Predictions</h2>
                <pre>{json.dumps(costs, indent=2)}</pre>
                <h2>Risk Assessment</h2>
                <pre>{json.dumps(risks, indent=2)}</pre>
            </body>
            </html>
            """
            report_file.write_text(html_content)

        return {"status": "success", "report_file": str(report_file), "format": format}

    except Exception as e:
        logger.error(f"Report generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# ヘルスチェック
# ============================================
@app.get("/health")
async def health_check() -> dict[str, Any]:
    """ダッシュボードヘルスチェック"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat(), "version": "1.0.0"}


if __name__ == "__main__":
    import os

    import uvicorn

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("ML_DASHBOARD_HOST", "127.0.0.1")
    uvicorn.run(app, host=host, port=8300, log_level="info")

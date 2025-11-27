#!/usr/bin/env python3
"""
YouTube API Quota Management Dashboard

FastAPIベースのリアルタイム監視ダッシュボード
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from ..analytics.anomaly_detector import AnomalyDetector
from ..analytics.performance_analyzer import ChannelPerformanceAnalyzer
from ..analytics.predictor import QuotaPredictor
from ..analytics.stats_analyzer import QuotaStatsAnalyzer

logger = logging.getLogger(__name__)

# プロジェクトルート取得
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
CACHE_DIR = PROJECT_ROOT / ".tech_cache"
TEMPLATE_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"

# ファイルパス
QUOTA_FILE = CACHE_DIR / "youtube_quota.json"
DISCOVERY_FILE = CACHE_DIR / "youtube_discoveries.jsonl"

# FastAPIアプリケーション初期化
app = FastAPI(
    title="YouTube API Quota Dashboard",
    description="リアルタイムQuota監視・分析ダッシュボード",
    version="1.0.0",
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 本番環境では適切に制限
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静的ファイル・テンプレート設定
STATIC_DIR.mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "css").mkdir(exist_ok=True)
(STATIC_DIR / "js").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


# =============================================================================
# ヘルパー関数
# =============================================================================


def get_analyzers() -> tuple[QuotaStatsAnalyzer, QuotaPredictor, ChannelPerformanceAnalyzer, AnomalyDetector]:
    """分析エンジンのインスタンスを取得"""
    stats_analyzer = QuotaStatsAnalyzer(QUOTA_FILE)
    predictor = QuotaPredictor(QUOTA_FILE)
    performance = ChannelPerformanceAnalyzer(QUOTA_FILE, DISCOVERY_FILE)
    anomaly = AnomalyDetector(QUOTA_FILE)
    return stats_analyzer, predictor, performance, anomaly


# =============================================================================
# APIエンドポイント
# =============================================================================


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """メインダッシュボード画面"""
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/health")
async def health_check():
    """ヘルスチェックエンドポイント"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "quota_file_exists": QUOTA_FILE.exists(),
        "discovery_file_exists": DISCOVERY_FILE.exists(),
    }


@app.get("/api/statistics")
async def get_statistics():
    """統計情報を取得"""
    try:
        stats_analyzer = QuotaStatsAnalyzer(QUOTA_FILE)
        report = stats_analyzer.generate_report()
        return JSONResponse(content=report)
    except Exception as e:
        logger.error(f"統計情報取得エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/predictions")
async def get_predictions():
    """予測情報を取得"""
    try:
        predictor = QuotaPredictor(QUOTA_FILE)
        report = predictor.generate_forecast_report()
        return JSONResponse(content=report)
    except Exception as e:
        logger.error(f"予測情報取得エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/performance")
async def get_performance():
    """パフォーマンス分析を取得"""
    try:
        performance = ChannelPerformanceAnalyzer(QUOTA_FILE, DISCOVERY_FILE)
        report = performance.generate_performance_report()
        return JSONResponse(content=report)
    except Exception as e:
        logger.error(f"パフォーマンス分析取得エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/anomalies")
async def get_anomalies():
    """異常検出情報を取得"""
    try:
        anomaly = AnomalyDetector(QUOTA_FILE)
        report = anomaly.detect_all_anomalies()
        return JSONResponse(content=report)
    except Exception as e:
        logger.error(f"異常検出取得エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/channels/statistics")
async def get_channel_statistics():
    """チャンネル統計データを取得"""
    try:
        channel_data_file = CACHE_DIR / "youtube_channel_data.json"

        if not channel_data_file.exists():
            return JSONResponse(
                content={
                    "status": "no_data",
                    "message": "チャンネルデータがまだ収集されていません",
                    "channels": {},
                },
                status_code=200,
            )

        # チャンネルデータ読み込み
        with open(channel_data_file, encoding="utf-8") as f:
            channel_data = json.load(f)

        return JSONResponse(content=channel_data)

    except Exception as e:
        logger.error(f"チャンネル統計取得エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/channels/roi")
async def get_channel_roi():
    """チャンネル別ROIデータを取得"""
    try:
        performance = ChannelPerformanceAnalyzer(QUOTA_FILE, DISCOVERY_FILE)

        # ROI計算
        roi_data = performance.calculate_channel_roi()

        # チャンネル比較
        comparison = performance.compare_channels()

        # 低パフォーマンスチャンネル
        underperforming = performance.identify_underperforming_channels(threshold=1.0)

        # 高価値チャンネル
        high_value = performance.identify_high_value_channels(top_n=5)

        return JSONResponse(
            content={
                "roi": roi_data,
                "comparison": comparison,
                "underperforming": underperforming,
                "high_value": high_value,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    except Exception as e:
        logger.error(f"ROI計算エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/channels/activity")
async def get_channel_activity(days_back: int = 7):
    """チャンネル活動分析を取得

    Args:
        days_back: 分析対象日数（デフォルト: 7日）
    """
    try:
        performance = ChannelPerformanceAnalyzer(QUOTA_FILE, DISCOVERY_FILE)

        # 活動分析
        activity_data = performance.analyze_channel_activity(days_back=days_back)

        return JSONResponse(
            content={
                "activity": activity_data,
                "days_back": days_back,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    except Exception as e:
        logger.error(f"活動分析エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


@app.get("/api/report")
async def get_comprehensive_report():
    """包括的な分析レポートを取得"""
    try:
        stats_analyzer, predictor, performance, anomaly = get_analyzers()

        comprehensive_report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "statistics": stats_analyzer.generate_report(),
            "predictions": predictor.generate_forecast_report(),
            "performance": performance.generate_performance_report(),
            "anomalies": anomaly.detect_all_anomalies(),
        }

        return JSONResponse(content=comprehensive_report)
    except Exception as e:
        logger.error(f"包括的レポート取得エラー: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)


# =============================================================================
# Server-Sent Events (SSE) エンドポイント
# =============================================================================


async def generate_sse_updates():
    """リアルタイム更新用のSSEストリームを生成"""
    while True:
        try:
            stats_analyzer, predictor, performance, anomaly = get_analyzers()

            # 現在の統計情報
            current_stats = stats_analyzer.get_current_stats()

            # 異常検出サマリー
            anomaly_summary = anomaly.get_anomaly_summary()

            # 予測情報
            daily_prediction = predictor.predict_daily_usage(hours_sample=6)

            # SSEフォーマットでデータを送信
            data = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "current_stats": current_stats,
                "anomaly_summary": anomaly_summary,
                "daily_prediction": daily_prediction,
            }

            yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

            # 30秒ごとに更新
            await asyncio.sleep(30)

        except Exception as e:
            logger.error(f"SSE更新エラー: {e}")
            error_data = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": str(e),
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
            await asyncio.sleep(30)


@app.get("/api/stream")
async def stream_updates():
    """リアルタイム更新ストリーム（SSE）"""
    return StreamingResponse(
        generate_sse_updates(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Nginxバッファリング無効化
        },
    )


# =============================================================================
# サーバー起動関数
# =============================================================================


def start_dashboard(host: str = "0.0.0.0", port: int = 8100, reload: bool = False):
    """ダッシュボードサーバーを起動

    Args:
        host: ホストアドレス（デフォルト: 0.0.0.0）
        port: ポート番号（デフォルト: 8100）
        reload: ホットリロードを有効化（開発用）
    """
    import uvicorn

    logger.info(f"🚀 YouTube API Quota Dashboard starting on http://{host}:{port}")
    logger.info(f"📊 Quota file: {QUOTA_FILE}")
    logger.info(f"📁 Discovery file: {DISCOVERY_FILE}")

    uvicorn.run(
        "src.tech_auto_adopter.dashboard.app:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


if __name__ == "__main__":
    # 開発用起動
    start_dashboard(host="127.0.0.1", port=8100, reload=True)

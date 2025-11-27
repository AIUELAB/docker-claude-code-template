#!/usr/bin/env python3
"""
統合ダッシュボード - Unified Dashboard Server
全システムのリアルタイム監視とコントロール
"""

import asyncio
import json
import logging
import subprocess
import sys
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Set, Dict, List

import psutil
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.unified_mcp import UnifiedMCPManager
from src.dashboard.anomaly_detector import AnomalyDetector
from src.dashboard.alert_manager import AlertManager
from src.dashboard.analytics_engine import AnalyticsEngine
from src.dashboard.action_engine import ActionEngine

# メトリクス履歴保存用（メモリベース：最新1000件）
metrics_history: deque = deque(maxlen=1000)
metrics_history_file = project_root / ".cache" / "metrics_history.json"

# 異常検知システム
anomaly_detector = AnomalyDetector(cache_dir=project_root / ".cache")

# アラート管理システム
alert_manager = AlertManager(cache_dir=project_root / ".cache")

# 分析エンジン
analytics_engine = AnalyticsEngine(cache_dir=project_root / ".cache")

# アクションエンジン
action_engine = ActionEngine(cache_dir=project_root / ".cache")

# Phase 15: AnalyticsEngineにdelivery_loggerを渡す
analytics_engine = AnalyticsEngine(
    cache_dir=project_root / ".cache",
    delivery_logger=action_engine.delivery_logger
)

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# FastAPIアプリ
app = FastAPI(
    title="AIUELAB Unified Dashboard",
    description="統合システム監視ダッシュボード",
    version="1.0.0"
)

# テンプレート設定
templates_dir = Path(__file__).parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

# UnifiedMCPManager
mcp_manager = UnifiedMCPManager(project_root)


# ============================================
# WebSocket接続マネージャー
# ============================================

class ConnectionManager:
    """WebSocket接続を管理するクラス"""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """WebSocket接続を受け入れる"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """WebSocket接続を切断"""
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """全接続にメッセージをブロードキャスト"""
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send message: {e}")
                disconnected.add(connection)

        # 切断された接続を削除
        for conn in disconnected:
            self.disconnect(conn)

manager = ConnectionManager()


# ============================================
# メトリクス履歴管理
# ============================================

def save_metrics_to_history(metrics: Dict[str, Any]):
    """メトリクスを履歴に保存"""
    timestamp = datetime.now().isoformat()

    # システムメトリクスのみを履歴に保存（軽量化）
    history_entry = {
        "timestamp": timestamp,
        "cpu": metrics["system"]["cpu"]["percent"],
        "memory": metrics["system"]["memory"]["percent"],
        "disk": metrics["system"]["disk"]["percent"],
        "services_running": metrics["mcp_services"]["running"],
        "services_failed": metrics["mcp_services"]["failed"]
    }

    metrics_history.append(history_entry)

    # 定期的にファイルに保存（10件ごと）
    if len(metrics_history) % 10 == 0:
        save_metrics_to_file()


def save_metrics_to_file():
    """メトリクス履歴をファイルに保存"""
    try:
        metrics_history_file.parent.mkdir(parents=True, exist_ok=True)
        with open(metrics_history_file, 'w') as f:
            json.dump(list(metrics_history), f, indent=2)
        logger.debug(f"Saved {len(metrics_history)} metrics to file")
    except Exception as e:
        logger.error(f"Failed to save metrics history: {e}")


def load_metrics_from_file():
    """ファイルからメトリクス履歴を読み込み"""
    try:
        if metrics_history_file.exists():
            with open(metrics_history_file, 'r') as f:
                data = json.load(f)
                metrics_history.extend(data)
            logger.info(f"Loaded {len(data)} metrics from file")
    except Exception as e:
        logger.error(f"Failed to load metrics history: {e}")


def get_metrics_history(hours: int = 24) -> List[Dict[str, Any]]:
    """指定時間のメトリクス履歴を取得"""
    cutoff_time = datetime.now() - timedelta(hours=hours)

    return [
        entry for entry in metrics_history
        if datetime.fromisoformat(entry["timestamp"]) > cutoff_time
    ]


# ============================================
# データ取得関数
# ============================================

def get_system_metrics() -> dict[str, Any]:
    """システムメトリクスを取得"""
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    return {
        "timestamp": datetime.now().isoformat(),
        "cpu": {
            "percent": cpu_percent,
            "count": psutil.cpu_count(),
        },
        "memory": {
            "percent": memory.percent,
            "used_gb": memory.used / (1024**3),
            "total_gb": memory.total / (1024**3),
        },
        "disk": {
            "percent": disk.percent,
            "used_gb": disk.used / (1024**3),
            "total_gb": disk.total / (1024**3),
        }
    }


def get_mcp_services_status() -> dict[str, Any]:
    """MCPサービスステータスを取得"""
    try:
        services = mcp_manager.list_services()
        return {
            "total": len(services),
            "running": sum(1 for s in services if s.status == "running"),
            "stopped": sum(1 for s in services if s.status == "stopped"),
            "failed": sum(1 for s in services if s.status == "failed"),
            "services": [
                {
                    "name": s.name,
                    "status": s.status,
                    "port": s.port,
                    "pid": s.pid
                }
                for s in services
            ]
        }
    except Exception as e:
        logger.error(f"Failed to get MCP services: {e}")
        return {
            "total": 0,
            "running": 0,
            "stopped": 0,
            "failed": 0,
            "services": [],
            "error": str(e)
        }


def get_cursor_guardian_status() -> dict[str, Any]:
    """Cursor Guardianステータスを取得"""
    try:
        result = subprocess.run(
            ["python3", str(project_root / "scripts/cursor-guardian.py"), "check"],
            capture_output=True,
            text=True,
            timeout=10
        )

        return {
            "healthy": result.returncode == 0,
            "status": "safe" if result.returncode == 0 else "warning",
            "message": "システムリソース良好" if result.returncode == 0 else "リソース不足の可能性"
        }
    except Exception as e:
        logger.error(f"Failed to get Cursor Guardian status: {e}")
        return {
            "healthy": False,
            "status": "error",
            "message": str(e)
        }


def get_prm_status() -> dict[str, Any]:
    """PRM（Project Resource Manager）ステータスを取得"""
    try:
        prm_bin = project_root / "bin/prm"
        if not prm_bin.exists():
            return {"available": False, "message": "PRM not found"}

        result = subprocess.run(
            [str(prm_bin), "can-start", str(project_root)],
            capture_output=True,
            text=True,
            timeout=10
        )

        return {
            "available": True,
            "can_start": result.returncode == 0,
            "status": "ready" if result.returncode == 0 else "warning",
            "message": "プロジェクト起動条件良好" if result.returncode == 0 else "リソース使用率が高め"
        }
    except Exception as e:
        logger.error(f"Failed to get PRM status: {e}")
        return {
            "available": False,
            "status": "error",
            "message": str(e)
        }


def get_auto_optimizer_status() -> dict[str, Any]:
    """Auto Optimizerステータスを取得"""
    try:
        result = subprocess.run(
            ["python3", str(project_root / "src/auto_optimizer.py"), "check"],
            capture_output=True,
            text=True,
            timeout=15
        )

        if result.returncode == 0 and result.stdout:
            data = json.loads(result.stdout)
            return {
                "available": True,
                "status": data.get("status", "unknown"),
                "checks": data.get("checks", {}),
                "actions": data.get("actions", [])
            }
        else:
            return {
                "available": True,
                "status": "error",
                "message": result.stderr or "Unknown error"
            }
    except Exception as e:
        logger.error(f"Failed to get Auto Optimizer status: {e}")
        return {
            "available": False,
            "status": "error",
            "message": str(e)
        }


# ============================================
# API エンドポイント
# ============================================

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """ダッシュボードメインページ"""
    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "title": "AIUELAB Unified Dashboard"}
    )


@app.get("/api/health")
async def health_check():
    """ヘルスチェック"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "unified-dashboard"
    }


@app.get("/api/metrics")
async def get_metrics():
    """全メトリクスを取得"""
    return {
        "timestamp": datetime.now().isoformat(),
        "system": get_system_metrics(),
        "mcp_services": get_mcp_services_status(),
        "cursor_guardian": get_cursor_guardian_status(),
        "prm": get_prm_status(),
        "auto_optimizer": get_auto_optimizer_status()
    }


@app.get("/api/system")
async def get_system():
    """システムメトリクスのみ"""
    return get_system_metrics()


@app.get("/api/services")
async def get_services():
    """MCPサービスステータスのみ"""
    return get_mcp_services_status()


@app.get("/api/history")
async def get_history(hours: int = 24):
    """メトリクス履歴を取得"""
    try:
        history = get_metrics_history(hours)
        return {
            "success": True,
            "data": history,
            "count": len(history),
            "hours": hours
        }
    except Exception as e:
        logger.error(f"Failed to get metrics history: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/anomaly/train")
async def train_anomaly_model():
    """異常検知モデルを学習"""
    try:
        history = list(metrics_history)

        if len(history) < anomaly_detector.min_training_samples:
            return {
                "success": False,
                "message": f"Not enough data: {len(history)} < {anomaly_detector.min_training_samples}"
            }

        success = anomaly_detector.train(history)

        if success:
            return {
                "success": True,
                "message": f"Model trained with {len(history)} samples",
                "baseline": anomaly_detector.baseline
            }
        else:
            return {
                "success": False,
                "message": "Training failed"
            }

    except Exception as e:
        logger.error(f"Failed to train anomaly model: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/anomaly/detect")
async def detect_current_anomaly():
    """現在のメトリクスの異常検知"""
    try:
        # 最新のメトリクスを取得
        if not metrics_history:
            return {
                "success": False,
                "message": "No metrics available"
            }

        latest = metrics_history[-1]
        metrics = {
            "cpu": latest["cpu"],
            "memory": latest["memory"],
            "disk": latest["disk"]
        }

        result = anomaly_detector.detect_anomaly(metrics)

        return {
            "success": True,
            "result": result,
            "metrics": metrics
        }

    except Exception as e:
        logger.error(f"Failed to detect anomaly: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/anomaly/predict")
async def predict_future_metrics(minutes: int = 30):
    """将来のメトリクスを予測"""
    try:
        history = list(metrics_history)

        if len(history) < anomaly_detector.min_training_samples:
            return {
                "success": False,
                "message": f"Not enough data for prediction: {len(history)}"
            }

        result = anomaly_detector.predict_future(history, minutes)

        return result

    except Exception as e:
        logger.error(f"Failed to predict future metrics: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/anomaly/status")
async def get_anomaly_status():
    """異常検知システムのステータスを取得"""
    try:
        status = anomaly_detector.get_status()
        return {
            "success": True,
            "status": status
        }
    except Exception as e:
        logger.error(f"Failed to get anomaly status: {e}")
        return {
            "success": False,
            "message": str(e)
        }


# ============================================
# アラート管理API
# ============================================

@app.get("/api/alerts/recent")
async def get_recent_alerts(limit: int = 50, severity: Optional[str] = None):
    """最近のアラートを取得"""
    try:
        alerts = alert_manager.get_recent_alerts(limit=limit, severity_filter=severity)
        return {
            "success": True,
            "alerts": alerts,
            "count": len(alerts)
        }
    except Exception as e:
        logger.error(f"Failed to get recent alerts: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/alerts/statistics")
async def get_alert_statistics(hours: int = 24):
    """アラート統計を取得"""
    try:
        stats = alert_manager.get_alert_statistics(hours=hours)
        return {
            "success": True,
            "statistics": stats
        }
    except Exception as e:
        logger.error(f"Failed to get alert statistics: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/alerts/config")
async def get_alert_config():
    """アラート設定を取得"""
    try:
        config = alert_manager.get_config()
        return {
            "success": True,
            "config": config
        }
    except Exception as e:
        logger.error(f"Failed to get alert config: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/alerts/config/thresholds")
async def update_thresholds(request: dict):
    """閾値を更新"""
    try:
        thresholds = request.get("thresholds", {})
        success = alert_manager.update_thresholds(thresholds)

        if success:
            return {
                "success": True,
                "message": "Thresholds updated successfully",
                "thresholds": alert_manager.thresholds
            }
        else:
            return {
                "success": False,
                "message": "Failed to update thresholds"
            }
    except Exception as e:
        logger.error(f"Failed to update thresholds: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/alerts/config/notification-rules")
async def update_notification_rules(request: dict):
    """通知ルールを更新"""
    try:
        rules = request.get("rules", {})
        success = alert_manager.update_notification_rules(rules)

        if success:
            return {
                "success": True,
                "message": "Notification rules updated successfully",
                "rules": alert_manager.notification_rules
            }
        else:
            return {
                "success": False,
                "message": "Failed to update notification rules"
            }
    except Exception as e:
        logger.error(f"Failed to update notification rules: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/alerts/config/reset")
async def reset_alert_config():
    """設定をデフォルトに戻す"""
    try:
        success = alert_manager.reset_to_defaults()

        if success:
            return {
                "success": True,
                "message": "Settings reset to defaults",
                "config": alert_manager.get_config()
            }
        else:
            return {
                "success": False,
                "message": "Failed to reset settings"
            }
    except Exception as e:
        logger.error(f"Failed to reset settings: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.delete("/api/alerts/history")
async def clear_alert_history(hours: Optional[int] = None):
    """アラート履歴をクリア"""
    try:
        deleted_count = alert_manager.clear_alert_history(hours=hours)

        return {
            "success": True,
            "message": f"Deleted {deleted_count} alerts",
            "deleted_count": deleted_count
        }
    except Exception as e:
        logger.error(f"Failed to clear alert history: {e}")
        return {
            "success": False,
            "message": str(e)
        }


# ============================================
# Phase 10: アラート分析API
# ============================================

@app.get("/api/analytics/trends")
async def get_alert_trends(
    hours: int = 24,
    interval: int = 60
):
    """アラートトレンド分析"""
    try:
        alerts = alert_manager.get_recent_alerts(limit=10000)
        trend_data = analytics_engine.analyze_alert_trends(
            alerts=alerts,
            period_hours=hours,
            interval_minutes=interval
        )
        return trend_data
    except Exception as e:
        logger.error(f"Failed to analyze trends: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/analytics/patterns")
async def get_anomaly_patterns(hours: int = 24):
    """異常パターン検出"""
    try:
        alerts = alert_manager.get_recent_alerts(limit=10000)
        pattern_data = analytics_engine.detect_anomaly_patterns(
            alerts=alerts,
            hours=hours
        )
        return pattern_data
    except Exception as e:
        logger.error(f"Failed to detect patterns: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/analytics/reports/generate")
async def generate_report(report_type: str = "weekly"):
    """週次/月次レポート生成"""
    try:
        # アラート履歴取得
        alerts = alert_manager.get_recent_alerts(limit=10000)

        # メトリクス履歴取得
        metrics_history = []
        if metrics_manager.history:
            metrics_history = [
                {
                    "timestamp": m.get("timestamp", ""),
                    "cpu": m.get("cpu", 0),
                    "memory": m.get("memory", 0),
                    "disk": m.get("disk", 0)
                }
                for m in metrics_manager.history
            ]

        # レポート生成
        result = analytics_engine.generate_report(
            alerts=alerts,
            metrics_history=metrics_history,
            report_type=report_type
        )

        return result
    except Exception as e:
        logger.error(f"Failed to generate report: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/analytics/reports")
async def list_reports(limit: int = 10):
    """最近のレポート一覧"""
    try:
        reports = analytics_engine.get_recent_reports(limit=limit)
        return {
            "success": True,
            "reports": reports
        }
    except Exception as e:
        logger.error(f"Failed to list reports: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/analytics/reports/{filename}")
async def download_report(filename: str):
    """レポートファイルのダウンロード"""
    try:
        from fastapi.responses import FileResponse

        reports_dir = Path(__file__).parent.parent.parent / ".cache" / "reports"
        file_path = reports_dir / filename

        if not file_path.exists():
            return {
                "success": False,
                "message": "Report file not found"
            }

        # JSONまたはMarkdownファイルを返す
        if filename.endswith('.json'):
            media_type = "application/json"
        elif filename.endswith('.md'):
            media_type = "text/markdown"
        else:
            media_type = "text/plain"

        return FileResponse(
            path=str(file_path),
            media_type=media_type,
            filename=filename
        )
    except Exception as e:
        logger.error(f"Failed to download report: {e}")
        return {
            "success": False,
            "message": str(e)
        }


# ============================================
# Phase 11: アクション自動対応API
# ============================================

@app.get("/api/actions/rules")
async def get_action_rules():
    """アクションルール一覧を取得"""
    try:
        rules = action_engine.get_rules()
        return {
            "success": True,
            "rules": rules
        }
    except Exception as e:
        logger.error(f"Failed to get action rules: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/actions/rules/{rule_id}")
async def get_action_rule(rule_id: str):
    """特定のアクションルールを取得"""
    try:
        rule = action_engine.get_rule(rule_id)
        if rule:
            return {
                "success": True,
                "rule": rule
            }
        else:
            return {
                "success": False,
                "message": "Rule not found"
            }
    except Exception as e:
        logger.error(f"Failed to get action rule: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/actions/rules")
async def create_action_rule(rule: dict):
    """新しいアクションルールを作成"""
    try:
        success = action_engine.add_rule(rule)
        if success:
            return {
                "success": True,
                "message": "Rule created successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to create rule (duplicate ID?)"
            }
    except Exception as e:
        logger.error(f"Failed to create action rule: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.put("/api/actions/rules/{rule_id}")
async def update_action_rule(rule_id: str, rule: dict):
    """アクションルールを更新"""
    try:
        success = action_engine.update_rule(rule_id, rule)
        if success:
            return {
                "success": True,
                "message": "Rule updated successfully"
            }
        else:
            return {
                "success": False,
                "message": "Rule not found"
            }
    except Exception as e:
        logger.error(f"Failed to update action rule: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.delete("/api/actions/rules/{rule_id}")
async def delete_action_rule(rule_id: str):
    """アクションルールを削除"""
    try:
        success = action_engine.delete_rule(rule_id)
        if success:
            return {
                "success": True,
                "message": "Rule deleted successfully"
            }
        else:
            return {
                "success": False,
                "message": "Rule not found"
            }
    except Exception as e:
        logger.error(f"Failed to delete action rule: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/actions/rules/{rule_id}/toggle")
async def toggle_action_rule(rule_id: str):
    """アクションルールの有効/無効を切り替え"""
    try:
        success = action_engine.toggle_rule(rule_id)
        if success:
            rule = action_engine.get_rule(rule_id)
            status = "enabled" if rule.get("enabled") else "disabled"
            return {
                "success": True,
                "message": f"Rule {status}",
                "enabled": rule.get("enabled")
            }
        else:
            return {
                "success": False,
                "message": "Rule not found"
            }
    except Exception as e:
        logger.error(f"Failed to toggle action rule: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/actions/test")
async def test_action(test_request: dict):
    """アクションをテスト実行"""
    try:
        # テスト用のアラートを作成
        alert = test_request.get("alert", {
            "type": "test",
            "severity": "info",
            "message": "Test alert",
            "timestamp": datetime.now().isoformat()
        })

        # アクションを実行
        results = await action_engine.process_alert(alert)

        return {
            "success": True,
            "results": results
        }
    except Exception as e:
        logger.error(f"Failed to test action: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/actions/history")
async def get_action_history(limit: int = 100):
    """アクション実行履歴を取得"""
    try:
        history = action_engine.get_action_history(limit=limit)
        return {
            "success": True,
            "history": history
        }
    except Exception as e:
        logger.error(f"Failed to get action history: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/actions/counters/reset")
async def reset_counter(rule_id: str, alert_type: str = ""):
    """Phase 12: カウンターをリセット"""
    try:
        action_engine.reset_counter(rule_id, alert_type if alert_type else None)
        return {
            "success": True,
            "message": f"Counter reset for {rule_id}" + (f":{alert_type}" if alert_type else "")
        }
    except Exception as e:
        logger.error(f"Failed to reset counter: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/actions/counters")
async def get_counters(rule_id: str = ""):
    """Phase 12: カウンター状態を取得"""
    try:
        counters = action_engine.get_counters(rule_id if rule_id else None)
        return {
            "success": True,
            "counters": counters
        }
    except Exception as e:
        logger.error(f"Failed to get counters: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/actions/frequency")
async def get_frequency_stats(rule_id: str = ""):
    """Phase 12: 頻度統計を取得"""
    try:
        stats = action_engine.get_frequency_stats(rule_id if rule_id else None)
        return {
            "success": True,
            "frequency": stats
        }
    except Exception as e:
        logger.error(f"Failed to get frequency stats: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/templates")
async def get_templates(provider: str = ""):
    """Phase 13: テンプレート一覧を取得"""
    try:
        templates = action_engine.template_manager.list_templates(
            provider if provider else None
        )
        return {
            "success": True,
            "templates": templates
        }
    except Exception as e:
        logger.error(f"Failed to get templates: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/templates/{template_id}")
async def get_template(template_id: str):
    """Phase 13: 特定テンプレートを取得"""
    try:
        template = action_engine.template_manager.get_template(template_id)
        if template:
            return {
                "success": True,
                "template": template
            }
        else:
            return {
                "success": False,
                "message": "Template not found"
            }
    except Exception as e:
        logger.error(f"Failed to get template: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/templates")
async def create_template(request: Request):
    """Phase 13: テンプレートを作成"""
    try:
        template = await request.json()
        success = action_engine.template_manager.create_template(template)
        if success:
            return {
                "success": True,
                "message": "Template created successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to create template"
            }
    except Exception as e:
        logger.error(f"Failed to create template: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.put("/api/templates/{template_id}")
async def update_template(template_id: str, request: Request):
    """Phase 13: テンプレートを更新"""
    try:
        updates = await request.json()
        success = action_engine.template_manager.update_template(template_id, updates)
        if success:
            return {
                "success": True,
                "message": "Template updated successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to update template"
            }
    except Exception as e:
        logger.error(f"Failed to update template: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.delete("/api/templates/{template_id}")
async def delete_template(template_id: str):
    """Phase 13: テンプレートを削除"""
    try:
        success = action_engine.template_manager.delete_template(template_id)
        if success:
            return {
                "success": True,
                "message": "Template deleted successfully"
            }
        else:
            return {
                "success": False,
                "message": "Failed to delete template"
            }
    except Exception as e:
        logger.error(f"Failed to delete template: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/templates/preview")
async def preview_template(request: Request):
    """Phase 13: テンプレートをプレビュー"""
    try:
        data = await request.json()
        template_str = data.get("template", "")
        context = data.get("context", {})

        # テストコンテキストをマージ
        if not context:
            from datetime import datetime
            context = {
                "alert": {
                    "type": "test",
                    "severity": "critical",
                    "message": "This is a test alert message",
                    "timestamp": datetime.now().isoformat(),
                    "source": "test_source"
                },
                "rule": {
                    "id": "test_rule",
                    "name": "Test Rule",
                    "description": "Test description"
                },
                "counter": {
                    "count": 3,
                    "threshold": 5
                }
            }

        rendered = action_engine.template_manager.engine.render(template_str, context)
        return {
            "success": True,
            "rendered": rendered
        }
    except Exception as e:
        logger.error(f"Failed to preview template: {e}")
        return {
            "success": False,
            "message": str(e),
            "rendered": ""
        }


# ==================================================
# Phase 14: Webhook配信統計・履歴API
# ==================================================

@app.get("/api/webhook/deliveries")
async def get_webhook_deliveries(
    limit: int = 100,
    rule_id: str = "",
    success_only: str = "",
    hours: int = 24
):
    """
    Phase 14: Webhook配信履歴を取得

    Args:
        limit: 取得件数（デフォルト100）
        rule_id: ルールIDでフィルター
        success_only: "true"=成功のみ、"false"=失敗のみ、""=すべて
        hours: 過去N時間以内（デフォルト24）
    """
    try:
        success_filter = None
        if success_only == "true":
            success_filter = True
        elif success_only == "false":
            success_filter = False

        deliveries = action_engine.delivery_logger.get_delivery_history(
            limit=limit,
            rule_id=rule_id if rule_id else None,
            success_only=success_filter,
            hours=hours
        )

        return {
            "success": True,
            "deliveries": deliveries,
            "count": len(deliveries)
        }
    except Exception as e:
        logger.error(f"Failed to get webhook deliveries: {e}")
        return {
            "success": False,
            "message": str(e),
            "deliveries": []
        }


@app.get("/api/webhook/stats")
async def get_webhook_stats(hours: int = 24):
    """
    Phase 14: Webhook配信統計を取得

    Args:
        hours: 過去N時間以内の統計（デフォルト24）
    """
    try:
        stats = action_engine.delivery_logger.get_delivery_stats(hours=hours)

        return {
            "success": True,
            "stats": stats
        }
    except Exception as e:
        logger.error(f"Failed to get webhook stats: {e}")
        return {
            "success": False,
            "message": str(e),
            "stats": {}
        }


@app.post("/api/webhook/retry/{delivery_id}")
async def retry_webhook_delivery(delivery_id: str):
    """
    Phase 14: Webhook配信を手動で再送

    Args:
        delivery_id: 配信ID
    """
    try:
        success = action_engine.retry_manager.retry_delivery_manually(delivery_id)

        return {
            "success": success,
            "message": "Retry successful" if success else "Retry failed"
        }
    except Exception as e:
        logger.error(f"Failed to retry webhook delivery: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/webhook/retry-queue")
async def get_retry_queue_status():
    """
    Phase 14: 再送キューの状態を取得
    """
    try:
        status = action_engine.retry_manager.get_retry_queue_status()

        return {
            "success": True,
            "retry_queue": status
        }
    except Exception as e:
        logger.error(f"Failed to get retry queue status: {e}")
        return {
            "success": False,
            "message": str(e),
            "retry_queue": {}
        }


@app.post("/api/services/{service_name}/start")
async def start_service(service_name: str):
    """サービス起動"""
    try:
        mcp_manager.start_service(service_name)
        return {
            "success": True,
            "message": f"Service {service_name} started"
        }
    except Exception as e:
        logger.error(f"Failed to start {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/services/{service_name}/stop")
async def stop_service(service_name: str):
    """サービス停止"""
    try:
        mcp_manager.stop_service(service_name)
        return {
            "success": True,
            "message": f"Service {service_name} stopped"
        }
    except Exception as e:
        logger.error(f"Failed to stop {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/services/{service_name}/restart")
async def restart_service(service_name: str):
    """サービス再起動"""
    try:
        mcp_manager.restart_service(service_name)
        return {
            "success": True,
            "message": f"Service {service_name} restarted"
        }
    except Exception as e:
        logger.error(f"Failed to restart {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/logs/{service_name}")
async def get_service_logs(service_name: str, lines: int = 50):
    """サービスログを取得"""
    try:
        log_file = project_root / "logs" / f"{service_name}.log"

        # 代替ログファイルも探す
        if not log_file.exists():
            alt_log_files = list((project_root / "logs").glob(f"*{service_name}*.log"))
            if alt_log_files:
                log_file = alt_log_files[0]

        if not log_file.exists():
            return {
                "success": False,
                "message": f"Log file not found for {service_name}"
            }

        # 最後のN行を取得
        result = subprocess.run(
            ["tail", "-n", str(lines), str(log_file)],
            capture_output=True,
            text=True,
            timeout=5
        )

        return {
            "success": True,
            "logs": result.stdout,
            "lines": len(result.stdout.splitlines())
        }
    except Exception as e:
        logger.error(f"Failed to get logs for {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/logs/system/all")
async def get_system_logs(lines: int = 100):
    """システム全体のログを取得"""
    try:
        logs = {}
        log_dir = project_root / "logs"

        # 主要なログファイル
        important_logs = [
            "unified_startup",
            "dashboard",
            "serena",
            "codex",
            "pdca_guardian"
        ]

        for log_name in important_logs:
            log_files = list(log_dir.glob(f"*{log_name}*.log"))
            if log_files:
                log_file = log_files[0]
                result = subprocess.run(
                    ["tail", "-n", str(lines), str(log_file)],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                logs[log_name] = result.stdout

        return {
            "success": True,
            "logs": logs
        }
    except Exception as e:
        logger.error(f"Failed to get system logs: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/services/{service_name}/start")
async def start_service(service_name: str):
    """サービスを起動"""
    try:
        result = subprocess.run(
            ["python3", str(project_root / "scripts/mcp-unified-manager.py"), "start", service_name],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0:
            return {
                "success": True,
                "message": f"Service {service_name} started successfully",
                "output": result.stdout
            }
        else:
            return {
                "success": False,
                "message": result.stderr or f"Failed to start {service_name}"
            }
    except Exception as e:
        logger.error(f"Failed to start service {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/services/{service_name}/stop")
async def stop_service(service_name: str):
    """サービスを停止"""
    try:
        result = subprocess.run(
            ["python3", str(project_root / "scripts/mcp-unified-manager.py"), "stop", service_name],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode == 0:
            return {
                "success": True,
                "message": f"Service {service_name} stopped successfully",
                "output": result.stdout
            }
        else:
            return {
                "success": False,
                "message": result.stderr or f"Failed to stop {service_name}"
            }
    except Exception as e:
        logger.error(f"Failed to stop service {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/services/{service_name}/restart")
async def restart_service(service_name: str):
    """サービスを再起動"""
    try:
        result = subprocess.run(
            ["python3", str(project_root / "scripts/mcp-unified-manager.py"), "restart", service_name],
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode == 0:
            return {
                "success": True,
                "message": f"Service {service_name} restarted successfully",
                "output": result.stdout
            }
        else:
            return {
                "success": False,
                "message": result.stderr or f"Failed to restart {service_name}"
            }
    except Exception as e:
        logger.error(f"Failed to restart service {service_name}: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.post("/api/optimizer/run")
async def run_optimizer():
    """Auto Optimizer実行"""
    try:
        result = subprocess.run(
            ["python3", str(project_root / "src/auto_optimizer.py"), "optimize"],
            capture_output=True,
            text=True,
            timeout=60
        )

        if result.returncode == 0 and result.stdout:
            data = json.loads(result.stdout)
            return {
                "success": True,
                "result": data
            }
        else:
            return {
                "success": False,
                "message": result.stderr or "Optimization failed"
            }
    except Exception as e:
        logger.error(f"Failed to run optimizer: {e}")
        return {
            "success": False,
            "message": str(e)
        }


@app.get("/api/stream")
async def stream_metrics():
    """Server-Sent Events でメトリクスをストリーム"""
    async def event_generator():
        while True:
            try:
                metrics = {
                    "timestamp": datetime.now().isoformat(),
                    "system": get_system_metrics(),
                    "mcp_services": get_mcp_services_status(),
                }

                yield f"data: {json.dumps(metrics)}\n\n"
                await asyncio.sleep(3)  # 3秒間隔
            except Exception as e:
                logger.error(f"Stream error: {e}")
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                await asyncio.sleep(5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocketエンドポイント - リアルタイムデータ配信"""
    await manager.connect(websocket)

    try:
        # クライアントからのメッセージを受信（Keep-alive用）
        while True:
            try:
                data = await websocket.receive_text()
                # クライアントからのping応答
                if data == "ping":
                    await websocket.send_text("pong")
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                break
    finally:
        manager.disconnect(websocket)


@app.websocket("/ws/logs/{service_name}")
async def websocket_logs(websocket: WebSocket, service_name: str):
    """WebSocketログストリーミング"""
    await websocket.accept()
    logger.info(f"Log streaming started for {service_name}")

    try:
        log_file = project_root / "logs" / f"{service_name}.log"

        # 代替ログファイルを探す
        if not log_file.exists():
            alt_log_files = list((project_root / "logs").glob(f"*{service_name}*.log"))
            if alt_log_files:
                log_file = alt_log_files[0]

        if not log_file.exists():
            await websocket.send_json({
                "error": f"Log file not found for {service_name}"
            })
            return

        # tailコマンドでリアルタイムログストリーミング
        process = await asyncio.create_subprocess_exec(
            "tail", "-f", "-n", "50", str(log_file),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        # ログをリアルタイムでクライアントに送信
        while True:
            line = await process.stdout.readline()
            if not line:
                break

            await websocket.send_json({
                "line": line.decode().rstrip(),
                "timestamp": datetime.now().isoformat()
            })

    except WebSocketDisconnect:
        logger.info(f"Log streaming disconnected for {service_name}")
        if process:
            process.terminate()
    except Exception as e:
        logger.error(f"Log streaming error: {e}")
        await websocket.send_json({"error": str(e)})
    finally:
        if process:
            process.terminate()
        await websocket.close()


# ============================================
# バックグラウンドタスク
# ============================================

async def broadcast_metrics():
    """定期的にメトリクスをWebSocketでブロードキャスト"""
    while True:
        try:
            if manager.active_connections:
                metrics = {
                    "type": "metrics",
                    "timestamp": datetime.now().isoformat(),
                    "system": get_system_metrics(),
                    "mcp_services": get_mcp_services_status(),
                    "cursor_guardian": get_cursor_guardian_status(),
                    "prm": get_prm_status(),
                    "auto_optimizer": get_auto_optimizer_status()
                }
                await manager.broadcast(metrics)

                # メトリクスを履歴に保存
                save_metrics_to_history(metrics)

        except Exception as e:
            logger.error(f"Broadcast error: {e}")

        await asyncio.sleep(3)  # 3秒間隔


@app.on_event("startup")
async def startup_event():
    """アプリケーション起動時の処理"""
    logger.info("🎯 統合ダッシュボード起動 - WebSocket + 履歴 + 異常検知")

    # メトリクス履歴を読み込み
    load_metrics_from_file()

    # 異常検知モデルを読み込み
    anomaly_detector.load_model()

    # 十分なデータがあれば異常検知モデルを学習
    if len(metrics_history) >= anomaly_detector.min_training_samples:
        logger.info(f"🤖 Training anomaly detection model with {len(metrics_history)} samples...")
        success = anomaly_detector.train(list(metrics_history))
        if success:
            logger.info("✅ Anomaly detection model trained successfully")
        else:
            logger.warning("⚠️ Failed to train anomaly detection model")
    else:
        logger.info(f"⏳ Waiting for more data to train model ({len(metrics_history)}/{anomaly_detector.min_training_samples})")

    # バックグラウンドでメトリクスブロードキャスト開始
    asyncio.create_task(broadcast_metrics())


@app.on_event("shutdown")
async def shutdown_event():
    """アプリケーション終了時の処理"""
    logger.info("🛑 統合ダッシュボード終了")

    # メトリクス履歴をファイルに保存
    save_metrics_to_file()


# ============================================
# Phase 15: 時系列分析・アラート API
# ============================================

@app.get("/api/analytics/timeseries")
async def get_analytics_timeseries(
    interval: str = "1h",  # 1h, 6h, 1d
    hours: int = 24
):
    """
    配信の時系列データを取得

    Args:
        interval: データポイントの間隔（1h, 6h, 1d）
        hours: 取得する時間範囲（時間）

    Returns:
        時系列データ
    """
    try:
        result = analytics_engine.get_delivery_timeseries(
            interval=interval,
            hours=hours
        )
        return result
    except Exception as e:
        logger.error(f"Failed to get timeseries: {e}")
        return {"success": False, "error": str(e)}


@app.get("/api/analytics/comparison")
async def get_analytics_comparison(hours: int = 24):
    """
    配信の比較分析データを取得

    Args:
        hours: 分析期間（時間）

    Returns:
        ルール別・プロバイダー別の比較データ
    """
    try:
        result = analytics_engine.get_delivery_comparison(hours=hours)
        return result
    except Exception as e:
        logger.error(f"Failed to get comparison: {e}")
        return {"success": False, "error": str(e)}


@app.get("/api/alerts/active")
async def get_active_alerts(hours: int = 24):
    """
    アクティブな配信アラートを取得

    Args:
        hours: 期間（時間）

    Returns:
        アクティブアラートのリスト
    """
    try:
        alerts = alert_manager.get_active_delivery_alerts(hours=hours)
        return {
            "success": True,
            "alerts": alerts,
            "count": len(alerts)
        }
    except Exception as e:
        logger.error(f"Failed to get active alerts: {e}")
        return {"success": False, "error": str(e), "alerts": []}


@app.post("/api/alerts/acknowledge/{alert_id}")
async def acknowledge_alert(alert_id: str):
    """
    アラートを確認済みにする

    Args:
        alert_id: アラートID

    Returns:
        成功したか
    """
    try:
        success = alert_manager.acknowledge_alert(alert_id)
        return {
            "success": success,
            "message": "Alert acknowledged" if success else "Alert not found"
        }
    except Exception as e:
        logger.error(f"Failed to acknowledge alert: {e}")
        return {"success": False, "error": str(e)}


@app.post("/api/analytics/check-alerts")
async def check_delivery_alerts(hours: int = 1):
    """
    配信統計を分析してアラートをチェック

    Args:
        hours: 分析期間（時間）

    Returns:
        発生したアラートのリスト
    """
    try:
        # 配信統計を取得
        delivery_stats = action_engine.delivery_logger.get_delivery_stats(hours=hours)

        # アラートをチェック
        alerts = alert_manager.check_delivery_alerts(
            delivery_stats=delivery_stats,
            hours=hours
        )

        return {
            "success": True,
            "alerts": alerts,
            "count": len(alerts)
        }
    except Exception as e:
        logger.error(f"Failed to check alerts: {e}")
        return {"success": False, "error": str(e), "alerts": []}


# ============================================
# メイン起動
# ============================================

def main():
    """メインエントリーポイント"""
    import uvicorn

    logger.info("🎯 統合ダッシュボードサーバー起動中...")
    logger.info(f"📂 プロジェクトルート: {project_root}")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8100,
        log_level="info"
    )


if __name__ == "__main__":
    main()

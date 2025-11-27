#!/usr/bin/env python3
"""
協議システム リアルタイムダッシュボード

このモジュールは、Claude Code + Codex MCP協議システムの
リアルタイム監視用Webダッシュボードを提供します。

フェーズ3実装:
- リアルタイム協議状況の可視化
- 統計情報の表示
- 学習データの分析
- パフォーマンスメトリクス
"""

import logging
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 既存モジュールのインポート
from claude_code_auto_consultation import IntegratedConsultationSystem

app = FastAPI(title="Consultation Dashboard")

# テンプレートディレクトリ
templates_dir = Path(__file__).parent.parent / "templates"
templates_dir.mkdir(exist_ok=True)

# グローバル変数
consultation_system = IntegratedConsultationSystem()
connected_clients: list[WebSocket] = []
consultation_history: list[dict] = []


@dataclass
class DashboardMetrics:
    """ダッシュボードメトリクス"""

    total_consultations: int = 0
    active_consultations: int = 0
    average_confidence: float = 0.0
    average_execution_time: float = 0.0
    consultation_rate: float = 0.0
    success_rate: float = 0.0
    complexity_distribution: dict[str, int] = None


class DashboardManager:
    """ダッシュボード管理"""

    def __init__(self) -> None:
        """初期化"""
        self.metrics = DashboardMetrics()
        self.recent_consultations = []
        self.max_history = 50

    def update_metrics(self, stats: dict[str, Any]) -> DashboardMetrics:
        """メトリクスを更新"""
        consultation_stats = stats.get("consultation_stats", {})

        self.metrics.total_consultations = consultation_stats.get("total", 0)
        self.metrics.active_consultations = stats.get("active_consultations", 0)

        # 成功率
        completed = consultation_stats.get("completed", 0)
        failed = consultation_stats.get("failed", 0)
        if completed + failed > 0:
            self.metrics.success_rate = completed / (completed + failed)

        # 協議率
        auto_triggered = consultation_stats.get("auto_triggered", 0)
        if self.metrics.total_consultations > 0:
            self.metrics.consultation_rate = auto_triggered / self.metrics.total_consultations

        # 複雑度分布
        self.metrics.complexity_distribution = self._calculate_complexity_distribution()

        return self.metrics

    def _calculate_complexity_distribution(self) -> dict[str, int]:
        """複雑度分布を計算"""
        distribution = {"TRIVIAL": 0, "SIMPLE": 0, "MODERATE": 0, "COMPLEX": 0, "CRITICAL": 0}

        # 最近の協議から集計
        for consultation in self.recent_consultations[-20:]:
            complexity = consultation.get("complexity", "MODERATE")
            if complexity in distribution:
                distribution[complexity] += 1

        return distribution

    def add_consultation(self, consultation_data: dict) -> None:
        """協議を追加"""
        self.recent_consultations.append(consultation_data)
        if len(self.recent_consultations) > self.max_history:
            self.recent_consultations.pop(0)


dashboard_manager = DashboardManager()


@app.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    """ダッシュボードのホームページ"""
    html_content = """
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Claude Code + Codex MCP 協議ダッシュボード</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #333;
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        .header {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 30px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
        }

        .header h1 {
            color: #333;
            font-size: 28px;
            margin-bottom: 10px;
        }

        .status {
            display: inline-block;
            padding: 5px 12px;
            background: #10b981;
            color: white;
            border-radius: 20px;
            font-size: 14px;
        }

        .status.offline {
            background: #ef4444;
        }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .metric-card {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s;
        }

        .metric-card:hover {
            transform: translateY(-5px);
        }

        .metric-label {
            color: #666;
            font-size: 14px;
            margin-bottom: 10px;
        }

        .metric-value {
            font-size: 32px;
            font-weight: bold;
            color: #333;
        }

        .metric-unit {
            color: #666;
            font-size: 16px;
            margin-left: 5px;
        }

        .chart-container {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 30px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
        }

        .consultation-log {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 12px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            max-height: 500px;
            overflow-y: auto;
        }

        .log-entry {
            padding: 12px;
            border-left: 4px solid #667eea;
            margin-bottom: 12px;
            background: #f9fafb;
            border-radius: 6px;
        }

        .log-entry.success {
            border-left-color: #10b981;
        }

        .log-entry.error {
            border-left-color: #ef4444;
        }

        .log-time {
            color: #666;
            font-size: 12px;
        }

        .complexity-bar {
            display: flex;
            height: 30px;
            border-radius: 6px;
            overflow: hidden;
            margin-top: 10px;
        }

        .complexity-segment {
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-size: 12px;
            font-weight: bold;
        }

        .complexity-segment.trivial { background: #10b981; }
        .complexity-segment.simple { background: #3b82f6; }
        .complexity-segment.moderate { background: #f59e0b; }
        .complexity-segment.complex { background: #ef4444; }
        .complexity-segment.critical { background: #dc2626; }

        #ws-status {
            position: fixed;
            bottom: 20px;
            right: 20px;
            padding: 10px 20px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            border-radius: 20px;
            font-size: 12px;
        }
    </style>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤝 Claude Code + Codex MCP 協議ダッシュボード</h1>
            <span class="status" id="system-status">システム稼働中</span>
        </div>

        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-label">総協議数</div>
                <div class="metric-value" id="total-consultations">0</div>
            </div>

            <div class="metric-card">
                <div class="metric-label">アクティブ協議</div>
                <div class="metric-value" id="active-consultations">0</div>
            </div>

            <div class="metric-card">
                <div class="metric-label">成功率</div>
                <div class="metric-value">
                    <span id="success-rate">0</span><span class="metric-unit">%</span>
                </div>
            </div>

            <div class="metric-card">
                <div class="metric-label">自動協議率</div>
                <div class="metric-value">
                    <span id="consultation-rate">0</span><span class="metric-unit">%</span>
                </div>
            </div>
        </div>

        <div class="chart-container">
            <h3>複雑度分布</h3>
            <div class="complexity-bar" id="complexity-bar">
                <!-- 動的に生成 -->
            </div>
        </div>

        <div class="chart-container">
            <h3>協議パフォーマンス</h3>
            <canvas id="performance-chart" width="400" height="100"></canvas>
        </div>

        <div class="consultation-log">
            <h3>最近の協議</h3>
            <div id="log-container">
                <!-- 動的に生成 -->
            </div>
        </div>
    </div>

    <div id="ws-status">WebSocket: 接続中...</div>

    <script>
        // WebSocket接続
        const ws = new WebSocket(`ws://localhost:8000/ws`);

        ws.onopen = function(event) {
            document.getElementById('ws-status').textContent = 'WebSocket: 接続済み';
            document.getElementById('ws-status').style.background = '#10b981';
        };

        ws.onmessage = function(event) {
            const data = JSON.parse(event.data);
            updateDashboard(data);
        };

        ws.onclose = function(event) {
            document.getElementById('ws-status').textContent = 'WebSocket: 切断';
            document.getElementById('ws-status').style.background = '#ef4444';
        };

        // パフォーマンスチャート
        const ctx = document.getElementById('performance-chart').getContext('2d');
        const performanceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: '信頼度',
                    data: [],
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    tension: 0.4
                }, {
                    label: '実行時間 (秒)',
                    data: [],
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 1
                    }
                }
            }
        });

        function updateDashboard(data) {
            // メトリクスの更新
            if (data.metrics) {
                document.getElementById('total-consultations').textContent =
                    data.metrics.total_consultations || 0;
                document.getElementById('active-consultations').textContent =
                    data.metrics.active_consultations || 0;
                document.getElementById('success-rate').textContent =
                    Math.round((data.metrics.success_rate || 0) * 100);
                document.getElementById('consultation-rate').textContent =
                    Math.round((data.metrics.consultation_rate || 0) * 100);

                // 複雑度分布の更新
                updateComplexityBar(data.metrics.complexity_distribution);
            }

            // ログの更新
            if (data.log) {
                addLogEntry(data.log);
            }

            // チャートの更新
            if (data.chart_data) {
                updateChart(data.chart_data);
            }
        }

        function updateComplexityBar(distribution) {
            if (!distribution) return;

            const bar = document.getElementById('complexity-bar');
            const total = Object.values(distribution).reduce((a, b) => a + b, 0);

            if (total === 0) return;

            bar.innerHTML = '';

            const complexityClasses = {
                'TRIVIAL': 'trivial',
                'SIMPLE': 'simple',
                'MODERATE': 'moderate',
                'COMPLEX': 'complex',
                'CRITICAL': 'critical'
            };

            for (const [level, count] of Object.entries(distribution)) {
                if (count > 0) {
                    const segment = document.createElement('div');
                    segment.className = `complexity-segment ${complexityClasses[level]}`;
                    segment.style.width = `${(count / total) * 100}%`;
                    segment.textContent = `${level}: ${count}`;
                    bar.appendChild(segment);
                }
            }
        }

        function addLogEntry(log) {
            const container = document.getElementById('log-container');
            const entry = document.createElement('div');
            entry.className = `log-entry ${log.status}`;

            const time = new Date(log.timestamp).toLocaleTimeString();

            entry.innerHTML = `
                <div class="log-time">${time}</div>
                <div>${log.message}</div>
                ${log.details ? `<div style="font-size: 12px; color: #666;">${log.details}</div>` : ''}
            `;

            container.insertBefore(entry, container.firstChild);

            // 最大20エントリまで
            while (container.children.length > 20) {
                container.removeChild(container.lastChild);
            }
        }

        function updateChart(chartData) {
            // チャートデータを追加
            performanceChart.data.labels.push(chartData.label);
            performanceChart.data.datasets[0].data.push(chartData.confidence);
            performanceChart.data.datasets[1].data.push(chartData.execution_time);

            // 最大20データポイント
            if (performanceChart.data.labels.length > 20) {
                performanceChart.data.labels.shift();
                performanceChart.data.datasets[0].data.shift();
                performanceChart.data.datasets[1].data.shift();
            }

            performanceChart.update();
        }

        // 定期的にメトリクスを取得
        setInterval(async () => {
            try {
                const response = await fetch('/api/metrics');
                const data = await response.json();
                updateDashboard({ metrics: data });
            } catch (error) {
                console.error('Failed to fetch metrics:', error);
            }
        }, 5000);
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """WebSocket接続エンドポイント"""
    await websocket.accept()
    connected_clients.append(websocket)

    try:
        # 初期データを送信
        stats = consultation_system.get_stats()
        metrics = dashboard_manager.update_metrics(stats)
        await websocket.send_json({"metrics": asdict(metrics)})

        while True:
            # クライアントからのメッセージを待つ
            await websocket.receive_text()
            # 必要に応じて処理

    except WebSocketDisconnect:
        connected_clients.remove(websocket)


@app.get("/api/metrics")
async def get_metrics() -> dict[str, Any]:
    """メトリクスを取得"""
    stats = consultation_system.get_stats()
    metrics = dashboard_manager.update_metrics(stats)
    return asdict(metrics)


@app.post("/api/consultation")
async def trigger_consultation(request: dict[str, Any]) -> dict[str, str | bool]:
    """協議をトリガー"""
    task_description = request.get("task", "")
    context = request.get("context", {})

    # 協議を実行
    _result, consultation_result = await consultation_system.process_task(
        task_description, context, auto_consult=True
    )

    # ログエントリを作成
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "message": f"協議: {task_description[:50]}...",
        "status": "success" if consultation_result else "info",
        "details": f"信頼度: {consultation_result.confidence:.2%}"
        if consultation_result
        else "協議不要",
    }

    # 接続されているクライアントに送信
    for client in connected_clients:
        try:
            await client.send_json({"log": log_entry})
        except Exception as e:
            logger.warning(f"Failed to send update to client: {e}")

    return {"status": "ok", "consultation_triggered": consultation_result is not None}


async def broadcast_update(data: dict) -> None:
    """すべてのクライアントに更新を送信"""
    for client in connected_clients:
        try:
            await client.send_json(data)
        except Exception as e:
            logger.warning(f"Failed to broadcast update to client: {e}")


def run_dashboard(host: str | None = None, port: int = 8000) -> None:
    """ダッシュボードを実行

    Args:
        host: バインドするホスト（デフォルト: 127.0.0.1、環境変数DASHBOARD_HOSTで変更可）
        port: ポート番号
    """
    if host is None:
        host = os.getenv("DASHBOARD_HOST", "127.0.0.1")
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    print("🚀 協議ダッシュボードを起動中...")
    print("📊 http://localhost:8000 でアクセスしてください")
    run_dashboard()

#!/usr/bin/env python3
"""
PDCAダッシュボード - Webインターフェース
リアルタイムで品質メトリクスと違反状況を表示
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, render_template

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder="../templates")


def load_project_memory() -> dict[str, Any]:
    """プロジェクトメモリの読み込み"""
    memory_file = Path("project_memory.json")
    if memory_file.exists():
        with open(memory_file, encoding="utf-8") as f:
            return json.load(f)
    return {}


def load_pdca_config() -> dict[str, Any]:
    """PDCA設定の読み込み"""
    config_file = Path("pdca_config.json")
    if config_file.exists():
        with open(config_file, encoding="utf-8") as f:
            return json.load(f)
    return {}


@app.route("/")
def dashboard() -> str:
    """メインダッシュボード"""
    memory = load_project_memory()
    config = load_pdca_config()

    # テンプレートに渡すデータ
    context = {
        "project_name": memory.get("metadata", {}).get("project_name", "Unknown"),
        "last_updated": datetime.now().strftime("%Y年%m月%d日 %H:%M:%S"),
        "quality_metrics": memory.get("quality_metrics", {}),
        "permanent_rules": memory.get("permanent_rules", []),
        "failed_patterns": memory.get("failed_patterns", []),
        "success_patterns": memory.get("success_patterns", []),
        "system_config": config,
    }

    return render_template("pdca_dashboard.html", **context)


@app.route("/realtime")
def realtime_dashboard() -> str:
    """リアルタイムダッシュボード"""
    return render_template("pdca_realtime_dashboard.html")


@app.route("/api/metrics")
def get_metrics() -> Response:
    """メトリクスAPI"""
    memory = load_project_memory()
    return jsonify(
        {
            "timestamp": datetime.now().isoformat(),
            "metrics": memory.get("quality_metrics", {}),
            "compliance_rate": memory.get("quality_metrics", {}).get("compliance_rate", 0),
            "violations_count": sum(
                1 for p in memory.get("failed_patterns", []) if p.get("occurrences", 0) > 0
            ),
        }
    )


@app.route("/api/violations")
def get_violations() -> Response:
    """違反情報API"""
    memory = load_project_memory()
    violations = []

    for pattern in memory.get("failed_patterns", []):
        if pattern.get("occurrences", 0) > 0:
            violations.append(
                {
                    "pattern": pattern.get("pattern"),
                    "occurrences": pattern.get("occurrences"),
                    "severity": pattern.get("severity"),
                    "last_seen": pattern.get("last_seen"),
                }
            )

    return jsonify(
        {
            "timestamp": datetime.now().isoformat(),
            "violations": violations,
            "total": len(violations),
        }
    )


@app.route("/api/rules")
def get_rules() -> Response:
    """ルール一覧API"""
    memory = load_project_memory()
    return jsonify(
        {
            "timestamp": datetime.now().isoformat(),
            "rules": memory.get("permanent_rules", []),
            "total": len(memory.get("permanent_rules", [])),
        }
    )


@app.route("/api/health")
def health_check() -> Response:
    """ヘルスチェックAPI"""
    return jsonify(
        {"status": "healthy", "timestamp": datetime.now().isoformat(), "service": "PDCA Dashboard"}
    )


def start_dashboard(port: int = 5000, debug: bool = False) -> None:
    """
    ダッシュボード起動

    Args:
        port: ポート番号
        debug: デバッグモード

    Note:
        デフォルトでローカルホスト(127.0.0.1)にバインド
        外部アクセスを許可する場合は環境変数 PDCA_DASHBOARD_HOST を設定
    """
    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("PDCA_DASHBOARD_HOST", "127.0.0.1")
    logger.info(f"🚀 PDCAダッシュボードを起動中... http://{host}:{port}")
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    # ポート設定
    config = load_pdca_config()
    port = config.get("system", {}).get("dashboard_port", 5000)

    # ダッシュボード起動
    start_dashboard(port=port, debug=True)

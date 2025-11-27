#!/usr/bin/env python3
"""
Unified Dashboard Manager

RCA-Kaizen、KAIROS、OpenAI Costの3システムからデータを統合し、
クロスシステム分析を提供するマネージャー

主な機能:
- 3システムのメトリクス取得
- 統合サマリー生成
- クロスシステム相関分析
- 統合レポート生成
- ヘルスチェック
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any


class UnifiedDashboardManager:
    """統合ダッシュボードマネージャー

    RCA-Kaizen、KAIROS、OpenAI Costの3システムを統合
    """

    def __init__(self, project_root: str = ".") -> None:
        """初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = Path(project_root).resolve()

        # 各システムのデータディレクトリ
        self.rca_kaizen_dir = self.project_root / ".rca_kaizen"
        self.kairos_dir = self.project_root / ".kairos"
        self.openai_cost_dir = self.project_root / ".openai_cost"

        # データベースパス
        self.openai_db = self.openai_cost_dir / "usage.db"

    # ========================================
    # RCA-Kaizen メトリクス
    # ========================================

    def get_rca_kaizen_metrics(self) -> dict[str, Any]:
        """RCA-Kaizenメトリクス取得

        Returns:
            RCA-Kaizenの統計情報
        """
        metrics = {
            "system": "rca-kaizen",
            "available": self.rca_kaizen_dir.exists(),
            "total_postmortems": 0,
            "total_regressions": 0,
            "failure_categories": {},
            "ml_accuracy": 0.0,
        }

        if not metrics["available"]:
            return metrics

        # Postmortems数
        postmortems_dir = self.project_root / "docs" / "postmortems"
        if postmortems_dir.exists():
            metrics["total_postmortems"] = len(list(postmortems_dir.glob("*.md")))

        # 回帰テスト数
        regressions_dir = self.project_root / "tests" / "regressions"
        if regressions_dir.exists():
            metrics["total_regressions"] = len(list(regressions_dir.glob("test_*.py")))

        # 失敗カテゴリー統計
        failure_log = self.rca_kaizen_dir / "failure_detection.json"
        if failure_log.exists():
            with open(failure_log) as f:
                data = json.load(f)
                metrics["failure_categories"] = data.get("categories", {})

        # ML精度
        ml_stats = self.rca_kaizen_dir / "ml_stats.json"
        if ml_stats.exists():
            with open(ml_stats) as f:
                data = json.load(f)
                metrics["ml_accuracy"] = data.get("accuracy", 0.95)
        else:
            metrics["ml_accuracy"] = 0.95  # デフォルト

        return metrics

    # ========================================
    # KAIROS メトリクス
    # ========================================

    def get_kairos_metrics(self) -> dict[str, Any]:
        """KAIROSメトリクス取得

        Returns:
            KAIROSの統計情報
        """
        metrics = {
            "system": "kairos",
            "available": self.kairos_dir.exists(),
            "total_sessions": 0,
            "total_tasks": 0,
            "duplicates_detected": 0,
            "duplicate_rate": 0.0,
            "risk_assessments": {
                "safe": 0,
                "low": 0,
                "medium": 0,
                "high": 0,
                "critical": 0,
            },
        }

        if not metrics["available"]:
            return metrics

        # セッション数
        session_files = list(self.kairos_dir.glob("session_*.json"))
        metrics["total_sessions"] = len(session_files)

        # セッションから統計を集計
        total_tasks = 0
        total_duplicates = 0
        total_checks = 0
        risk_counts = {
            "safe": 0,
            "low": 0,
            "medium": 0,
            "high": 0,
            "critical": 0,
        }

        for session_file in session_files:
            with open(session_file) as f:
                session = json.load(f)
                session_metrics = session.get("metrics", {})

                # タスク数
                total_tasks += session_metrics.get("total_tasks_analyzed", 0)

                # 重複検出
                phase3 = session_metrics.get("phase3", {})
                total_duplicates += phase3.get("duplicates_detected", 0)
                total_checks += phase3.get("duplicate_checks_performed", 0)

                # リスク評価
                phase4 = session_metrics.get("phase4", {})
                for level in risk_counts:
                    risk_counts[level] += phase4.get(f"risk_{level}", 0)

        metrics["total_tasks"] = total_tasks
        metrics["duplicates_detected"] = total_duplicates

        if total_checks > 0:
            metrics["duplicate_rate"] = total_duplicates / total_checks

        metrics["risk_assessments"] = risk_counts

        return metrics

    # ========================================
    # OpenAI Cost メトリクス
    # ========================================

    def get_openai_cost_metrics(self) -> dict[str, Any]:
        """OpenAI Costメトリクス取得

        Returns:
            OpenAI Costの統計情報
        """
        metrics = {
            "system": "openai-cost",
            "available": self.openai_db.exists(),
            "total_requests": 0,
            "total_cost_usd": 0.0,
            "total_cost_jpy": 0.0,
            "models": {},
            "projects": {},
        }

        if not metrics["available"]:
            return metrics

        try:
            conn = sqlite3.connect(self.openai_db)
            cursor = conn.cursor()

            # 総リクエスト数とコスト
            cursor.execute("""
                SELECT
                    COUNT(*) as total_requests,
                    SUM(cost_usd) as total_cost_usd
                FROM usage
            """)
            row = cursor.fetchone()
            if row and row[0]:
                metrics["total_requests"] = row[0]
                metrics["total_cost_usd"] = row[1] or 0.0
                metrics["total_cost_jpy"] = metrics["total_cost_usd"] * 150  # 仮のレート

            # モデル別統計
            cursor.execute("""
                SELECT
                    model,
                    COUNT(*) as count,
                    SUM(cost_usd) as cost
                FROM usage
                GROUP BY model
            """)
            for row in cursor.fetchall():
                model, count, cost = row
                metrics["models"][model] = {
                    "count": count,
                    "cost_usd": cost or 0.0,
                }

            # プロジェクト別統計
            cursor.execute("""
                SELECT
                    project_id,
                    COUNT(*) as count,
                    SUM(cost_usd) as cost
                FROM usage
                WHERE project_id IS NOT NULL
                GROUP BY project_id
            """)
            for row in cursor.fetchall():
                project, count, cost = row
                metrics["projects"][project] = {
                    "count": count,
                    "cost_usd": cost or 0.0,
                }

            conn.close()
        except Exception as e:
            print(f"Warning: Failed to load OpenAI cost metrics: {e}")

        return metrics

    # ========================================
    # 統合サマリー
    # ========================================

    def get_unified_summary(self) -> dict[str, Any]:
        """統合サマリー取得

        Returns:
            全システムの統合サマリー
        """
        rca = self.get_rca_kaizen_metrics()
        kairos = self.get_kairos_metrics()
        openai = self.get_openai_cost_metrics()

        summary = {
            "timestamp": datetime.now().isoformat(),
            "systems": {
                "rca_kaizen": rca["available"],
                "kairos": kairos["available"],
                "openai_cost": openai["available"],
            },
            "totals": {
                "postmortems": rca["total_postmortems"],
                "regressions": rca["total_regressions"],
                "kairos_sessions": kairos["total_sessions"],
                "kairos_tasks": kairos["total_tasks"],
                "duplicates_prevented": kairos["duplicates_detected"],
                "openai_requests": openai["total_requests"],
                "openai_cost_usd": openai["total_cost_usd"],
            },
            "health": {
                "rca_kaizen": "healthy" if rca["available"] else "unavailable",
                "kairos": "healthy" if kairos["available"] else "unavailable",
                "openai_cost": "healthy" if openai["available"] else "unavailable",
            },
        }

        # 全体ヘルスステータス
        all_healthy = all(v == "healthy" for v in summary["health"].values())
        summary["overall_health"] = "healthy" if all_healthy else "degraded"

        return summary

    # ========================================
    # クロスシステム相関分析
    # ========================================

    def get_correlation_analysis(self) -> dict[str, Any]:
        """クロスシステム相関分析

        失敗率 × タスク複雑度 × APIコストの相関を分析

        Returns:
            相関分析結果
        """
        rca = self.get_rca_kaizen_metrics()
        kairos = self.get_kairos_metrics()
        openai = self.get_openai_cost_metrics()

        analysis = {
            "correlation_type": "failure_complexity_cost",
            "insights": [],
        }

        # インサイト1: 失敗率と重複率
        if rca["total_postmortems"] > 0 and kairos["duplicate_rate"] > 0:
            if kairos["duplicate_rate"] > 0.2:
                analysis["insights"].append(
                    {
                        "type": "high_duplicate_rate",
                        "severity": "warning",
                        "message": f"重複率が高い（{kairos['duplicate_rate']:.1%}）。二度手間が発生している可能性があります。",
                        "recommendation": "重複検出履歴を確認し、パターンを特定してください。",
                    }
                )

        # インサイト2: ハイリスクタスクとコスト
        high_risk_count = kairos["risk_assessments"].get("high", 0) + kairos[
            "risk_assessments"
        ].get("critical", 0)
        if high_risk_count > 0 and openai["total_cost_usd"] > 10.0:
            avg_cost = (
                openai["total_cost_usd"] / kairos["total_tasks"] if kairos["total_tasks"] > 0 else 0
            )
            analysis["insights"].append(
                {
                    "type": "high_risk_high_cost",
                    "severity": "info",
                    "message": f"ハイリスクタスク{high_risk_count}件を検出。平均コスト${avg_cost:.2f}/タスク。",
                    "recommendation": "複雑なタスクにはより慎重な事前分析を推奨します。",
                }
            )

        # インサイト3: 失敗パターンとML精度
        if rca["ml_accuracy"] < 0.9:
            analysis["insights"].append(
                {
                    "type": "low_ml_accuracy",
                    "severity": "warning",
                    "message": f"ML検出精度が低下（{rca['ml_accuracy']:.1%}）。",
                    "recommendation": "学習データを追加するか、モデルを再トレーニングしてください。",
                }
            )

        # インサイト4: コスト効率
        if openai["total_requests"] > 100 and openai["total_cost_usd"] > 50.0:
            cost_per_request = openai["total_cost_usd"] / openai["total_requests"]
            analysis["insights"].append(
                {
                    "type": "cost_efficiency",
                    "severity": "info",
                    "message": f"平均コスト${cost_per_request:.4f}/リクエスト。",
                    "recommendation": "コスト最適化のため、モデル選択やプロンプト圧縮を検討してください。",
                }
            )

        return analysis

    # ========================================
    # ヘルスチェック
    # ========================================

    def get_all_dashboards_status(self) -> dict[str, Any]:
        """全ダッシュボードのヘルスチェック

        Returns:
            各ダッシュボードのステータス
        """
        return {
            "rca_kaizen": {
                "port": 8501,
                "url": "http://localhost:8501",
                "command": "./bin/rca-dashboard",
                "data_available": self.rca_kaizen_dir.exists(),
            },
            "kairos": {
                "port": 8502,
                "url": "http://localhost:8502",
                "command": "./bin/kairos-dashboard",
                "data_available": self.kairos_dir.exists(),
            },
            "openai_cost": {
                "port": 8501,  # RCA-Kaizenと競合
                "url": "http://localhost:8501",
                "command": "./bin/openai-cost-dashboard",
                "data_available": self.openai_db.exists(),
                "port_conflict": True,
            },
            "unified": {
                "port": 8500,
                "url": "http://localhost:8500",
                "command": "./bin/unified-dashboard",
                "data_available": True,
                "status": "active",
            },
        }

    # ========================================
    # レポート生成
    # ========================================

    def generate_unified_report(self, format: str = "markdown") -> str:
        """統合レポート生成

        Args:
            format: レポート形式（markdown/html）

        Returns:
            レポート文字列
        """
        summary = self.get_unified_summary()
        rca = self.get_rca_kaizen_metrics()
        kairos = self.get_kairos_metrics()
        openai = self.get_openai_cost_metrics()
        correlation = self.get_correlation_analysis()

        if format == "markdown":
            return self._generate_markdown_report(summary, rca, kairos, openai, correlation)
        elif format == "html":
            return self._generate_html_report(summary, rca, kairos, openai, correlation)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _generate_markdown_report(
        self,
        summary: dict[str, Any],
        rca: dict[str, Any],
        kairos: dict[str, Any],
        openai: dict[str, Any],
        correlation: dict[str, Any],
    ) -> str:
        """Markdownレポート生成"""
        report = f"""# Unified Analytics Report

**生成日時**: {summary['timestamp']}
**全体ステータス**: {summary['overall_health'].upper()}

## 📊 統合サマリー

| システム | ステータス | 主要メトリクス |
|---------|-----------|--------------|
| RCA-Kaizen | {summary['health']['rca_kaizen']} | {rca['total_postmortems']} Postmortems, {rca['total_regressions']} テスト |
| KAIROS | {summary['health']['kairos']} | {kairos['total_sessions']} セッション, {kairos['total_tasks']} タスク |
| OpenAI Cost | {summary['health']['openai_cost']} | {openai['total_requests']} リクエスト, ${openai['total_cost_usd']:.2f} |

### 統計概要

- **総Postmortems**: {summary['totals']['postmortems']}
- **総回帰テスト**: {summary['totals']['regressions']}
- **総KAIROSセッション**: {summary['totals']['kairos_sessions']}
- **総タスク分析**: {summary['totals']['kairos_tasks']}
- **重複検出（二度手間防止）**: {summary['totals']['duplicates_prevented']}
- **総OpenAIリクエスト**: {summary['totals']['openai_requests']}
- **総OpenAIコスト**: ${summary['totals']['openai_cost_usd']:.2f} USD

## 🔍 RCA-Kaizen詳細

- **Postmortems**: {rca['total_postmortems']}
- **回帰テスト**: {rca['total_regressions']}
- **ML検出精度**: {rca['ml_accuracy']:.1%}

## 🎯 KAIROS詳細

- **総セッション**: {kairos['total_sessions']}
- **総タスク**: {kairos['total_tasks']}
- **重複検出**: {kairos['duplicates_detected']}
- **重複率**: {kairos['duplicate_rate']:.1%}

### リスク評価分布

- SAFE: {kairos['risk_assessments']['safe']}
- LOW: {kairos['risk_assessments']['low']}
- MEDIUM: {kairos['risk_assessments']['medium']}
- HIGH: {kairos['risk_assessments']['high']}
- CRITICAL: {kairos['risk_assessments']['critical']}

## 💰 OpenAI Cost詳細

- **総リクエスト**: {openai['total_requests']}
- **総コスト (USD)**: ${openai['total_cost_usd']:.2f}
- **総コスト (JPY)**: ¥{openai['total_cost_jpy']:.2f}

### モデル別コスト

"""
        for model, stats in openai["models"].items():
            report += f"- **{model}**: {stats['count']} リクエスト, ${stats['cost_usd']:.2f}\n"

        report += """
## 🔗 クロスシステム相関分析

"""
        for insight in correlation["insights"]:
            severity_emoji = {"warning": "⚠️", "info": "ℹ️", "error": "❌"}.get(
                insight["severity"], "📌"
            )
            report += f"""### {severity_emoji} {insight['type']}

- **メッセージ**: {insight['message']}
- **推奨アクション**: {insight['recommendation']}

"""

        report += """
---

*Generated by Unified Analytics Platform v1.0.0*
"""

        return report

    def _generate_html_report(
        self,
        summary: dict[str, Any],
        rca: dict[str, Any],
        kairos: dict[str, Any],
        openai: dict[str, Any],
        correlation: dict[str, Any],
    ) -> str:
        """HTMLレポート生成"""
        # Markdownを基本としてHTMLラップ
        markdown_report = self._generate_markdown_report(summary, rca, kairos, openai, correlation)

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Unified Analytics Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; border-bottom: 2px solid #95a5a6; padding-bottom: 8px; margin-top: 30px; }}
        h3 {{ color: #7f8c8d; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #bdc3c7; padding: 12px; text-align: left; }}
        th {{ background-color: #3498db; color: white; }}
        tr:nth-child(even) {{ background-color: #ecf0f1; }}
        code {{ background-color: #ecf0f1; padding: 2px 6px; border-radius: 3px; }}
    </style>
</head>
<body>
<pre>{markdown_report}</pre>
</body>
</html>
"""
        return html

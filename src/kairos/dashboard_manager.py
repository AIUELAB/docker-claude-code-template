#!/usr/bin/env python3
"""
KAIROS Dashboard Manager
ダッシュボード用のデータ管理とレポート生成
"""

import json
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class DashboardManager:
    """KAIROSダッシュボードマネージャー"""

    def __init__(self, project_root: str = ".") -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.kairos_dir = self.project_root / ".kairos"
        self.kairos_dir.mkdir(exist_ok=True)

    def get_all_sessions(self) -> list[dict[str, Any]]:
        """
        全セッションデータを取得

        Returns:
            セッションデータのリスト
        """
        sessions = []

        # .kairos/session_*.json ファイルを検索
        for session_file in self.kairos_dir.glob("session_*.json"):
            try:
                with session_file.open() as f:
                    session_data = json.load(f)
                    session_data["file_path"] = str(session_file)
                    sessions.append(session_data)
            except Exception as e:
                logger.warning(f"Failed to load session {session_file}: {e}")

        # セッションIDでソート（新しい順）
        sessions.sort(key=lambda x: x.get("session_id", ""), reverse=True)

        return sessions

    def get_session_by_id(self, session_id: str) -> dict[str, Any] | None:
        """
        特定のセッションデータを取得

        Args:
            session_id: セッションID

        Returns:
            セッションデータ（存在しない場合はNone）
        """
        session_file = self.kairos_dir / f"session_{session_id}.json"

        if not session_file.exists():
            return None

        try:
            with session_file.open() as f:
                session_data = json.load(f)
                session_data["file_path"] = str(session_file)
                return session_data
        except Exception as e:
            logger.error(f"Failed to load session {session_id}: {e}")
            return None

    def get_aggregate_statistics(self) -> dict[str, Any]:
        """
        全セッションの集計統計を取得

        Returns:
            集計統計
        """
        sessions = self.get_all_sessions()

        if not sessions:
            return {
                "total_sessions": 0,
                "total_tasks": 0,
                "total_duplicates": 0,
                "total_failures": 0,
                "average_risk_score": 0,
                "risk_distribution": {},
                "phase_stats": {},
            }

        total_tasks = 0
        total_duplicates = 0
        defaultdict(int)

        # Phase別統計
        phase_stats = {
            "phase1_2": {"tasks_analyzed": 0},
            "phase3": {
                "duplicates_detected": 0,
                "history_size": 0,
                "failures_learned": 0,
            },
            "phase4": {
                "assessments_performed": 0,
                "warnings_issued": 0,
                "executions_prevented": 0,
            },
            "phase5": {
                "serena_saves": 0,
                "pdca_registrations": 0,
                "rca_kaizen_records": 0,
            },
        }

        for session in sessions:
            # メトリクス
            metrics = session.get("metrics", {})
            total_tasks += metrics.get("total_tasks_analyzed", 0)

            # Phase 3統計
            dup_stats = session.get("duplicate_detector_stats", {})
            total_duplicates += dup_stats.get("duplicates_detected", 0)
            phase_stats["phase3"]["duplicates_detected"] += dup_stats.get("duplicates_detected", 0)
            phase_stats["phase3"]["history_size"] += dup_stats.get("history_size", 0)

            learning_stats = session.get("learning_engine_stats", {})
            phase_stats["phase3"]["failures_learned"] += learning_stats.get("total_failures", 0)

            # Phase 4統計
            prevention_stats = session.get("prevention_engine_stats", {})
            phase_stats["phase4"]["assessments_performed"] += prevention_stats.get(
                "assessments_performed", 0
            )
            phase_stats["phase4"]["warnings_issued"] += prevention_stats.get("warnings_issued", 0)
            phase_stats["phase4"]["executions_prevented"] += prevention_stats.get(
                "executions_prevented", 0
            )

            # Phase 5統計
            integration_stats = session.get("integration_stats", {})
            phase_stats["phase5"]["serena_saves"] += integration_stats.get("serena_saves", 0)
            phase_stats["phase5"]["pdca_registrations"] += integration_stats.get(
                "pdca_registrations", 0
            )
            phase_stats["phase5"]["rca_kaizen_records"] += integration_stats.get(
                "rca_kaizen_records", 0
            )

            # Phase 1-2統計
            phase_stats["phase1_2"]["tasks_analyzed"] += metrics.get("total_tasks_analyzed", 0)

        return {
            "total_sessions": len(sessions),
            "total_tasks": total_tasks,
            "total_duplicates": total_duplicates,
            "duplicate_rate": (total_duplicates / total_tasks if total_tasks > 0 else 0),
            "phase_stats": phase_stats,
        }

    def get_risk_distribution(self) -> dict[str, int]:
        """
        リスクレベル分布を取得

        Returns:
            リスクレベル別のタスク数
        """
        # TODO: 実装（タスク履歴からリスク評価を集計）
        return {
            "SAFE": 0,
            "LOW": 0,
            "MEDIUM": 0,
            "HIGH": 0,
            "CRITICAL": 0,
        }

    def get_recent_sessions(self, days: int = 7) -> list[dict[str, Any]]:
        """
        最近のセッションを取得

        Args:
            days: 取得する日数

        Returns:
            最近のセッションリスト
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        all_sessions = self.get_all_sessions()

        recent_sessions = []
        for session in all_sessions:
            session_id = session.get("session_id", "")
            if not session_id:
                continue

            try:
                # session_id: YYYYMMDD_HHMMSS
                session_date = datetime.strptime(session_id, "%Y%m%d_%H%M%S")
                if session_date >= cutoff_date:
                    recent_sessions.append(session)
            except ValueError:
                # 形式が異なる場合はスキップ
                continue

        return recent_sessions

    def generate_session_report(self, session_id: str, format: str = "markdown") -> str:
        """
        セッションレポートを生成

        Args:
            session_id: セッションID
            format: レポート形式（markdown/html）

        Returns:
            レポート文字列
        """
        session = self.get_session_by_id(session_id)

        if not session:
            return f"❌ Session {session_id} not found"

        if format == "markdown":
            return self._generate_markdown_report(session)
        elif format == "html":
            return self._generate_html_report(session)
        else:
            return f"❌ Unsupported format: {format}"

    def _generate_markdown_report(self, session: dict[str, Any]) -> str:
        """Markdownレポート生成"""
        session_id = session.get("session_id", "unknown")
        duration = session.get("duration_seconds", 0)
        metrics = session.get("metrics", {})

        report = f"""# KAIROS Session Report

**Session ID**: {session_id}
**Duration**: {duration:.2f} seconds
**Date**: {session_id[:8]}

## 📊 Overview

- **Total Tasks Analyzed**: {metrics.get('total_tasks_analyzed', 0)}
- **Delegations**: {metrics.get('total_delegations', 0)}

## Phase 1-2: Foundation & Orchestration

- Tasks Analyzed: {metrics.get('total_tasks_analyzed', 0)}
- Delegations: {metrics.get('total_delegations', 0)}

"""

        # Phase 3統計
        if "duplicate_detector_stats" in session:
            dup_stats = session["duplicate_detector_stats"]
            report += f"""## Phase 3: Memory & Learning

### Duplicate Detection
- Total Checks: {dup_stats.get('total_checks', 0)}
- Duplicates Detected: {dup_stats.get('duplicates_detected', 0)}
- History Size: {dup_stats.get('history_size', 0)}
- Duplicate Rate: {dup_stats.get('duplicate_rate', 0):.1%}

"""

        if "learning_engine_stats" in session:
            learning_stats = session["learning_engine_stats"]
            report += f"""### Failure Learning
- Total Failures: {learning_stats.get('total_failures', 0)}
- Known Issues Detected: {learning_stats.get('known_issues_detected', 0)}

"""

        # Phase 4統計
        if "prevention_engine_stats" in session:
            prevention_stats = session["prevention_engine_stats"]
            report += f"""## Phase 4: Proactive Prevention

- Risk Assessments: {prevention_stats.get('assessments_performed', 0)}
- Warnings Issued: {prevention_stats.get('warnings_issued', 0)}
- Executions Prevented: {prevention_stats.get('executions_prevented', 0)}

"""

        # Phase 5統計
        if "integration_stats" in session:
            integration_stats = session["integration_stats"]
            report += f"""## Phase 5: System Integration

- Serena Saves: {integration_stats.get('serena_saves', 0)}
- PDCA Registrations: {integration_stats.get('pdca_registrations', 0)}
- RCA-Kaizen Records: {integration_stats.get('rca_kaizen_records', 0)}

**Integration Status**:
- Serena: {'✅' if integration_stats.get('serena_enabled') else '❌'}
- PDCA: {'✅' if integration_stats.get('pdca_enabled') else '❌'}
- RCA-Kaizen: {'✅' if integration_stats.get('rca_kaizen_enabled') else '❌'}

"""

        report += """
---
*Generated by KAIROS Dashboard*
"""

        return report

    def _generate_html_report(self, session: dict[str, Any]) -> str:
        """HTMLレポート生成"""
        # Markdownをベースにして、簡易的なHTML変換
        markdown_report = self._generate_markdown_report(session)

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>KAIROS Session Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 5px; }}
        h3 {{ color: #7f8c8d; }}
        code {{ background-color: #ecf0f1; padding: 2px 5px; border-radius: 3px; }}
        ul {{ line-height: 1.8; }}
    </style>
</head>
<body>
    <pre>{markdown_report}</pre>
</body>
</html>
"""
        return html

    def get_integration_status(self) -> dict[str, Any]:
        """
        統合システムのステータスを取得

        Returns:
            統合システムステータス
        """
        # 最新セッションから取得
        sessions = self.get_all_sessions()

        if not sessions:
            return {
                "serena_enabled": False,
                "pdca_enabled": False,
                "rca_kaizen_enabled": False,
            }

        latest_session = sessions[0]
        integration_stats = latest_session.get("integration_stats", {})

        return {
            "serena_enabled": integration_stats.get("serena_enabled", False),
            "serena_available": integration_stats.get("serena_available", False),
            "pdca_enabled": integration_stats.get("pdca_enabled", False),
            "pdca_available": integration_stats.get("pdca_available", False),
            "rca_kaizen_enabled": integration_stats.get("rca_kaizen_enabled", False),
        }

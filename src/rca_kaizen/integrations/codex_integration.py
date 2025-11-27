"""
RCA-Kaizen Loop: Codex MCP協議システム統合

Claude CodeとCodex MCPの協議結果をRCA-Kaizen Loopに統合
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from ..failure_detector import FailureEvent, FailureSeverity
from ..ml_analyzer import RCAInsight

logger = logging.getLogger(__name__)


class CodexIntegration:
    """Codex MCP協議システム統合"""

    def __init__(self, project_root: Path, codex_api_url: str = "http://localhost:8765") -> None:
        self.project_root = project_root
        self.codex_api_url = codex_api_url
        self.enabled = self._check_codex_availability()

    def _check_codex_availability(self) -> bool:
        """Codex MCPサーバーの可用性をチェック"""
        try:
            response = httpx.get(f"{self.codex_api_url}/health", timeout=2.0)
            available = response.status_code == 200
            if available:
                logger.info("Codex MCP server is available")
            else:
                logger.warning("Codex MCP server is not responding")
            return available
        except Exception as e:
            logger.warning(f"Codex MCP server not available: {e}")
            return False

    async def consult_on_failure(
        self, event: FailureEvent, claude_insight: RCAInsight | None = None
    ) -> dict[str, Any]:
        """失敗イベントについてCodex MCPと協議"""

        if not self.enabled:
            logger.warning("Codex MCP not available, skipping consultation")
            return {"status": "skipped", "reason": "codex_unavailable"}

        # 協議リクエストを構築
        consultation_request = {
            "type": "rca_analysis",
            "timestamp": datetime.now().isoformat(),
            "event": {
                "title": event.title,
                "description": event.description,
                "category": event.category.value,
                "severity": event.severity.value,
                "stack_trace": event.stack_trace,
                "affected_modules": event.affected_modules or [],
            },
            "claude_insight": {
                "confidence": claude_insight.confidence if claude_insight else 0.0,
                "root_causes": claude_insight.root_causes if claude_insight else [],
                "suggested_actions": claude_insight.suggested_actions if claude_insight else [],
                "risk_score": claude_insight.risk_score if claude_insight else 0.0,
            }
            if claude_insight
            else None,
            "mode": "detailed"
            if event.severity in [FailureSeverity.P0_CRITICAL, FailureSeverity.P1_HIGH]
            else "standard",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.codex_api_url}/consult", json=consultation_request
                )
                response.raise_for_status()
                codex_result = response.json()

            logger.info(
                f"Codex consultation completed: confidence={codex_result.get('confidence', 0.0)}"
            )

            # 協議結果を統合
            consensus = self._merge_insights(claude_insight, codex_result)

            # 協議履歴を保存
            self._save_consultation_history(event, consultation_request, codex_result, consensus)

            return consensus

        except Exception as e:
            logger.error(f"Codex consultation failed: {e}")
            return {"status": "error", "error": str(e), "fallback": "claude_only"}

    def _merge_insights(
        self, claude_insight: RCAInsight | None, codex_result: dict[str, Any]
    ) -> dict[str, Any]:
        """Claude CodeとCodex MCPのインサイトを統合"""

        consensus = {
            "timestamp": datetime.now().isoformat(),
            "sources": [],
            "confidence": 0.0,
            "root_causes": [],
            "suggested_actions": [],
            "agreements": [],
            "disagreements": [],
            "risk_score": 0.0,
        }

        # Claude Codeのインサイト
        if claude_insight:
            consensus["sources"].append("claude_code")
            consensus["confidence"] += claude_insight.confidence * 0.5
            consensus["root_causes"].extend(claude_insight.root_causes)
            consensus["suggested_actions"].extend(claude_insight.suggested_actions)
            consensus["risk_score"] += claude_insight.risk_score * 0.5

        # Codex MCPの結果
        if codex_result.get("status") == "success":
            consensus["sources"].append("codex_mcp")
            codex_confidence = codex_result.get("confidence", 0.0)
            consensus["confidence"] += codex_confidence * 0.5

            codex_causes = codex_result.get("root_causes", [])
            codex_actions = codex_result.get("suggested_actions", [])

            consensus["root_causes"].extend(codex_causes)
            consensus["suggested_actions"].extend(codex_actions)
            consensus["risk_score"] += codex_result.get("risk_score", 0.0) * 0.5

            # 合意と不一致を検出
            if claude_insight:
                agreements = set(claude_insight.root_causes) & set(codex_causes)
                consensus["agreements"] = list(agreements)

                claude_only = set(claude_insight.root_causes) - set(codex_causes)
                codex_only = set(codex_causes) - set(claude_insight.root_causes)
                consensus["disagreements"] = [
                    {"source": "claude_only", "items": list(claude_only)},
                    {"source": "codex_only", "items": list(codex_only)},
                ]

        # 重複を削除
        consensus["root_causes"] = list(dict.fromkeys(consensus["root_causes"]))
        consensus["suggested_actions"] = list(dict.fromkeys(consensus["suggested_actions"]))

        # 合意があれば信頼度を上げる
        if consensus["agreements"]:
            consensus["confidence"] = min(
                1.0, consensus["confidence"] + 0.1 * len(consensus["agreements"])
            )

        return consensus

    def _save_consultation_history(
        self,
        event: FailureEvent,
        request: dict[str, Any],
        codex_result: dict[str, Any],
        consensus: dict[str, Any],
    ) -> None:
        """協議履歴を保存"""

        history_dir = self.project_root / ".rca_kaizen" / "consultations"
        history_dir.mkdir(parents=True, exist_ok=True)

        history_file = history_dir / "consultation_log.jsonl"

        entry = {
            "timestamp": datetime.now().isoformat(),
            "event_title": event.title,
            "event_severity": event.severity.value,
            "request": request,
            "codex_result": codex_result,
            "consensus": consensus,
        }

        with open(history_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def get_consultation_stats(self, hours: int = 24) -> dict[str, Any]:
        """協議統計を取得"""

        history_file = (
            self.project_root / ".rca_kaizen" / "consultations" / "consultation_log.jsonl"
        )

        if not history_file.exists():
            return {"total": 0, "avg_confidence": 0.0, "agreement_rate": 0.0}

        from datetime import timedelta

        cutoff = datetime.now() - timedelta(hours=hours)

        total = 0
        confidences = []
        agreements = []

        with open(history_file) as f:
            for line in f:
                entry = json.loads(line)
                timestamp = datetime.fromisoformat(entry["timestamp"])

                if timestamp >= cutoff:
                    total += 1
                    consensus = entry.get("consensus", {})
                    confidences.append(consensus.get("confidence", 0.0))

                    if consensus.get("agreements"):
                        agreements.append(len(consensus["agreements"]))

        return {
            "total": total,
            "avg_confidence": sum(confidences) / len(confidences) if confidences else 0.0,
            "agreement_rate": (len(agreements) / total * 100) if total > 0 else 0.0,
            "avg_agreements": sum(agreements) / len(agreements) if agreements else 0.0,
        }


def create_codex_integration(
    project_root: Path | None = None, codex_api_url: str = "http://localhost:8765"
) -> CodexIntegration:
    """CodexIntegrationのファクトリ関数"""

    if project_root is None:
        project_root = Path.cwd()

    return CodexIntegration(project_root, codex_api_url)

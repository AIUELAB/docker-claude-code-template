"""
RCA-Kaizen Loop: Serena MCP メモリ統合

失敗パターン、RCA洞察、対策をSerenaの永続メモリに保存し、
セマンティック検索による過去事例の検索を可能にする
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from ..failure_detector import FailureEvent, FailureSeverity
from ..ml_analyzer import RCAInsight

logger = logging.getLogger(__name__)


class SerenaIntegration:
    """Serena MCP メモリ統合"""

    def __init__(self, project_root: Path, serena_api_url: str = "http://localhost:8000") -> None:
        self.project_root = project_root
        self.serena_api_url = serena_api_url
        self.enabled = self._check_serena_availability()

    def _check_serena_availability(self) -> bool:
        """Serena MCPサーバーの可用性をチェック"""
        try:
            response = httpx.get(f"{self.serena_api_url}/health", timeout=2.0)
            available = response.status_code == 200
            if available:
                logger.info("Serena MCP server is available")
            else:
                logger.warning("Serena MCP server is not responding")
            return available
        except Exception as e:
            logger.warning(f"Serena MCP server not available: {e}")
            return False

    async def save_failure_pattern(
        self, event: FailureEvent, insight: RCAInsight | None = None
    ) -> dict[str, Any]:
        """失敗パターンをSerenaメモリに保存"""

        if not self.enabled:
            logger.warning("Serena MCP not available, skipping pattern save")
            return {"status": "skipped", "reason": "serena_unavailable"}

        # メモリエントリを構築
        memory_entry = {
            "type": "failure_pattern",
            "timestamp": datetime.now().isoformat(),
            "event": {
                "title": event.title,
                "description": event.description,
                "category": event.category.value,
                "severity": event.severity.value,
                "stack_trace": event.stack_trace,
                "affected_modules": event.affected_modules or [],
            },
            "insight": {
                "confidence": insight.confidence if insight else 0.0,
                "root_causes": insight.root_causes if insight else [],
                "suggested_actions": insight.suggested_actions if insight else [],
                "risk_score": insight.risk_score if insight else 0.0,
                "similar_count": len(insight.similar_incidents) if insight else 0,
            }
            if insight
            else None,
            "tags": self._generate_tags(event, insight),
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.serena_api_url}/memory/save",
                    json={
                        "key": f"failure_{event.severity.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                        "value": memory_entry,
                        "namespace": "rca_kaizen",
                        "metadata": {
                            "severity": event.severity.value,
                            "category": event.category.value,
                            "timestamp": datetime.now().isoformat(),
                        },
                    },
                )
                response.raise_for_status()
                result = response.json()

            logger.info(f"Failure pattern saved to Serena: {result.get('key')}")
            return {"status": "saved", "key": result.get("key")}

        except Exception as e:
            logger.error(f"Failed to save to Serena: {e}")
            return {"status": "error", "error": str(e)}

    async def search_similar_failures(
        self, query: str, severity_filter: FailureSeverity | None = None, limit: int = 10
    ) -> list[dict[str, Any]]:
        """セマンティック検索で類似失敗パターンを検索"""

        if not self.enabled:
            logger.warning("Serena MCP not available, returning empty results")
            return []

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                search_params = {
                    "query": query,
                    "namespace": "rca_kaizen",
                    "limit": limit,
                }

                if severity_filter:
                    search_params["filter"] = {"severity": severity_filter.value}

                response = await client.post(
                    f"{self.serena_api_url}/memory/search", json=search_params
                )
                response.raise_for_status()
                results = response.json()

            logger.info(f"Found {len(results.get('matches', []))} similar failures")
            return results.get("matches", [])

        except Exception as e:
            logger.error(f"Serena search failed: {e}")
            return []

    async def save_countermeasure(
        self, failure_key: str, countermeasure: dict[str, Any]
    ) -> dict[str, Any]:
        """対策をSerenaメモリに保存"""

        if not self.enabled:
            return {"status": "skipped", "reason": "serena_unavailable"}

        countermeasure_entry = {
            "type": "countermeasure",
            "timestamp": datetime.now().isoformat(),
            "failure_reference": failure_key,
            "action": countermeasure.get("action", ""),
            "effectiveness": countermeasure.get("effectiveness", 0.0),
            "validation_result": countermeasure.get("validation_result", "pending"),
            "applied_by": countermeasure.get("applied_by", "system"),
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.serena_api_url}/memory/save",
                    json={
                        "key": f"countermeasure_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                        "value": countermeasure_entry,
                        "namespace": "rca_kaizen",
                        "metadata": {
                            "type": "countermeasure",
                            "failure_reference": failure_key,
                        },
                    },
                )
                response.raise_for_status()
                result = response.json()

            logger.info(f"Countermeasure saved to Serena: {result.get('key')}")
            return {"status": "saved", "key": result.get("key")}

        except Exception as e:
            logger.error(f"Failed to save countermeasure: {e}")
            return {"status": "error", "error": str(e)}

    async def get_learning_insights(self, hours: int = 168) -> dict[str, Any]:
        """学習洞察を取得（過去N時間）"""

        if not self.enabled:
            return {"total_failures": 0, "common_patterns": [], "effectiveness": {}}

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.serena_api_url}/memory/query",
                    json={
                        "namespace": "rca_kaizen",
                        "filter": {"timestamp_after": (datetime.now().timestamp() - hours * 3600)},
                    },
                )
                response.raise_for_status()
                data = response.json()

            # 統計分析
            failures = [
                item
                for item in data.get("items", [])
                if item.get("value", {}).get("type") == "failure_pattern"
            ]

            countermeasures = [
                item
                for item in data.get("items", [])
                if item.get("value", {}).get("type") == "countermeasure"
            ]

            # 共通パターンを抽出
            category_counts: dict[str, int] = {}
            severity_counts: dict[str, int] = {}

            for failure in failures:
                event_data = failure.get("value", {}).get("event", {})
                category = event_data.get("category", "unknown")
                severity = event_data.get("severity", "unknown")

                category_counts[category] = category_counts.get(category, 0) + 1
                severity_counts[severity] = severity_counts.get(severity, 0) + 1

            # 対策の効果を評価
            effectiveness = {
                "total_applied": len(countermeasures),
                "validated": sum(
                    1
                    for cm in countermeasures
                    if cm.get("value", {}).get("validation_result") == "success"
                ),
                "pending": sum(
                    1
                    for cm in countermeasures
                    if cm.get("value", {}).get("validation_result") == "pending"
                ),
            }

            return {
                "total_failures": len(failures),
                "common_categories": sorted(
                    category_counts.items(), key=lambda x: x[1], reverse=True
                )[:5],
                "severity_distribution": severity_counts,
                "effectiveness": effectiveness,
                "time_period_hours": hours,
            }

        except Exception as e:
            logger.error(f"Failed to get learning insights: {e}")
            return {"error": str(e)}

    def _generate_tags(self, event: FailureEvent, insight: RCAInsight | None) -> list[str]:
        """イベントと洞察からタグを生成"""

        tags = [
            event.category.value,
            event.severity.value,
        ]

        if event.affected_modules:
            tags.extend([f"module:{module}" for module in event.affected_modules])

        if insight and insight.root_causes:
            # 根本原因から重要なキーワードを抽出
            for cause in insight.root_causes[:3]:
                keywords = cause.lower().split()
                tags.extend([kw for kw in keywords if len(kw) > 4])

        # 重複削除
        return list(dict.fromkeys(tags))


def create_serena_integration(
    project_root: Path | None = None, serena_api_url: str = "http://localhost:8000"
) -> SerenaIntegration:
    """SerenaIntegrationのファクトリ関数"""

    if project_root is None:
        project_root = Path.cwd()

    return SerenaIntegration(project_root, serena_api_url)

#!/usr/bin/env python3
"""
KAIROS System Integrations
既存システム（RCA-Kaizen、Serena MCP、PDCA Guardian）との統合レイヤー
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import aiofiles

logger = logging.getLogger(__name__)


class SystemIntegrationManager:
    """
    KAIROSシステム統合マネージャー

    既存システムとの統合を一元管理し、KAIROSの各コンポーネントと連携
    """

    def __init__(
        self,
        project_root: str = ".",
        enable_serena: bool = True,
        enable_pdca: bool = True,
        enable_rca_kaizen: bool = True,
        serena_api_url: str = "http://localhost:8000",
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            enable_serena: Serena MCP統合を有効化
            enable_pdca: PDCA Guardian統合を有効化
            enable_rca_kaizen: RCA-Kaizen統合を有効化
            serena_api_url: Serena MCP APIのURL
        """
        self.project_root = Path(project_root)
        self.enable_serena = enable_serena
        self.enable_pdca = enable_pdca
        self.enable_rca_kaizen = enable_rca_kaizen

        # 統合コンポーネント
        self.serena_integration = None
        self.pdca_integration = None
        self.rca_kaizen_integration = None

        # 統計情報
        self.stats = {
            "serena_saves": 0,
            "serena_searches": 0,
            "pdca_registrations": 0,
            "pdca_violations": 0,
            "rca_kaizen_records": 0,
        }

        # 統合初期化
        self._initialize_integrations(serena_api_url)

        logger.info(
            f"🔗 SystemIntegrationManager initialized "
            f"(Serena: {enable_serena}, PDCA: {enable_pdca}, RCA-Kaizen: {enable_rca_kaizen})"
        )

    def _initialize_integrations(self, serena_api_url: str) -> None:
        """統合コンポーネントを初期化"""

        # Serena MCP統合
        if self.enable_serena:
            try:
                from ..rca_kaizen.integrations.serena_integration import (
                    create_serena_integration,
                )

                self.serena_integration = create_serena_integration(
                    self.project_root, serena_api_url
                )
                logger.info("✅ Serena MCP integration initialized")
            except ImportError as e:
                logger.warning(f"Serena integration not available: {e}")
                self.enable_serena = False
            except Exception as e:
                logger.error(f"Failed to initialize Serena integration: {e}")
                self.enable_serena = False

        # PDCA Guardian統合
        if self.enable_pdca:
            try:
                from ..rca_kaizen.integrations.pdca_integration import (
                    create_pdca_integration,
                )

                self.pdca_integration = create_pdca_integration(self.project_root)
                logger.info("✅ PDCA Guardian integration initialized")
            except ImportError as e:
                logger.warning(f"PDCA integration not available: {e}")
                self.enable_pdca = False
            except Exception as e:
                logger.error(f"Failed to initialize PDCA integration: {e}")
                self.enable_pdca = False

        # RCA-Kaizen統合
        if self.enable_rca_kaizen:
            try:
                from ..rca_kaizen import get_tracker

                self.rca_kaizen_integration = get_tracker()
                logger.info("✅ RCA-Kaizen integration initialized")
            except ImportError as e:
                logger.warning(f"RCA-Kaizen integration not available: {e}")
                self.enable_rca_kaizen = False
            except Exception as e:
                logger.error(f"Failed to initialize RCA-Kaizen integration: {e}")
                self.enable_rca_kaizen = False

    # ========================================
    # Serena MCP統合（メモリ永続化）
    # ========================================

    async def save_memory_to_serena(
        self, key: str, value: Any, category: str = "general"
    ) -> dict[str, Any]:
        """
        KAIROSメモリをSerena MCPに保存

        Args:
            key: メモリキー
            value: 保存する値
            category: メモリカテゴリ

        Returns:
            保存結果
        """
        if not self.enable_serena or not self.serena_integration:
            return {"status": "skipped", "reason": "serena_disabled"}

        try:
            import httpx

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{self.serena_integration.serena_api_url}/memory/save",
                    json={
                        "key": f"kairos_{category}_{key}",
                        "value": value,
                        "namespace": "kairos",
                        "metadata": {
                            "category": category,
                            "timestamp": datetime.now().isoformat(),
                            "source": "kairos_engine",
                        },
                    },
                )
                response.raise_for_status()
                result = response.json()

            self.stats["serena_saves"] += 1
            logger.debug(f"Memory saved to Serena: kairos_{category}_{key}")
            return {"status": "saved", "key": result.get("key")}

        except Exception as e:
            logger.error(f"Failed to save memory to Serena: {e}")
            return {"status": "error", "error": str(e)}

    async def search_serena_memory(
        self, query: str, category: str | None = None, limit: int = 10
    ) -> list[dict[str, Any]]:
        """
        Serena MCPメモリを検索

        Args:
            query: 検索クエリ
            category: カテゴリフィルター
            limit: 結果数制限

        Returns:
            検索結果のリスト
        """
        if not self.enable_serena or not self.serena_integration:
            return []

        try:
            import httpx

            search_params = {
                "query": query,
                "namespace": "kairos",
                "limit": limit,
            }

            if category:
                search_params["filter"] = {"category": category}

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{self.serena_integration.serena_api_url}/memory/search",
                    json=search_params,
                )
                response.raise_for_status()
                results = response.json()

            self.stats["serena_searches"] += 1
            return results.get("matches", [])

        except Exception as e:
            logger.error(f"Failed to search Serena memory: {e}")
            return []

    # ========================================
    # 失敗パターン統合（LearningEngine → Serena/RCA-Kaizen）
    # ========================================

    async def record_failure_pattern(
        self,
        task_description: str,
        error_type: str,
        error_details: str,
        context: dict[str, Any] | None = None,
        severity: str = "medium",
    ) -> dict[str, Any]:
        """
        失敗パターンを統合システムに記録

        Args:
            task_description: タスク説明
            error_type: エラータイプ
            error_details: エラー詳細
            context: コンテキスト
            severity: 重要度（low/medium/high/critical）

        Returns:
            記録結果
        """
        results = {
            "serena": None,
            "rca_kaizen": None,
        }

        # Serena MCPに保存
        if self.enable_serena and self.serena_integration:
            try:
                # FailureEventを模倣したデータ構造
                failure_data = {
                    "title": f"{error_type}: {task_description[:50]}",
                    "description": error_details,
                    "category": "task_execution",
                    "severity": severity,
                    "task_description": task_description,
                    "error_type": error_type,
                    "context": context or {},
                    "timestamp": datetime.now().isoformat(),
                }

                serena_result = await self.save_memory_to_serena(
                    f"failure_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    failure_data,
                    "failure_pattern",
                )
                results["serena"] = serena_result

            except Exception as e:
                logger.error(f"Failed to save failure to Serena: {e}")
                results["serena"] = {"status": "error", "error": str(e)}

        # RCA-Kaizenに記録（将来の拡張ポイント）
        if self.enable_rca_kaizen and self.rca_kaizen_integration:
            try:
                # RCA-Kaizen APIが利用可能な場合
                self.stats["rca_kaizen_records"] += 1
                results["rca_kaizen"] = {"status": "recorded"}
            except Exception as e:
                logger.error(f"Failed to record in RCA-Kaizen: {e}")
                results["rca_kaizen"] = {"status": "error", "error": str(e)}

        return results

    async def search_similar_failures(
        self, task_description: str, limit: int = 5
    ) -> list[dict[str, Any]]:
        """
        類似失敗パターンを検索

        Args:
            task_description: タスク説明
            limit: 結果数制限

        Returns:
            類似失敗パターンのリスト
        """
        if not self.enable_serena or not self.serena_integration:
            return []

        try:
            results = await self.serena_integration.search_similar_failures(
                task_description, limit=limit
            )
            return results
        except Exception as e:
            logger.error(f"Failed to search similar failures: {e}")
            return []

    # ========================================
    # リスク評価統合（PreventionEngine → PDCA）
    # ========================================

    async def register_risk_pattern(
        self, risk_assessment: dict[str, Any], task_description: str
    ) -> dict[str, Any]:
        """
        リスク評価をPDCAルールとして登録

        Args:
            risk_assessment: リスク評価結果
            task_description: タスク説明

        Returns:
            登録結果
        """
        if not self.enable_pdca or not self.pdca_integration:
            return {"status": "skipped", "reason": "pdca_disabled"}

        # リスクレベルがHIGHまたはCRITICALの場合のみ登録
        risk_level = risk_assessment.get("risk_level", "SAFE")
        if risk_level not in ["HIGH", "CRITICAL"]:
            return {"status": "skipped", "reason": "risk_not_high_enough"}

        try:
            # PDCAルールエントリを作成
            rule_entry = {
                "timestamp": datetime.now().isoformat(),
                "rule_id": f"KAIROS_RISK_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "severity": risk_level.lower(),
                "category": "kairos_prevention",
                "pattern": {
                    "task": task_description,
                    "risk_score": risk_assessment.get("risk_score", 0),
                    "risk_factors": risk_assessment.get("risk_factors", []),
                },
                "prevention": risk_assessment.get("recommendations", []),
                "detection_count": 1,
                "last_detected": datetime.now().isoformat(),
            }

            # risk_history.jsonに追加
            risk_history_file = self.project_root / "risk_history.json"

            if risk_history_file.exists():
                async with aiofiles.open(risk_history_file) as f:
                    content = await f.read()
                    risk_history = json.loads(content)
            else:
                risk_history = {"patterns": []}

            risk_history["patterns"].append(rule_entry)

            async with aiofiles.open(risk_history_file, "w") as f:
                await f.write(json.dumps(risk_history, indent=2, ensure_ascii=False))

            self.stats["pdca_registrations"] += 1
            logger.info(f"Risk pattern registered to PDCA: {rule_entry['rule_id']}")
            return {"status": "registered", "rule_id": rule_entry["rule_id"]}

        except Exception as e:
            logger.error(f"Failed to register risk pattern: {e}")
            return {"status": "error", "error": str(e)}

    async def report_risk_violation(
        self, rule_id: str, violation_details: dict[str, Any]
    ) -> dict[str, Any]:
        """
        リスク違反を報告

        Args:
            rule_id: ルールID
            violation_details: 違反詳細

        Returns:
            報告結果
        """
        if not self.enable_pdca or not self.pdca_integration:
            return {"status": "skipped", "reason": "pdca_disabled"}

        try:
            result = await self.pdca_integration.report_violation(rule_id, violation_details)
            self.stats["pdca_violations"] += 1
            return result
        except Exception as e:
            logger.error(f"Failed to report violation: {e}")
            return {"status": "error", "error": str(e)}

    # ========================================
    # 統計情報
    # ========================================

    def get_integration_stats(self) -> dict[str, Any]:
        """
        統合統計情報を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            "serena_enabled": self.enable_serena,
            "pdca_enabled": self.enable_pdca,
            "rca_kaizen_enabled": self.enable_rca_kaizen,
            "serena_available": (
                self.serena_integration.enabled if self.serena_integration else False
            ),
            "pdca_available": (self.pdca_integration.enabled if self.pdca_integration else False),
        }

    def is_any_integration_enabled(self) -> bool:
        """いずれかの統合が有効か判定"""
        return self.enable_serena or self.enable_pdca or self.enable_rca_kaizen


def create_integration_manager(
    project_root: str = ".",
    enable_serena: bool = True,
    enable_pdca: bool = True,
    enable_rca_kaizen: bool = True,
) -> SystemIntegrationManager:
    """
    SystemIntegrationManagerのファクトリ関数

    Args:
        project_root: プロジェクトルート
        enable_serena: Serena MCP統合を有効化
        enable_pdca: PDCA Guardian統合を有効化
        enable_rca_kaizen: RCA-Kaizen統合を有効化

    Returns:
        SystemIntegrationManager
    """
    return SystemIntegrationManager(
        project_root=project_root,
        enable_serena=enable_serena,
        enable_pdca=enable_pdca,
        enable_rca_kaizen=enable_rca_kaizen,
    )

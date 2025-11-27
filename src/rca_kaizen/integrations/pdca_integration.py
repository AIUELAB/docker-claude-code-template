"""
RCA-Kaizen Loop: PDCAガーディアン連携

RCA-Kaizen Loopで学習した失敗パターンをPDCAガーディアンに登録し、
リアルタイムで品質ルール違反を検出・防止
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import aiofiles

from ..failure_detector import FailureCategory, FailureEvent
from ..ml_analyzer import RCAInsight

logger = logging.getLogger(__name__)


class PDCAIntegration:
    """PDCAガーディアン連携"""

    def __init__(self, project_root: Path, pdca_config_path: Path | None = None) -> None:
        self.project_root = project_root
        self.pdca_config_path = pdca_config_path or (project_root / "pdca_config.json")
        self.enabled = self._check_pdca_availability()

    def _check_pdca_availability(self) -> bool:
        """PDCAガーディアンの可用性をチェック"""
        if not self.pdca_config_path.exists():
            logger.warning(f"PDCA config not found: {self.pdca_config_path}")
            return False

        try:
            with open(self.pdca_config_path) as f:
                config = json.load(f)

            if not config.get("enabled", False):
                logger.info("PDCA Guardian is disabled in config")
                return False

            logger.info("PDCA Guardian is available")
            return True

        except Exception as e:
            logger.warning(f"Failed to load PDCA config: {e}")
            return False

    async def register_failure_pattern(
        self, event: FailureEvent, insight: RCAInsight | None = None
    ) -> dict[str, Any]:
        """失敗パターンをPDCAガーディアンに登録"""

        if not self.enabled:
            logger.warning("PDCA Guardian not available, skipping registration")
            return {"status": "skipped", "reason": "pdca_unavailable"}

        # PDCAルールを生成
        rule = self._generate_pdca_rule(event, insight)

        # ルール履歴に追加
        risk_history_file = self.project_root / "risk_history.json"

        try:
            if risk_history_file.exists():
                async with aiofiles.open(risk_history_file) as f:
                    content = await f.read()
                    risk_history = json.loads(content)
            else:
                risk_history = {"patterns": []}

            # 新しいパターンを追加
            risk_history["patterns"].append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "rule_id": rule["rule_id"],
                    "severity": event.severity.value,
                    "category": event.category.value,
                    "pattern": rule["pattern"],
                    "prevention": rule["prevention"],
                    "detection_count": 1,
                    "last_detected": datetime.now().isoformat(),
                }
            )

            # 保存
            async with aiofiles.open(risk_history_file, "w") as f:
                await f.write(json.dumps(risk_history, indent=2, ensure_ascii=False))

            logger.info(f"Registered PDCA rule: {rule['rule_id']}")
            return {"status": "registered", "rule_id": rule["rule_id"]}

        except Exception as e:
            logger.error(f"Failed to register PDCA rule: {e}")
            return {"status": "error", "error": str(e)}

    async def report_violation(
        self, rule_id: str, violation_details: dict[str, Any]
    ) -> dict[str, Any]:
        """PDCA違反を報告"""

        if not self.enabled:
            return {"status": "skipped", "reason": "pdca_unavailable"}

        violation_log = self.project_root / ".rca_kaizen" / "pdca_violations.jsonl"
        violation_log.parent.mkdir(parents=True, exist_ok=True)

        violation_entry = {
            "timestamp": datetime.now().isoformat(),
            "rule_id": rule_id,
            "details": violation_details,
            "status": "reported",
        }

        try:
            async with aiofiles.open(violation_log, "a") as f:
                await f.write(json.dumps(violation_entry, ensure_ascii=False) + "\n")

            logger.warning(f"PDCA violation reported: {rule_id}")
            return {"status": "reported", "rule_id": rule_id}

        except Exception as e:
            logger.error(f"Failed to report violation: {e}")
            return {"status": "error", "error": str(e)}

    async def get_prevention_suggestions(self, category: FailureCategory) -> list[dict[str, Any]]:
        """カテゴリーに基づく予防策を取得"""

        if not self.enabled:
            return []

        risk_history_file = self.project_root / "risk_history.json"

        try:
            if not risk_history_file.exists():
                return []

            async with aiofiles.open(risk_history_file) as f:
                content = await f.read()
                risk_history = json.loads(content)

            # カテゴリーが一致するパターンを抽出
            suggestions = [
                {
                    "rule_id": pattern["rule_id"],
                    "prevention": pattern["prevention"],
                    "detection_count": pattern.get("detection_count", 0),
                    "last_detected": pattern.get("last_detected", ""),
                }
                for pattern in risk_history.get("patterns", [])
                if pattern.get("category") == category.value
            ]

            # 検出回数でソート
            suggestions.sort(key=lambda x: x["detection_count"], reverse=True)

            logger.info(f"Found {len(suggestions)} prevention suggestions for {category.value}")
            return suggestions[:10]  # 上位10件

        except Exception as e:
            logger.error(f"Failed to get prevention suggestions: {e}")
            return []

    async def update_rule_effectiveness(
        self, rule_id: str, effectiveness: float, notes: str = ""
    ) -> dict[str, Any]:
        """ルールの効果を更新"""

        if not self.enabled:
            return {"status": "skipped", "reason": "pdca_unavailable"}

        risk_history_file = self.project_root / "risk_history.json"

        try:
            if not risk_history_file.exists():
                return {"status": "error", "error": "risk_history not found"}

            async with aiofiles.open(risk_history_file) as f:
                content = await f.read()
                risk_history = json.loads(content)

            # ルールを検索して更新
            updated = False
            for pattern in risk_history.get("patterns", []):
                if pattern.get("rule_id") == rule_id:
                    pattern["effectiveness"] = effectiveness
                    pattern["effectiveness_notes"] = notes
                    pattern["last_updated"] = datetime.now().isoformat()
                    updated = True
                    break

            if updated:
                async with aiofiles.open(risk_history_file, "w") as f:
                    await f.write(json.dumps(risk_history, indent=2, ensure_ascii=False))

                logger.info(f"Updated rule effectiveness: {rule_id} = {effectiveness}")
                return {"status": "updated", "rule_id": rule_id, "effectiveness": effectiveness}
            else:
                return {"status": "not_found", "rule_id": rule_id}

        except Exception as e:
            logger.error(f"Failed to update rule effectiveness: {e}")
            return {"status": "error", "error": str(e)}

    def _generate_pdca_rule(
        self, event: FailureEvent, insight: RCAInsight | None
    ) -> dict[str, Any]:
        """失敗イベントからPDCAルールを生成"""

        rule_id = f"RCA_{event.severity.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # パターンを抽出
        pattern = {
            "category": event.category.value,
            "severity": event.severity.value,
            "keywords": self._extract_keywords(event),
        }

        # 予防策を生成
        prevention = []

        if insight and insight.suggested_actions:
            prevention.extend(insight.suggested_actions[:3])
        else:
            # デフォルト予防策
            prevention.append(f"Avoid {event.category.value} errors")
            prevention.append("Implement defensive programming")
            prevention.append("Add comprehensive tests")

        return {
            "rule_id": rule_id,
            "pattern": pattern,
            "prevention": prevention,
            "created_at": datetime.now().isoformat(),
            "severity": event.severity.value,
        }

    def _extract_keywords(self, event: FailureEvent) -> list[str]:
        """イベントからキーワードを抽出"""

        keywords = []

        # タイトルから
        title_words = event.title.lower().split()
        keywords.extend([w for w in title_words if len(w) > 4])

        # 説明から
        desc_words = event.description.lower().split()
        keywords.extend([w for w in desc_words if len(w) > 4])

        # 重複削除
        return list(dict.fromkeys(keywords))[:10]


def create_pdca_integration(
    project_root: Path | None = None, pdca_config_path: Path | None = None
) -> PDCAIntegration:
    """PDCAIntegrationのファクトリ関数"""

    if project_root is None:
        project_root = Path.cwd()

    return PDCAIntegration(project_root, pdca_config_path)

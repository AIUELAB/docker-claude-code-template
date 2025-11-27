#!/usr/bin/env python3
"""
PDCA Guardian System - プロジェクトルール永続適用システム
PDCAサイクルの監視と違反防止を行う品質保証システム

このシステムはプロジェクトの品質を守る最後の砦として機能します。
過去の失敗を記憶し、同じ過ちを二度と繰り返さないよう監視します。

UnifiedFailureDatabase統合版 - Phase 1 Week 2
"""

import asyncio
import hashlib
import json
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

# ログ設定
logging.basicConfig(level=logging.INFO, format="%(asctime)s - [%(levelname)s] - %(message)s")
logger = logging.getLogger(__name__)

# UnifiedFailureDatabase統合
try:
    from src.unified_systems import (
        create_pdca_adapter,
        get_database,
    )

    UNIFIED_DB_AVAILABLE = True
except ImportError:
    logger.warning("UnifiedFailureDatabase not available - using local storage only")
    UNIFIED_DB_AVAILABLE = False


class Priority(Enum):
    """ルール優先度"""

    CRITICAL = "CRITICAL"  # 違反したら即座に停止
    HIGH = "HIGH"  # 重要な警告
    MEDIUM = "MEDIUM"  # 通常の警告
    LOW = "LOW"  # 情報レベル


class ViolationType(Enum):
    """違反タイプ"""

    CALIBRATED_SCORE_USAGE = "calibrated_score使用"
    API_NOT_USED = "API未使用"
    DUMMY_DATA_RETURN = "ダミーデータ返却"
    QUALITY_GATE_FAILURE = "品質ゲート違反"
    DELETION_RATE_ABNORMAL = "削除率異常"
    PROTECTION_LIST_INSUFFICIENT = "保護リスト不足"
    ERROR_SUPPRESSION = "エラー隠蔽"
    SUBSTRING_MATCHING = "部分文字列マッチング"
    MISSING_DISPLAY_NAME_FIELD = "person_name_displayフィールド欠落"
    INCOMPLETE_PERSON_FIELDS = "必須フィールド不完全"
    DASHBOARD_UPDATE_FAILURE = "ダッシュボード更新失敗"
    DUAL_IMPLEMENTATION_CONFLICT = "二重実装による競合"


@dataclass
class RuleViolation:
    """ルール違反情報"""

    rule_id: str
    violation_type: ViolationType
    description: str
    file_path: str | None
    line_number: int | None
    severity: Priority
    timestamp: datetime = field(default_factory=datetime.now)
    suggested_fix: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.severity, str):
            self.severity = Priority[self.severity.upper()]


# 後方互換性のため旧名称 Violation をエイリアスとして公開
@dataclass(init=False)
class Violation(RuleViolation):
    """Compat alias for legacy tests importing `Violation` directly."""

    def __init__(
        self,
        violation_type: ViolationType,
        line_number: int,
        file_path: str,
        description: str,
        severity: str | Priority,
    ) -> None:
        super().__init__(
            rule_id=f"RULE_{violation_type.name}",
            violation_type=violation_type,
            description=description,
            file_path=file_path,
            line_number=line_number,
            severity=Priority[severity] if isinstance(severity, str) else severity,
        )


@dataclass
class PDCACycle:
    """PDCAサイクル記録"""

    cycle_id: str
    plan: dict[str, Any]
    do: dict[str, Any]
    check: dict[str, Any]
    act: dict[str, Any]
    started_at: datetime
    completed_at: datetime | None = None
    status: str = "in_progress"
    violations: list[RuleViolation] = field(default_factory=list)


class PDCAGuardian:
    """
    PDCA監視システム

    プロジェクトルールの永続的適用と
    品質保証を実現する統合管理システム
    """

    def __init__(self, memory_file: str = "project_memory.json", project_root: str = ".") -> None:
        """
        初期化

        Args:
            memory_file: プロジェクトメモリファイルパス
            project_root: プロジェクトルート（UnifiedDB用）
        """
        self.memory_file = Path(memory_file)
        self.project_root = Path(project_root)
        self.memory = self._load_memory()
        self.current_cycle: PDCACycle | None = None
        self.violation_count = 0

        # UnifiedFailureDatabase統合
        self.unified_db = None
        self.unified_adapter = None
        if UNIFIED_DB_AVAILABLE:
            try:
                self.unified_db = get_database(str(self.project_root / ".unified_db"))
                self.unified_adapter = create_pdca_adapter(self.unified_db)
                logger.info("✅ UnifiedFailureDatabase integration enabled for PDCA Guardian")
            except Exception as e:
                logger.warning(f"Failed to initialize UnifiedFailureDatabase: {e}")

        logger.info("=" * 60)
        logger.info("🛡️ PDCA Guardian System 起動")
        logger.info("=" * 60)
        logger.info(f"📚 永続ルール数: {len(self.memory['permanent_rules'])}")
        logger.info(f"❌ 過去の失敗パターン: {len(self.memory['failed_patterns'])}")
        logger.info(f"✅ 成功パターン: {len(self.memory['success_patterns'])}")

    def _load_memory(self) -> dict:
        """プロジェクトメモリ読み込み"""
        if self.memory_file.exists():
            with open(self.memory_file, encoding="utf-8") as f:
                return json.load(f)
        else:
            logger.warning(f"⚠️ {self.memory_file} が見つかりません。新規作成します。")
            return self._initialize_memory()

    def _initialize_memory(self) -> dict:
        """メモリ初期化"""
        return {
            "metadata": {
                "version": "1.0.0",
                "created": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
            },
            "permanent_rules": [],
            "quality_metrics": {},
            "failed_patterns": [],
            "success_patterns": [],
            "pdca_history": [],
            "improvement_log": [],
        }

    def _save_memory(self) -> None:
        """メモリ永続化"""
        self.memory["metadata"]["last_updated"] = datetime.now().isoformat()
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(self.memory, f, ensure_ascii=False, indent=2, default=str)

    # ========== コード分析ユーティリティ ==========

    def analyze_code(self, code: str, file_path: str | None = None) -> list[RuleViolation]:
        """コード文字列からルール違反を抽出"""
        violations: list[RuleViolation] = []
        lines = code.splitlines()

        def add_violation(
            violation_type: ViolationType, description: str, severity: Priority, line_number: int | None
        ) -> None:
            violations.append(
                RuleViolation(
                    rule_id=f"RULE_{violation_type.name}",
                    violation_type=violation_type,
                    description=description,
                    file_path=file_path,
                    line_number=line_number,
                    severity=severity,
                )
            )

        for idx, line in enumerate(lines, start=1):
            normalized = line.strip().lower()

            if "calibrated_score" in normalized:
                add_violation(
                    ViolationType.CALIBRATED_SCORE_USAGE,
                    "calibrated_scoreの直接使用が検出されました",
                    Priority.CRITICAL,
                    idx,
                )

            if '"dummy"' in normalized or "'dummy'" in normalized:
                add_violation(
                    ViolationType.DUMMY_DATA_RETURN,
                    "ダミーデータ返却の可能性があります",
                    Priority.CRITICAL,
                    idx,
                )

            if "api未使用" in normalized:
                add_violation(
                    ViolationType.API_NOT_USED,
                    "APIを利用していない処理が検出されました",
                    Priority.HIGH,
                    idx,
                )

        return violations

    def check_file(self, file_path: str) -> list[RuleViolation]:
        """ファイルを読み込み analyze_code を実行"""
        try:
            with open(file_path, encoding="utf-8") as handle:
                code = handle.read()
        except OSError:
            logger.warning(f"ファイルを読み込めませんでした: {file_path}")
            return []

        return self.analyze_code(code, file_path)

    def calculate_risk_score(self, violations: list[RuleViolation]) -> float:
        """違反リストからリスクスコアを算出（0.0〜1.0）"""
        if not violations:
            return 0.0

        severity_weight = {
            Priority.CRITICAL: 0.4,
            Priority.HIGH: 0.2,
            Priority.MEDIUM: 0.1,
            Priority.LOW: 0.05,
        }

        score = 0.0
        for violation in violations:
            score += severity_weight.get(violation.severity, 0.05)

        score += len(violations) * 0.02
        return min(score, 1.0)

    def check_quality_gate(
        self, violations: list[RuleViolation], risk_score: float
    ) -> dict[str, Any]:
        """品質ゲート判定結果を辞書で返す"""
        reasons: list[str] = []

        if len(violations) >= 10:
            reasons.append("violations")
        if risk_score >= 0.7:
            reasons.append("risk_score")

        return {
            "passed": len(reasons) == 0,
            "reasons": reasons,
            "violation_count": len(violations),
            "risk_score": risk_score,
        }

    async def analyze_file_async(self, file_path: str) -> list[RuleViolation]:
        """非同期にファイル分析を実行"""
        return await asyncio.to_thread(self.check_file, file_path)

    def generate_json_report(self, violations: list[RuleViolation]) -> dict[str, Any]:
        """違反情報をJSONシリアライズ可能な辞書に変換"""
        return {
            "timestamp": datetime.now().isoformat(),
            "total_violations": len(violations),
            "violations": [
                {
                    "rule_id": violation.rule_id,
                    "type": violation.violation_type.value,
                    "description": violation.description,
                    "file_path": violation.file_path,
                    "line_number": violation.line_number,
                    "severity": violation.severity.value,
                    "suggested_fix": violation.suggested_fix,
                    "timestamp": violation.timestamp.isoformat(),
                }
                for violation in violations
            ],
            "risk_score": self.calculate_risk_score(violations),
        }

    # ========== PDCAサイクル管理 ==========

    def start_pdca_cycle(self, plan: dict[str, Any]) -> str:
        """
        新しいPDCAサイクル開始

        Args:
            plan: 計画内容

        Returns:
            サイクルID
        """
        cycle_id = self._generate_cycle_id()

        self.current_cycle = PDCACycle(
            cycle_id=cycle_id, plan=plan, do={}, check={}, act={}, started_at=datetime.now()
        )

        logger.info(f"\n🔄 PDCAサイクル開始: {cycle_id}")
        logger.info(f"📋 Plan: {plan.get('description', 'No description')}")

        # 事前チェック
        violations = self.check_plan_compliance(plan)
        if violations:
            self._handle_violations(violations)

        return cycle_id

    def _generate_cycle_id(self) -> str:
        """サイクルID生成"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_part = hashlib.sha256(os.urandom(16)).hexdigest()[:8]
        return f"PDCA_{timestamp}_{random_part}"

    def update_do_phase(self, implementation: dict[str, Any]) -> None:
        """Do フェーズ更新"""
        if not self.current_cycle:
            logger.error("❌ アクティブなPDCAサイクルがありません")
            return

        self.current_cycle.do = implementation
        logger.info(f"🔨 Do: {implementation.get('action', 'No action')}")

        # 実装中チェック
        self.validate_implementation(implementation)

    def update_check_phase(self, verification: dict[str, Any]) -> None:
        """Check フェーズ更新"""
        if not self.current_cycle:
            return

        self.current_cycle.check = verification
        logger.info(f"🔍 Check: {verification.get('result', 'No result')}")

        # 結果検証
        self.verify_results(verification)

    def update_act_phase(self, improvement: dict[str, Any]) -> None:
        """Act フェーズ更新"""
        if not self.current_cycle:
            return

        self.current_cycle.act = improvement
        self.current_cycle.completed_at = datetime.now()
        self.current_cycle.status = "completed"

        logger.info(f"📈 Act: {improvement.get('action', 'No action')}")

        # 履歴に追加
        self._save_cycle_to_history()

        # 学習と改善
        self._learn_from_cycle()

    def _save_cycle_to_history(self) -> None:
        """サイクルを履歴に保存"""
        if not self.current_cycle:
            return

        cycle_data = {
            "cycle_id": self.current_cycle.cycle_id,
            "plan": self.current_cycle.plan,
            "do": self.current_cycle.do,
            "check": self.current_cycle.check,
            "act": self.current_cycle.act,
            "started_at": self.current_cycle.started_at.isoformat(),
            "completed_at": self.current_cycle.completed_at.isoformat()
            if self.current_cycle.completed_at
            else None,
            "status": self.current_cycle.status,
            "violations": [self._violation_to_dict(v) for v in self.current_cycle.violations],
        }

        self.memory["pdca_history"].append(cycle_data)

        # 最新10件のみ保持
        if len(self.memory["pdca_history"]) > 10:
            self.memory["pdca_history"] = self.memory["pdca_history"][-10:]

        self._save_memory()

    def _violation_to_dict(self, violation: RuleViolation) -> dict:
        """違反オブジェクトを辞書に変換"""
        return {
            "rule_id": violation.rule_id,
            "violation_type": violation.violation_type.value,
            "description": violation.description,
            "file_path": violation.file_path,
            "line_number": violation.line_number,
            "severity": violation.severity.value,
            "timestamp": violation.timestamp.isoformat(),
            "suggested_fix": violation.suggested_fix,
        }

    def _learn_from_cycle(self) -> None:
        """サイクルから学習"""
        if not self.current_cycle:
            return

        # 違反があった場合は失敗パターンに追加
        if self.current_cycle.violations:
            for violation in self.current_cycle.violations:
                self._add_failed_pattern(violation)

        # 成功した場合は成功パターンに追加
        elif self.current_cycle.status == "completed":
            self._add_success_pattern()

    def _add_failed_pattern(self, violation: RuleViolation) -> None:
        """
        失敗パターン追加（UnifiedFailureDatabase統合版）

        Dual-write strategy:
        1. Write to legacy project_memory.json (existing functionality)
        2. Write to UnifiedFailureDatabase (new functionality)

        Args:
            violation: ルール違反情報
        """
        # Phase 1: Existing functionality (maintained for backward compatibility)
        pattern = {
            "id": f"FAIL_{len(self.memory['failed_patterns']) + 1:03d}",
            "date": datetime.now().isoformat(),
            "pattern": violation.violation_type.value,
            "description": violation.description,
            "consequence": "品質問題発生",
            "prevention": violation.suggested_fix or "ルールの徹底",
        }

        self.memory["failed_patterns"].append(pattern)
        self._save_memory()

        # Phase 2: NEW - Write to UnifiedFailureDatabase via adapter
        if self.unified_adapter:
            try:
                failure_id = self.unified_adapter.record_rule_violation(
                    rule_violated=violation.rule_id,
                    pattern=violation.violation_type.value,
                    description=violation.description,
                    severity=violation.severity.value.lower(),
                    context={
                        "file_path": violation.file_path,
                        "line_number": violation.line_number,
                        "suggested_fix": violation.suggested_fix,
                        "consequence": "品質問題発生",
                    },
                )
                logger.debug(f"📊 Recorded in UnifiedFailureDatabase: {failure_id}")

            except Exception as e:
                logger.warning(f"Failed to record in UnifiedFailureDatabase: {e}")
                # Continue execution - UnifiedDB failure should not break existing functionality

    def _add_success_pattern(self) -> None:
        """成功パターン追加"""
        if not self.current_cycle:
            return

        pattern = {
            "id": f"SUCCESS_{len(self.memory['success_patterns']) + 1:03d}",
            "date": datetime.now().isoformat(),
            "pattern": self.current_cycle.plan.get("description", ""),
            "description": "PDCAサイクル成功完了",
            "result": self.current_cycle.check.get("result", ""),
            "reusable": True,
        }

        self.memory["success_patterns"].append(pattern)
        self._save_memory()

    # ========== ルールチェック機能 ==========

    def check_plan_compliance(self, plan: dict[str, Any]) -> list[RuleViolation]:
        """計画のルール準拠チェック"""
        violations = []

        # calibrated_score使用チェック
        if "calibrated_score" in str(plan):
            violations.append(
                RuleViolation(
                    rule_id="RULE_001",
                    violation_type=ViolationType.CALIBRATED_SCORE_USAGE,
                    description="計画にcalibrated_scoreの使用が含まれています",
                    file_path=None,
                    line_number=None,
                    severity=Priority.CRITICAL,
                    suggested_fix="calibrated_scoreを完全に除外してください",
                )
            )

        # API使用チェック
        if plan.get("use_apis", True) is False:
            violations.append(
                RuleViolation(
                    rule_id="RULE_002",
                    violation_type=ViolationType.API_NOT_USED,
                    description="APIを使用しない計画です",
                    file_path=None,
                    line_number=None,
                    severity=Priority.CRITICAL,
                    suggested_fix="利用可能なAPIを必ず使用してください",
                )
            )

        return violations

    def validate_implementation(self, implementation: dict[str, Any]) -> list[RuleViolation]:
        """実装の妥当性検証"""
        violations = []

        code = implementation.get("code", "")
        file_path = implementation.get("file_path", "")

        # ダミーデータ返却チェック
        if "return {'results': 0, 'data': []}" in code or "return []" in code:
            violations.append(
                RuleViolation(
                    rule_id="RULE_003",
                    violation_type=ViolationType.DUMMY_DATA_RETURN,
                    description="ダミーデータを返却するコードが検出されました",
                    file_path=file_path,
                    line_number=None,
                    severity=Priority.CRITICAL,
                    suggested_fix="エラーを発生させて処理を停止してください",
                )
            )

        # エラー隠蔽チェック
        if "except:" in code and "pass" in code:
            violations.append(
                RuleViolation(
                    rule_id="RULE_008",
                    violation_type=ViolationType.ERROR_SUPPRESSION,
                    description="エラーを握りつぶすコードが検出されました",
                    file_path=file_path,
                    line_number=None,
                    severity=Priority.HIGH,
                    suggested_fix="適切なエラーハンドリングを実装してください",
                )
            )

        # 部分文字列マッチングチェック
        if "if protected in name" in code:
            violations.append(
                RuleViolation(
                    rule_id="RULE_009",
                    violation_type=ViolationType.SUBSTRING_MATCHING,
                    description="部分文字列マッチングが検出されました",
                    file_path=file_path,
                    line_number=None,
                    severity=Priority.HIGH,
                    suggested_fix="完全一致（==）を使用してください",
                )
            )

        if violations:
            self._handle_violations(violations)

        return violations

    def verify_results(self, results: dict[str, Any]) -> bool:
        """結果の妥当性検証"""
        violations = []

        # 削除率チェック
        deletion_rate = results.get("deletion_rate", 0)
        if deletion_rate < 0.10 or deletion_rate > 0.20:
            violations.append(
                RuleViolation(
                    rule_id="RULE_004",
                    violation_type=ViolationType.DELETION_RATE_ABNORMAL,
                    description=f"削除率が異常です: {deletion_rate:.1%}",
                    file_path=None,
                    line_number=None,
                    severity=Priority.HIGH,
                    suggested_fix="削除基準を見直してください",
                )
            )

        # 有名人スコアチェック
        celebrity_scores = results.get("celebrity_scores", {})
        for name, score in celebrity_scores.items():
            if name in ["HIKAKIN", "ヒカキン", "大谷翔平"] and score < 7.0:
                violations.append(
                    RuleViolation(
                        rule_id="RULE_005",
                        violation_type=ViolationType.QUALITY_GATE_FAILURE,
                        description=f"{name}のスコアが低すぎます: {score}",
                        file_path=None,
                        line_number=None,
                        severity=Priority.CRITICAL,
                        suggested_fix="スコアリングアルゴリズムを修正してください",
                    )
                )

        if violations:
            self._handle_violations(violations)
            return False

        return True

    def _handle_violations(self, violations: list[RuleViolation]) -> None:
        """違反処理"""
        if not violations:
            return

        logger.error("=" * 60)
        logger.error("🚨 ルール違反が検出されました！")
        logger.error("=" * 60)

        critical_count = 0

        for violation in violations:
            # 現在のサイクルに違反を追加
            if self.current_cycle:
                self.current_cycle.violations.append(violation)

            # ログ出力
            emoji = {
                Priority.CRITICAL: "🔴",
                Priority.HIGH: "🟡",
                Priority.MEDIUM: "🟠",
                Priority.LOW: "🔵",
            }.get(violation.severity, "⚪")

            logger.error(f"\n{emoji} [{violation.severity.value}] {violation.violation_type.value}")
            logger.error(f"   規則: {violation.rule_id}")
            logger.error(f"   説明: {violation.description}")
            if violation.file_path:
                logger.error(f"   場所: {violation.file_path}:{violation.line_number}")
            if violation.suggested_fix:
                logger.error(f"   修正案: {violation.suggested_fix}")

            if violation.severity == Priority.CRITICAL:
                critical_count += 1

            # メモリに違反を記録
            self._record_violation(violation)

            # UnifiedFailureDatabaseにも即座に記録（CRITICAL違反でSystemErrorになる前に）
            self._add_failed_pattern(violation)

        # CRITICALがあれば処理停止
        if critical_count > 0:
            logger.error("\n❌ CRITICAL違反のため処理を停止します")
            raise SystemError(f"CRITICAL違反が{critical_count}件検出されました。処理を中止します。")

    def _record_violation(self, violation: RuleViolation) -> None:
        """違反をメモリに記録"""
        # 該当ルールを探す
        for rule in self.memory["permanent_rules"]:
            if rule["id"] == violation.rule_id:
                if "violations" not in rule:
                    rule["violations"] = []

                rule["violations"].append(
                    {
                        "date": violation.timestamp.isoformat(),
                        "type": violation.violation_type.value,
                        "description": violation.description,
                    }
                )

                # 最新5件のみ保持
                if len(rule["violations"]) > 5:
                    rule["violations"] = rule["violations"][-5:]

                break

        self._save_memory()

    # ========== ファイルチェック機能 ==========

    def check_file(self, file_path: str) -> list[RuleViolation]:
        """
        ファイルのルール違反チェック

        Args:
            file_path: チェック対象ファイル

        Returns:
            違反リスト
        """
        violations = []

        if not os.path.exists(file_path):
            logger.warning(f"⚠️ ファイルが存在しません: {file_path}")
            return violations

        with open(file_path, encoding="utf-8") as f:
            content = f.read()
            lines = content.split("\n")

        # 各行をチェック
        for i, line in enumerate(lines, 1):
            # calibrated_score使用チェック
            if "calibrated_score" in line and not line.strip().startswith("#"):
                violations.append(
                    RuleViolation(
                        rule_id="RULE_001",
                        violation_type=ViolationType.CALIBRATED_SCORE_USAGE,
                        description="calibrated_scoreの使用が検出されました",
                        file_path=file_path,
                        line_number=i,
                        severity=Priority.CRITICAL,
                        suggested_fix="calibrated_scoreを使用しないでください",
                    )
                )

            # ダミーデータチェック
            if "return {'results': 0" in line or "return []" in line:
                if "raise" not in lines[max(0, i - 3) : i]:  # 前3行にraiseがない
                    violations.append(
                        RuleViolation(
                            rule_id="RULE_003",
                            violation_type=ViolationType.DUMMY_DATA_RETURN,
                            description="ダミーデータ返却が検出されました",
                            file_path=file_path,
                            line_number=i,
                            severity=Priority.CRITICAL,
                            suggested_fix="エラーを発生させてください",
                        )
                    )

            # エラー隠蔽チェック
            if "except:" in line:
                # 次の数行をチェック
                for j in range(i, min(i + 5, len(lines))):
                    if "pass" in lines[j]:
                        violations.append(
                            RuleViolation(
                                rule_id="RULE_008",
                                violation_type=ViolationType.ERROR_SUPPRESSION,
                                description="エラー隠蔽が検出されました",
                                file_path=file_path,
                                line_number=i,
                                severity=Priority.HIGH,
                                suggested_fix="適切なエラーハンドリングを実装してください",
                            )
                        )
                        break

        return violations

    def check_proposal(self, proposal_text: str) -> list[str]:
        """
        提案段階でのルールチェック（RULE_017実装）

        Args:
            proposal_text: 提案内容のテキスト

        Returns:
            検出された違反のリスト
        """
        import re

        violations = []

        # 品質妥協キーワードの検出
        compromise_keywords = [
            "ハイブリッド",
            "部分的",
            "一部のみ",
            "上位.*のみ",
            "簡易版",
            "シンプル版",
            "高速版",
            "quick",
            "fast",
            "simple",
            "短縮",
            "早く",
            "速く",
        ]

        for keyword in compromise_keywords:
            if re.search(keyword, proposal_text, re.IGNORECASE):
                violations.append(f"品質妥協キーワード検出: {keyword}")

        # 時間短縮提案の検出
        time_reduction_patterns = [
            r"\d+分.*短縮",
            r"早く.*処理",
            r"速.*処理",
            r"\d+-\d+分",
            r"約\d+分",
        ]

        for pattern in time_reduction_patterns:
            if re.search(pattern, proposal_text):
                # 5時間以上の記述がない場合は違反
                if not re.search(r"[5-9]時間|\d{2,}時間", proposal_text):
                    violations.append(f"非現実的な時間短縮提案: {pattern}")

        # 品質優先の明示的確認
        quality_keywords = ["品質", "精度", "API", "完全", "全件"]
        if not any(keyword in proposal_text for keyword in quality_keywords):
            violations.append("品質優先の明示的記述がありません")

        # RULE_011違反キーワード
        if re.search(r"ハイブリッド方式|部分処理|選択的", proposal_text):
            violations.append("RULE_011違反: 品質妥協方式の提案")

        return violations

    # ========== レポート生成 ==========

    def generate_report(self) -> str:
        """PDCAレポート生成"""
        report = []
        report.append("=" * 60)
        report.append("📊 PDCA Guardian Report")
        report.append("=" * 60)
        report.append(f"生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")

        # ルール違反統計
        report.append("## 📋 ルール違反統計")
        total_violations = 0
        for rule in self.memory["permanent_rules"]:
            violation_count = len(rule.get("violations", []))
            if violation_count > 0:
                total_violations += violation_count
                report.append(f"- {rule['id']}: {violation_count}件")
                report.append(f"  {rule['rule']}")

        if total_violations == 0:
            report.append("✅ 違反なし")

        report.append("")

        # 最近のPDCAサイクル
        report.append("## 🔄 最近のPDCAサイクル")
        if self.memory["pdca_history"]:
            for cycle in self.memory["pdca_history"][-3:]:
                report.append(f"\n### {cycle['cycle_id']}")
                report.append(f"- Plan: {cycle['plan'].get('description', 'N/A')}")
                report.append(f"- Do: {cycle['do'].get('action', 'N/A')}")
                report.append(f"- Check: {cycle['check'].get('result', 'N/A')}")
                report.append(f"- Act: {cycle['act'].get('action', 'N/A')}")
                report.append(f"- 違反: {len(cycle.get('violations', []))}件")
        else:
            report.append("履歴なし")

        report.append("")

        # 改善提案
        report.append("## 💡 改善提案")
        if self.memory["failed_patterns"]:
            report.append("最近の失敗パターンに基づく提案:")
            for pattern in self.memory["failed_patterns"][-3:]:
                report.append(f"- {pattern['pattern']}: {pattern['prevention']}")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)

    # ========== 品質ゲート ==========

    def quality_gate_check(self, metrics: dict[str, Any]) -> bool:
        """
        品質ゲートチェック

        Args:
            metrics: 測定メトリクス

        Returns:
            合格/不合格
        """
        passed = True

        # API応答率チェック
        api_rate = metrics.get("api_response_rate", 0)
        if api_rate < 0.95:
            logger.error(f"❌ API応答率が基準未満: {api_rate:.1%} < 95%")
            passed = False

        # 削除率チェック
        deletion_rate = metrics.get("deletion_rate", 0)
        if not (0.10 <= deletion_rate <= 0.20):
            logger.error(f"❌ 削除率が範囲外: {deletion_rate:.1%}")
            passed = False

        # ダミーデータチェック
        dummy_count = metrics.get("dummy_data_count", 0)
        if dummy_count > 0:
            logger.error(f"❌ ダミーデータが検出されました: {dummy_count}件")
            passed = False

        # 有名人スコアチェック
        celebrity_scores = metrics.get("celebrity_scores", {})
        for name in ["HIKAKIN", "大谷翔平", "Ado"]:
            if name in celebrity_scores and celebrity_scores[name] < 7.0:
                logger.error(f"❌ {name}のスコアが低すぎます: {celebrity_scores[name]}")
                passed = False

        if passed:
            logger.info("✅ 品質ゲート通過")
        else:
            logger.error("❌ 品質ゲート不合格")

        return passed


def main() -> None:
    """メイン実行"""
    guardian = PDCAGuardian()

    # テスト: PDCAサイクル実行
    logger.info("\n" + "=" * 60)
    logger.info("テスト実行")
    logger.info("=" * 60)

    # 1. 良いサイクル
    logger.info("\n### 良いPDCAサイクルの例")
    guardian.start_pdca_cycle(
        {
            "description": "複数APIを統合した知名度評価システム",
            "use_apis": True,
            "multi_api_integration": True,
        }
    )

    guardian.update_do_phase(
        {
            "action": "ultimate_recognition_system.pyの実装",
            "code": "score = api_result['score']",
            "file_path": "ultimate_recognition_system.py",
        }
    )

    guardian.update_check_phase(
        {
            "result": "成功",
            "deletion_rate": 0.15,
            "celebrity_scores": {"HIKAKIN": 8.5, "大谷翔平": 9.0},
        }
    )

    guardian.update_act_phase({"action": "本番環境へのデプロイ準備"})

    # 2. 悪いサイクル（違反あり）
    logger.info("\n### 違反のあるPDCAサイクルの例")
    try:
        guardian.start_pdca_cycle(
            {
                "description": "簡易版知名度評価",
                "use_apis": False,  # 違反！
                "calibrated_score": True,  # 違反！
            }
        )
    except SystemError as e:
        logger.info(f"期待通りエラー: {e}")

    # 3. ファイルチェック
    logger.info("\n### ファイルチェックの例")
    test_file = "apply_recognition_simple.py"
    if os.path.exists(test_file):
        violations = guardian.check_file(test_file)
        if violations:
            logger.info(f"✅ {len(violations)}件の違反を検出")

    # 4. レポート生成
    logger.info("\n### レポート生成")
    report = guardian.generate_report()
    print(report)

    # 5. 品質ゲートチェック
    logger.info("\n### 品質ゲートチェック")
    metrics = {
        "api_response_rate": 0.98,
        "deletion_rate": 0.15,
        "dummy_data_count": 0,
        "celebrity_scores": {"HIKAKIN": 8.5, "大谷翔平": 9.2, "Ado": 8.0},
    }

    if guardian.quality_gate_check(metrics):
        logger.info("✅ 品質基準をクリア")
    else:
        logger.error("❌ 品質基準未達")

    logger.info("\n✅ PDCAガーディアンのテスト完了")


if __name__ == "__main__":
    main()

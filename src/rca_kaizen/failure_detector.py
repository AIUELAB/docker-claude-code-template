"""
RCA-Kaizen Loop: 失敗検出システム

自動的にエラー、テスト失敗、期待値不一致を検出し、RCA-Kaizen Loopをトリガーする。
"""

import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class FailureSeverity(Enum):
    """失敗の重要度"""

    P0_CRITICAL = "P0"  # システムダウン、データ損失
    P1_HIGH = "P1"  # 主要機能停止
    P2_MEDIUM = "P2"  # 副次機能障害
    P3_LOW = "P3"  # 軽微な問題


class FailureCategory(Enum):
    """失敗カテゴリ"""

    CODE_ERROR = "code_error"
    TEST_FAILURE = "test_failure"
    EXPECTATION_MISMATCH = "expectation_mismatch"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    SECURITY_VIOLATION = "security_violation"
    DATA_INCONSISTENCY = "data_inconsistency"


@dataclass
class FailureEvent:
    """失敗イベント"""

    timestamp: datetime
    category: FailureCategory
    severity: FailureSeverity
    title: str
    description: str
    stack_trace: str | None = None
    reproduction_steps: list[str] | None = None
    expected_output: str | None = None
    actual_output: str | None = None
    affected_modules: list[str] | None = None
    session_id: str | None = None
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """辞書に変換"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "category": self.category.value,
            "severity": self.severity.value,
            "title": self.title,
            "description": self.description,
            "stack_trace": self.stack_trace,
            "reproduction_steps": self.reproduction_steps,
            "expected_output": self.expected_output,
            "actual_output": self.actual_output,
            "affected_modules": self.affected_modules,
            "session_id": self.session_id,
            "metadata": self.metadata or {},
        }


class FailureDetector:
    """失敗検出エンジン"""

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.detection_log = project_root / ".rca_kaizen" / "detection_log.jsonl"
        self.detection_log.parent.mkdir(parents=True, exist_ok=True)

        # 既知の失敗パターンをロード
        self.known_patterns = self._load_known_patterns()

    def _load_known_patterns(self) -> list[dict[str, Any]]:
        """既知の失敗パターンをロード"""
        patterns_file = self.project_root / "docs" / "cases" / "failure_patterns.json"

        if patterns_file.exists():
            with open(patterns_file) as f:
                return json.load(f)
        return []

    def detect_from_logs(self, log_content: str) -> list[FailureEvent]:
        """ログから失敗を検出"""
        events = []

        # エラーパターンマッチング
        error_patterns = [
            (r"ERROR:(.+)", FailureCategory.CODE_ERROR, FailureSeverity.P2_MEDIUM),
            (r"CRITICAL:(.+)", FailureCategory.CODE_ERROR, FailureSeverity.P0_CRITICAL),
            (r"FAILED (.+)", FailureCategory.TEST_FAILURE, FailureSeverity.P1_HIGH),
            (r"AssertionError:(.+)", FailureCategory.TEST_FAILURE, FailureSeverity.P1_HIGH),
            (
                r"SecurityWarning:(.+)",
                FailureCategory.SECURITY_VIOLATION,
                FailureSeverity.P0_CRITICAL,
            ),
        ]

        for pattern, category, severity in error_patterns:
            matches = re.finditer(pattern, log_content, re.MULTILINE)
            for match in matches:
                event = FailureEvent(
                    timestamp=datetime.now(),
                    category=category,
                    severity=severity,
                    title=f"{category.value}: {match.group(1)[:50]}",
                    description=match.group(0),
                    stack_trace=self._extract_stack_trace(log_content, match.start()),
                )
                events.append(event)

        return events

    def detect_from_test_results(self, test_output: str) -> list[FailureEvent]:
        """テスト結果から失敗を検出"""
        events = []

        # Pytestの失敗パターン
        pytest_failure = r"FAILED (.+?)::(.*?) - (.+)"
        matches = re.finditer(pytest_failure, test_output, re.MULTILINE)

        for match in matches:
            file_path, test_name, error_msg = match.groups()
            event = FailureEvent(
                timestamp=datetime.now(),
                category=FailureCategory.TEST_FAILURE,
                severity=FailureSeverity.P1_HIGH,
                title=f"Test failure: {test_name}",
                description=error_msg,
                affected_modules=[file_path],
                stack_trace=self._extract_stack_trace(test_output, match.start()),
            )
            events.append(event)

        return events

    def detect_expectation_mismatch(
        self, expected: str, actual: str, context: str = ""
    ) -> FailureEvent | None:
        """期待値と実際の値の不一致を検出"""
        if expected.strip() == actual.strip():
            return None

        return FailureEvent(
            timestamp=datetime.now(),
            category=FailureCategory.EXPECTATION_MISMATCH,
            severity=FailureSeverity.P2_MEDIUM,
            title="Output mismatch detected",
            description=f"Context: {context}",
            expected_output=expected,
            actual_output=actual,
        )

    def detect_similar_failures(self, event: FailureEvent) -> list[dict[str, Any]]:
        """類似の過去の失敗を検出"""
        similar = []

        for pattern in self.known_patterns:
            # タイトルの類似度チェック（簡易版）
            if self._calculate_similarity(event.title, pattern.get("title", "")) > 0.7:
                similar.append(pattern)
            # エラーメッセージの類似度チェック
            elif (
                self._calculate_similarity(event.description, pattern.get("description", "")) > 0.8
            ):
                similar.append(pattern)

        return similar

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """テキスト類似度計算（簡易版）"""
        if not text1 or not text2:
            return 0.0

        # 単語ベースのJaccard類似度
        words1 = set(re.findall(r"\w+", text1.lower()))
        words2 = set(re.findall(r"\w+", text2.lower()))

        if not words1 or not words2:
            return 0.0

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union > 0 else 0.0

    def _extract_stack_trace(self, content: str, error_position: int) -> str | None:
        """エラー位置からスタックトレースを抽出"""
        lines = content[:error_position].split("\n")[-20:]  # 前20行
        lines += content[error_position:].split("\n")[:30]  # 後30行

        # Traceback を探す
        traceback_start = None
        for i, line in enumerate(lines):
            if "Traceback" in line or "Stack trace" in line:
                traceback_start = i
                break

        if traceback_start is not None:
            return "\n".join(lines[traceback_start:])

        return None

    def log_event(self, event: FailureEvent) -> None:
        """イベントをログに記録"""
        with open(self.detection_log, "a") as f:
            f.write(json.dumps(event.to_dict()) + "\n")

        logger.info(f"Failure detected: {event.title} ({event.severity.value})")

    def should_trigger_rca(self, event: FailureEvent) -> bool:
        """RCA-Kaizen Loopをトリガーすべきか判定"""
        # P0/P1は即座にトリガー
        if event.severity in [FailureSeverity.P0_CRITICAL, FailureSeverity.P1_HIGH]:
            return True

        # 類似失敗が過去にあればトリガー
        similar = self.detect_similar_failures(event)
        if similar:
            logger.warning(f"Similar failure detected: {len(similar)} past incidents")
            return True

        # P2でもテスト失敗はトリガー
        if event.category == FailureCategory.TEST_FAILURE:
            return True

        return False

    def get_recent_events(self, hours: int = 24) -> list[FailureEvent]:
        """最近の失敗イベントを取得"""
        events = []
        cutoff = datetime.now().timestamp() - (hours * 3600)

        if not self.detection_log.exists():
            return events

        with open(self.detection_log) as f:
            for line in f:
                data = json.loads(line)
                timestamp = datetime.fromisoformat(data["timestamp"])

                if timestamp.timestamp() >= cutoff:
                    events.append(
                        FailureEvent(
                            timestamp=timestamp,
                            category=FailureCategory(data["category"]),
                            severity=FailureSeverity(data["severity"]),
                            title=data["title"],
                            description=data["description"],
                            stack_trace=data.get("stack_trace"),
                            reproduction_steps=data.get("reproduction_steps"),
                            expected_output=data.get("expected_output"),
                            actual_output=data.get("actual_output"),
                            affected_modules=data.get("affected_modules"),
                            session_id=data.get("session_id"),
                            metadata=data.get("metadata"),
                        )
                    )

        return events


def create_detector(project_root: Path | None = None) -> FailureDetector:
    """FailureDetectorのファクトリ関数"""
    if project_root is None:
        project_root = Path.cwd()

    return FailureDetector(project_root)

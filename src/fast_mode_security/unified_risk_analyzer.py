"""
Unified Risk Analyzer
=====================

統合されたリスク分析システム。過剰な理論的実装を排除し、
実用的な機能のみを提供します。

主要機能:
1. 基本的なリスクスコアリング
2. パターンベースの脅威検出
3. シンプルな予測分析
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class RiskScore:
    """統合リスクスコア"""

    current: float  # 現在のリスクレベル (0-10)
    pattern_match: bool  # 危険パターンの検出
    predicted: float  # 予測リスク (0-10)
    confidence: float  # 信頼度 (0-1)
    recommendation: str  # 推奨アクション

    @property
    def is_high_risk(self) -> bool:
        """高リスクかどうか"""
        return self.current >= 7.0 or self.predicted >= 8.0

    @property
    def should_block(self) -> bool:
        """ブロックすべきかどうか"""
        return self.current >= 9.0 or (self.pattern_match and self.current >= 7.0)


class UnifiedRiskAnalyzer:
    """統合リスク分析システム"""

    # 危険な操作パターン
    DANGEROUS_PATTERNS = [
        r"rm\s+-rf\s+/",
        r"chmod\s+777",
        r"eval\(",
        r"exec\(",
        r"__import__",
        r"os\.system",
        r"subprocess\.call.*shell=True",
        r"DELETE\s+FROM.*WHERE\s+1=1",
        r"DROP\s+TABLE",
        r"sudo\s+rm",
    ]

    # 操作のリスクレベル定義
    OPERATION_RISKS = {
        "file_delete": 8.0,
        "file_write": 4.0,
        "file_read": 2.0,
        "code_execution": 9.0,
        "network_request": 5.0,
        "database_write": 6.0,
        "database_delete": 8.0,
        "system_command": 7.0,
        "permission_change": 7.0,
        "config_change": 6.0,
    }

    def __init__(self, history_file: Path | None = None) -> None:
        """
        初期化

        Args:
            history_file: 履歴ファイルのパス（予測用）
        """
        self.history_file = history_file or Path("risk_history.json")
        self.history = self._load_history()

    def _load_history(self) -> list[dict]:
        """履歴の読み込み"""
        if self.history_file.exists():
            try:
                with self.history_file.open() as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load history: {e}")
        return []

    def _save_history(self) -> None:
        """履歴の保存"""
        try:
            # 最新100件のみ保持
            self.history = self.history[-100:]
            with self.history_file.open("w") as f:
                json.dump(self.history, f)
        except Exception as e:
            logger.warning(f"Failed to save history: {e}")

    def analyze_risk(
        self, operation: str, operation_type: str, context: dict | None = None
    ) -> RiskScore:
        """
        統合リスク分析

        Args:
            operation: 実行しようとしている操作
            operation_type: 操作の種類
            context: 追加のコンテキスト情報

        Returns:
            RiskScore: 統合されたリスクスコア
        """
        context = context or {}

        # 1. 基本リスクスコアの計算
        base_score = self._calculate_base_score(operation_type, context)

        # 2. パターンマッチング
        pattern_match = self._check_dangerous_patterns(operation)
        if pattern_match:
            base_score = min(10.0, base_score + 3.0)

        # 3. 予測リスクの計算（シンプルな移動平均）
        predicted_score = self._predict_risk(operation_type)

        # 4. 信頼度の計算
        confidence = self._calculate_confidence(len(self.history))

        # 5. 推奨アクションの決定
        recommendation = self._get_recommendation(base_score, pattern_match)

        # 6. 履歴に記録
        self._record_risk(operation_type, base_score)

        return RiskScore(
            current=base_score,
            pattern_match=pattern_match,
            predicted=predicted_score,
            confidence=confidence,
            recommendation=recommendation,
        )

    def _calculate_base_score(self, operation_type: str, context: dict) -> float:
        """基本リスクスコアの計算"""
        # 操作タイプによる基本スコア
        base = self.OPERATION_RISKS.get(operation_type, 5.0)

        # コンテキストによる調整
        if context.get("is_production", False):
            base += 2.0
        if context.get("affects_multiple_files", False):
            base += 1.0
        if context.get("irreversible", False):
            base += 2.0
        if context.get("user_confirmed", False):
            base -= 1.0

        return min(10.0, max(0.0, base))

    def _check_dangerous_patterns(self, operation: str) -> bool:
        """危険なパターンのチェック"""
        import re

        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, operation, re.IGNORECASE):
                return True
        return False

    def _predict_risk(self, operation_type: str) -> float:
        """リスクの予測（移動平均）"""
        if not self.history:
            return 5.0  # デフォルト値

        # 同じタイプの操作の履歴を取得
        relevant_history = [
            h["score"] for h in self.history[-20:] if h.get("type") == operation_type
        ]

        if not relevant_history:
            return self.OPERATION_RISKS.get(operation_type, 5.0)

        # 単純移動平均
        return sum(relevant_history) / len(relevant_history)

    def _calculate_confidence(self, history_size: int) -> float:
        """信頼度の計算"""
        # 履歴が多いほど信頼度が高い（最大0.9）
        return min(0.9, history_size / 100)

    def _get_recommendation(self, score: float, pattern_match: bool) -> str:
        """推奨アクションの決定"""
        if score >= 9.0 or (pattern_match and score >= 7.0):
            return "BLOCK: 操作は非常に危険です。実行を中止してください。"
        elif score >= 7.0:
            return "WARNING: 高リスクの操作です。慎重に確認してください。"
        elif score >= 5.0:
            return "CAUTION: 中程度のリスクがあります。内容を確認してください。"
        else:
            return "SAFE: 低リスクの操作です。実行可能です。"

    def _record_risk(self, operation_type: str, score: float) -> None:
        """リスクの記録"""
        self.history.append(
            {"timestamp": datetime.now().isoformat(), "type": operation_type, "score": score}
        )
        self._save_history()

    def get_risk_summary(self) -> dict[str, Any]:
        """リスクサマリーの取得"""
        if not self.history:
            return {
                "total_operations": 0,
                "average_risk": 0.0,
                "high_risk_count": 0,
                "recent_trend": "stable",
            }

        scores = [h["score"] for h in self.history]
        recent_scores = scores[-10:] if len(scores) >= 10 else scores

        # トレンドの計算
        trend = "stable"
        if len(recent_scores) >= 2:
            recent_avg = sum(recent_scores[-5:]) / len(recent_scores[-5:])
            older_avg = (
                sum(recent_scores[:-5]) / len(recent_scores[:-5])
                if len(recent_scores[:-5]) > 0
                else recent_avg
            )
            if recent_avg > older_avg + 1.0:
                trend = "increasing"
            elif recent_avg < older_avg - 1.0:
                trend = "decreasing"

        return {
            "total_operations": len(self.history),
            "average_risk": sum(scores) / len(scores),
            "high_risk_count": sum(1 for s in scores if s >= 7.0),
            "recent_trend": trend,
        }


# 使用例
if __name__ == "__main__":
    analyzer = UnifiedRiskAnalyzer()

    # テストケース
    test_cases = [
        ("rm -rf /tmp/test", "file_delete", {}),
        ("echo 'hello' > file.txt", "file_write", {}),
        ("cat README.md", "file_read", {}),
        ("eval(user_input)", "code_execution", {"is_production": True}),
    ]

    for operation, op_type, context in test_cases:
        risk = analyzer.analyze_risk(operation, op_type, context)
        print(f"\nOperation: {operation}")
        print(f"Risk Score: {risk.current:.1f}")
        print(f"Pattern Match: {risk.pattern_match}")
        print(f"Recommendation: {risk.recommendation}")
        print(f"Should Block: {risk.should_block}")

    # サマリー表示
    print("\n" + "=" * 50)
    print("Risk Summary:")
    summary = analyzer.get_risk_summary()
    for key, value in summary.items():
        print(f"  {key}: {value}")

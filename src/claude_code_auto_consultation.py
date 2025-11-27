#!/usr/bin/env python3
"""
Claude Code 自動協議統合システム

このモジュールは、Claude Codeのワークフローに協議システムを完全統合し、
複雑なタスクを自動検出して協議を開始する機能を提供します。

フェーズ3実装:
- Claude Codeワークフローへの完全統合
- 複雑度に基づく自動協議トリガー
- 学習・改善システム
- リアルタイム監視
"""

import asyncio
import logging
import pickle
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

# ログ設定
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# 既存のモジュールをインポート
from claude_codex_consultation import AnalysisMode
from claude_codex_live_integration import LiveConsultationSystem, LiveResult, LiveTask, TaskType


class ComplexityLevel(Enum):
    """タスクの複雑度レベル"""

    TRIVIAL = 1  # 単純なタスク（協議不要）
    SIMPLE = 2  # シンプルなタスク（協議不要）
    MODERATE = 3  # 中程度（協議推奨）
    COMPLEX = 4  # 複雑（協議必須）
    CRITICAL = 5  # クリティカル（協議必須 + レビュー）


@dataclass
class TaskComplexityMetrics:
    """タスク複雑度メトリクス"""

    lines_of_code: int = 0
    number_of_files: int = 0
    cyclomatic_complexity: int = 0
    dependencies: int = 0
    error_keywords: int = 0
    uncertainty_indicators: int = 0
    time_constraint: timedelta | None = None
    risk_level: float = 0.0
    historical_failures: int = 0


@dataclass
class ConsultationDecision:
    """協議実行の決定"""

    should_consult: bool
    complexity_level: ComplexityLevel
    reasons: list[str]
    recommended_mode: AnalysisMode
    confidence: float


@dataclass
class LearningData:
    """学習データ"""

    task_id: str
    task_description: str
    complexity_metrics: TaskComplexityMetrics
    consultation_used: bool
    result_quality: float  # 0.0-1.0
    execution_time: float
    user_satisfaction: float | None = None  # 0.0-1.0
    timestamp: datetime = field(default_factory=datetime.now)


class ComplexityAnalyzer:
    """タスク複雑度分析器"""

    # 複雑度を示すキーワード
    COMPLEXITY_KEYWORDS = {
        "critical": [
            "architecture",
            "system design",
            "scalability",
            "security",
            "performance critical",
            "production",
            "mission critical",
            "multi-component",
            "distributed",
            "microservice",
            "アーキテクチャ",
            "本番",
            "クリティカル",
            "マイクロサービス",
            "大規模",
        ],
        "high": [
            "complex",
            "difficult",
            "challenging",
            "intricate",
            "sophisticated",
            "debugging",
            "intermittent",
            "race condition",
            "memory leak",
            "concurrency",
            "thread-safe",
            "async/await",
            "複雑",
            "難しい",
            "調査",
            "クラッシュ",
            "不具合",
        ],
        "moderate": [
            "analyze",
            "design",
            "optimize",
            "refactor",
            "implement",
            "investigate",
            "review",
            "test",
            "validate",
            "verify",
            "設計",
            "実装",
            "改善",
            "分析",
        ],
        "low": ["simple", "basic", "trivial", "straightforward", "easy", "簡単", "単純"],
    }

    # 不確実性を示すキーワード
    UNCERTAINTY_KEYWORDS = [
        "maybe",
        "possibly",
        "might",
        "could",
        "should",
        "perhaps",
        "not sure",
        "uncertain",
        "unclear",
        "ambiguous",
        "vague",
        "unknown",
        "investigate",
        "check",
        "verify",
        "confirm",
        "たぶん",
        "もしかしたら",
        "かもしれない",
        "不明",
        "曖昧",
        "要確認",
    ]

    # エラー関連キーワード
    ERROR_KEYWORDS = [
        "error",
        "bug",
        "issue",
        "problem",
        "crash",
        "fail",
        "broken",
        "wrong",
        "incorrect",
        "malfunction",
        "exception",
        "panic",
        "segfault",
        "deadlock",
        "timeout",
        "race condition",
        "エラー",
        "バグ",
        "問題",
        "クラッシュ",
        "障害",
        "失敗",
    ]

    # 段階的分析が必要なキーワード
    STEP_BY_STEP_KEYWORDS = [
        "段階的",
        "step by step",
        "詳細",
        "detailed",
        "分解",
        "break down",
        "各要素",
        "each element",
        "慎重",
        "carefully",
        "複数の観点",
        "multiple perspectives",
        "潜在的",
        "potential",
    ]

    # コード分析が必要なキーワード
    CODE_ANALYSIS_KEYWORDS = [
        "コード",
        "code",
        "関数",
        "function",
        "class",
        "クラス",
        "module",
        "モジュール",
        "structure",
        "構造",
        "logic",
        "ロジック",
        "algorithm",
        "アルゴリズム",
        "implementation",
        "実装",
    ]

    def __init__(self) -> None:
        """初期化"""
        self.metrics_cache = {}

    def analyze_task(
        self, task_description: str, context: dict | None = None
    ) -> TaskComplexityMetrics:
        """タスクの複雑度を分析"""
        metrics = TaskComplexityMetrics()

        # テキスト分析
        lower_desc = task_description.lower()

        # 複雑度キーワードをカウント（強化版）
        complexity_score = 0
        for level, keywords in self.COMPLEXITY_KEYWORDS.items():
            count = sum(1 for kw in keywords if kw in lower_desc)
            if level == "critical":
                complexity_score += count * 5  # クリティカルレベルを追加
            elif level == "high":
                complexity_score += count * 3
            elif level == "moderate":
                complexity_score += count * 2
            else:
                complexity_score -= count

        # 段階的分析要求のチェック
        step_by_step_count = sum(1 for kw in self.STEP_BY_STEP_KEYWORDS if kw in lower_desc)
        if step_by_step_count > 0:
            complexity_score += step_by_step_count * 4  # 段階的分析要求は高優先度

        # コード分析要求のチェック
        code_analysis_count = sum(1 for kw in self.CODE_ANALYSIS_KEYWORDS if kw in lower_desc)
        if code_analysis_count > 0:
            complexity_score += code_analysis_count * 2

        # 不確実性インジケーター
        metrics.uncertainty_indicators = sum(
            1 for kw in self.UNCERTAINTY_KEYWORDS if kw in lower_desc
        )

        # エラーキーワード
        metrics.error_keywords = sum(1 for kw in self.ERROR_KEYWORDS if kw in lower_desc)

        # コンテキストから追加メトリクス
        if context:
            metrics.lines_of_code = context.get("lines_of_code", 0)
            metrics.number_of_files = context.get("files_count", 0)
            metrics.dependencies = context.get("dependencies", 0)
            # 大規模なコードベース・依存数を複雑度に加味
            complexity_score += metrics.lines_of_code // 1000
            complexity_score += metrics.number_of_files // 5
            complexity_score += metrics.dependencies // 5

        metrics.cyclomatic_complexity = max(1, complexity_score)

        # リスクレベル計算
        metrics.risk_level = self._calculate_risk_level(metrics)

        return metrics

    def _calculate_risk_level(self, metrics: TaskComplexityMetrics) -> float:
        """リスクレベルを計算（0.0-1.0）"""
        risk = 0.0

        # 各要因の寄与
        risk += min(metrics.cyclomatic_complexity / 20, 0.3)
        risk += min(metrics.uncertainty_indicators / 5, 0.2)
        risk += min(metrics.error_keywords / 3, 0.2)
        risk += min(metrics.number_of_files / 10, 0.15)
        risk += min(metrics.lines_of_code / 1000, 0.15)

        return min(risk, 1.0)


class AutoConsultationTrigger:
    """自動協議トリガー"""

    # 協議が必要な閾値
    CONSULTATION_THRESHOLDS = {
        "risk_level": 0.4,
        "uncertainty": 2,
        "error_keywords": 2,
        "complexity": 5,
        "files": 5,
        "lines": 500,
    }

    def __init__(self, analyzer: ComplexityAnalyzer) -> None:
        """初期化"""
        self.analyzer = analyzer
        self.decision_history = []

    def should_consult(
        self, task_description: str, context: dict | None = None, force: bool = False
    ) -> ConsultationDecision:
        """協議が必要か判定"""
        if force:
            return ConsultationDecision(
                should_consult=True,
                complexity_level=ComplexityLevel.CRITICAL,
                reasons=["User requested consultation"],
                recommended_mode=AnalysisMode.DETAILED,
                confidence=1.0,
            )

        # 複雑度メトリクスを分析
        metrics = self.analyzer.analyze_task(task_description, context)

        # 判定理由
        reasons = []
        score = 0

        # リスクレベルチェック
        if metrics.risk_level >= self.CONSULTATION_THRESHOLDS["risk_level"]:
            reasons.append(f"High risk level: {metrics.risk_level:.2f}")
            score += 3

        # 不確実性チェック
        if metrics.uncertainty_indicators >= self.CONSULTATION_THRESHOLDS["uncertainty"]:
            reasons.append(f"High uncertainty: {metrics.uncertainty_indicators} indicators")
            score += 2

        # エラーキーワードチェック
        if metrics.error_keywords >= self.CONSULTATION_THRESHOLDS["error_keywords"]:
            reasons.append(f"Error-prone task: {metrics.error_keywords} error keywords")
            score += 3

        # 複雑度チェック
        if metrics.cyclomatic_complexity >= self.CONSULTATION_THRESHOLDS["complexity"]:
            reasons.append(f"High complexity: {metrics.cyclomatic_complexity}")
            score += 2

        # ファイル数チェック
        if metrics.number_of_files >= self.CONSULTATION_THRESHOLDS["files"]:
            reasons.append(f"Multiple files: {metrics.number_of_files}")
            score += 1

        # コード行数チェック
        if metrics.lines_of_code >= self.CONSULTATION_THRESHOLDS["lines"]:
            reasons.append(f"Large codebase: {metrics.lines_of_code} lines")
            score += 1

        # 複雑度レベル決定
        if score >= 8:
            complexity_level = ComplexityLevel.CRITICAL
        elif score >= 5:
            complexity_level = ComplexityLevel.COMPLEX
        elif score >= 3:
            complexity_level = ComplexityLevel.MODERATE
        elif score >= 1:
            complexity_level = ComplexityLevel.SIMPLE
        else:
            complexity_level = ComplexityLevel.TRIVIAL

        # 協議の必要性判定
        should_consult = complexity_level.value >= ComplexityLevel.MODERATE.value

        # 推奨分析モード
        if complexity_level == ComplexityLevel.CRITICAL:
            recommended_mode = AnalysisMode.DETAILED
        elif complexity_level == ComplexityLevel.COMPLEX:
            recommended_mode = AnalysisMode.MULTI_ASPECT
        elif complexity_level == ComplexityLevel.MODERATE:
            recommended_mode = AnalysisMode.STEP_BY_STEP
        else:
            recommended_mode = AnalysisMode.SIMPLE

        # 信頼度計算
        confidence = min(score / 10, 0.95)

        decision = ConsultationDecision(
            should_consult=should_consult,
            complexity_level=complexity_level,
            reasons=reasons,
            recommended_mode=recommended_mode,
            confidence=confidence,
        )

        # 履歴に追加
        self.decision_history.append((datetime.now(), decision))

        return decision


class LearningSystem:
    """協議結果から学習するシステム"""

    def __init__(self, data_dir: Path = Path("./consultation_data")) -> None:
        """初期化"""
        self.data_dir = data_dir
        self.data_dir.mkdir(exist_ok=True)
        self.learning_data = []
        self.model = None
        self._load_data()

    def _load_data(self) -> None:
        """過去の学習データを読み込み"""
        data_file = self.data_dir / "learning_data.pkl"
        if data_file.exists():
            try:
                with data_file.open("rb") as f:
                    # SECURITY WARNING: pickle.load can execute arbitrary code.
                    # Only load pickle files from trusted sources that were created by this application.
                    # This file is locally generated and controlled by this system.
                    self.learning_data = pickle.load(f)  # noqa: S301
                logger.info(f"Loaded {len(self.learning_data)} learning records")
            except Exception as e:
                logger.error(f"Failed to load learning data: {e}")

    def save_data(self) -> None:
        """学習データを保存"""
        data_file = self.data_dir / "learning_data.pkl"
        try:
            with data_file.open("wb") as f:
                pickle.dump(self.learning_data, f)
            logger.info(f"Saved {len(self.learning_data)} learning records")
        except Exception as e:
            logger.error(f"Failed to save learning data: {e}")

    def record_result(
        self,
        task_id: str,
        task_description: str,
        metrics: TaskComplexityMetrics,
        consultation_used: bool,
        result: LiveResult | None = None,
        user_feedback: float | None = None,
    ) -> None:
        """結果を記録"""
        # 結果品質を評価
        if result:
            quality = result.confidence
        else:
            quality = 0.5  # デフォルト

        # 実行時間
        exec_time = result.execution_time if result else 0.0

        # 学習データを作成
        data = LearningData(
            task_id=task_id,
            task_description=task_description[:200],  # 最初の200文字
            complexity_metrics=metrics,
            consultation_used=consultation_used,
            result_quality=quality,
            execution_time=exec_time,
            user_satisfaction=user_feedback,
        )

        self.learning_data.append(data)

        # 定期的に保存
        if len(self.learning_data) % 10 == 0:
            self.save_data()

    def analyze_patterns(self) -> dict[str, Any]:
        """パターンを分析"""
        if not self.learning_data:
            return {}

        # 協議使用時と非使用時の比較
        consulted = [d for d in self.learning_data if d.consultation_used]
        not_consulted = [d for d in self.learning_data if not d.consultation_used]

        analysis = {
            "total_tasks": len(self.learning_data),
            "consultation_rate": len(consulted) / len(self.learning_data),
            "consulted_stats": {},
            "not_consulted_stats": {},
            "recommendations": [],
        }

        # 協議使用時の統計
        if consulted:
            analysis["consulted_stats"] = {
                "avg_quality": sum(d.result_quality for d in consulted) / len(consulted),
                "avg_time": sum(d.execution_time for d in consulted) / len(consulted),
                "avg_satisfaction": self._avg_satisfaction(consulted),
            }

        # 協議非使用時の統計
        if not_consulted:
            analysis["not_consulted_stats"] = {
                "avg_quality": sum(d.result_quality for d in not_consulted) / len(not_consulted),
                "avg_time": sum(d.execution_time for d in not_consulted) / len(not_consulted),
                "avg_satisfaction": self._avg_satisfaction(not_consulted),
            }

        # 推奨事項を生成
        analysis["recommendations"] = self._generate_recommendations(analysis)

        return analysis

    def _avg_satisfaction(self, data: list[LearningData]) -> float | None:
        """平均満足度を計算"""
        satisfied = [d.user_satisfaction for d in data if d.user_satisfaction is not None]
        return sum(satisfied) / len(satisfied) if satisfied else None

    def _generate_recommendations(self, analysis: dict) -> list[str]:
        """推奨事項を生成"""
        recommendations = []

        # 品質比較
        if analysis.get("consulted_stats") and analysis.get("not_consulted_stats"):
            consulted_quality = analysis["consulted_stats"]["avg_quality"]
            not_consulted_quality = analysis["not_consulted_stats"]["avg_quality"]

            if consulted_quality > not_consulted_quality * 1.2:
                recommendations.append(
                    f"協議により品質が{(consulted_quality/not_consulted_quality - 1)*100:.1f}%向上"
                )

        # 協議率が低い場合
        if analysis["consultation_rate"] < 0.3:
            recommendations.append("協議率が低いです。複雑なタスクでは協議を検討してください")

        return recommendations


class IntegratedConsultationSystem:
    """統合協議システム"""

    def __init__(self) -> None:
        """初期化"""
        self.consultation_system = LiveConsultationSystem()
        self.complexity_analyzer = ComplexityAnalyzer()
        self.auto_trigger = AutoConsultationTrigger(self.complexity_analyzer)
        self.learning_system = LearningSystem()
        self.active_consultations = {}
        self.consultation_stats = {
            "total": 0,
            "auto_triggered": 0,
            "manual": 0,
            "completed": 0,
            "failed": 0,
        }

    async def process_task(
        self,
        task_description: str,
        context: dict | None = None,
        auto_consult: bool = True,
        callback: Callable | None = None,
    ) -> tuple[Any, LiveResult | None]:
        """タスクを処理（必要に応じて協議）"""

        task_id = (
            f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(task_description) % 10000}"
        )

        logger.info(f"Processing task: {task_id}")

        # 複雑度メトリクスを分析
        metrics = self.complexity_analyzer.analyze_task(task_description, context)

        consultation_result = None

        if auto_consult:
            # 自動協議の判定
            decision = self.auto_trigger.should_consult(task_description, context)

            if decision.should_consult:
                logger.info(f"Auto-triggering consultation: {', '.join(decision.reasons)}")
                self.consultation_stats["auto_triggered"] += 1

                # コールバック通知
                if callback:
                    await callback(
                        {
                            "event": "consultation_started",
                            "task_id": task_id,
                            "complexity": decision.complexity_level.name,
                            "reasons": decision.reasons,
                        }
                    )

                # 協議を実行
                try:
                    live_task = LiveTask(
                        id=task_id,
                        type=self._determine_task_type(task_description),
                        description=task_description,
                        context=str(context) if context else None,
                    )

                    consultation_result = await self.consultation_system.process_live_task(
                        live_task
                    )

                    self.consultation_stats["completed"] += 1

                    # 結果を学習システムに記録
                    self.learning_system.record_result(
                        task_id=task_id,
                        task_description=task_description,
                        metrics=metrics,
                        consultation_used=True,
                        result=consultation_result,
                    )

                    if callback:
                        await callback(
                            {
                                "event": "consultation_completed",
                                "task_id": task_id,
                                "confidence": consultation_result.confidence,
                            }
                        )

                except Exception as e:
                    logger.error(f"Consultation failed: {e}")
                    self.consultation_stats["failed"] += 1

                    if callback:
                        await callback(
                            {"event": "consultation_failed", "task_id": task_id, "error": str(e)}
                        )
            else:
                logger.info(
                    f"Task complexity: {decision.complexity_level.name} - No consultation needed"
                )

                # 協議なしで記録
                self.learning_system.record_result(
                    task_id=task_id,
                    task_description=task_description,
                    metrics=metrics,
                    consultation_used=False,
                )

        # タスクの通常処理（シミュレーション）
        result = await self._process_task_normally(task_description, context)

        self.consultation_stats["total"] += 1

        return result, consultation_result

    async def _process_task_normally(self, task_description: str, context: dict | None) -> Any:
        """タスクを通常処理（シミュレーション）"""
        await asyncio.sleep(0.1)  # 処理時間をシミュレート
        return {
            "status": "completed",
            "task": task_description[:100],
            "timestamp": datetime.now().isoformat(),
        }

    def _determine_task_type(self, description: str) -> TaskType:
        """説明からタスクタイプを判定"""
        lower_desc = description.lower()

        if "debug" in lower_desc or "bug" in lower_desc or "fix" in lower_desc:
            return TaskType.DEBUGGING
        elif "review" in lower_desc:
            return TaskType.CODE_REVIEW
        elif "optimize" in lower_desc or "performance" in lower_desc:
            return TaskType.OPTIMIZATION
        elif "test" in lower_desc:
            return TaskType.TESTING
        elif "document" in lower_desc:
            return TaskType.DOCUMENTATION
        elif "architect" in lower_desc or "design" in lower_desc:
            return TaskType.ARCHITECTURE
        else:
            return TaskType.CODE_GENERATION

    def get_stats(self) -> dict[str, Any]:
        """統計情報を取得"""
        learning_analysis = self.learning_system.analyze_patterns()

        return {
            "consultation_stats": self.consultation_stats,
            "learning_analysis": learning_analysis,
            "active_consultations": len(self.active_consultations),
            "decision_history": len(self.auto_trigger.decision_history),
        }


async def demonstration() -> None:
    """統合システムのデモンストレーション"""
    print("\n" + "=" * 70)
    print("🚀 Claude Code 自動協議統合システム デモ")
    print("=" * 70)
    print("複雑なタスクを自動検出して協議を開始します\n")

    system = IntegratedConsultationSystem()

    # コールバック関数
    async def progress_callback(event: dict) -> None:
        if event["event"] == "consultation_started":
            print(f"\n🔍 自動協議開始: {event['complexity']}")
            for reason in event["reasons"]:
                print(f"   • {reason}")
        elif event["event"] == "consultation_completed":
            print(f"✅ 協議完了 (信頼度: {event['confidence']:.2%})")

    # テストケース
    test_cases = [
        {
            "description": "簡単なHello Worldプログラムを作成",
            "context": {"lines_of_code": 10, "files_count": 1},
        },
        {
            "description": "複雑なマイクロサービスアーキテクチャの設計と実装。セキュリティ、スケーラビリティ、パフォーマンスを考慮",
            "context": {"lines_of_code": 5000, "files_count": 20, "dependencies": 15},
        },
        {
            "description": "本番環境でクラッシュする断続的なバグを調査・修正。エラーメッセージが不明確で再現が困難",
            "context": {"lines_of_code": 2000, "files_count": 8},
        },
        {
            "description": "データベースクエリの最適化",
            "context": {"lines_of_code": 200, "files_count": 3},
        },
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'='*60}")
        print(f"テストケース {i}: {test_case['description'][:50]}...")

        _result, consultation = await system.process_task(
            test_case["description"],
            test_case["context"],
            auto_consult=True,
            callback=progress_callback,
        )

        if consultation:
            print(f"📊 協議結果の信頼度: {consultation.confidence:.2%}")
        else:
            print("💡 協議不要と判定されました")

        await asyncio.sleep(0.5)

    # 統計表示
    stats = system.get_stats()
    print(f"\n{'='*60}")
    print("📈 実行統計:")
    print(f"  総タスク数: {stats['consultation_stats']['total']}")
    print(f"  自動協議: {stats['consultation_stats']['auto_triggered']}")
    print(f"  完了: {stats['consultation_stats']['completed']}")
    print(f"  失敗: {stats['consultation_stats']['failed']}")

    if stats["learning_analysis"]:
        print("\n🧠 学習システム分析:")
        print(f"  分析済みタスク: {stats['learning_analysis'].get('total_tasks', 0)}")
        print(f"  協議率: {stats['learning_analysis'].get('consultation_rate', 0):.2%}")

    print(f"\n{'='*60}")
    print("✅ デモ完了")


async def run_daemon() -> None:
    """デーモンモードで常駐実行"""
    logger.info("🚀 Claude Code 自動協議システム - デーモンモード起動")

    system = IntegratedConsultationSystem()

    # 段階的分析プロンプトパターン

    async def progress_callback(event: dict) -> None:
        """協議進捗のコールバック"""
        if event["event"] == "consultation_started":
            logger.info(f"🔍 自動協議開始: {event['complexity']}")
            for reason in event["reasons"]:
                logger.info(f"   • {reason}")
        elif event["event"] == "consultation_completed":
            logger.info(f"✅ 協議完了 (信頼度: {event['confidence']:.2%})")
        elif event["event"] == "consultation_failed":
            logger.error(f"❌ 協議失敗: {event.get('error', 'Unknown error')}")

    # 標準入力からタスクを受け取る（常駐モード）
    logger.info("📡 タスク待機中... (stdin から入力を受け付けます)")
    logger.info("💡 終了するには Ctrl+C を押してください")

    try:
        while True:
            try:
                # タスク入力を待機（実際の実装ではAPIリクエストなどから受け取る）
                await asyncio.sleep(5)  # 5秒間隔でチェック

                # 統計を定期的にログ出力
                stats = system.get_stats()
                if stats["consultation_stats"]["total"] > 0:
                    logger.info(
                        f"📊 統計: "
                        f"総タスク={stats['consultation_stats']['total']}, "
                        f"自動協議={stats['consultation_stats']['auto_triggered']}, "
                        f"完了={stats['consultation_stats']['completed']}, "
                        f"失敗={stats['consultation_stats']['failed']}"
                    )

            except KeyboardInterrupt:
                logger.info("⏹️  停止シグナルを受信しました")
                break
            except Exception as e:
                logger.error(f"エラー発生: {e}", exc_info=True)
                await asyncio.sleep(1)

    finally:
        # 終了処理
        logger.info("📊 最終統計:")
        stats = system.get_stats()
        logger.info(f"  総タスク数: {stats['consultation_stats']['total']}")
        logger.info(f"  自動協議: {stats['consultation_stats']['auto_triggered']}")
        logger.info(f"  完了: {stats['consultation_stats']['completed']}")
        logger.info(f"  失敗: {stats['consultation_stats']['failed']}")

        # 学習データを保存
        system.learning_system.save_data()
        logger.info("💾 学習データを保存しました")
        logger.info("👋 自動協議システムを終了します")


if __name__ == "__main__":
    import sys

    # コマンドライン引数でモード選択
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        asyncio.run(demonstration())
    else:
        # デフォルトはデーモンモード
        asyncio.run(run_daemon())

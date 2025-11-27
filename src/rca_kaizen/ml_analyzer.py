"""
RCA-Kaizen Loop: 機械学習分析エンジン

AIを活用した根本原因分析の自動化と対策提案
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

# NLP関連
try:
    from sentence_transformers import SentenceTransformer

    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

# sklearn関連
try:
    from sklearn.cluster import DBSCAN
    from sklearn.metrics.pairwise import cosine_similarity

    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

from .failure_detector import FailureCategory, FailureEvent, FailureSeverity

logger = logging.getLogger(__name__)


@dataclass
class RCAInsight:
    """RCA分析の洞察"""

    confidence: float  # 0.0-1.0
    root_causes: list[str]  # 推定される根本原因
    similar_incidents: list[dict[str, Any]]  # 類似インシデント
    suggested_actions: list[str]  # 推奨対策
    related_patterns: list[str]  # 関連パターン
    risk_score: float  # リスクスコア（0.0-10.0）
    impact_estimation: dict[str, Any]  # 影響範囲の推定


class MLAnalyzer:
    """機械学習ベースの分析エンジン"""

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.model_cache_dir = project_root / ".rca_kaizen" / "ml_cache"
        self.model_cache_dir.mkdir(parents=True, exist_ok=True)

        # Sentence Transformerモデル（軽量版）
        self.embedding_model = None
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
                logger.info("Sentence Transformer loaded: all-MiniLM-L6-v2")
            except Exception as e:
                logger.warning(f"Failed to load Sentence Transformer: {e}")

        # 失敗パターンデータベース
        self.patterns_db = self._load_patterns_db()

        # エンベディングキャッシュ
        self.embeddings_cache: dict[str, np.ndarray] = {}

    def _load_patterns_db(self) -> list[dict[str, Any]]:
        """失敗パターンデータベースをロード"""
        db_path = self.project_root / "docs" / "cases" / "failure_patterns.json"

        if db_path.exists():
            with open(db_path) as f:
                return json.load(f)
        return []

    def analyze_failure(self, event: FailureEvent) -> RCAInsight:
        """失敗イベントを分析してRCA洞察を生成"""

        # 1. 類似インシデント検索（セマンティック類似度）
        similar_incidents = self._find_similar_incidents_semantic(event)

        # 2. 根本原因の推定
        root_causes = self._estimate_root_causes(event, similar_incidents)

        # 3. 推奨対策の生成
        suggested_actions = self._generate_suggestions(event, similar_incidents)

        # 4. 関連パターンの抽出
        related_patterns = self._extract_patterns(event, similar_incidents)

        # 5. リスクスコア計算
        risk_score = self._calculate_risk_score(event, similar_incidents)

        # 6. 影響範囲の推定
        impact = self._estimate_impact(event, similar_incidents)

        # 7. 信頼度スコア計算
        confidence = self._calculate_confidence(similar_incidents, root_causes)

        return RCAInsight(
            confidence=confidence,
            root_causes=root_causes,
            similar_incidents=similar_incidents,
            suggested_actions=suggested_actions,
            related_patterns=related_patterns,
            risk_score=risk_score,
            impact_estimation=impact,
        )

    def _find_similar_incidents_semantic(
        self, event: FailureEvent, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """セマンティック類似度で類似インシデントを検索"""

        if not self.embedding_model or not SKLEARN_AVAILABLE:
            # フォールバック: 単純な単語マッチング
            return self._find_similar_incidents_keyword(event, top_k)

        # イベントのテキスト表現
        event_text = f"{event.title} {event.description}"

        # エンベディング計算（キャッシュ利用）
        if event_text not in self.embeddings_cache:
            event_embedding = self.embedding_model.encode([event_text])[0]
            self.embeddings_cache[event_text] = event_embedding
        else:
            event_embedding = self.embeddings_cache[event_text]

        # パターンDBとの類似度計算
        similarities = []
        for pattern in self.patterns_db:
            pattern_text = f"{pattern.get('title', '')} {pattern.get('description', '')}"

            if pattern_text not in self.embeddings_cache:
                pattern_embedding = self.embedding_model.encode([pattern_text])[0]
                self.embeddings_cache[pattern_text] = pattern_embedding
            else:
                pattern_embedding = self.embeddings_cache[pattern_text]

            # コサイン類似度
            similarity = cosine_similarity([event_embedding], [pattern_embedding])[0][0]

            similarities.append((similarity, pattern))

        # Top-K取得
        similarities.sort(reverse=True, key=lambda x: x[0])
        return [
            {**pattern, "similarity": float(sim)}
            for sim, pattern in similarities[:top_k]
            if sim > 0.5  # 閾値
        ]

    def _find_similar_incidents_keyword(
        self, event: FailureEvent, top_k: int = 5
    ) -> list[dict[str, Any]]:
        """キーワードベースの類似インシデント検索（フォールバック）"""

        import re

        event_words = set(re.findall(r"\w+", f"{event.title} {event.description}".lower()))

        similarities = []
        for pattern in self.patterns_db:
            pattern_text = f"{pattern.get('title', '')} {pattern.get('description', '')}"
            pattern_words = set(re.findall(r"\w+", pattern_text.lower()))

            # Jaccard類似度
            if not event_words or not pattern_words:
                continue

            intersection = len(event_words & pattern_words)
            union = len(event_words | pattern_words)
            similarity = intersection / union if union > 0 else 0.0

            similarities.append((similarity, pattern))

        similarities.sort(reverse=True, key=lambda x: x[0])
        return [
            {**pattern, "similarity": float(sim)}
            for sim, pattern in similarities[:top_k]
            if sim > 0.3
        ]

    def _estimate_root_causes(
        self, event: FailureEvent, similar_incidents: list[dict[str, Any]]
    ) -> list[str]:
        """根本原因を推定"""

        root_causes = []

        # 1. カテゴリベースの典型原因
        category_causes = {
            FailureCategory.CODE_ERROR: [
                "未処理の例外",
                "型の不一致",
                "nullポインタ参照",
                "境界値エラー",
            ],
            FailureCategory.TEST_FAILURE: [
                "期待値の誤り",
                "テスト環境の設定ミス",
                "タイミング依存の問題",
                "副作用の管理不足",
            ],
            FailureCategory.PERFORMANCE_DEGRADATION: [
                "アルゴリズムの非効率性（O(n²)以上）",
                "メモリリーク",
                "データベースクエリの非最適化",
                "キャッシュ無効化",
            ],
            FailureCategory.SECURITY_VIOLATION: [
                "入力検証の欠如",
                "認証・認可の不備",
                "機密情報の露出",
                "依存関係の脆弱性",
            ],
        }

        if event.category in category_causes:
            root_causes.extend(category_causes[event.category])

        # 2. 類似インシデントからの学習
        for incident in similar_incidents[:3]:  # Top 3
            if "root_cause" in incident:
                cause = incident["root_cause"]
                if cause and cause not in root_causes:
                    root_causes.append(f"過去事例より: {cause}")

        # 3. スタックトレースからの推定
        if event.stack_trace:
            if "timeout" in event.stack_trace.lower():
                root_causes.append("タイムアウト設定不足")
            if "permission" in event.stack_trace.lower():
                root_causes.append("権限設定の誤り")
            if "memory" in event.stack_trace.lower():
                root_causes.append("メモリ不足またはリーク")

        return root_causes[:10]  # Top 10

    def _generate_suggestions(
        self, event: FailureEvent, similar_incidents: list[dict[str, Any]]
    ) -> list[str]:
        """推奨対策を生成"""

        suggestions = []

        # 1. 重要度ベースの即座対応
        if event.severity == FailureSeverity.P0_CRITICAL:
            suggestions.append("🚨 即座にロールバックを検討")
            suggestions.append("🚨 影響範囲の緊急調査")
            suggestions.append("🚨 インシデント対応チームの招集")

        # 2. カテゴリ別の対策
        if event.category == FailureCategory.TEST_FAILURE:
            suggestions.append("回帰テストを作成して再発防止")
            suggestions.append("CI/CDパイプラインに組み込み")

        if event.category == FailureCategory.SECURITY_VIOLATION:
            suggestions.append("セキュリティスキャンの実施")
            suggestions.append("依存関係の更新")
            suggestions.append("ペネトレーションテストの実施")

        # 3. 類似インシデントからの学習
        for incident in similar_incidents[:3]:
            if "countermeasure" in incident:
                measure = incident["countermeasure"]
                if measure:
                    suggestions.append(f"過去の成功例: {measure}")

        # 4. ベストプラクティス
        suggestions.extend(
            [
                "詳細なログを追加して診断を容易化",
                "モニタリングアラートを設定",
                "ドキュメントに失敗事例として追加",
            ]
        )

        return suggestions[:15]

    def _extract_patterns(
        self, event: FailureEvent, similar_incidents: list[dict[str, Any]]
    ) -> list[str]:
        """関連パターンを抽出"""

        patterns = []

        # 1. 頻出単語の抽出
        import re
        from collections import Counter

        all_text = event.title + " " + event.description
        for incident in similar_incidents:
            all_text += " " + incident.get("title", "") + " " + incident.get("description", "")

        words = re.findall(r"\w{4,}", all_text.lower())  # 4文字以上
        word_counts = Counter(words)

        # 頻出上位5単語
        top_words = [word for word, count in word_counts.most_common(5) if count >= 2]
        if top_words:
            patterns.append(f"頻出キーワード: {', '.join(top_words)}")

        # 2. カテゴリパターン
        category_counts = Counter(
            [event.category]
            + [
                FailureCategory(inc.get("category", "code_error"))
                for inc in similar_incidents
                if "category" in inc
            ]
        )

        if len(category_counts) > 1:
            patterns.append(
                f"関連カテゴリ: {', '.join([c.value for c, _ in category_counts.most_common(3)])}"
            )

        # 3. 時間的パターン（類似失敗の発生頻度）
        if len(similar_incidents) >= 3:
            patterns.append(f"過去に{len(similar_incidents)}件の類似失敗")

        return patterns

    def _calculate_risk_score(
        self, event: FailureEvent, similar_incidents: list[dict[str, Any]]
    ) -> float:
        """リスクスコアを計算（0.0-10.0）"""

        score = 0.0

        # 1. 重要度ベース
        severity_scores = {
            FailureSeverity.P0_CRITICAL: 10.0,
            FailureSeverity.P1_HIGH: 7.5,
            FailureSeverity.P2_MEDIUM: 5.0,
            FailureSeverity.P3_LOW: 2.5,
        }
        score += severity_scores.get(event.severity, 5.0)

        # 2. 再発頻度（類似インシデント数）
        recurrence_factor = min(len(similar_incidents) * 0.5, 5.0)
        score += recurrence_factor

        # 3. カテゴリリスク
        category_risks = {
            FailureCategory.SECURITY_VIOLATION: 3.0,
            FailureCategory.DATA_INCONSISTENCY: 2.5,
            FailureCategory.CODE_ERROR: 2.0,
            FailureCategory.TEST_FAILURE: 1.5,
            FailureCategory.PERFORMANCE_DEGRADATION: 1.0,
            FailureCategory.EXPECTATION_MISMATCH: 0.5,
        }
        score += category_risks.get(event.category, 1.0)

        # 4. 影響範囲
        if event.affected_modules and len(event.affected_modules) > 5:
            score += 2.0
        elif event.affected_modules and len(event.affected_modules) > 2:
            score += 1.0

        # 正規化（0.0-10.0）
        return min(score, 10.0)

    def _estimate_impact(
        self, event: FailureEvent, similar_incidents: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """影響範囲を推定"""

        impact = {
            "users": "不明",
            "systems": event.affected_modules or [],
            "data_risk": "低",
            "business_impact": "軽微",
            "estimated_downtime": "なし",
        }

        # 重要度ベースの影響
        if event.severity == FailureSeverity.P0_CRITICAL:
            impact["users"] = "全ユーザー"
            impact["data_risk"] = "高"
            impact["business_impact"] = "重大"
            impact["estimated_downtime"] = "> 1時間"
        elif event.severity == FailureSeverity.P1_HIGH:
            impact["users"] = "多数のユーザー"
            impact["data_risk"] = "中"
            impact["business_impact"] = "大"
            impact["estimated_downtime"] = "< 1時間"

        # カテゴリベースの影響
        if event.category == FailureCategory.SECURITY_VIOLATION:
            impact["data_risk"] = "高"
            impact["business_impact"] = "重大（セキュリティ違反）"

        if event.category == FailureCategory.DATA_INCONSISTENCY:
            impact["data_risk"] = "高"

        return impact

    def _calculate_confidence(
        self, similar_incidents: list[dict[str, Any]], root_causes: list[str]
    ) -> float:
        """信頼度スコアを計算（0.0-1.0）"""

        confidence = 0.5  # ベースライン

        # 類似インシデント数による信頼度向上
        if len(similar_incidents) >= 5:
            confidence += 0.3
        elif len(similar_incidents) >= 3:
            confidence += 0.2
        elif len(similar_incidents) >= 1:
            confidence += 0.1

        # 類似度スコアによる調整
        if similar_incidents:
            avg_similarity = np.mean([inc.get("similarity", 0.0) for inc in similar_incidents])
            confidence += avg_similarity * 0.2

        # 根本原因の明確性
        if len(root_causes) >= 3:
            confidence += 0.1

        return min(confidence, 1.0)

    def cluster_failures(
        self, events: list[FailureEvent], eps: float = 0.3, min_samples: int = 2
    ) -> list[list[FailureEvent]]:
        """失敗イベントをクラスタリング"""

        if not self.embedding_model or not SKLEARN_AVAILABLE:
            logger.warning("Clustering not available (missing dependencies)")
            return [[event] for event in events]

        if len(events) < 2:
            return [[event] for event in events]

        # エンベディング計算
        texts = [f"{e.title} {e.description}" for e in events]
        embeddings = self.embedding_model.encode(texts)

        # DBSCANクラスタリング
        clustering = DBSCAN(eps=eps, min_samples=min_samples, metric="cosine")
        labels = clustering.fit_predict(embeddings)

        # クラスタごとにグループ化
        clusters: dict[int, list[FailureEvent]] = {}
        for event, label in zip(events, labels, strict=False):
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(event)

        return list(clusters.values())

    def suggest_automation(self, event: FailureEvent) -> list[str]:
        """自動化提案を生成"""

        automations = []

        # 1. 頻出パターンには自動修正
        if event.category == FailureCategory.CODE_ERROR:
            automations.append("自動フォーマッターの導入（Ruff/Black）")
            automations.append("型チェッカーの厳格化（mypy --strict）")

        # 2. テスト失敗には自動回帰テスト
        if event.category == FailureCategory.TEST_FAILURE:
            automations.append("回帰テストの自動生成と自動追加")
            automations.append("PRごとの自動テスト実行")

        # 3. セキュリティにはスキャン自動化
        if event.category == FailureCategory.SECURITY_VIOLATION:
            automations.append("Trivyセキュリティスキャンの定期実行")
            automations.append("依存関係の自動更新（Dependabot）")

        # 4. パフォーマンスにはプロファイリング
        if event.category == FailureCategory.PERFORMANCE_DEGRADATION:
            automations.append("パフォーマンステストの自動実行")
            automations.append("プロファイリング結果の自動レポート")

        return automations


def create_ml_analyzer(project_root: Path | None = None) -> MLAnalyzer:
    """MLAnalyzerのファクトリ関数"""
    if project_root is None:
        project_root = Path.cwd()

    return MLAnalyzer(project_root)

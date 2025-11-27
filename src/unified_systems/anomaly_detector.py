#!/usr/bin/env python3
"""
Anomaly Detection System for UnifiedFailureDatabase

Machine learning-based anomaly detection to identify:
- Unusual failure patterns
- Outlier failures
- Potential security issues
- System degradation indicators

Uses Isolation Forest algorithm for unsupervised anomaly detection.
"""

import logging
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import LabelEncoder

from .failure_database import (
    FailureSeverity,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


@dataclass
class AnomalyResult:
    """異常検出結果"""

    failure_id: str
    anomaly_score: float  # -1 to 1 (lower = more anomalous)
    is_anomaly: bool
    confidence: float  # 0.0 to 1.0
    anomaly_reasons: list[str]
    similar_normal_failures: list[str]


@dataclass
class AnomalyStats:
    """異常検出統計"""

    total_analyzed: int
    anomalies_detected: int
    anomaly_rate: float
    by_source: dict[str, int]
    by_severity: dict[str, int]
    by_type: dict[str, int]
    avg_anomaly_score: float


@dataclass
class ClusterAnalysisResult:
    """クラスタリング分析結果"""

    n_clusters: int
    clusters: list[dict[str, Any]]
    silhouette_score: float


class AnomalyDetector:
    """
    異常検出システム

    Isolation Forestを使用して、通常とは異なる失敗を検出
    """

    def __init__(
        self,
        database: UnifiedFailureDatabase,
        contamination: float = 0.1,
        n_estimators: int = 100,
        min_samples: int = 20,
    ) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
            contamination: 異常値の推定割合 (0.0-0.5)
            n_estimators: Isolation Forestの木の数
            min_samples: 最小サンプル数
        """
        self.database = database
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.min_samples = min_samples

        # Models
        self.isolation_forest: IsolationForest | None = None
        self.tfidf_vectorizer: TfidfVectorizer | None = None
        self.source_encoder = LabelEncoder()
        self.severity_encoder = LabelEncoder()

        # Training data
        self._corpus_texts: list[str] = []
        self._corpus_ids: list[str] = []
        self._feature_matrix: np.ndarray | None = None

        logger.info("AnomalyDetector initialized")

    def _extract_features(self, entry: UnifiedFailureEntry) -> dict[str, Any]:
        """
        エントリから特徴量を抽出

        Args:
            entry: UnifiedFailureEntry

        Returns:
            Dict[str, Any]: 特徴量辞書
        """
        # テキスト特徴量
        text = " ".join(
            [
                entry.failure_type,
                entry.description,
                " ".join(entry.tags),
            ]
        )

        # カテゴリカル特徴量
        source_encoded = self.source_encoder.transform([entry.source.value])[0]
        severity_encoded = self.severity_encoder.transform([entry.severity.value])[0]

        # 数値特徴量
        tag_count = len(entry.tags)
        description_length = len(entry.description)
        context_size = len(entry.context)

        return {
            "text": text,
            "source": source_encoded,
            "severity": severity_encoded,
            "tag_count": tag_count,
            "description_length": description_length,
            "context_size": context_size,
        }

    def fit(self, lookback_days: int = 30) -> dict[str, Any]:
        """
        モデルを学習

        Args:
            lookback_days: 過去何日分のデータを使用するか

        Returns:
            Dict[str, Any]: 学習結果
        """
        # データ取得
        start_time = datetime.now() - timedelta(days=lookback_days)
        all_failures = self.database.query_failures(start_time=start_time)

        if len(all_failures) < self.min_samples:
            logger.warning(f"Insufficient samples: {len(all_failures)} < {self.min_samples}")
            return {
                "status": "insufficient_samples",
                "sample_count": len(all_failures),
                "min_samples": self.min_samples,
            }

        # エンコーダー学習
        sources = [e.source.value for e in all_failures]
        severities = [e.severity.value for e in all_failures]
        self.source_encoder.fit(sources)
        self.severity_encoder.fit(severities)

        # テキストコーパス作成
        self._corpus_texts = []
        self._corpus_ids = []
        features_list = []

        for entry in all_failures:
            features = self._extract_features(entry)
            self._corpus_texts.append(features["text"])
            self._corpus_ids.append(entry.id)
            features_list.append(
                [
                    features["source"],
                    features["severity"],
                    features["tag_count"],
                    features["description_length"],
                    features["context_size"],
                ]
            )

        # TF-IDF変換
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=100,
            stop_words="english",
            ngram_range=(1, 2),
            min_df=2,
        )

        try:
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(self._corpus_texts)
            logger.info(f"TF-IDF matrix: {tfidf_matrix.shape}")
        except Exception as e:
            logger.error(f"Failed to build TF-IDF matrix: {e}")
            return {
                "status": "error",
                "error": str(e),
            }

        # 特徴量行列結合
        features_array = np.array(features_list)
        self._feature_matrix = np.hstack([tfidf_matrix.toarray(), features_array])

        # Isolation Forest学習
        try:
            self.isolation_forest = IsolationForest(
                contamination=self.contamination,
                n_estimators=self.n_estimators,
                random_state=42,
                n_jobs=-1,
            )
            self.isolation_forest.fit(self._feature_matrix)

            logger.info(f"Isolation Forest fitted with {len(all_failures)} samples")

        except Exception as e:
            logger.error(f"Failed to fit Isolation Forest: {e}")
            return {
                "status": "error",
                "error": str(e),
            }

        return {
            "status": "success",
            "sample_count": len(all_failures),
            "n_estimators": self.n_estimators,
            "contamination": self.contamination,
            "feature_dimensions": self._feature_matrix.shape[1],
        }

    def predict(self, failure_id: str) -> AnomalyResult | None:
        """
        失敗が異常かどうかを判定

        Args:
            failure_id: 失敗ID

        Returns:
            AnomalyResult: 異常検出結果（学習されていない場合はNone）
        """
        if self.isolation_forest is None:
            logger.warning("Model not trained. Call fit() first.")
            return None

        # 失敗を取得
        failure = self.database.get_failure(failure_id)
        if not failure:
            logger.warning(f"Failure {failure_id} not found")
            return None

        # 特徴量抽出
        features = self._extract_features(failure)

        # TF-IDF変換
        tfidf_vector = self.tfidf_vectorizer.transform([features["text"]])

        # 特徴量ベクトル作成
        feature_vector = np.hstack(
            [
                tfidf_vector.toarray(),
                np.array(
                    [
                        [
                            features["source"],
                            features["severity"],
                            features["tag_count"],
                            features["description_length"],
                            features["context_size"],
                        ]
                    ]
                ),
            ]
        )

        # 異常スコア計算
        anomaly_score = self.isolation_forest.score_samples(feature_vector)[0]
        is_anomaly = self.isolation_forest.predict(feature_vector)[0] == -1

        # 信頼度計算（スコアを0-1にスケール）
        confidence = 1.0 - (anomaly_score + 0.5)  # Rough normalization
        confidence = max(0.0, min(1.0, confidence))

        # 異常理由を推論
        anomaly_reasons = self._infer_anomaly_reasons(failure, features)

        # 類似の正常失敗を検索
        similar_normal = self._find_similar_normal_failures(feature_vector, failure_id)

        return AnomalyResult(
            failure_id=failure_id,
            anomaly_score=float(anomaly_score),
            is_anomaly=bool(is_anomaly),
            confidence=float(confidence),
            anomaly_reasons=anomaly_reasons,
            similar_normal_failures=similar_normal,
        )

    def _infer_anomaly_reasons(
        self, failure: UnifiedFailureEntry, features: dict[str, Any]
    ) -> list[str]:
        """異常理由を推論"""
        reasons = []

        # 説明文の長さ
        if features["description_length"] < 10:
            reasons.append("Very short description (< 10 chars)")
        elif features["description_length"] > 500:
            reasons.append("Very long description (> 500 chars)")

        # タグの数
        if features["tag_count"] == 0:
            reasons.append("No tags assigned")
        elif features["tag_count"] > 10:
            reasons.append("Unusually many tags (> 10)")

        # コンテキストサイズ
        if features["context_size"] > 20:
            reasons.append("Large context size (> 20 keys)")

        # 重要度
        if failure.severity == FailureSeverity.CRITICAL:
            reasons.append("Critical severity (high impact)")

        # タグの希少性
        all_failures = self.database.query_failures(limit=100)
        all_tags = []
        for f in all_failures:
            all_tags.extend(f.tags)
        tag_counts = Counter(all_tags)

        for tag in failure.tags:
            if tag_counts.get(tag, 0) == 1:
                reasons.append(f"Rare tag: '{tag}'")

        return reasons[:5]  # 最大5個

    def _find_similar_normal_failures(
        self,
        feature_vector: np.ndarray,
        exclude_id: str,
    ) -> list[str]:
        """類似の正常失敗を検索"""
        if self._feature_matrix is None or len(self._corpus_ids) == 0:
            return []

        # コサイン類似度計算
        from sklearn.metrics.pairwise import cosine_similarity

        similarities = cosine_similarity(feature_vector, self._feature_matrix)[0]

        # 正常と判定されたもののみ
        predictions = self.isolation_forest.predict(self._feature_matrix)
        normal_indices = np.where(predictions == 1)[0]

        if len(normal_indices) == 0:
            return []

        # 類似度でソート
        normal_similarities = [(idx, similarities[idx]) for idx in normal_indices]
        normal_similarities.sort(key=lambda x: x[1], reverse=True)

        # 上位5件
        similar_ids = []
        for idx, _ in normal_similarities[:5]:
            fid = self._corpus_ids[idx]
            if fid != exclude_id:
                similar_ids.append(fid)

        return similar_ids[:3]

    def analyze_recent_anomalies(
        self, days: int = 7, min_confidence: float = 0.5
    ) -> tuple[list[AnomalyResult], AnomalyStats]:
        """
        最近の異常を分析

        Args:
            days: 分析期間（日数）
            min_confidence: 最小信頼度

        Returns:
            Tuple[List[AnomalyResult], AnomalyStats]: 異常リストと統計
        """
        if self.isolation_forest is None:
            logger.warning("Model not trained. Call fit() first.")
            return [], AnomalyStats(
                total_analyzed=0,
                anomalies_detected=0,
                anomaly_rate=0.0,
                by_source={},
                by_severity={},
                by_type={},
                avg_anomaly_score=0.0,
            )

        # 最近の失敗を取得
        start_time = datetime.now() - timedelta(days=days)
        recent_failures = self.database.query_failures(start_time=start_time)

        anomalies = []
        anomaly_scores = []

        for failure in recent_failures:
            result = self.predict(failure.id)

            if result and result.is_anomaly and result.confidence >= min_confidence:
                anomalies.append(result)
                anomaly_scores.append(result.anomaly_score)

        # 統計計算
        by_source: dict[str, int] = {}
        by_severity: dict[str, int] = {}
        by_type: dict[str, int] = {}

        for anomaly in anomalies:
            failure = self.database.get_failure(anomaly.failure_id)
            if failure:
                by_source[failure.source.value] = by_source.get(failure.source.value, 0) + 1
                by_severity[failure.severity.value] = by_severity.get(failure.severity.value, 0) + 1
                by_type[failure.failure_type] = by_type.get(failure.failure_type, 0) + 1

        stats = AnomalyStats(
            total_analyzed=len(recent_failures),
            anomalies_detected=len(anomalies),
            anomaly_rate=len(anomalies) / len(recent_failures) if recent_failures else 0.0,
            by_source=by_source,
            by_severity=by_severity,
            by_type=by_type,
            avg_anomaly_score=float(np.mean(anomaly_scores)) if anomaly_scores else 0.0,
        )

        logger.info(
            f"Analyzed {len(recent_failures)} failures, "
            f"found {len(anomalies)} anomalies ({stats.anomaly_rate:.1%})"
        )

        return anomalies, stats

    def cluster_failures(self, n_clusters: int = 3) -> ClusterAnalysisResult:
        """
        失敗をクラスタリング

        Args:
            n_clusters: クラスタ数

        Returns:
            ClusterAnalysisResult: クラスタリング結果
        """
        if self._feature_matrix is None or len(self._feature_matrix) == 0:
            fit_status = self.fit()
            if fit_status.get("status") != "success":
                return ClusterAnalysisResult(
                    n_clusters=0,
                    clusters=[],
                    silhouette_score=0.0,
                )

        if self._feature_matrix is None or len(self._feature_matrix) == 0:
            return ClusterAnalysisResult(n_clusters=0, clusters=[], silhouette_score=0.0)

        sample_count = self._feature_matrix.shape[0]
        if sample_count < 2:
            # クラスタリングに十分なサンプルがない場合
            cluster_info = [
                {
                    "cluster_id": 0,
                    "size": sample_count,
                    "sample_failures": self._corpus_ids[:sample_count],
                    "top_failure_types": [],
                    "severity_distribution": {},
                }
            ]
            return ClusterAnalysisResult(
                n_clusters=1 if sample_count else 0,
                clusters=cluster_info,
                silhouette_score=0.0,
            )

        effective_clusters = max(1, min(n_clusters, sample_count))

        kmeans = KMeans(
            n_clusters=effective_clusters,
            random_state=42,
            n_init=10,
        )
        labels = kmeans.fit_predict(self._feature_matrix)

        if len(set(labels)) > 1:
            score = float(silhouette_score(self._feature_matrix, labels))
        else:
            score = 0.0

        clusters: list[dict[str, Any]] = []
        for cluster_id in range(effective_clusters):
            member_indices = np.where(labels == cluster_id)[0]
            member_ids = [self._corpus_ids[idx] for idx in member_indices]

            failures = [self.database.get_failure(fid) for fid in member_ids]
            failures = [f for f in failures if f is not None]

            type_counts = Counter(f.failure_type for f in failures)
            severity_counts = Counter(f.severity.value for f in failures)

            clusters.append(
                {
                    "cluster_id": cluster_id,
                    "size": len(member_ids),
                    "sample_failures": member_ids[:5],
                    "top_failure_types": [
                        {"failure_type": name, "count": count}
                        for name, count in type_counts.most_common(3)
                    ],
                    "severity_distribution": dict(severity_counts),
                }
            )

        return ClusterAnalysisResult(
            n_clusters=effective_clusters,
            clusters=clusters,
            silhouette_score=score,
        )

    def get_anomaly_threshold(self) -> float:
        """異常判定の閾値を取得"""
        if self.isolation_forest is None:
            return 0.0

        # Isolation Forestの決定関数の閾値
        return float(self.isolation_forest.offset_)

    def update_model(self, new_failures_only: bool = True) -> dict[str, Any]:
        """
        モデルを更新

        Args:
            new_failures_only: 新しい失敗のみを使用するか

        Returns:
            Dict[str, Any]: 更新結果
        """
        # 再学習
        return self.fit(lookback_days=30 if new_failures_only else 365)

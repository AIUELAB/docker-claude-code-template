#!/usr/bin/env python3
"""
ML-based Failure Pattern Classifier

機械学習による失敗パターンの自動分類:
- TF-IDFベクトライゼーション
- K-meansクラスタリング（類似失敗のグルーピング）
- 頻出パターン抽出
- 自動タグ付け
- 類似度計算
"""

import logging
from collections import Counter
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score

from .failure_database import (
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


@dataclass
class FailureCluster:
    """失敗クラスタ"""

    cluster_id: int
    size: int  # クラスタ内の失敗数
    centroid: np.ndarray  # クラスタの重心
    common_keywords: list[str]  # 頻出キーワード
    representative_failure_id: str  # 代表的な失敗ID
    suggested_tags: list[str]  # 推奨タグ


@dataclass
class ClassificationResult:
    """分類結果"""

    failure_id: str
    cluster_id: int
    confidence: float  # 信頼度スコア（0.0-1.0）
    similar_failures: list[str]  # 同じクラスタの類似失敗ID
    suggested_tags: list[str]  # 推奨タグ


class FailurePatternClassifier:
    """
    失敗パターン分類器

    機械学習を使用して失敗を自動的に分類・グルーピング
    """

    def __init__(
        self,
        database: UnifiedFailureDatabase,
        n_clusters: int = 5,
        min_samples: int = 10,
    ) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
            n_clusters: クラスタ数（自動決定する場合はNone）
            min_samples: 最小サンプル数（これ以下の場合は分類しない）
        """
        self.database = database
        self.n_clusters = n_clusters
        self.min_samples = min_samples

        # TF-IDF vectorizer
        self.vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words="english",
            ngram_range=(1, 2),
            min_df=2,  # 最低2回出現するワードのみ
        )

        # K-means model
        self.kmeans: KMeans | None = None

        # Corpus
        self._corpus_texts: list[str] = []
        self._corpus_ids: list[str] = []
        self._tfidf_matrix: np.ndarray | None = None

        # Cluster information
        self.clusters: dict[int, FailureCluster] = {}

        logger.info("FailurePatternClassifier initialized")

    def _extract_text(self, entry: UnifiedFailureEntry) -> str:
        """
        エントリからテキストを抽出

        Args:
            entry: UnifiedFailureEntry

        Returns:
            str: 抽出されたテキスト
        """
        parts = [
            entry.failure_type,
            entry.description,
            " ".join(entry.tags),
        ]

        # コンテキストからテキスト抽出
        for _key, value in entry.context.items():
            if isinstance(value, str):
                parts.append(value)

        return " ".join(parts)

    def fit(self, min_samples: int | None = None) -> dict[str, Any]:
        """
        分類器を学習

        Args:
            min_samples: 最小サンプル数（指定しない場合は初期化時の値）

        Returns:
            Dict[str, Any]: 学習結果の統計
        """
        if min_samples is None:
            min_samples = self.min_samples

        # すべての失敗を取得
        all_failures = self.database.query_failures()

        if len(all_failures) < min_samples:
            logger.warning(f"Insufficient samples: {len(all_failures)} < {min_samples}")
            return {
                "status": "insufficient_samples",
                "sample_count": len(all_failures),
                "min_samples": min_samples,
            }

        # テキストコーパス作成
        self._corpus_texts = []
        self._corpus_ids = []

        for entry in all_failures:
            text = self._extract_text(entry)
            self._corpus_texts.append(text)
            self._corpus_ids.append(entry.id)

        # TF-IDF変換
        try:
            self._tfidf_matrix = self.vectorizer.fit_transform(self._corpus_texts)
            logger.info(f"TF-IDF matrix: {self._tfidf_matrix.shape}")
        except Exception as e:
            logger.error(f"Failed to build TF-IDF matrix: {e}")
            return {
                "status": "error",
                "error": str(e),
            }

        # 最適なクラスタ数を決定
        if self.n_clusters is None:
            self.n_clusters = self._determine_optimal_clusters()
            logger.info(f"Optimal clusters determined: {self.n_clusters}")

        # K-meansクラスタリング
        try:
            self.kmeans = KMeans(
                n_clusters=self.n_clusters,
                random_state=42,
                n_init=10,
            )
            cluster_labels = self.kmeans.fit_predict(self._tfidf_matrix)

            # Silhouetteスコア計算（クラスタ品質評価）
            if len(set(cluster_labels)) > 1:
                silhouette_avg = silhouette_score(self._tfidf_matrix, cluster_labels)
            else:
                silhouette_avg = 0.0

            logger.info(f"K-means fitted. Silhouette score: {silhouette_avg:.3f}")

        except Exception as e:
            logger.error(f"Failed to fit K-means: {e}")
            return {
                "status": "error",
                "error": str(e),
            }

        # クラスタ情報を構築
        self._build_cluster_info(cluster_labels)

        return {
            "status": "success",
            "sample_count": len(all_failures),
            "n_clusters": self.n_clusters,
            "silhouette_score": float(silhouette_avg),
            "clusters": {cluster_id: cluster.size for cluster_id, cluster in self.clusters.items()},
        }

    def _determine_optimal_clusters(self) -> int:
        """
        最適なクラスタ数を決定（エルボー法）

        Returns:
            int: 最適なクラスタ数
        """
        n_samples = len(self._corpus_texts)

        # サンプル数に応じて候補を決定
        max_k = min(10, n_samples // 3)
        if max_k < 2:
            return 2

        # 2からmax_kまでのクラスタ数でイナーシャを計算
        inertias = []
        k_range = range(2, max_k + 1)

        for k in k_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(self._tfidf_matrix)
            inertias.append(kmeans.inertia_)

        # エルボーポイントを探す（簡易版：変化率が最大のところ）
        if len(inertias) < 2:
            return 2

        diffs = np.diff(inertias)
        elbow_idx = np.argmax(np.abs(diffs)) + 2  # +2 because we started from k=2

        return elbow_idx

    def _build_cluster_info(self, cluster_labels: np.ndarray) -> None:
        """
        クラスタ情報を構築

        Args:
            cluster_labels: クラスタラベル配列
        """
        self.clusters = {}

        for cluster_id in range(self.n_clusters):
            # このクラスタに属する失敗のインデックス
            cluster_indices = np.where(cluster_labels == cluster_id)[0]

            if len(cluster_indices) == 0:
                continue

            # クラスタ内の失敗を取得
            cluster_failure_ids = [self._corpus_ids[idx] for idx in cluster_indices]
            cluster_failures = [self.database.get_failure(fid) for fid in cluster_failure_ids]
            cluster_failures = [f for f in cluster_failures if f is not None]

            # 頻出キーワードを抽出
            common_keywords = self._extract_common_keywords(cluster_indices, top_n=10)

            # 代表的な失敗（重心に最も近い失敗）
            centroid = self.kmeans.cluster_centers_[cluster_id]
            distances = np.linalg.norm(
                self._tfidf_matrix[cluster_indices].toarray() - centroid, axis=1
            )
            representative_idx = cluster_indices[np.argmin(distances)]
            representative_id = self._corpus_ids[representative_idx]

            # 推奨タグ（頻出タグ）
            all_tags = []
            for failure in cluster_failures:
                all_tags.extend(failure.tags)
            tag_counts = Counter(all_tags)
            suggested_tags = [tag for tag, _ in tag_counts.most_common(5)]

            self.clusters[cluster_id] = FailureCluster(
                cluster_id=cluster_id,
                size=len(cluster_indices),
                centroid=centroid,
                common_keywords=common_keywords,
                representative_failure_id=representative_id,
                suggested_tags=suggested_tags,
            )

            logger.info(
                f"Cluster {cluster_id}: {len(cluster_indices)} failures, "
                f"keywords: {common_keywords[:3]}"
            )

    def _extract_common_keywords(self, cluster_indices: np.ndarray, top_n: int = 10) -> list[str]:
        """
        クラスタ内の頻出キーワードを抽出

        Args:
            cluster_indices: クラスタに属する失敗のインデックス
            top_n: 上位何個のキーワードを返すか

        Returns:
            List[str]: 頻出キーワード
        """
        # クラスタ内のTF-IDFベクトルの平均
        cluster_vectors = self._tfidf_matrix[cluster_indices]
        mean_vector = cluster_vectors.mean(axis=0).A1  # Convert to 1D array

        # 上位のキーワードを取得
        feature_names = self.vectorizer.get_feature_names_out()
        top_indices = mean_vector.argsort()[-top_n:][::-1]

        return [feature_names[idx] for idx in top_indices]

    def predict(self, failure_id: str) -> ClassificationResult | None:
        """
        失敗を分類

        Args:
            failure_id: 失敗ID

        Returns:
            ClassificationResult: 分類結果（学習されていない場合はNone）
        """
        if self.kmeans is None:
            logger.warning("Classifier not trained. Call fit() first.")
            return None

        # 失敗を取得
        failure = self.database.get_failure(failure_id)
        if not failure:
            logger.warning(f"Failure {failure_id} not found")
            return None

        # テキスト抽出とベクトル化
        text = self._extract_text(failure)
        vector = self.vectorizer.transform([text])

        # クラスタ予測
        cluster_id = self.kmeans.predict(vector)[0]

        # 信頼度（重心からの距離の逆数）
        centroid = self.kmeans.cluster_centers_[cluster_id]
        distance = np.linalg.norm(vector.toarray() - centroid)
        confidence = 1.0 / (1.0 + distance)  # 0.0-1.0にスケール

        # 同じクラスタの類似失敗を取得
        cluster_failure_ids = [
            self._corpus_ids[idx]
            for idx, label in enumerate(self.kmeans.labels_)
            if label == cluster_id and self._corpus_ids[idx] != failure_id
        ]

        # 推奨タグ
        suggested_tags = self.clusters[cluster_id].suggested_tags

        return ClassificationResult(
            failure_id=failure_id,
            cluster_id=int(cluster_id),
            confidence=float(confidence),
            similar_failures=cluster_failure_ids[:10],  # 最大10件
            suggested_tags=suggested_tags,
        )

    def predict_batch(self, failure_ids: list[str]) -> list[ClassificationResult]:
        """
        複数の失敗をバッチ分類

        Args:
            failure_ids: 失敗IDリスト

        Returns:
            List[ClassificationResult]: 分類結果リスト
        """
        results = []

        for failure_id in failure_ids:
            result = self.predict(failure_id)
            if result:
                results.append(result)

        return results

    def get_cluster_summary(self, cluster_id: int) -> dict[str, Any] | None:
        """
        クラスタのサマリーを取得

        Args:
            cluster_id: クラスタID

        Returns:
            Dict[str, Any]: クラスタサマリー（存在しない場合はNone）
        """
        cluster = self.clusters.get(cluster_id)
        if not cluster:
            return None

        # 代表的な失敗を取得
        representative = self.database.get_failure(cluster.representative_failure_id)

        return {
            "cluster_id": cluster.cluster_id,
            "size": cluster.size,
            "common_keywords": cluster.common_keywords,
            "suggested_tags": cluster.suggested_tags,
            "representative_failure": {
                "id": representative.id if representative else None,
                "failure_type": representative.failure_type if representative else None,
                "description": representative.description if representative else None,
            }
            if representative
            else None,
        }

    def get_all_cluster_summaries(self) -> list[dict[str, Any]]:
        """
        すべてのクラスタのサマリーを取得

        Returns:
            List[Dict[str, Any]]: クラスタサマリーリスト
        """
        summaries = []

        for cluster_id in sorted(self.clusters.keys()):
            summary = self.get_cluster_summary(cluster_id)
            if summary:
                summaries.append(summary)

        return summaries

    def auto_tag_failures(self, min_confidence: float = 0.5) -> dict[str, list[str]]:
        """
        すべての失敗に自動的にタグを付与

        Args:
            min_confidence: 最小信頼度（これ以下の場合はタグ付けしない）

        Returns:
            Dict[str, List[str]]: {failure_id: [suggested_tags]}
        """
        if self.kmeans is None:
            logger.warning("Classifier not trained. Call fit() first.")
            return {}

        auto_tagged = {}

        for failure_id in self._corpus_ids:
            result = self.predict(failure_id)

            if result and result.confidence >= min_confidence:
                # 既存のタグと重複しないタグのみ追加
                failure = self.database.get_failure(failure_id)
                if failure:
                    new_tags = [tag for tag in result.suggested_tags if tag not in failure.tags]

                    if new_tags:
                        auto_tagged[failure_id] = new_tags

        logger.info(f"Auto-tagged {len(auto_tagged)} failures")
        return auto_tagged

    def find_frequent_patterns(self, min_support: int = 3) -> list[dict[str, Any]]:
        """
        頻出パターンを検出

        Args:
            min_support: 最小サポート（これ以上の出現回数）

        Returns:
            List[Dict[str, Any]]: 頻出パターンリスト
        """
        # failure_typeの頻度
        failure_type_counts = Counter()

        # タグの組み合わせ頻度
        tag_combo_counts = Counter()

        all_failures = self.database.query_failures()

        for failure in all_failures:
            failure_type_counts[failure.failure_type] += 1

            # タグの組み合わせ（ソート済み）
            if failure.tags:
                tag_combo = tuple(sorted(failure.tags))
                tag_combo_counts[tag_combo] += 1

        # 頻出パターン抽出
        patterns = []

        # 頻出failure_type
        for failure_type, count in failure_type_counts.items():
            if count >= min_support:
                patterns.append(
                    {
                        "type": "failure_type",
                        "pattern": failure_type,
                        "support": count,
                        "frequency": count / len(all_failures),
                    }
                )

        # 頻出タグ組み合わせ
        for tag_combo, count in tag_combo_counts.items():
            if count >= min_support:
                patterns.append(
                    {
                        "type": "tag_combination",
                        "pattern": list(tag_combo),
                        "support": count,
                        "frequency": count / len(all_failures),
                    }
                )

        # サポート順にソート
        patterns.sort(key=lambda p: p["support"], reverse=True)

        return patterns

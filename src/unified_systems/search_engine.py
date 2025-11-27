#!/usr/bin/env python3
"""
Cross-System Search Engine for UnifiedFailureDatabase

高度な検索機能を提供:
- 全文検索（description, context内のテキスト）
- TF-IDF + コサイン類似度による類似失敗検索
- 複合クエリ（AND/OR/NOT条件）
- ランキング機能（関連度スコアによるソート）
"""

import logging
import re
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """検索結果"""

    entry: UnifiedFailureEntry
    score: float  # 関連度スコア（0.0-1.0）
    matched_fields: list[str]  # マッチしたフィールド
    highlights: dict[str, str]  # ハイライト付きテキスト


class QueryOperator:
    """クエリ演算子"""

    AND = "AND"
    OR = "OR"
    NOT = "NOT"


class SearchQuery:
    """検索クエリ"""

    def __init__(
        self,
        text: str | None = None,
        source: SourceSystem | None = None,
        failure_type: str | None = None,
        severity: FailureSeverity | None = None,
        resolution_status: ResolutionStatus | None = None,
        tags: list[str] | None = None,
        operator: str = QueryOperator.AND,
        min_score: float = 0.0,
    ) -> None:
        """
        検索クエリ

        Args:
            text: 全文検索テキスト
            source: ソースシステムフィルタ
            failure_type: 失敗タイプフィルタ
            severity: 重要度フィルタ
            resolution_status: 解決状態フィルタ
            tags: タグフィルタ
            operator: 複数条件の結合演算子（AND/OR）
            min_score: 最小関連度スコア
        """
        self.text = text
        self.source = source
        self.failure_type = failure_type
        self.severity = severity
        self.resolution_status = resolution_status
        self.tags = tags or []
        self.operator = operator
        self.min_score = min_score


class UnifiedSearchEngine:
    """
    統一検索エンジン

    UnifiedFailureDatabaseに対する高度な検索機能を提供
    """

    def __init__(self, database: UnifiedFailureDatabase) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
        """
        self.database = database

        # TF-IDF vectorizer
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words="english",
            ngram_range=(1, 2),  # unigram and bigram
        )

        # Document corpus and IDs
        self._corpus_texts: list[str] = []
        self._corpus_ids: list[str] = []
        self._tfidf_matrix: np.ndarray | None = None

        # Build initial index
        self._build_index()

        logger.info(f"SearchEngine initialized with {len(self._corpus_ids)} documents")

    def _build_index(self) -> None:
        """検索インデックスを構築"""
        all_failures = self.database.query_failures()

        self._corpus_texts = []
        self._corpus_ids = []

        for entry in all_failures:
            # テキストコーパス作成
            text = self._extract_text(entry)
            self._corpus_texts.append(text)
            self._corpus_ids.append(entry.id)

        # TF-IDF matrix構築
        if self._corpus_texts:
            try:
                self._tfidf_matrix = self.vectorizer.fit_transform(self._corpus_texts)
                logger.info(f"TF-IDF index built: {self._tfidf_matrix.shape}")
            except Exception as e:
                logger.error(f"Failed to build TF-IDF index: {e}")
                self._tfidf_matrix = None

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

    def rebuild_index(self) -> None:
        """インデックスを再構築"""
        self._build_index()

    def search(self, query: SearchQuery, limit: int = 10) -> list[SearchResult]:
        """
        検索実行

        Args:
            query: 検索クエリ
            limit: 最大結果数

        Returns:
            List[SearchResult]: 検索結果（スコア順）
        """
        # 基本フィルタで候補を絞り込み
        candidates = self._filter_by_metadata(query)

        if not candidates:
            return []

        # テキスト検索
        if query.text:
            candidates = self._filter_by_text(candidates, query)

        # スコアリング
        results = self._score_results(candidates, query)

        # 最小スコアでフィルタ
        results = [r for r in results if r.score >= query.min_score]

        # スコア順にソート
        results.sort(key=lambda r: r.score, reverse=True)

        return results[:limit]

    def _filter_by_metadata(self, query: SearchQuery) -> list[UnifiedFailureEntry]:
        """メタデータによるフィルタリング"""
        candidates = self.database.query_failures(
            source=query.source,
            failure_type=query.failure_type,
            severity=query.severity,
            resolution_status=query.resolution_status,
            tags=query.tags if query.tags else None,
        )

        return candidates

    def _filter_by_text(
        self, candidates: list[UnifiedFailureEntry], query: SearchQuery
    ) -> list[UnifiedFailureEntry]:
        """テキストによるフィルタリング（キーワードマッチ）"""
        if not query.text:
            return candidates

        # 簡易キーワードマッチ
        keywords = query.text.lower().split()
        filtered = []

        for entry in candidates:
            text = self._extract_text(entry).lower()

            # ANDの場合はすべてのキーワードが含まれる必要がある
            if query.operator == QueryOperator.AND:
                if all(keyword in text for keyword in keywords):
                    filtered.append(entry)
            # ORの場合はいずれかのキーワードが含まれればOK
            elif query.operator == QueryOperator.OR:
                if any(keyword in text for keyword in keywords):
                    filtered.append(entry)

        return filtered

    def _score_results(
        self, candidates: list[UnifiedFailureEntry], query: SearchQuery
    ) -> list[SearchResult]:
        """結果のスコアリング"""
        results = []

        for entry in candidates:
            score = 0.0
            matched_fields = []
            highlights = {}

            # テキストマッチスコア
            if query.text:
                text = self._extract_text(entry)
                keywords = query.text.lower().split()

                # キーワードマッチ数
                matches = sum(1 for kw in keywords if kw in text.lower())
                text_score = matches / len(keywords) if keywords else 0.0
                score += text_score * 0.5

                if matches > 0:
                    matched_fields.append("text")
                    highlights["text"] = self._highlight_text(text, keywords)

            # メタデータマッチスコア
            if query.source and entry.source == query.source:
                score += 0.1
                matched_fields.append("source")

            if query.failure_type and entry.failure_type == query.failure_type:
                score += 0.2
                matched_fields.append("failure_type")

            if query.severity and entry.severity == query.severity:
                score += 0.1
                matched_fields.append("severity")

            if query.tags:
                tag_matches = len(set(query.tags) & set(entry.tags))
                if tag_matches > 0:
                    score += (tag_matches / len(query.tags)) * 0.1
                    matched_fields.append("tags")

            results.append(
                SearchResult(
                    entry=entry,
                    score=min(score, 1.0),  # Cap at 1.0
                    matched_fields=matched_fields,
                    highlights=highlights,
                )
            )

        return results

    def _highlight_text(self, text: str, keywords: list[str]) -> str:
        """テキスト内のキーワードをハイライト"""
        highlighted = text
        for keyword in keywords:
            pattern = re.compile(re.escape(keyword), re.IGNORECASE)
            highlighted = pattern.sub(f"**{keyword}**", highlighted)

        # 最初の200文字のみ返す
        return highlighted[:200] + "..." if len(highlighted) > 200 else highlighted

    def find_similar(
        self, failure_id: str, top_n: int = 5, min_similarity: float = 0.3
    ) -> list[SearchResult]:
        """
        類似失敗を検索

        Args:
            failure_id: 基準となる失敗ID
            top_n: 返す類似失敗の最大数
            min_similarity: 最小類似度スコア

        Returns:
            List[SearchResult]: 類似失敗（類似度順）
        """
        # 基準となる失敗を取得
        base_failure = self.database.get_failure(failure_id)
        if not base_failure:
            logger.warning(f"Failure {failure_id} not found")
            return []

        # TF-IDF indexが構築されていない場合は構築
        if self._tfidf_matrix is None:
            self._build_index()

        if self._tfidf_matrix is None:
            logger.error("TF-IDF index is not available")
            return []

        # 基準失敗のインデックスを取得
        try:
            base_index = self._corpus_ids.index(failure_id)
        except ValueError:
            logger.warning(f"Failure {failure_id} not in index")
            return []

        # コサイン類似度計算
        base_vector = self._tfidf_matrix[base_index]
        similarities = cosine_similarity(base_vector, self._tfidf_matrix)[0]

        # 類似度でソート（自分自身を除く）
        similar_indices = np.argsort(similarities)[::-1][1 : top_n + 1]

        # 結果作成
        results = []
        for idx in similar_indices:
            similarity = similarities[idx]

            if similarity < min_similarity:
                continue

            failure_id_similar = self._corpus_ids[idx]
            entry = self.database.get_failure(failure_id_similar)

            if entry:
                results.append(
                    SearchResult(
                        entry=entry,
                        score=float(similarity),
                        matched_fields=["similarity"],
                        highlights={},
                    )
                )

        return results

    def search_by_keywords(
        self, keywords: list[str], limit: int = 10, operator: str = QueryOperator.OR
    ) -> list[SearchResult]:
        """
        キーワード検索

        Args:
            keywords: キーワードリスト
            limit: 最大結果数
            operator: 演算子（AND/OR）

        Returns:
            List[SearchResult]: 検索結果
        """
        query = SearchQuery(
            text=" ".join(keywords),
            operator=operator,
            min_score=0.1,
        )

        return self.search(query, limit=limit)

    def search_by_context(
        self, context_key: str, context_value: str, limit: int = 10
    ) -> list[SearchResult]:
        """
        コンテキストフィールドで検索

        Args:
            context_key: コンテキストキー
            context_value: コンテキスト値
            limit: 最大結果数

        Returns:
            List[SearchResult]: 検索結果
        """
        all_failures = self.database.query_failures()

        candidates = [
            entry for entry in all_failures if entry.context.get(context_key) == context_value
        ]

        results = [
            SearchResult(
                entry=entry,
                score=1.0,
                matched_fields=["context"],
                highlights={},
            )
            for entry in candidates
        ]

        return results[:limit]

    def get_search_suggestions(self, partial_query: str, limit: int = 5) -> list[str]:
        """
        検索候補を取得

        Args:
            partial_query: 部分的なクエリ
            limit: 最大候補数

        Returns:
            List[str]: 検索候補
        """
        suggestions = set()

        # failure_typeから候補
        all_failures = self.database.query_failures()
        for entry in all_failures:
            if partial_query.lower() in entry.failure_type.lower():
                suggestions.add(entry.failure_type)

        # タグから候補
        for entry in all_failures:
            for tag in entry.tags:
                if partial_query.lower() in tag.lower():
                    suggestions.add(tag)

        return list(suggestions)[:limit]

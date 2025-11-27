#!/usr/bin/env python3
"""
KAIROS Duplicate Work Detector
二度手間検出器 - 類似タスクの重複実行を防止
"""

import json
import logging
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class DuplicateDetector:
    """
    二度手間検出器

    過去のタスク履歴と比較して、類似タスクの重複実行を検出・防止
    """

    # 類似度閾値（85%以上で重複と判定）
    SIMILARITY_THRESHOLD = 0.85

    # タスク履歴の保持期間（デフォルト: 30日）
    HISTORY_RETENTION_DAYS = 30

    def __init__(self, kairos_dir: str) -> None:
        """
        初期化

        Args:
            kairos_dir: KAIROSディレクトリパス
        """
        self.kairos_dir = Path(kairos_dir)
        self.history_file = self.kairos_dir / "task_history.json"

        # タスク履歴をロード
        self.task_history: list[dict[str, Any]] = self._load_history()

        # 統計情報
        self.stats = {
            "total_checks": 0,
            "duplicates_detected": 0,
            "duplicates_prevented": 0,
        }

    def check_duplicate(
        self, task_description: str, context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        タスクの重複をチェック

        Args:
            task_description: タスク説明
            context: コンテキスト（オプション）

        Returns:
            チェック結果（is_duplicate, similar_tasks, recommendation）
        """
        self.stats["total_checks"] += 1

        if context is None:
            context = {}

        # 履歴クリーンアップ（古いタスクを削除）
        self._cleanup_old_history()

        # 類似タスクを検索
        similar_tasks = self._find_similar_tasks(task_description, context)

        # 最も類似度が高いタスク
        if similar_tasks:
            most_similar = similar_tasks[0]
            similarity = most_similar["similarity"]

            if similarity >= self.SIMILARITY_THRESHOLD:
                # 重複検出！
                self.stats["duplicates_detected"] += 1

                logger.warning(
                    f"⚠️ Duplicate task detected! "
                    f"Similarity: {similarity:.1%} with task from "
                    f"{most_similar['timestamp']}"
                )

                return {
                    "is_duplicate": True,
                    "similarity": similarity,
                    "similar_task": most_similar,
                    "all_similar_tasks": similar_tasks,
                    "recommendation": self._generate_duplicate_recommendation(most_similar),
                }

        # 重複なし - 新しいタスクとして記録
        self._record_task(task_description, context)

        return {
            "is_duplicate": False,
            "similarity": similar_tasks[0]["similarity"] if similar_tasks else 0.0,
            "similar_tasks": similar_tasks,
            "recommendation": "Proceed with task execution",
        }

    def _find_similar_tasks(
        self, task_description: str, context: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """
        類似タスクを検索

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            類似タスクリスト（類似度降順）
        """
        similar_tasks = []

        for past_task in self.task_history:
            # テキスト類似度を計算
            text_similarity = self._calculate_text_similarity(
                task_description, past_task["description"]
            )

            # コンテキスト類似度を計算
            context_similarity = self._calculate_context_similarity(
                context, past_task.get("context", {})
            )

            # 総合類似度（テキスト80%、コンテキスト20%の重み）
            overall_similarity = (text_similarity * 0.8) + (context_similarity * 0.2)

            # 類似度が50%以上のタスクのみ記録
            if overall_similarity >= 0.5:
                similar_tasks.append(
                    {
                        "description": past_task["description"],
                        "timestamp": past_task["timestamp"],
                        "context": past_task.get("context", {}),
                        "outcome": past_task.get("outcome", "unknown"),
                        "similarity": overall_similarity,
                        "text_similarity": text_similarity,
                        "context_similarity": context_similarity,
                    }
                )

        # 類似度で降順ソート
        similar_tasks.sort(key=lambda x: x["similarity"], reverse=True)

        return similar_tasks[:5]  # 上位5件のみ返す

    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """
        テキスト類似度を計算（SequenceMatcher使用）

        Args:
            text1: テキスト1
            text2: テキスト2

        Returns:
            類似度（0.0-1.0）
        """
        # 小文字化して比較
        text1_lower = text1.lower()
        text2_lower = text2.lower()

        # SequenceMatcherで類似度計算
        return SequenceMatcher(None, text1_lower, text2_lower).ratio()

    def _calculate_context_similarity(
        self, context1: dict[str, Any], context2: dict[str, Any]
    ) -> float:
        """
        コンテキスト類似度を計算

        Args:
            context1: コンテキスト1
            context2: コンテキスト2

        Returns:
            類似度（0.0-1.0）
        """
        if not context1 and not context2:
            return 1.0  # 両方空なら完全一致

        # 比較する主要キー
        comparison_keys = ["file_count", "directory_count", "dependencies"]

        matches = 0
        total = 0

        for key in comparison_keys:
            if key in context1 or key in context2:
                total += 1

                val1 = context1.get(key)
                val2 = context2.get(key)

                # 数値の場合は範囲で比較
                if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                    # 20%以内の差なら類似と判定
                    if val1 == 0 and val2 == 0:
                        matches += 1
                    elif val1 == 0 or val2 == 0:
                        continue
                    else:
                        ratio = min(val1, val2) / max(val1, val2)
                        if ratio >= 0.8:
                            matches += 1

                # リストの場合は重複要素で比較
                elif isinstance(val1, list) and isinstance(val2, list):
                    if not val1 and not val2:
                        matches += 1
                    elif val1 and val2:
                        set1 = set(str(v) for v in val1)
                        set2 = set(str(v) for v in val2)
                        overlap = len(set1 & set2)
                        union = len(set1 | set2)
                        if union > 0 and overlap / union >= 0.5:
                            matches += 1

                # その他は完全一致のみ
                elif val1 == val2:
                    matches += 1

        return matches / total if total > 0 else 0.0

    def _generate_duplicate_recommendation(self, similar_task: dict[str, Any]) -> str:
        """
        重複タスクの推奨アクションを生成

        Args:
            similar_task: 類似タスク情報

        Returns:
            推奨アクション
        """
        outcome = similar_task.get("outcome", "unknown")
        timestamp = similar_task.get("timestamp", "unknown")
        similarity = similar_task.get("similarity", 0)

        recommendation = f"""⚠️ DUPLICATE TASK DETECTED ({similarity:.1%} similar)

Previous execution: {timestamp}
Previous outcome: {outcome}

Recommendations:
1. Review the previous task execution results
2. Check if the task has already been completed
3. Consider if this is a retry due to previous failure
4. If retrying, analyze why the previous attempt failed

Actions:
- SKIP: If task is already complete
- RETRY: If previous attempt failed and issue is resolved
- MODIFY: If task needs different approach
- PROCEED: If this is intentionally a similar but different task
"""

        return recommendation

    def _record_task(self, task_description: str, context: dict[str, Any]) -> None:
        """
        タスクを履歴に記録

        Args:
            task_description: タスク説明
            context: コンテキスト
        """
        task_record = {
            "description": task_description,
            "timestamp": datetime.now().isoformat(),
            "context": context,
            "outcome": "pending",  # 実行後に更新される
        }

        self.task_history.append(task_record)
        self._save_history()

        logger.debug(f"📝 Recorded new task: {task_description[:50]}...")

    def mark_task_outcome(
        self, task_description: str, outcome: str, details: str | None = None
    ) -> None:
        """
        タスクの結果を記録

        Args:
            task_description: タスク説明
            outcome: 結果（success/failure/cancelled）
            details: 詳細情報（オプション）
        """
        # 最新の一致するタスクを検索
        for task in reversed(self.task_history):
            if self._calculate_text_similarity(task_description, task["description"]) >= 0.9:
                task["outcome"] = outcome
                if details:
                    task["outcome_details"] = details
                self._save_history()
                logger.info(f"✅ Marked task outcome: {outcome}")
                return

        logger.warning(f"⚠️ Task not found in history: {task_description[:50]}...")

    def _cleanup_old_history(self) -> None:
        """古いタスク履歴を削除"""
        cutoff_date = datetime.now() - timedelta(days=self.HISTORY_RETENTION_DAYS)

        original_count = len(self.task_history)

        self.task_history = [
            task
            for task in self.task_history
            if datetime.fromisoformat(task["timestamp"]) >= cutoff_date
        ]

        removed_count = original_count - len(self.task_history)

        if removed_count > 0:
            logger.debug(
                f"🧹 Cleaned up {removed_count} old tasks " f"(>{self.HISTORY_RETENTION_DAYS} days)"
            )
            self._save_history()

    def get_stats(self) -> dict[str, Any]:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            "history_size": len(self.task_history),
            "duplicate_rate": (
                self.stats["duplicates_detected"] / self.stats["total_checks"]
                if self.stats["total_checks"] > 0
                else 0
            ),
        }

    def _load_history(self) -> list[dict[str, Any]]:
        """
        タスク履歴をロード

        Returns:
            タスク履歴リスト
        """
        if self.history_file.exists():
            with self.history_file.open() as f:
                return json.load(f)
        return []

    def _save_history(self) -> None:
        """タスク履歴を保存"""
        with self.history_file.open("w") as f:
            json.dump(self.task_history, f, indent=2, ensure_ascii=False)

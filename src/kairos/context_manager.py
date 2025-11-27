#!/usr/bin/env python3
"""
KAIROS Context Manager
Context Engineeringの4戦略を実装: Write, Select, Compress, Isolate
"""

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class ContextManager:
    """コンテキスト最適化マネージャー（LangChain Context Engineering準拠）"""

    # トークン使用量の閾値
    TOKEN_YELLOW_THRESHOLD = 150000  # 75% of 200K
    TOKEN_RED_THRESHOLD = 170000  # 85% of 200K

    def __init__(self, kairos_dir: str) -> None:
        """
        初期化

        Args:
            kairos_dir: KAIROSディレクトリパス
        """
        self.kairos_dir = Path(kairos_dir)
        self.scratchpad_file = self.kairos_dir / "scratchpad.json"
        self.context_cache_dir = self.kairos_dir / "context_cache"
        self.context_cache_dir.mkdir(exist_ok=True)

        # スクラッチパッド（セッション間の永続記憶）
        self.scratchpad: dict[str, Any] = self._load_scratchpad()

        # 統計情報
        self.stats = {
            "optimizations": 0,
            "compressions": 0,
            "isolations": 0,
            "scratchpad_writes": 0,
            "scratchpad_reads": 0,
        }

    def optimize(self, task_description: str, context: dict[str, Any]) -> dict[str, Any]:
        """
        コンテキストを最適化（4戦略を適用）

        Args:
            task_description: タスク説明
            context: 元のコンテキスト

        Returns:
            最適化されたコンテキスト
        """
        self.stats["optimizations"] += 1

        # 1. Write: スクラッチパッドに重要情報を書き込み
        optimized = self._strategy_write(task_description, context)

        # 2. Select: 必要な情報のみを選択
        optimized = self._strategy_select(task_description, optimized)

        # 3. Compress: トークン使用量が多い場合は圧縮
        current_tokens = context.get("estimated_tokens", 0)
        if current_tokens > self.TOKEN_YELLOW_THRESHOLD:
            optimized = self._strategy_compress(optimized)

        # 4. Isolate: サブエージェント用に分離されたコンテキスト作成
        if context.get("requires_isolation", False):
            optimized = self._strategy_isolate(task_description, optimized)

        logger.info(f"📝 Context optimized: {len(context)} → {len(optimized)} keys")

        return optimized

    def _strategy_write(self, task_description: str, context: dict[str, Any]) -> dict[str, Any]:
        """
        Write戦略: スクラッチパッドへの永続化

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            更新されたコンテキスト
        """
        # 重要な情報をスクラッチパッドに記録
        task_id = self._generate_task_id(task_description)

        scratchpad_entry = {
            "task": task_description[:200],
            "timestamp": datetime.now().isoformat(),
            "key_context": {
                "file_count": context.get("file_count", 0),
                "directory_count": context.get("directory_count", 0),
                "dependencies": context.get("dependencies", [])[:5],  # 最初の5つのみ
            },
        }

        self.scratchpad[task_id] = scratchpad_entry
        self._save_scratchpad()
        self.stats["scratchpad_writes"] += 1

        # コンテキストにスクラッチパッド参照を追加
        context["scratchpad_id"] = task_id
        return context

    def _strategy_select(self, task_description: str, context: dict[str, Any]) -> dict[str, Any]:
        """
        Select戦略: 必要な情報のみを選択

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            選択されたコンテキスト
        """
        # タスクに関連する情報のみを選択
        selected = {}

        # 常に必要な基本情報
        essential_keys = [
            "file_count",
            "directory_count",
            "complexity_score",
            "scratchpad_id",
        ]

        for key in essential_keys:
            if key in context:
                selected[key] = context[key]

        # タスク説明からキーワードを抽出して関連情報を選択
        keywords = self._extract_keywords(task_description)

        for key, value in context.items():
            if key in essential_keys:
                continue

            # キーワードに関連するキーのみ選択
            if any(keyword in str(key).lower() for keyword in keywords):
                selected[key] = value

        return selected

    def _strategy_compress(self, context: dict[str, Any]) -> dict[str, Any]:
        """
        Compress戦略: コンテキストの圧縮

        Args:
            context: コンテキスト

        Returns:
            圧縮されたコンテキスト
        """
        self.stats["compressions"] += 1
        compressed = {}

        for key, value in context.items():
            # リストの場合は最初の3要素のみ保持
            if isinstance(value, list) and len(value) > 3:
                compressed[key] = [*value[:3], f"... and {len(value) - 3} more"]
                logger.debug(f"🗜️ Compressed list {key}: {len(value)} → 3 items")

            # 文字列の場合は200文字に制限
            elif isinstance(value, str) and len(value) > 200:
                compressed[key] = value[:200] + "..."
                logger.debug(f"🗜️ Compressed string {key}: {len(value)} → 200 chars")

            else:
                compressed[key] = value

        return compressed

    def _strategy_isolate(self, task_description: str, context: dict[str, Any]) -> dict[str, Any]:
        """
        Isolate戦略: サブエージェント用の分離コンテキスト作成

        Args:
            task_description: タスク説明
            context: コンテキスト

        Returns:
            分離されたコンテキスト
        """
        self.stats["isolations"] += 1

        # 最小限のコンテキストのみを含める
        isolated = {
            "task_description": task_description,
            "essential_files": context.get("essential_files", [])[:5],
            "key_dependencies": context.get("dependencies", [])[:3],
            "isolation_level": "sub_agent",
        }

        # 分離されたコンテキストをキャッシュ
        cache_id = self._cache_context(isolated)
        isolated["cache_id"] = cache_id

        logger.info(f"🔒 Isolated context created (cache_id: {cache_id})")

        return isolated

    def _extract_keywords(self, text: str) -> list[str]:
        """
        テキストからキーワードを抽出

        Args:
            text: テキスト

        Returns:
            キーワードリスト
        """
        # 簡易実装: 単語を分割して小文字化
        import re

        words = re.findall(r"\w+", text.lower())

        # ストップワードを除外
        stopwords = {
            "the",
            "a",
            "an",
            "and",
            "or",
            "but",
            "in",
            "on",
            "at",
            "to",
            "for",
            "の",
            "は",
            "を",
            "に",
            "が",
            "で",
        }

        keywords = [w for w in words if w not in stopwords and len(w) > 2]

        return keywords[:10]  # 最大10個

    def _generate_task_id(self, task_description: str) -> str:
        """
        タスクIDを生成

        Args:
            task_description: タスク説明

        Returns:
            タスクID（ハッシュ）
        """
        hash_obj = hashlib.sha256(task_description.encode())
        return hash_obj.hexdigest()[:16]

    def _cache_context(self, context: dict[str, Any]) -> str:
        """
        コンテキストをキャッシュ

        Args:
            context: コンテキスト

        Returns:
            キャッシュID
        """
        cache_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        cache_file = self.context_cache_dir / f"context_{cache_id}.json"

        with cache_file.open("w") as f:
            json.dump(context, f, indent=2, ensure_ascii=False)

        return cache_id

    def retrieve_scratchpad(self, task_id: str) -> dict[str, Any] | None:
        """
        スクラッチパッドから情報を取得

        Args:
            task_id: タスクID

        Returns:
            スクラッチパッド情報
        """
        self.stats["scratchpad_reads"] += 1
        return self.scratchpad.get(task_id)

    def _load_scratchpad(self) -> dict[str, Any]:
        """
        スクラッチパッドをロード

        Returns:
            スクラッチパッドデータ
        """
        if self.scratchpad_file.exists():
            with self.scratchpad_file.open() as f:
                return json.load(f)
        return {}

    def _save_scratchpad(self) -> None:
        """スクラッチパッドを保存"""
        with self.scratchpad_file.open("w") as f:
            json.dump(self.scratchpad, f, indent=2, ensure_ascii=False)

    def get_stats(self) -> dict[str, Any]:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            "scratchpad_entries": len(self.scratchpad),
            "cached_contexts": len(list(self.context_cache_dir.glob("*.json"))),
        }

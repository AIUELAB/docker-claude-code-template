#!/usr/bin/env python3
"""
KAIROS Memory Manager
Serena MCP統合による永続メモリ管理
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    メモリマネージャー（Serena MCP統合）

    プロジェクトメモリの永続化と高度な検索機能を提供
    """

    def __init__(self, kairos_dir: str, project_root: str = ".") -> None:
        """
        初期化

        Args:
            kairos_dir: KAIROSディレクトリパス
            project_root: プロジェクトルート
        """
        self.kairos_dir = Path(kairos_dir)
        self.project_root = Path(project_root)
        self.memory_file = self.kairos_dir / "project_memory.json"

        # メモリストア
        self.memory: dict[str, Any] = self._load_memory()

        # Serena MCP利用可能性チェック
        self.serena_available = self._check_serena_availability()

        if self.serena_available:
            logger.info("✅ Serena MCP integration enabled")
        else:
            logger.info("ℹ️ Serena MCP not available - using local storage")

        # 統計情報
        self.stats = {
            "memory_writes": 0,
            "memory_reads": 0,
            "serena_calls": 0,
        }

    def _check_serena_availability(self) -> bool:
        """
        Serena MCPの利用可能性をチェック

        Returns:
            利用可能ならTrue
        """
        # TODO: 実際のSerena MCP接続チェック
        # 現在は .pids/serena.pid の存在確認
        serena_pid_file = self.project_root / ".pids" / "serena.pid"
        return serena_pid_file.exists()

    def write_memory(self, key: str, value: Any, category: str = "general") -> None:
        """
        メモリに書き込み

        Args:
            key: メモリキー
            value: 値
            category: カテゴリ（general/task/analysis/decision）
        """
        self.stats["memory_writes"] += 1

        memory_entry = {
            "value": value,
            "category": category,
            "timestamp": datetime.now().isoformat(),
            "source": "kairos",
        }

        # カテゴリごとに整理
        if category not in self.memory:
            self.memory[category] = {}

        self.memory[category][key] = memory_entry

        # ローカルに保存
        self._save_memory()

        # Serena MCPにも保存（利用可能な場合）
        if self.serena_available:
            self._write_to_serena(key, memory_entry)

        logger.debug(f"💾 Memory written: {category}/{key}")

    def read_memory(self, key: str, category: str = "general") -> dict[str, Any] | None:
        """
        メモリから読み込み

        Args:
            key: メモリキー
            category: カテゴリ

        Returns:
            メモリエントリ（存在しない場合はNone）
        """
        self.stats["memory_reads"] += 1

        # ローカルメモリから検索
        if category in self.memory and key in self.memory[category]:
            logger.debug(f"📖 Memory read: {category}/{key}")
            return self.memory[category][key]

        # Serena MCPから検索（利用可能な場合）
        if self.serena_available:
            serena_result = self._read_from_serena(key, category)
            if serena_result:
                return serena_result

        logger.debug(f"❌ Memory not found: {category}/{key}")
        return None

    def list_memories(self, category: str | None = None) -> list[str]:
        """
        メモリキー一覧を取得

        Args:
            category: カテゴリ（指定しない場合は全カテゴリ）

        Returns:
            メモリキーリスト
        """
        if category:
            return list(self.memory.get(category, {}).keys())

        # 全カテゴリのキーを取得
        all_keys = []
        for cat, entries in self.memory.items():
            for key in entries.keys():
                all_keys.append(f"{cat}/{key}")

        return all_keys

    def delete_memory(self, key: str, category: str = "general") -> bool:
        """
        メモリを削除

        Args:
            key: メモリキー
            category: カテゴリ

        Returns:
            削除成功ならTrue
        """
        if category in self.memory and key in self.memory[category]:
            del self.memory[category][key]
            self._save_memory()

            # Serena MCPからも削除
            if self.serena_available:
                self._delete_from_serena(key, category)

            logger.debug(f"🗑️ Memory deleted: {category}/{key}")
            return True

        return False

    def search_memory(self, query: str, category: str | None = None) -> list[dict]:
        """
        メモリを検索

        Args:
            query: 検索クエリ
            category: カテゴリ（オプション）

        Returns:
            検索結果リスト
        """
        results = []
        query_lower = query.lower()

        categories = [category] if category else self.memory.keys()

        for cat in categories:
            if cat not in self.memory:
                continue

            for key, entry in self.memory[cat].items():
                # キーまたは値に検索クエリが含まれるか
                if query_lower in key.lower():
                    results.append({"category": cat, "key": key, "entry": entry})
                elif query_lower in str(entry.get("value", "")).lower():
                    results.append({"category": cat, "key": key, "entry": entry})

        logger.debug(f"🔍 Memory search: '{query}' → {len(results)} results")
        return results

    def think_about_collected_information(self) -> dict[str, Any]:
        """
        収集された情報について分析（SuperClaudeフレームワーク互換）

        Returns:
            分析結果
        """
        analysis = {
            "total_memories": sum(len(entries) for entries in self.memory.values()),
            "categories": list(self.memory.keys()),
            "recent_memories": self._get_recent_memories(5),
            "memory_distribution": {cat: len(entries) for cat, entries in self.memory.items()},
        }

        logger.info(
            f"🧠 Analyzed memory: {analysis['total_memories']} entries "
            f"across {len(analysis['categories'])} categories"
        )

        return analysis

    def think_about_task_adherence(self, current_task: str) -> dict[str, Any]:
        """
        タスク遵守状況を分析（SuperClaudeフレームワーク互換）

        Args:
            current_task: 現在のタスク

        Returns:
            分析結果
        """
        # タスク関連のメモリを検索
        task_memories = self.search_memory(current_task)

        analysis = {
            "current_task": current_task,
            "related_memories": len(task_memories),
            "previous_attempts": self._count_previous_attempts(current_task),
            "status": "on_track" if len(task_memories) > 0 else "new_task",
        }

        return analysis

    def think_about_whether_you_are_done(self) -> dict[str, Any]:
        """
        タスク完了状況を分析（SuperClaudeフレームワーク互換）

        Returns:
            完了状況分析
        """
        # 保留中のタスクを検索
        pending_tasks = self.search_memory("pending", category="task")

        analysis = {
            "pending_tasks": len(pending_tasks),
            "completion_status": "incomplete" if pending_tasks else "complete",
            "pending_items": [
                {"key": item["key"], "value": item["entry"]["value"]} for item in pending_tasks[:5]
            ],
        }

        return analysis

    def _get_recent_memories(self, limit: int = 5) -> list[dict[str, Any]]:
        """
        最近のメモリを取得

        Args:
            limit: 取得数

        Returns:
            最近のメモリリスト
        """
        all_memories = []

        for category, entries in self.memory.items():
            for key, entry in entries.items():
                all_memories.append({"category": category, "key": key, "entry": entry})

        # タイムスタンプでソート
        all_memories.sort(key=lambda x: x["entry"].get("timestamp", ""), reverse=True)

        return all_memories[:limit]

    def _count_previous_attempts(self, task: str) -> int:
        """
        過去の試行回数をカウント

        Args:
            task: タスク

        Returns:
            試行回数
        """
        results = self.search_memory(task, category="task")
        return len(results)

    def _write_to_serena(self, key: str, entry: dict[str, Any]) -> None:
        """
        Serena MCPにメモリを書き込み

        Args:
            key: キー
            entry: エントリ
        """
        self.stats["serena_calls"] += 1
        # TODO: 実際のSerena MCP API呼び出し
        logger.debug(f"📡 Serena write: {key}")

    def _read_from_serena(self, key: str, category: str) -> dict[str, Any] | None:
        """
        Serena MCPからメモリを読み込み

        Args:
            key: キー
            category: カテゴリ

        Returns:
            メモリエントリ
        """
        self.stats["serena_calls"] += 1
        # TODO: 実際のSerena MCP API呼び出し
        logger.debug(f"📡 Serena read: {category}/{key}")
        return None

    def _delete_from_serena(self, key: str, category: str) -> None:
        """
        Serena MCPからメモリを削除

        Args:
            key: キー
            category: カテゴリ
        """
        self.stats["serena_calls"] += 1
        # TODO: 実際のSerena MCP API呼び出し
        logger.debug(f"📡 Serena delete: {category}/{key}")

    def get_stats(self) -> dict[str, Any]:
        """
        統計情報を取得

        Returns:
            統計情報
        """
        return {
            **self.stats,
            "total_memories": sum(len(entries) for entries in self.memory.values()),
            "categories": len(self.memory),
            "serena_enabled": self.serena_available,
        }

    def _load_memory(self) -> dict[str, Any]:
        """
        メモリをロード

        Returns:
            メモリデータ
        """
        if self.memory_file.exists():
            with self.memory_file.open() as f:
                return json.load(f)
        return {}

    def _save_memory(self) -> None:
        """メモリを保存"""
        with self.memory_file.open("w") as f:
            json.dump(self.memory, f, indent=2, ensure_ascii=False)

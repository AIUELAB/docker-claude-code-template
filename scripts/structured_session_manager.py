#!/usr/bin/env python3
"""
構造化セッション管理システム - RCA-Kaizen改善版

Phase 1実装:
1. タスク状態の明確な管理（EXECUTING/PLANNED/COMPLETED）
2. TodoList統合によるクラッシュ復旧自動化
3. 自動復旧ロジック（in_progressタスク検出）

根本原因:
- セッションログのタスク状態が不明確
- TodoList未活用による進捗管理の欠如
- 自動復旧ロジックの不完全性
"""

import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
SESSION_DIR = PROJECT_ROOT / ".session"
STRUCTURED_LOG_FILE = SESSION_DIR / "structured_tasks.json"
TODO_STATE_FILE = SESSION_DIR / "todo_state.json"


class TaskStatus(Enum):
    """タスク状態（明確な定義）"""

    PLANNED = "planned"  # 計画中（実行前）
    EXECUTING = "executing"  # 実行中（クラッシュ時に復旧対象）
    PAUSED = "paused"  # 一時停止
    COMPLETED = "completed"  # 完了
    FAILED = "failed"  # 失敗


@dataclass
class StructuredTask:
    """構造化タスク情報"""

    task_id: str
    name: str
    status: TaskStatus
    started_at: str | None = None
    completed_at: str | None = None
    progress_percent: int = 0
    subtasks: list[str] | None = None
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict:
        """辞書に変換"""
        data = asdict(self)
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "StructuredTask":
        """辞書から復元"""
        data["status"] = TaskStatus(data["status"])
        return cls(**data)


class StructuredSessionManager:
    """構造化セッション管理"""

    def __init__(self) -> None:
        self.ensure_directories()
        self.tasks: list[StructuredTask] = self._load_tasks()

    def ensure_directories(self) -> None:
        """ディレクトリ作成"""
        SESSION_DIR.mkdir(exist_ok=True)

    def _load_tasks(self) -> list[StructuredTask]:
        """タスクをロード"""
        if not STRUCTURED_LOG_FILE.exists():
            return []

        try:
            with open(STRUCTURED_LOG_FILE, encoding="utf-8") as f:
                data = json.load(f)
            return [StructuredTask.from_dict(task) for task in data]
        except Exception:
            return []

    def _save_tasks(self) -> None:
        """タスクを保存"""
        with open(STRUCTURED_LOG_FILE, "w", encoding="utf-8") as f:
            json.dump([task.to_dict() for task in self.tasks], f, indent=2, ensure_ascii=False)

    def create_task(
        self, name: str, subtasks: list[str] | None = None, metadata: dict | None = None
    ) -> str:
        """
        新規タスク作成

        Args:
            name: タスク名
            subtasks: サブタスクリスト
            metadata: メタデータ

        Returns:
            タスクID
        """
        # マイクロ秒を含めて一意性を確保
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        task_id = f"task_{timestamp}"

        task = StructuredTask(
            task_id=task_id, name=name, status=TaskStatus.PLANNED, subtasks=subtasks, metadata=metadata
        )

        self.tasks.append(task)
        self._save_tasks()

        return task_id

    def start_task(self, task_id: str) -> bool:
        """
        タスク開始

        Args:
            task_id: タスクID

        Returns:
            成功した場合True
        """
        task = self._find_task(task_id)
        if not task:
            return False

        task.status = TaskStatus.EXECUTING
        task.started_at = datetime.now().isoformat()
        self._save_tasks()

        return True

    def complete_task(self, task_id: str) -> bool:
        """
        タスク完了

        Args:
            task_id: タスクID

        Returns:
            成功した場合True
        """
        task = self._find_task(task_id)
        if not task:
            return False

        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now().isoformat()
        task.progress_percent = 100
        self._save_tasks()

        return True

    def update_progress(self, task_id: str, percent: int) -> bool:
        """
        進捗更新

        Args:
            task_id: タスクID
            percent: 進捗率（0-100）

        Returns:
            成功した場合True
        """
        task = self._find_task(task_id)
        if not task:
            return False

        task.progress_percent = max(0, min(100, percent))
        self._save_tasks()

        return True

    def _find_task(self, task_id: str) -> StructuredTask | None:
        """タスクを検索"""
        for task in self.tasks:
            if task.task_id == task_id:
                return task
        return None

    def get_executing_tasks(self) -> list[StructuredTask]:
        """実行中のタスクを取得（クラッシュ復旧用）"""
        return [task for task in self.tasks if task.status == TaskStatus.EXECUTING]

    def get_planned_tasks(self) -> list[StructuredTask]:
        """計画中のタスクを取得"""
        return [task for task in self.tasks if task.status == TaskStatus.PLANNED]

    def get_task_summary(self) -> dict:
        """タスクサマリーを取得"""
        return {
            "total": len(self.tasks),
            "executing": len(self.get_executing_tasks()),
            "planned": len(self.get_planned_tasks()),
            "completed": len([t for t in self.tasks if t.status == TaskStatus.COMPLETED]),
            "failed": len([t for t in self.tasks if t.status == TaskStatus.FAILED]),
        }

    def generate_recovery_plan(self) -> dict:
        """
        クラッシュ復旧プランを生成

        Returns:
            復旧プラン（実行中タスク + 計画中タスク）
        """
        executing = self.get_executing_tasks()
        planned = self.get_planned_tasks()

        return {
            "has_interrupted_tasks": len(executing) > 0,
            "interrupted_tasks": [
                {"id": t.task_id, "name": t.name, "progress": t.progress_percent} for t in executing
            ],
            "planned_tasks": [{"id": t.task_id, "name": t.name} for t in planned],
            "recovery_action": "auto_resume" if executing else "confirm_planned" if planned else "new_task",
        }


class TodoListIntegration:
    """TodoList統合（Claude Code TodoWrite連携）"""

    def __init__(self, session_manager: StructuredSessionManager) -> None:
        self.session_manager = session_manager

    def sync_from_todowrite(self, todos: list[dict]) -> None:
        """
        TodoWriteからの同期

        Args:
            todos: TodoWriteのtodoリスト
                  [{"content": "...", "status": "in_progress", "activeForm": "..."}]
        """
        # in_progressタスクを検出してEXECUTINGに変換
        for todo in todos:
            if todo["status"] == "in_progress":
                task_id = self.session_manager.create_task(
                    name=todo["content"], metadata={"source": "todowrite", "active_form": todo["activeForm"]}
                )
                self.session_manager.start_task(task_id)

            elif todo["status"] == "completed":
                # 既存タスクを探して完了にする
                for task in self.session_manager.tasks:
                    if task.name == todo["content"] and task.status == TaskStatus.EXECUTING:
                        self.session_manager.complete_task(task.task_id)
                        break

    def save_todo_state(self, todos: list[dict]) -> None:
        """
        TodoList状態を保存（クラッシュ復旧用）

        Args:
            todos: TodoWriteのtodoリスト
        """
        with open(TODO_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "timestamp": datetime.now().isoformat(),
                    "todos": todos,
                },
                f,
                indent=2,
                ensure_ascii=False,
            )

    def load_todo_state(self) -> list[dict] | None:
        """
        TodoList状態をロード

        Returns:
            TodoList（クラッシュ前の状態）
        """
        if not TODO_STATE_FILE.exists():
            return None

        try:
            with open(TODO_STATE_FILE, encoding="utf-8") as f:
                data = json.load(f)
            return data.get("todos")
        except Exception:
            return None


def main():
    """テスト実行"""
    manager = StructuredSessionManager()

    # テストタスク作成
    task_id = manager.create_task(
        name="複雑関数のリファクタリング", subtasks=["_check_environment_variables分割", "_record_decision分割"]
    )

    print(f"✅ タスク作成: {task_id}")

    # タスク開始
    manager.start_task(task_id)
    print("✅ タスク開始")

    # 進捗更新
    manager.update_progress(task_id, 50)
    print("✅ 進捗50%")

    # サマリー表示
    print("\n📊 タスクサマリー:")
    print(json.dumps(manager.get_task_summary(), indent=2))

    # 復旧プラン生成
    print("\n🔄 復旧プラン:")
    print(json.dumps(manager.generate_recovery_plan(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

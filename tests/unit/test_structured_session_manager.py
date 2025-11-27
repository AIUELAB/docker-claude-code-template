#!/usr/bin/env python3
"""
構造化セッションマネージャーのユニットテスト

Phase 2実装:
- タスク作成・状態管理のテスト
- TodoList統合のテスト
- クラッシュ復旧プラン生成のテスト
"""

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from structured_session_manager import (
    StructuredSessionManager,
    StructuredTask,
    TaskStatus,
    TodoListIntegration,
)


class TestStructuredTask:
    """StructuredTaskのテスト"""

    def test_to_dict(self):
        """辞書変換のテスト"""
        task = StructuredTask(
            task_id="test_001",
            name="テストタスク",
            status=TaskStatus.EXECUTING,
            started_at="2025-10-20T07:00:00",
            progress_percent=50,
            subtasks=["サブタスク1", "サブタスク2"],
        )

        data = task.to_dict()

        assert data["task_id"] == "test_001"
        assert data["name"] == "テストタスク"
        assert data["status"] == "executing"  # Enumの値
        assert data["started_at"] == "2025-10-20T07:00:00"
        assert data["progress_percent"] == 50
        assert data["subtasks"] == ["サブタスク1", "サブタスク2"]

    def test_from_dict(self):
        """辞書からの復元テスト"""
        data = {
            "task_id": "test_002",
            "name": "復元テスト",
            "status": "completed",
            "started_at": "2025-10-20T07:00:00",
            "completed_at": "2025-10-20T08:00:00",
            "progress_percent": 100,
            "subtasks": None,
            "metadata": {"source": "test"},
        }

        task = StructuredTask.from_dict(data)

        assert task.task_id == "test_002"
        assert task.name == "復元テスト"
        assert task.status == TaskStatus.COMPLETED
        assert task.started_at == "2025-10-20T07:00:00"
        assert task.completed_at == "2025-10-20T08:00:00"
        assert task.progress_percent == 100
        assert task.metadata == {"source": "test"}


class TestStructuredSessionManager:
    """StructuredSessionManagerのテスト"""

    @pytest.fixture
    def temp_session_dir(self, tmp_path_factory):
        """一時的なセッションディレクトリを作成（各テストで独立）"""
        session_dir = tmp_path_factory.mktemp("session") / ".session"
        session_dir.mkdir(exist_ok=True)
        return session_dir

    @pytest.fixture
    def session_manager(self, temp_session_dir, monkeypatch):
        """セッションマネージャーインスタンスを作成（各テストで独立）"""
        import structured_session_manager

        monkeypatch.setattr(structured_session_manager, "SESSION_DIR", temp_session_dir)
        monkeypatch.setattr(
            structured_session_manager,
            "STRUCTURED_LOG_FILE",
            temp_session_dir / "structured_tasks.json",
        )
        monkeypatch.setattr(
            structured_session_manager,
            "TODO_STATE_FILE",
            temp_session_dir / "todo_state.json",
        )

        return StructuredSessionManager()

    def test_ensure_directories(self, session_manager, temp_session_dir):
        """ディレクトリ作成のテスト"""
        assert temp_session_dir.exists()
        assert temp_session_dir.is_dir()

    def test_create_task(self, session_manager):
        """タスク作成のテスト"""
        task_id = session_manager.create_task(
            name="テストタスク", subtasks=["サブ1", "サブ2"], metadata={"priority": "high"}
        )

        assert task_id.startswith("task_")
        assert len(session_manager.tasks) == 1

        task = session_manager.tasks[0]
        assert task.task_id == task_id
        assert task.name == "テストタスク"
        assert task.status == TaskStatus.PLANNED
        assert task.subtasks == ["サブ1", "サブ2"]
        assert task.metadata == {"priority": "high"}

    def test_start_task(self, session_manager):
        """タスク開始のテスト"""
        task_id = session_manager.create_task(name="開始テスト")

        # タスク開始
        success = session_manager.start_task(task_id)
        assert success

        task = session_manager._find_task(task_id)
        assert task.status == TaskStatus.EXECUTING
        assert task.started_at is not None

    def test_complete_task(self, session_manager):
        """タスク完了のテスト"""
        task_id = session_manager.create_task(name="完了テスト")
        session_manager.start_task(task_id)

        # タスク完了
        success = session_manager.complete_task(task_id)
        assert success

        task = session_manager._find_task(task_id)
        assert task.status == TaskStatus.COMPLETED
        assert task.completed_at is not None
        assert task.progress_percent == 100

    def test_update_progress(self, session_manager):
        """進捗更新のテスト"""
        task_id = session_manager.create_task(name="進捗テスト")
        session_manager.start_task(task_id)

        # 進捗を50%に更新
        success = session_manager.update_progress(task_id, 50)
        assert success

        task = session_manager._find_task(task_id)
        assert task.progress_percent == 50

        # 進捗を120%に更新（100%にクランプされる）
        session_manager.update_progress(task_id, 120)
        task = session_manager._find_task(task_id)
        assert task.progress_percent == 100

        # 進捗を-10%に更新（0%にクランプされる）
        session_manager.update_progress(task_id, -10)
        task = session_manager._find_task(task_id)
        assert task.progress_percent == 0

    def test_get_executing_tasks(self, session_manager):
        """実行中タスク取得のテスト（クラッシュ復旧用）"""
        # 複数タスクを作成
        task1_id = session_manager.create_task(name="実行中タスク1")
        task2_id = session_manager.create_task(name="実行中タスク2")
        task3_id = session_manager.create_task(name="計画中タスク3")

        # 一部を実行中に
        session_manager.start_task(task1_id)
        session_manager.start_task(task2_id)

        # task2を完了にする前に、実行中のタスク数を確認
        executing_before = session_manager.get_executing_tasks()
        assert len(executing_before) == 2

        session_manager.complete_task(task2_id)  # 完了

        # 実行中タスクを再取得
        executing = session_manager.get_executing_tasks()

        assert len(executing) == 1
        assert executing[0].task_id == task1_id
        assert executing[0].status == TaskStatus.EXECUTING

    def test_get_planned_tasks(self, session_manager):
        """計画中タスク取得のテスト"""
        # 複数タスクを作成
        task1_id = session_manager.create_task(name="計画タスク1")
        task2_id = session_manager.create_task(name="計画タスク2")
        task3_id = session_manager.create_task(name="計画タスク3")

        # 一部を実行
        session_manager.start_task(task2_id)

        # 計画中タスクを取得
        planned = session_manager.get_planned_tasks()

        assert len(planned) == 2
        assert all(t.status == TaskStatus.PLANNED for t in planned)

    def test_get_task_summary(self, session_manager):
        """タスクサマリー取得のテスト"""
        # 各状態のタスクを作成
        task1_id = session_manager.create_task(name="サマリー計画タスク")
        task2_id = session_manager.create_task(name="サマリー実行タスク")
        task3_id = session_manager.create_task(name="サマリー完了タスク")

        # タスク2を実行中に
        session_manager.start_task(task2_id)

        # タスク3を開始して完了
        session_manager.start_task(task3_id)
        session_manager.complete_task(task3_id)

        # サマリー取得前に状態確認
        executing_tasks = session_manager.get_executing_tasks()
        planned_tasks = session_manager.get_planned_tasks()

        # サマリー取得
        summary = session_manager.get_task_summary()

        assert summary["total"] == 3
        assert summary["executing"] == 1, f"Expected 1 executing, got {summary['executing']}. Executing tasks: {[t.name for t in executing_tasks]}"
        assert summary["planned"] == 1
        assert summary["completed"] == 1
        assert summary["failed"] == 0

    def test_generate_recovery_plan(self, session_manager):
        """クラッシュ復旧プラン生成のテスト"""
        # 実行中タスクがある場合
        task1_id = session_manager.create_task(name="中断タスク")
        session_manager.start_task(task1_id)
        session_manager.update_progress(task1_id, 60)

        plan = session_manager.generate_recovery_plan()

        assert plan["has_interrupted_tasks"] is True
        assert len(plan["interrupted_tasks"]) == 1
        assert plan["interrupted_tasks"][0]["name"] == "中断タスク"
        assert plan["interrupted_tasks"][0]["progress"] == 60
        assert plan["recovery_action"] == "auto_resume"

    def test_generate_recovery_plan_no_interrupted(self, session_manager):
        """中断タスクがない場合の復旧プラン"""
        # 計画中タスクのみ
        session_manager.create_task(name="計画タスク")

        plan = session_manager.generate_recovery_plan()

        assert plan["has_interrupted_tasks"] is False
        assert len(plan["interrupted_tasks"]) == 0
        assert len(plan["planned_tasks"]) == 1
        assert plan["recovery_action"] == "confirm_planned"

    def test_generate_recovery_plan_empty(self, session_manager):
        """タスクが何もない場合の復旧プラン"""
        plan = session_manager.generate_recovery_plan()

        assert plan["has_interrupted_tasks"] is False
        assert len(plan["interrupted_tasks"]) == 0
        assert len(plan["planned_tasks"]) == 0
        assert plan["recovery_action"] == "new_task"

    def test_persistence(self, session_manager, temp_session_dir):
        """永続化のテスト"""
        # タスク作成
        task_id = session_manager.create_task(name="永続化テスト")
        session_manager.start_task(task_id)

        # ファイルが作成されているか確認
        log_file = temp_session_dir / "structured_tasks.json"
        assert log_file.exists()

        # 内容確認
        with open(log_file, encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["task_id"] == task_id
        assert data[0]["status"] == "executing"


class TestTodoListIntegration:
    """TodoList統合のテスト"""

    @pytest.fixture
    def todo_integration(self, tmp_path, monkeypatch):
        """TodoList統合インスタンスを作成"""
        import structured_session_manager

        session_dir = tmp_path / ".session"
        session_dir.mkdir(exist_ok=True)

        monkeypatch.setattr(structured_session_manager, "SESSION_DIR", session_dir)
        monkeypatch.setattr(
            structured_session_manager,
            "STRUCTURED_LOG_FILE",
            session_dir / "structured_tasks.json",
        )
        monkeypatch.setattr(
            structured_session_manager, "TODO_STATE_FILE", session_dir / "todo_state.json"
        )

        session_manager = StructuredSessionManager()
        return TodoListIntegration(session_manager)

    def test_sync_from_todowrite_in_progress(self, todo_integration):
        """TodoWriteのin_progressタスク同期テスト"""
        todos = [
            {"content": "タスク1", "status": "in_progress", "activeForm": "タスク1を実行中"},
            {"content": "タスク2", "status": "pending", "activeForm": "タスク2を実行中"},
        ]

        todo_integration.sync_from_todowrite(todos)

        # in_progressタスクがEXECUTINGに変換されているか確認
        executing = todo_integration.session_manager.get_executing_tasks()
        assert len(executing) == 1
        assert executing[0].name == "タスク1"
        assert executing[0].status == TaskStatus.EXECUTING

    def test_sync_from_todowrite_completed(self, todo_integration):
        """TodoWriteのcompletedタスク同期テスト"""
        # 事前にタスクを作成
        task_id = todo_integration.session_manager.create_task(name="完了予定タスク")
        todo_integration.session_manager.start_task(task_id)

        # completedとして同期
        todos = [{"content": "完了予定タスク", "status": "completed", "activeForm": "完了予定タスクを完了中"}]

        todo_integration.sync_from_todowrite(todos)

        # タスクが完了状態になっているか確認
        task = todo_integration.session_manager._find_task(task_id)
        assert task.status == TaskStatus.COMPLETED

    def test_save_todo_state(self, todo_integration, tmp_path):
        """TodoList状態保存のテスト"""
        todos = [
            {"content": "保存テスト", "status": "in_progress", "activeForm": "保存テストを実行中"},
        ]

        todo_integration.save_todo_state(todos)

        # ファイルが作成されているか確認
        todo_file = tmp_path / ".session" / "todo_state.json"
        assert todo_file.exists()

        # 内容確認
        with open(todo_file, encoding="utf-8") as f:
            data = json.load(f)

        assert "timestamp" in data
        assert data["todos"] == todos

    def test_load_todo_state(self, todo_integration, tmp_path):
        """TodoList状態ロードのテスト"""
        # 事前に状態を保存
        todos = [
            {"content": "ロードテスト", "status": "in_progress", "activeForm": "ロードテストを実行中"},
        ]
        todo_integration.save_todo_state(todos)

        # ロード
        loaded_todos = todo_integration.load_todo_state()

        assert loaded_todos == todos

    def test_load_todo_state_not_exists(self, todo_integration):
        """TodoList状態ファイルが存在しない場合のロード"""
        loaded = todo_integration.load_todo_state()
        assert loaded is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

#!/usr/bin/env python3
"""
自動復旧システムのユニットテスト

Phase 2実装:
- クラッシュ状態検出のテスト
- 復旧メッセージ生成のテスト
- 自動復旧実行のテスト
"""

import json
import sys
from pathlib import Path

import pytest

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from auto_recovery_system import AutoRecoverySystem
from structured_session_manager import StructuredSessionManager, TaskStatus, TodoListIntegration


class TestAutoRecoverySystem:
    """自動復旧システムのテスト"""

    @pytest.fixture
    def temp_session_dir(self, tmp_path):
        """一時的なセッションディレクトリを作成"""
        session_dir = tmp_path / ".session"
        session_dir.mkdir(exist_ok=True)
        return session_dir

    @pytest.fixture
    def recovery_system(self, temp_session_dir, monkeypatch):
        """自動復旧システムインスタンスを作成"""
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

        return AutoRecoverySystem()

    def test_check_crash_state_no_crash(self, recovery_system):
        """クラッシュなし状態の検出テスト"""
        state = recovery_system.check_crash_state()

        assert state["crash_detected"] is False
        assert state["recovery_plan"]["has_interrupted_tasks"] is False
        assert state["recommendation"] == "ASK_USER_FOR_NEW_TASK"

    def test_check_crash_state_with_interrupted_tasks(self, recovery_system):
        """中断タスクあり状態の検出テスト"""
        # 実行中タスクを作成
        session_mgr = recovery_system.session_manager
        task_id = session_mgr.create_task(name="中断されたタスク")
        session_mgr.start_task(task_id)
        session_mgr.update_progress(task_id, 75)

        state = recovery_system.check_crash_state()

        assert state["crash_detected"] is True
        assert state["recovery_plan"]["has_interrupted_tasks"] is True
        assert len(state["recovery_plan"]["interrupted_tasks"]) == 1
        assert state["recovery_plan"]["interrupted_tasks"][0]["name"] == "中断されたタスク"
        assert state["recovery_plan"]["interrupted_tasks"][0]["progress"] == 75
        assert state["recommendation"] == "AUTO_RESUME_WITH_CONFIRMATION"

    def test_check_crash_state_with_planned_tasks(self, recovery_system):
        """計画タスクあり状態の検出テスト"""
        # 計画中タスクを作成
        session_mgr = recovery_system.session_manager
        session_mgr.create_task(name="計画中タスク1")
        session_mgr.create_task(name="計画中タスク2")

        state = recovery_system.check_crash_state()

        assert state["crash_detected"] is False
        assert len(state["recovery_plan"]["planned_tasks"]) == 2
        assert state["recommendation"] == "CONFIRM_PLANNED_TASKS"

    def test_check_crash_state_with_todo_state(self, recovery_system, temp_session_dir):
        """TodoList状態あり検出テスト"""
        # TodoList状態を保存
        todo_file = temp_session_dir / "todo_state.json"
        todos = [
            {"content": "TodoListタスク", "status": "in_progress", "activeForm": "TodoListタスクを実行中"},
        ]
        with open(todo_file, "w", encoding="utf-8") as f:
            json.dump({"timestamp": "2025-10-20T07:00:00", "todos": todos}, f)

        state = recovery_system.check_crash_state()

        assert state["todo_state"] == todos
        assert state["recommendation"] == "RESUME_FROM_TODO_STATE"

    def test_generate_recommendation(self, recovery_system):
        """推奨アクション生成のテスト"""
        # ケース1: 中断タスクあり
        recovery_plan = {"has_interrupted_tasks": True, "interrupted_tasks": [], "planned_tasks": []}
        recommendation = recovery_system._generate_recommendation(recovery_plan, None)
        assert recommendation == "AUTO_RESUME_WITH_CONFIRMATION"

        # ケース2: 計画タスクあり
        recovery_plan = {
            "has_interrupted_tasks": False,
            "interrupted_tasks": [],
            "planned_tasks": [{"id": "task_1"}],
        }
        recommendation = recovery_system._generate_recommendation(recovery_plan, None)
        assert recommendation == "CONFIRM_PLANNED_TASKS"

        # ケース3: TodoList in_progressあり
        recovery_plan = {"has_interrupted_tasks": False, "interrupted_tasks": [], "planned_tasks": []}
        todo_state = [{"status": "in_progress"}]
        recommendation = recovery_system._generate_recommendation(recovery_plan, todo_state)
        assert recommendation == "RESUME_FROM_TODO_STATE"

        # ケース4: 何もない
        recovery_plan = {"has_interrupted_tasks": False, "interrupted_tasks": [], "planned_tasks": []}
        recommendation = recovery_system._generate_recommendation(recovery_plan, None)
        assert recommendation == "ASK_USER_FOR_NEW_TASK"

    def test_generate_recovery_message_with_interrupted_tasks(self, recovery_system):
        """中断タスクありの復旧メッセージ生成テスト"""
        # 中断タスクを作成
        session_mgr = recovery_system.session_manager
        task_id = session_mgr.create_task(name="中断タスク1")
        session_mgr.start_task(task_id)
        session_mgr.update_progress(task_id, 50)

        message = recovery_system.generate_recovery_message()

        assert "# 🔄 クラッシュ復旧システム" in message
        assert "## ⚠️ 中断されたタスクを検出" in message
        assert "中断タスク1" in message
        assert "進捗: 50%" in message
        assert "**推奨アクション**: 中断されたタスクから再開します。" in message
        assert "よろしいですか？ [Y/n]" in message

    def test_generate_recovery_message_with_todo_state(self, recovery_system, temp_session_dir):
        """TodoList状態ありの復旧メッセージ生成テスト"""
        # TodoList状態を保存
        todo_file = temp_session_dir / "todo_state.json"
        todos = [
            {"content": "Todo1", "status": "in_progress", "activeForm": "Todo1を実行中"},
            {"content": "Todo2", "status": "in_progress", "activeForm": "Todo2を実行中"},
        ]
        with open(todo_file, "w", encoding="utf-8") as f:
            json.dump({"timestamp": "2025-10-20T07:00:00", "todos": todos}, f)

        message = recovery_system.generate_recovery_message()

        assert "# 🔄 クラッシュ復旧システム" in message
        assert "## 📋 実行中のTodoListを検出" in message
        assert "Todo1を実行中" in message
        assert "Todo2を実行中" in message
        assert "**推奨アクション**: TodoListから自動的に再開します。" in message

    def test_generate_recovery_message_no_recovery_needed(self, recovery_system):
        """復旧不要の場合のメッセージ生成テスト"""
        message = recovery_system.generate_recovery_message()
        assert message == ""

    def test_auto_recover_with_interrupted_tasks(self, recovery_system, monkeypatch):
        """中断タスクからの自動復旧テスト"""
        # 中断タスクを作成
        session_mgr = recovery_system.session_manager
        task_id = session_mgr.create_task(name="復旧タスク")
        session_mgr.start_task(task_id)
        session_mgr.update_progress(task_id, 30)

        # 自動確認モードで復旧実行
        result = recovery_system.auto_recover(auto_confirm=True)

        assert result is True

    def test_auto_recover_no_tasks(self, recovery_system):
        """復旧不要の場合の自動復旧テスト"""
        result = recovery_system.auto_recover(auto_confirm=True)
        assert result is True

    def test_resume_interrupted_tasks(self, recovery_system):
        """中断タスク再開のテスト"""
        interrupted_tasks = [
            {"name": "タスクA", "progress": 40},
            {"name": "タスクB", "progress": 80},
        ]

        # エラーなく実行できることを確認
        recovery_system._resume_interrupted_tasks(interrupted_tasks)

    def test_resume_from_todo_state(self, recovery_system):
        """TodoList状態からの復旧テスト"""
        todo_state = [
            {"content": "Todo1", "status": "in_progress", "activeForm": "Todo1を実行中"},
            {"content": "Todo2", "status": "pending", "activeForm": "Todo2を待機中"},
        ]

        # エラーなく実行できることを確認
        recovery_system._resume_from_todo_state(todo_state)

        # TodoList統合により、in_progressタスクがEXECUTINGに変換されているか確認
        executing = recovery_system.session_manager.get_executing_tasks()
        assert len(executing) == 1
        assert executing[0].name == "Todo1"

    def test_integration_crash_recovery_simulation(self, recovery_system):
        """統合テスト: クラッシュ復旧シミュレーション"""
        # セッション1: タスクを開始
        session_mgr = recovery_system.session_manager
        task1_id = session_mgr.create_task(name="長時間タスク", subtasks=["ステップ1", "ステップ2", "ステップ3"])
        session_mgr.start_task(task1_id)
        session_mgr.update_progress(task1_id, 60)

        # ここでクラッシュが発生したと仮定

        # セッション2: 復旧システム起動
        state = recovery_system.check_crash_state()

        # クラッシュ検出
        assert state["crash_detected"] is True
        assert state["recommendation"] == "AUTO_RESUME_WITH_CONFIRMATION"

        # 復旧メッセージ生成
        message = recovery_system.generate_recovery_message()
        assert "長時間タスク" in message
        assert "進捗: 60%" in message

        # 自動復旧実行
        result = recovery_system.auto_recover(auto_confirm=True)
        assert result is True

        # 復旧後の状態確認
        task = session_mgr._find_task(task1_id)
        assert task.status == TaskStatus.EXECUTING
        assert task.progress_percent == 60


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

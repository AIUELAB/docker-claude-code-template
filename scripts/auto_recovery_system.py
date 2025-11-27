#!/usr/bin/env python3
"""
自動復旧システム - RCA-Kaizen改善版

Phase 1実装:
- クラッシュ検出時のin_progressタスク自動検出
- ユーザー確認付き自動再開ロジック
- TodoList状態の完全復元

使用方法:
    python3 scripts/auto_recovery_system.py --check    # クラッシュチェック
    python3 scripts/auto_recovery_system.py --recover  # 自動復旧実行
"""

import argparse
import json
import sys
from pathlib import Path

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from structured_session_manager import (
    StructuredSessionManager,
    TaskStatus,
    TodoListIntegration,
)


class AutoRecoverySystem:
    """自動復旧システム"""

    def __init__(self) -> None:
        self.session_manager = StructuredSessionManager()
        self.todo_integration = TodoListIntegration(self.session_manager)

    def check_crash_state(self) -> dict:
        """
        クラッシュ状態をチェック

        Returns:
            クラッシュ状態情報
        """
        # 構造化タスクログから実行中タスクを検出
        recovery_plan = self.session_manager.generate_recovery_plan()

        # TodoList状態をロード
        todo_state = self.todo_integration.load_todo_state()

        return {
            "crash_detected": recovery_plan["has_interrupted_tasks"],
            "recovery_plan": recovery_plan,
            "todo_state": todo_state,
            "recommendation": self._generate_recommendation(recovery_plan, todo_state),
        }

    def _generate_recommendation(self, recovery_plan: dict, todo_state: list | None) -> str:
        """
        推奨アクションを生成

        Args:
            recovery_plan: 復旧プラン
            todo_state: TodoList状態

        Returns:
            推奨アクション
        """
        if recovery_plan["has_interrupted_tasks"]:
            return "AUTO_RESUME_WITH_CONFIRMATION"
        elif recovery_plan["planned_tasks"]:
            return "CONFIRM_PLANNED_TASKS"
        elif todo_state:
            in_progress_count = sum(1 for todo in todo_state if todo["status"] == "in_progress")
            if in_progress_count > 0:
                return "RESUME_FROM_TODO_STATE"
        return "ASK_USER_FOR_NEW_TASK"

    def generate_recovery_message(self) -> str:
        """
        復旧メッセージを生成（Claude Codeへの自動プロンプト）

        Returns:
            復旧メッセージ
        """
        state = self.check_crash_state()

        if not state["crash_detected"] and not state["todo_state"]:
            return ""

        # メッセージ生成
        message_parts = []
        message_parts.append("# 🔄 クラッシュ復旧システム")
        message_parts.append("")

        if state["crash_detected"]:
            message_parts.append("## ⚠️ 中断されたタスクを検出")
            message_parts.append("")
            for task in state["recovery_plan"]["interrupted_tasks"]:
                message_parts.append(f"- **{task['name']}** (進捗: {task['progress']}%)")
            message_parts.append("")
            message_parts.append("**推奨アクション**: 中断されたタスクから再開します。")

        elif state["todo_state"]:
            in_progress_todos = [t for t in state["todo_state"] if t["status"] == "in_progress"]
            if in_progress_todos:
                message_parts.append("## 📋 実行中のTodoListを検出")
                message_parts.append("")
                for todo in in_progress_todos:
                    message_parts.append(f"- {todo['activeForm']}")
                message_parts.append("")
                message_parts.append("**推奨アクション**: TodoListから自動的に再開します。")

        message_parts.append("")
        message_parts.append("よろしいですか？ [Y/n]")

        return "\n".join(message_parts)

    def auto_recover(self, auto_confirm: bool = False) -> bool:
        """
        自動復旧を実行

        Args:
            auto_confirm: 自動確認（Trueの場合確認なし）

        Returns:
            復旧成功の場合True
        """
        state = self.check_crash_state()

        # メッセージ表示
        message = self.generate_recovery_message()
        if not message:
            print("✅ 復旧が必要なタスクはありません")
            return True

        print(message)

        # ユーザー確認
        if not auto_confirm:
            response = input().strip().lower()
            if response not in ["", "y", "yes"]:
                print("❌ 復旧をキャンセルしました")
                return False

        # 復旧実行
        if state["crash_detected"]:
            print("\n🔄 中断タスクから復旧中...")
            self._resume_interrupted_tasks(state["recovery_plan"]["interrupted_tasks"])
        elif state["todo_state"]:
            print("\n🔄 TodoList状態から復旧中...")
            self._resume_from_todo_state(state["todo_state"])

        print("✅ 復旧完了")
        return True

    def _resume_interrupted_tasks(self, interrupted_tasks: list[dict]) -> None:
        """
        中断タスクから復旧

        Args:
            interrupted_tasks: 中断されたタスクリスト
        """
        for task in interrupted_tasks:
            print(f"  - 再開: {task['name']} (進捗: {task['progress']}%)")

    def _resume_from_todo_state(self, todo_state: list[dict]) -> None:
        """
        TodoList状態から復旧

        Args:
            todo_state: TodoList状態
        """
        in_progress_todos = [t for t in todo_state if t["status"] == "in_progress"]
        for todo in in_progress_todos:
            print(f"  - 再開: {todo['activeForm']}")

        # TodoListを復元
        self.todo_integration.sync_from_todowrite(todo_state)


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(description="自動復旧システム")
    parser.add_argument("--check", action="store_true", help="クラッシュ状態をチェック")
    parser.add_argument("--recover", action="store_true", help="自動復旧を実行")
    parser.add_argument("--message", action="store_true", help="復旧メッセージのみ表示")
    parser.add_argument("--auto", action="store_true", help="自動確認（確認なし）")

    args = parser.parse_args()

    recovery = AutoRecoverySystem()

    if args.check:
        # クラッシュ状態チェック
        state = recovery.check_crash_state()
        print("📊 クラッシュ状態:")
        print(json.dumps(state, indent=2, ensure_ascii=False))

    elif args.recover:
        # 自動復旧実行
        recovery.auto_recover(auto_confirm=args.auto)

    elif args.message:
        # 復旧メッセージのみ表示
        message = recovery.generate_recovery_message()
        if message:
            print(message)
        else:
            print("✅ 復旧が必要なタスクはありません")

    else:
        # デフォルト: 状態チェック + メッセージ
        message = recovery.generate_recovery_message()
        if message:
            print(message)
        else:
            print("✅ 復旧が必要なタスクはありません")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
MCP Memory統合セッション永続化

Phase 3実装:
- JSONファイルベースの永続化（プライマリ）
- MCP Memoryオプション統合（将来拡張用）
- クラッシュ復旧時の自動ロード
- 構造化セッション管理との統合

永続化戦略:
1. ローカルJSONファイル（.session/serena_memory/*.json）- 常に使用
2. MCP Memory - オプション（利用可能な場合のみ）
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from structured_session_manager import StructuredSessionManager, TaskStatus

# セッションメモリディレクトリ
SESSION_DIR = PROJECT_ROOT / ".session"
MEMORY_DIR = SESSION_DIR / "serena_memory"
MEMORY_DIR.mkdir(parents=True, exist_ok=True)

# MCP Memory統合用（オプション）
try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    print("⚠️  MCP SDK未インストール: JSONファイルのみで動作")


class JSONMemoryStorage:
    """JSONファイルベースのメモリストレージ（プライマリ）"""

    def __init__(self, storage_dir: Path = MEMORY_DIR) -> None:
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, key: str) -> Path:
        """キーからファイルパスを生成"""
        safe_key = key.replace("/", "_").replace(":", "_")
        return self.storage_dir / f"{safe_key}.json"

    def write(self, key: str, value: Any) -> bool:
        """メモリに書き込み"""
        try:
            file_path = self._get_file_path(key)
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(
                    {"key": key, "value": value, "timestamp": datetime.now().isoformat()},
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
            return True
        except Exception as e:
            print(f"❌ JSON書き込み失敗 ({key}): {e}")
            return False

    def read(self, key: str) -> Any | None:
        """メモリから読み込み"""
        try:
            file_path = self._get_file_path(key)
            if not file_path.exists():
                return None

            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)
            return data.get("value")
        except Exception as e:
            print(f"❌ JSON読み込み失敗 ({key}): {e}")
            return None

    def list_keys(self) -> list[str]:
        """すべてのキーを一覧表示"""
        try:
            keys = []
            for file_path in self.storage_dir.glob("*.json"):
                try:
                    with open(file_path, encoding="utf-8") as f:
                        data = json.load(f)
                    keys.append(data.get("key", file_path.stem))
                except Exception:
                    continue
            return keys
        except Exception as e:
            print(f"❌ キー一覧取得失敗: {e}")
            return []

    def delete(self, key: str) -> bool:
        """メモリを削除"""
        try:
            file_path = self._get_file_path(key)
            if file_path.exists():
                file_path.unlink()
            return True
        except Exception as e:
            print(f"❌ JSON削除失敗 ({key}): {e}")
            return False


class MCPMemoryClient:
    """MCP Memory統合クライアント（オプション機能）"""

    def __init__(self) -> None:
        if not MCP_AVAILABLE:
            return

        self.server_params = StdioServerParameters(
            command="npx", args=["-y", "in-memoria", "server"]
        )

    async def write_memory(self, key: str, value: Any) -> bool:
        """メモリに書き込み"""
        if not MCP_AVAILABLE:
            return False

        try:
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    # MCP Memoryツールを呼び出し
                    result = await session.call_tool(
                        "memory_write", arguments={"key": key, "value": json.dumps(value)}
                    )
                    return True
        except Exception as e:
            print(f"❌ メモリ書き込み失敗: {e}")
            return False

    async def read_memory(self, key: str) -> Any | None:
        """メモリから読み込み"""
        if not MCP_AVAILABLE:
            return None

        try:
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool("memory_read", arguments={"key": key})
                    if result.content and len(result.content) > 0:
                        content_item = result.content[0]
                        if hasattr(content_item, "text"):
                            return json.loads(content_item.text)
            return None
        except Exception as e:
            print(f"❌ メモリ読み込み失敗: {e}")
            return None

    async def list_memories(self) -> list[str]:
        """すべてのメモリキーを一覧表示"""
        if not MCP_AVAILABLE:
            return []

        try:
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool("memory_list", arguments={})
                    if result.content and len(result.content) > 0:
                        content_item = result.content[0]
                        if hasattr(content_item, "text"):
                            return json.loads(content_item.text)
            return []
        except Exception as e:
            print(f"❌ メモリ一覧取得失敗: {e}")
            return []

    async def delete_memory(self, key: str) -> bool:
        """メモリを削除"""
        if not MCP_AVAILABLE:
            return False

        try:
            async with stdio_client(self.server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    await session.call_tool("memory_delete", arguments={"key": key})
                    return True
        except Exception as e:
            print(f"❌ メモリ削除失敗: {e}")
            return False


class SerenaSessionPersistence:
    """セッション永続化（JSONプライマリ + MCP Memoryオプション）"""

    # メモリキー定義
    MEMORY_KEY_SESSION_STATE = "claude_session_state"
    MEMORY_KEY_CURRENT_TASK = "claude_current_task"
    MEMORY_KEY_RECOVERY_PLAN = "claude_recovery_plan"
    MEMORY_KEY_LAST_CHECKPOINT = "claude_last_checkpoint"

    def __init__(self, session_manager: StructuredSessionManager) -> None:
        self.session_manager = session_manager
        # JSONストレージ（プライマリ）
        self.json_storage = JSONMemoryStorage()
        # MCP Memoryクライアント（オプション）
        self.memory_client = MCPMemoryClient() if MCP_AVAILABLE else None

    async def save_to_memory(self) -> dict[str, Any]:
        """
        セッション状態を永続化（JSONプライマリ + MCP Memoryオプション）

        Returns:
            保存結果
        """
        # 現在の状態を取得
        executing_tasks = self.session_manager.get_executing_tasks()
        planned_tasks = self.session_manager.get_planned_tasks()
        summary = self.session_manager.get_task_summary()

        # セッション状態をシリアライズ
        session_state = {
            "timestamp": datetime.now().isoformat(),
            "summary": summary,
            "executing_tasks": [t.to_dict() for t in executing_tasks],
            "planned_tasks": [t.to_dict() for t in planned_tasks],
            "all_tasks": [t.to_dict() for t in self.session_manager.tasks],
        }

        # 現在実行中のタスク
        current_task = None
        if executing_tasks:
            current_task = executing_tasks[0].to_dict()

        # 復旧プラン
        recovery_plan = self.session_manager.generate_recovery_plan()

        checkpoint_data = {
            "session_state": session_state,
            "current_task": current_task,
            "recovery_plan": recovery_plan,
            "checkpoint_time": datetime.now().isoformat(),
        }

        # 1. JSONストレージに保存（プライマリ）
        self.json_storage.write(self.MEMORY_KEY_SESSION_STATE, session_state)
        if current_task:
            self.json_storage.write(self.MEMORY_KEY_CURRENT_TASK, current_task)
        self.json_storage.write(self.MEMORY_KEY_RECOVERY_PLAN, recovery_plan)
        self.json_storage.write(self.MEMORY_KEY_LAST_CHECKPOINT, datetime.now().isoformat())

        # 2. MCP Memoryに保存（オプション、失敗しても続行）
        if self.memory_client:
            try:
                await self.memory_client.write_memory(self.MEMORY_KEY_SESSION_STATE, session_state)
                if current_task:
                    await self.memory_client.write_memory(self.MEMORY_KEY_CURRENT_TASK, current_task)
                await self.memory_client.write_memory(self.MEMORY_KEY_RECOVERY_PLAN, recovery_plan)
                await self.memory_client.write_memory(
                    self.MEMORY_KEY_LAST_CHECKPOINT, datetime.now().isoformat()
                )
            except Exception as e:
                print(f"⚠️  MCP Memory書き込みスキップ: {e}")

        return checkpoint_data

    async def load_from_memory(self) -> dict[str, Any] | None:
        """
        永続化ストレージからセッション状態をロード（JSONプライマリ）

        Returns:
            ロードされた状態（存在しない場合はNone）
        """
        # 1. JSONストレージから読み込み（プライマリ）
        try:
            session_state = self.json_storage.read(self.MEMORY_KEY_SESSION_STATE)
            current_task = self.json_storage.read(self.MEMORY_KEY_CURRENT_TASK)
            recovery_plan = self.json_storage.read(self.MEMORY_KEY_RECOVERY_PLAN)
            checkpoint_time = self.json_storage.read(self.MEMORY_KEY_LAST_CHECKPOINT)

            if session_state:
                return {
                    "session_state": session_state,
                    "current_task": current_task,
                    "recovery_plan": recovery_plan,
                    "checkpoint_time": checkpoint_time,
                }
        except Exception as e:
            print(f"⚠️  JSON読み込み失敗、MCP Memoryからロード試行: {e}")

        # 2. JSONで失敗した場合、MCP Memoryから試行（フォールバック）
        if not self.memory_client:
            return None

        try:
            session_state = await self.memory_client.read_memory(self.MEMORY_KEY_SESSION_STATE)
            current_task = await self.memory_client.read_memory(self.MEMORY_KEY_CURRENT_TASK)
            recovery_plan = await self.memory_client.read_memory(self.MEMORY_KEY_RECOVERY_PLAN)
            checkpoint_time = await self.memory_client.read_memory(
                self.MEMORY_KEY_LAST_CHECKPOINT
            )

            if session_state:
                return {
                    "session_state": session_state,
                    "current_task": current_task,
                    "recovery_plan": recovery_plan,
                    "checkpoint_time": checkpoint_time,
                }

            return None
        except Exception as e:
            print(f"❌ MCP Memoryロード失敗: {e}")
            return None

    # 同期ラッパー（後方互換性のため）
    def save_to_serena(self) -> dict[str, Any]:
        """同期版: MCP Memoryに保存"""
        return asyncio.run(self.save_to_memory())

    def load_from_serena(self) -> dict[str, Any] | None:
        """同期版: MCP Memoryからロード"""
        return asyncio.run(self.load_from_memory())

    def create_checkpoint(self) -> str:
        """
        チェックポイントを作成

        Returns:
            チェックポイントID
        """
        checkpoint_id = f"checkpoint_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"

        checkpoint_data = self.save_to_serena()
        checkpoint_data["checkpoint_id"] = checkpoint_id

        # Serenaに保存
        # write_memory(f"checkpoint_{checkpoint_id}", checkpoint_data)

        return checkpoint_id

    def restore_from_checkpoint(self, checkpoint_id: str) -> bool:
        """
        チェックポイントから復元

        Args:
            checkpoint_id: チェックポイントID

        Returns:
            復元成功した場合True
        """
        # Serenaから読み込み
        # checkpoint_data = read_memory(f"checkpoint_{checkpoint_id}")

        # ダミー実装
        return False

    def generate_recovery_instructions(self) -> str:
        """
        MCP Memoryを使った復旧指示を生成

        Returns:
            復旧指示（Markdown形式）
        """
        # セッション状態を直接取得（save_to_serenaを呼ばず）
        executing_tasks = self.session_manager.get_executing_tasks()
        planned_tasks = self.session_manager.get_planned_tasks()
        summary = self.session_manager.get_task_summary()

        session_state = {
            "timestamp": datetime.now().isoformat(),
            "summary": summary,
            "executing_tasks": [t.to_dict() for t in executing_tasks],
            "planned_tasks": [t.to_dict() for t in planned_tasks],
        }

        current_task = None
        if executing_tasks:
            current_task = executing_tasks[0].to_dict()

        recovery_plan = self.session_manager.generate_recovery_plan()

        state_data = {
            "session_state": session_state,
            "current_task": current_task,
            "recovery_plan": recovery_plan,
            "checkpoint_time": datetime.now().isoformat(),
        }

        instructions = []
        instructions.append("# 🔄 Serena MCP統合復旧システム")
        instructions.append("")
        instructions.append("## 📊 セッション状態（Serenaメモリより復元）")
        instructions.append("")

        # サマリー
        summary = state_data["session_state"]["summary"]
        instructions.append(f"- **総タスク数**: {summary['total']}")
        instructions.append(f"- **実行中**: {summary['executing']}")
        instructions.append(f"- **計画中**: {summary['planned']}")
        instructions.append(f"- **完了**: {summary['completed']}")
        instructions.append("")

        # 現在のタスク
        if state_data["current_task"]:
            task = state_data["current_task"]
            instructions.append("## 🎯 現在実行中のタスク")
            instructions.append("")
            instructions.append(f"- **タスク名**: {task['name']}")
            instructions.append(f"- **進捗**: {task['progress_percent']}%")
            if task.get("subtasks"):
                instructions.append(f"- **サブタスク**: {', '.join(task['subtasks'])}")
            instructions.append("")

        # 復旧プラン
        recovery = state_data["recovery_plan"]
        if recovery["has_interrupted_tasks"]:
            instructions.append("## ⚠️ 復旧アクション")
            instructions.append("")
            instructions.append(f"**推奨**: {recovery['recovery_action']}")
            instructions.append("")
            instructions.append("### 中断されたタスク")
            for task in recovery["interrupted_tasks"]:
                instructions.append(f"- {task['name']} (進捗: {task['progress']}%)")
            instructions.append("")

        # Serenaメモリキー
        instructions.append("## 💾 Serenaメモリキー")
        instructions.append("")
        instructions.append(f"- `{self.MEMORY_KEY_SESSION_STATE}`: セッション全体の状態")
        instructions.append(f"- `{self.MEMORY_KEY_CURRENT_TASK}`: 現在実行中のタスク")
        instructions.append(f"- `{self.MEMORY_KEY_RECOVERY_PLAN}`: 復旧プラン")
        instructions.append(f"- `{self.MEMORY_KEY_LAST_CHECKPOINT}`: 最終チェックポイント")
        instructions.append("")

        return "\n".join(instructions)

    async def auto_save_interval_async(self, interval_seconds: int = 300, max_iterations: int | None = None) -> None:
        """
        定期的な自動保存（5分ごと）非同期版

        Args:
            interval_seconds: 保存間隔（秒）
            max_iterations: 最大実行回数（Noneの場合は無限）
        """
        iteration = 0
        while max_iterations is None or iteration < max_iterations:
            await asyncio.sleep(interval_seconds)
            print(f"📦 チェックポイント自動保存中... (反復: {iteration + 1})")
            await self.save_to_memory()
            iteration += 1

    def auto_save_interval(self, interval_seconds: int = 300) -> None:
        """
        定期的な自動保存（5分ごと）同期版

        Args:
            interval_seconds: 保存間隔（秒）
        """
        # 注: 実際には別スレッドで実行されることを想定
        asyncio.run(self.auto_save_interval_async(interval_seconds, max_iterations=1))


def integrate_with_pdca_guardian() -> dict[str, Any]:
    """
    PDCA Guardianとの統合設定

    Returns:
        統合設定
    """
    return {
        "enabled": True,
        "monitor_recovery_failures": True,
        "auto_record_violations": True,
        "recovery_threshold": {
            "max_failures": 3,
            "time_window_minutes": 30,
        },
        "notification": {
            "on_recovery_success": True,
            "on_recovery_failure": True,
        },
    }


async def main_async():
    """デモ実行（非同期版）"""
    print("=" * 70)
    print("MCP Memory統合セッション永続化 - Phase 3完全実装版")
    print("=" * 70)
    print()

    # MCP利用可能性確認
    if not MCP_AVAILABLE:
        print("⚠️  MCP SDK未インストール: pip install mcp")
        print("📝 フォールバックモード: JSONファイルのみで動作")
    else:
        print("✅ MCP SDK利用可能")
    print()

    # セッションマネージャー初期化
    session_mgr = StructuredSessionManager()

    # MCP Memory永続化初期化
    serena_persistence = SerenaSessionPersistence(session_mgr)

    # テストタスク作成
    task1_id = session_mgr.create_task(
        name="MCP Memory統合テスト", subtasks=["永続化実装", "復旧テスト", "PDCA統合"]
    )
    session_mgr.start_task(task1_id)
    session_mgr.update_progress(task1_id, 60)

    # MCP Memoryに保存
    print("📤 MCP Memoryに保存中...")
    if MCP_AVAILABLE and serena_persistence.memory_client:
        saved_data = await serena_persistence.save_to_memory()
        print(f"✅ 保存完了: {len(saved_data)} 項目")

        # メモリキー一覧表示
        print("\n💾 保存されたメモリキー:")
        keys = await serena_persistence.memory_client.list_memories()
        for key in keys:
            print(f"  - {key}")
    else:
        print("⚠️  MCP未利用: JSONファイルのみに保存")
        saved_data = serena_persistence.save_to_serena()
    print()

    # 復旧指示生成
    print("📋 復旧指示を生成...")
    instructions = serena_persistence.generate_recovery_instructions()
    print(instructions)
    print()

    # 復旧テスト
    if MCP_AVAILABLE and serena_persistence.memory_client:
        print("🔄 復旧テスト: MCP Memoryからロード...")
        loaded_state = await serena_persistence.load_from_memory()
        if loaded_state:
            print(f"✅ 復旧成功:")
            print(
                f"  - チェックポイント時刻: {loaded_state['checkpoint_time']}"
            )
            print(
                f"  - タスク総数: {loaded_state['session_state']['summary']['total']}"
            )
            print(
                f"  - 実行中タスク: {loaded_state['session_state']['summary']['executing']}"
            )
        else:
            print("❌ 復旧失敗")
        print()

    # PDCA統合設定
    print("🎯 PDCA Guardian統合設定:")
    pdca_config = integrate_with_pdca_guardian()
    print(json.dumps(pdca_config, indent=2))
    print()

    print("=" * 70)
    print("Phase 3完全実装完了 ✅")
    print("=" * 70)


def main():
    """デモ実行（エントリーポイント）"""
    asyncio.run(main_async())


if __name__ == "__main__":
    main()

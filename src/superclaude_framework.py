#!/usr/bin/env python3
"""
SuperClaude Framework Integration
SuperClaudeフレームワーク統合システム
"""

import asyncio
import json
import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from loguru import logger

from .auto_performance_tuner import get_performance_tuner
from .cache_manager import get_cache_manager
from .superclaude_project_config import get_config_manager


class ExecutionMode(Enum):
    """実行モード列挙"""

    STANDARD = "standard"
    BRAINSTORM = "brainstorm"
    INTROSPECT = "introspect"
    TASK_MANAGE = "task_manage"
    ORCHESTRATE = "orchestrate"
    TOKEN_EFFICIENT = "token_efficient"


class AnalysisDepth(Enum):
    """分析深度レベル"""

    STANDARD = "standard"  # ~4K tokens
    DEEP = "deep"  # ~10K tokens
    ULTRA = "ultra"  # ~32K tokens


@dataclass
class SuperClaudeFlags:
    """SuperClaudeフレームワークフラグ"""

    # モードフラグ
    brainstorm: bool = False
    introspect: bool = False
    task_manage: bool = False
    orchestrate: bool = False
    token_efficient: bool = False

    # MCPサーバーフラグ
    context7: bool = False
    sequential: bool = False
    serena: bool = True  # デフォルトで有効
    playwright: bool = False
    all_mcp: bool = False
    no_mcp: bool = False

    # 分析深度フラグ
    think: bool = False
    think_hard: bool = False
    ultrathink: bool = False

    # 実行制御フラグ
    delegate: str | None = None  # auto|files|folders
    concurrency: int = 5
    loop: bool = False
    iterations: int = 1
    validate: bool = False
    safe_mode: bool = False

    # 出力最適化フラグ
    ultracompressed: bool = False
    scope: str = "project"  # file|module|project|system
    focus: str | None = None  # performance|security|quality|architecture|accessibility|testing


class SuperClaudeFramework:
    """SuperClaude統合フレームワーク"""

    def __init__(self) -> None:
        self.project_root = Path(os.environ.get("CLAUDE_PROJECT_ROOT", "."))
        self.cache_manager = get_cache_manager()
        self.performance_tuner = get_performance_tuner()
        self.config_manager = get_config_manager()

        # フレームワーク設定
        self.flags = SuperClaudeFlags()
        self.current_mode = ExecutionMode.STANDARD
        self.analysis_depth = AnalysisDepth.STANDARD

        # ロードフレームワークドキュメント
        self.framework_docs = self._load_framework_docs()

        # メモリシステム
        self.memory: dict[str, Any] = {}

        # 統計
        self.stats = {
            "mode_switches": 0,
            "flags_applied": 0,
            "tokens_saved": 0,
            "parallel_operations": 0,
        }

    def _load_framework_docs(self) -> dict[str, str]:
        """フレームワークドキュメントをロード"""
        docs = {}
        claude_dir = self.project_root / ".claude"

        if claude_dir.exists():
            doc_files = [
                "FLAGS.md",
                "PRINCIPLES.md",
                "RULES.md",
                "MODE_Brainstorming.md",
                "MODE_Introspection.md",
                "MODE_Orchestration.md",
                "MODE_Task_Management.md",
                "MODE_Token_Efficiency.md",
            ]

            for doc_file in doc_files:
                doc_path = claude_dir / doc_file
                if doc_path.exists():
                    with open(doc_path, encoding="utf-8") as f:
                        docs[doc_file.replace(".md", "")] = f.read()
                        logger.debug(f"Loaded framework doc: {doc_file}")

        return docs

    def parse_flags(self, command: str) -> SuperClaudeFlags:
        """コマンドからフラグを解析"""
        flags = SuperClaudeFlags()

        # モードフラグ
        if "--brainstorm" in command or "--bs" in command:
            flags.brainstorm = True
        if "--introspect" in command:
            flags.introspect = True
        if "--task-manage" in command:
            flags.task_manage = True
        if "--orchestrate" in command:
            flags.orchestrate = True
        if "--token-efficient" in command or "--uc" in command:
            flags.token_efficient = True
            flags.ultracompressed = True

        # MCPサーバーフラグ
        if "--c7" in command or "--context7" in command:
            flags.context7 = True
        if "--seq" in command or "--sequential" in command:
            flags.sequential = True
        if "--serena" in command:
            flags.serena = True
        if "--play" in command or "--playwright" in command:
            flags.playwright = True
        if "--all-mcp" in command:
            flags.all_mcp = True
        if "--no-mcp" in command:
            flags.no_mcp = True
            flags.serena = False  # Serenaも無効化

        # 分析深度フラグ
        if "--ultrathink" in command:
            flags.ultrathink = True
        elif "--think-hard" in command:
            flags.think_hard = True
        elif "--think" in command:
            flags.think = True

        # 実行制御フラグ
        if "--delegate" in command:
            # --delegate [auto|files|folders]を解析
            parts = command.split("--delegate")
            if len(parts) > 1:
                next_part = parts[1].strip().split()[0]
                if next_part in ["auto", "files", "folders"]:
                    flags.delegate = next_part
                else:
                    flags.delegate = "auto"

        if "--concurrency" in command:
            # --concurrency [n]を解析
            parts = command.split("--concurrency")
            if len(parts) > 1:
                try:
                    n = int(parts[1].strip().split()[0])
                    flags.concurrency = min(max(1, n), 15)  # 1-15の範囲
                except (ValueError, IndexError) as e:
                    logger.warning(f"Invalid concurrency value, using default: {e}")
                    pass

        if "--loop" in command:
            flags.loop = True

        if "--iterations" in command:
            # --iterations [n]を解析
            parts = command.split("--iterations")
            if len(parts) > 1:
                try:
                    n = int(parts[1].strip().split()[0])
                    flags.iterations = min(max(1, n), 10)  # 1-10の範囲
                except (ValueError, IndexError) as e:
                    logger.warning(f"Invalid iterations value, using default: {e}")
                    pass

        if "--validate" in command:
            flags.validate = True

        if "--safe-mode" in command:
            flags.safe_mode = True
            flags.validate = True  # 自動的に検証も有効化
            flags.ultracompressed = True  # 自動的に--ucも有効化

        # スコープ設定
        if "--scope" in command:
            parts = command.split("--scope")
            if len(parts) > 1:
                scope = parts[1].strip().split()[0]
                if scope in ["file", "module", "project", "system"]:
                    flags.scope = scope

        # フォーカス設定
        if "--focus" in command:
            parts = command.split("--focus")
            if len(parts) > 1:
                focus = parts[1].strip().split()[0]
                if focus in [
                    "performance",
                    "security",
                    "quality",
                    "architecture",
                    "accessibility",
                    "testing",
                ]:
                    flags.focus = focus

        self.flags = flags
        self.stats["flags_applied"] += 1

        return flags

    def detect_mode(self, input_text: str) -> ExecutionMode:
        """入力テキストから適切なモードを検出"""
        text_lower = input_text.lower()

        # ブレインストーミングモード
        brainstorm_keywords = ["たぶん", "考えている", "確信がない", "何か作りたい", "探索", "議論"]
        if any(keyword in text_lower for keyword in brainstorm_keywords) or self.flags.brainstorm:
            return ExecutionMode.BRAINSTORM

        # 内省モード
        introspect_keywords = ["分析して", "振り返って", "なぜ", "推論を", "エラー回復"]
        if any(keyword in text_lower for keyword in introspect_keywords) or self.flags.introspect:
            return ExecutionMode.INTROSPECT

        # タスク管理モード
        if self.flags.task_manage or self._needs_task_management(input_text):
            return ExecutionMode.TASK_MANAGE

        # オーケストレーションモード
        if self.flags.orchestrate or self._needs_orchestration(input_text):
            return ExecutionMode.ORCHESTRATE

        # トークン効率モード
        if self.flags.token_efficient or self.flags.ultracompressed:
            return ExecutionMode.TOKEN_EFFICIENT

        return ExecutionMode.STANDARD

    def _needs_task_management(self, input_text: str) -> bool:
        """タスク管理が必要かチェック"""
        # 複数ステップの操作
        steps = input_text.count("そして") + input_text.count("次に") + input_text.count("その後")
        if steps > 2:
            return True

        # 複数ファイル/ディレクトリ
        files = input_text.count("ファイル") + input_text.count(".py") + input_text.count(".js")
        dirs = input_text.count("ディレクトリ") + input_text.count("フォルダ")
        if dirs > 2 or files > 3:
            return True

        return False

    def _needs_orchestration(self, input_text: str) -> bool:
        """オーケストレーションが必要かチェック"""
        # パフォーマンス関連
        if "パフォーマンス" in input_text or "高速" in input_text:
            return True

        # 並列実行の機会
        if "並列" in input_text or "同時" in input_text:
            return True

        # リソース使用率チェック
        import psutil

        if psutil.cpu_percent() > 75 or psutil.virtual_memory().percent > 75:
            return True

        return False

    def get_mcp_servers(self) -> list[str]:
        """有効なMCPサーバーリストを取得"""
        servers = []

        if self.flags.no_mcp:
            return []

        if self.flags.all_mcp:
            return [
                "serena",
                "github",
                "context7",
                "brave-search",
                "playwright",
                "firecrawl",
                "memory",
                "sequential-thinking",
            ]

        # 個別フラグチェック
        if self.flags.serena:
            servers.append("serena")
        if self.flags.context7:
            servers.append("context7")
        if self.flags.sequential:
            servers.append("sequential-thinking")
        if self.flags.playwright:
            servers.append("playwright")

        # モードベースの追加
        if self.current_mode == ExecutionMode.ORCHESTRATE:
            servers.extend(["serena", "memory"])

        if self.current_mode == ExecutionMode.TASK_MANAGE:
            servers.extend(["memory", "sequential-thinking"])

        # 重複削除
        return list(set(servers))

    def apply_mode(self, mode: ExecutionMode) -> dict[str, Any]:
        """モードを適用して設定を返す"""
        self.current_mode = mode
        self.stats["mode_switches"] += 1

        config = {"mode": mode.value, "mcp_servers": self.get_mcp_servers(), "settings": {}}

        if mode == ExecutionMode.BRAINSTORM:
            config["settings"] = {"interactive": True, "questions": True, "discovery": True}

        elif mode == ExecutionMode.INTROSPECT:
            config["settings"] = {
                "transparency": True,
                "markers": ["🤔", "🎯", "⚡", "📊", "💡"],
                "pattern_detection": True,
            }

        elif mode == ExecutionMode.TASK_MANAGE:
            config["settings"] = {
                "hierarchy": True,
                "memory": True,
                "todowrite": True,
                "checkpoints": True,
            }

        elif mode == ExecutionMode.ORCHESTRATE:
            config["settings"] = {
                "parallel": True,
                "optimization": True,
                "resource_aware": True,
                "concurrency": self.flags.concurrency,
            }

        elif mode == ExecutionMode.TOKEN_EFFICIENT:
            config["settings"] = {
                "compressed": True,
                "symbols": True,
                "abbreviations": True,
                "token_reduction": "30-50%",
            }

        logger.info(f"Applied mode: {mode.value}")
        return config

    async def optimize_for_task(self, task: str) -> dict[str, Any]:
        """タスクに対して最適化"""
        # フラグを解析
        self.parse_flags(task)

        # モードを検出
        mode = self.detect_mode(task)

        # モードを適用
        config = self.apply_mode(mode)

        # 分析深度を設定
        if self.flags.ultrathink:
            self.analysis_depth = AnalysisDepth.ULTRA
            config["analysis_depth"] = "ultra"
            config["max_tokens"] = 32000
        elif self.flags.think_hard:
            self.analysis_depth = AnalysisDepth.DEEP
            config["analysis_depth"] = "deep"
            config["max_tokens"] = 10000
        elif self.flags.think:
            self.analysis_depth = AnalysisDepth.STANDARD
            config["analysis_depth"] = "standard"
            config["max_tokens"] = 4000

        # パフォーマンス設定
        if self.flags.safe_mode:
            config["safety"] = "maximum"
            config["validation"] = True
            config["conservative"] = True

        if self.flags.validate:
            config["pre_validation"] = True
            config["risk_assessment"] = True

        # 委譲設定
        if self.flags.delegate:
            config["delegation"] = {"enabled": True, "mode": self.flags.delegate, "parallel": True}

        # フォーカス設定
        if self.flags.focus:
            config["focus_area"] = self.flags.focus

        # キャッシュに保存
        await self.cache_manager.set(f"superclaude_config_{hash(task)}", config, ttl=3600)

        return config

    def get_symbols(self) -> dict[str, str]:
        """トークン効率モードのシンボルを取得"""
        if not self.flags.token_efficient:
            return {}

        return {
            # 論理フロー
            "leads_to": "→",
            "transforms": "⇒",
            "rollback": "←",
            "bidirectional": "⇄",
            "and": "&",
            "or": "|",
            "define": ":",
            "sequence": "»",
            "therefore": "∴",
            "because": "∵",
            # ステータス
            "completed": "✅",
            "failed": "❌",
            "warning": "⚠️",
            "in_progress": "🔄",
            "pending": "⏳",
            "critical": "🚨",
            # 技術ドメイン
            "performance": "⚡",
            "analysis": "🔍",
            "config": "🔧",
            "security": "🛡️",
            "deployment": "📦",
            "design": "🎨",
            "architecture": "🏗️",
        }

    async def write_memory(self, key: str, value: Any) -> None:
        """メモリに書き込み"""
        self.memory[key] = value
        await self.cache_manager.set(f"superclaude_memory_{key}", value, ttl=86400)
        logger.debug(f"Memory written: {key}")

    async def read_memory(self, key: str) -> Any:
        """メモリから読み取り"""
        if key in self.memory:
            return self.memory[key]

        cached = await self.cache_manager.get(f"superclaude_memory_{key}")
        if cached:
            self.memory[key] = cached
            return cached

        return None

    async def list_memories(self) -> list[str]:
        """メモリキーのリストを取得"""
        return list(self.memory.keys())

    def get_status(self) -> dict[str, Any]:
        """フレームワークステータスを取得"""
        return {
            "current_mode": self.current_mode.value,
            "analysis_depth": self.analysis_depth.value,
            "flags": {
                "brainstorm": self.flags.brainstorm,
                "introspect": self.flags.introspect,
                "task_manage": self.flags.task_manage,
                "orchestrate": self.flags.orchestrate,
                "token_efficient": self.flags.token_efficient,
                "safe_mode": self.flags.safe_mode,
            },
            "mcp_servers": self.get_mcp_servers(),
            "memory_keys": len(self.memory),
            "stats": self.stats,
        }


# シングルトンインスタンス
_framework: SuperClaudeFramework | None = None


def get_superclaude_framework() -> SuperClaudeFramework:
    """SuperClaudeフレームワークのシングルトンを取得"""
    global _framework
    if _framework is None:
        _framework = SuperClaudeFramework()
    return _framework


async def main() -> None:
    """テスト実行"""
    framework = get_superclaude_framework()

    # テストコマンド
    test_commands = [
        "プロジェクトを分析して --ultrathink",
        "認証システムを作りたいが何から始めればいいか分からない --brainstorm",
        "パフォーマンスを最適化して --orchestrate --concurrency 10",
        "複雑なタスクを管理 --task-manage --delegate auto",
        "エラーを分析して原因を教えて --introspect",
        "簡潔に説明して --uc --token-efficient",
    ]

    for cmd in test_commands:
        print(f"\n{'='*60}")
        print(f"Command: {cmd}")
        config = await framework.optimize_for_task(cmd)
        print(f"Mode: {config['mode']}")
        print(f"MCP Servers: {config['mcp_servers']}")
        print(f"Settings: {config.get('settings', {})}")

    # ステータス表示
    print(f"\n{'='*60}")
    print("Framework Status:")
    print(json.dumps(framework.get_status(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())

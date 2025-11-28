"""
Programmatic Tool Calling Implementation

コード実行環境でのツール呼び出しによる効率化機能。

特徴:
- コードベースのツールオーケストレーション
- 37%のトークン消費削減
- 19+回の推論パスを削減（20+ツールワークフロー時）
- 並列処理とバッチ処理のサポート

Usage:
    from src.advanced_tool_use import ProgrammaticToolCaller, CodeExecutionContainer

    caller = ProgrammaticToolCaller()

    # コード実行ツールの取得
    code_exec_tool = caller.get_code_execution_tool()

    # プログラマティック呼び出し用ツールの作成
    tool = caller.create_programmatic_tool(
        name="query_database",
        description="Execute SQL queries",
        input_schema={...}
    )
"""

from __future__ import annotations

import asyncio
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

BETA_HEADER = "advanced-tool-use-2025-11-20"
CODE_EXECUTION_TYPE = "code_execution_20250825"


class CallerType(Enum):
    """ツール呼び出し元タイプ"""
    DIRECT = "direct"
    CODE_EXECUTION = "code_execution_20250825"


@dataclass
class CodeExecutionContainer:
    """
    コード実行コンテナ管理

    コンテナのライフサイクル:
    - 新規コンテナはセッションごとに作成
    - 約4.5分の非アクティブ時間後に期限切れ
    - container IDを渡して状態を維持
    """

    container_id: str | None = None
    created_at: float | None = None
    last_activity: float | None = None
    timeout_seconds: float = 270.0  # 4.5分

    def is_expired(self) -> bool:
        """コンテナが期限切れかどうかを確認"""
        if not self.last_activity:
            return True
        elapsed = time.time() - self.last_activity
        return elapsed > self.timeout_seconds

    def update_activity(self) -> None:
        """アクティビティタイムスタンプを更新"""
        self.last_activity = time.time()

    def set_container_id(self, container_id: str) -> None:
        """コンテナIDを設定"""
        self.container_id = container_id
        self.created_at = time.time()
        self.last_activity = time.time()


@dataclass
class ToolUseBlock:
    """ツール使用ブロック"""
    type: str = "tool_use"
    id: str = ""
    name: str = ""
    input: dict[str, Any] = field(default_factory=dict)
    caller: dict[str, str] | None = None

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        result = {
            "type": self.type,
            "id": self.id,
            "name": self.name,
            "input": self.input,
        }
        if self.caller:
            result["caller"] = self.caller
        return result


@dataclass
class ToolResultBlock:
    """ツール結果ブロック"""
    type: str = "tool_result"
    tool_use_id: str = ""
    content: str | list[Any] = ""

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "type": self.type,
            "tool_use_id": self.tool_use_id,
            "content": self.content,
        }


@dataclass
class CodeExecutionResult:
    """コード実行結果"""
    stdout: str = ""
    stderr: str = ""
    return_code: int = 0

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "type": "code_execution_result",
            "stdout": self.stdout,
            "stderr": self.stderr,
            "return_code": self.return_code,
        }


@dataclass
class ProgrammaticToolCaller:
    """
    Programmatic Tool Calling管理クラス

    コード実行環境を通じてツールを呼び出すことで、
    API往復を削減し、トークン消費を最適化します。

    効果:
    - 37%のトークン削減（43,588 → 27,297トークン）
    - 精度向上: 知識検索 25.6% → 28.5%, GIA 46.5% → 51.2%
    """

    container: CodeExecutionContainer = field(default_factory=CodeExecutionContainer)
    programmatic_tools: list[dict[str, Any]] = field(default_factory=list)

    def get_code_execution_tool(self) -> dict[str, Any]:
        """
        コード実行ツールの定義を取得

        Returns:
            API用のツール定義
        """
        return {
            "type": CODE_EXECUTION_TYPE,
            "name": "code_execution",
        }

    def create_programmatic_tool(
        self,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        allow_direct: bool = False,
    ) -> dict[str, Any]:
        """
        プログラマティック呼び出し用のツールを作成

        Args:
            name: ツール名
            description: ツールの説明
            input_schema: 入力スキーマ
            allow_direct: 直接呼び出しも許可するか

        Returns:
            API用のツール定義
        """
        allowed_callers = [CallerType.CODE_EXECUTION.value]
        if allow_direct:
            allowed_callers.insert(0, CallerType.DIRECT.value)

        tool = {
            "name": name,
            "description": description,
            "input_schema": input_schema,
            "allowed_callers": allowed_callers,
        }

        self.programmatic_tools.append(tool)
        return tool

    def get_tools_for_api(self) -> list[dict[str, Any]]:
        """
        API呼び出し用のツールリストを生成

        Returns:
            code execution toolとプログラマティックツールを含むリスト
        """
        tools = [self.get_code_execution_tool()]
        tools.extend(self.programmatic_tools)
        return tools

    def parse_tool_use_response(
        self,
        response_content: list[dict[str, Any]],
    ) -> list[ToolUseBlock]:
        """
        レスポンスからツール使用ブロックを抽出

        Args:
            response_content: APIレスポンスのcontent

        Returns:
            ToolUseBlockのリスト
        """
        tool_uses = []
        for block in response_content:
            if block.get("type") == "tool_use":
                tool_use = ToolUseBlock(
                    id=block.get("id", ""),
                    name=block.get("name", ""),
                    input=block.get("input", {}),
                    caller=block.get("caller"),
                )
                tool_uses.append(tool_use)
        return tool_uses

    def create_tool_result_message(
        self,
        tool_results: list[ToolResultBlock],
    ) -> dict[str, Any]:
        """
        ツール結果メッセージを作成

        注意: プログラマティック呼び出しへの応答には
        tool_resultブロックのみを含め、テキストは含めない

        Args:
            tool_results: ToolResultBlockのリスト

        Returns:
            APIメッセージ
        """
        return {
            "role": "user",
            "content": [result.to_dict() for result in tool_results],
        }

    def create_code_execution_result(
        self,
        tool_use_id: str,
        result: CodeExecutionResult,
    ) -> dict[str, Any]:
        """
        コード実行結果を作成

        Args:
            tool_use_id: ツール使用ID
            result: 実行結果

        Returns:
            code_execution_tool_result辞書
        """
        return {
            "type": "code_execution_tool_result",
            "tool_use_id": tool_use_id,
            "content": result.to_dict(),
        }

    def is_programmatic_call(self, tool_use: ToolUseBlock) -> bool:
        """
        プログラマティック呼び出しかどうかを判定

        Args:
            tool_use: ツール使用ブロック

        Returns:
            プログラマティック呼び出しの場合True
        """
        if tool_use.caller:
            return tool_use.caller.get("type") == CODE_EXECUTION_TYPE
        return False

    def get_beta_headers(self) -> dict[str, str]:
        """
        必要なベータヘッダーを取得

        Returns:
            ヘッダー辞書
        """
        return {"anthropic-beta": BETA_HEADER}

    def estimate_token_savings(
        self,
        tool_calls: int,
        avg_result_tokens: int = 500,
    ) -> dict[str, Any]:
        """
        トークン節約量を推定

        プログラマティック呼び出しでは、ツール結果がClaudeのコンテキストに
        追加されず、最終的なコード出力のみが含まれます。

        Args:
            tool_calls: ツール呼び出し回数
            avg_result_tokens: 結果あたりの平均トークン数

        Returns:
            節約量の統計
        """
        # 従来方式: 各ツール結果がコンテキストに追加
        traditional_tokens = tool_calls * avg_result_tokens

        # プログラマティック: 最終出力のみ
        # 平均的なコード出力は結果の合計よりはるかに少ない
        programmatic_tokens = min(1000, tool_calls * 50)

        saved_tokens = traditional_tokens - programmatic_tokens
        reduction_percent = (saved_tokens / traditional_tokens * 100) if traditional_tokens > 0 else 0

        return {
            "traditional_tokens": traditional_tokens,
            "programmatic_tokens": programmatic_tokens,
            "saved_tokens": saved_tokens,
            "reduction_percent": round(reduction_percent, 1),
            "tool_calls": tool_calls,
            "inference_passes_saved": tool_calls - 1,  # 1回のコード実行で済む
        }


def create_programmatic_api_request(
    model: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    max_tokens: int = 4096,
    container_id: str | None = None,
) -> dict[str, Any]:
    """
    Programmatic Tool Calling用のAPIリクエストを構築

    Args:
        model: モデル名
        messages: メッセージリスト
        tools: ツールリスト
        max_tokens: 最大トークン数
        container_id: 既存コンテナID（状態を維持する場合）

    Returns:
        APIリクエスト辞書
    """
    request = {
        "model": model,
        "betas": [BETA_HEADER],
        "max_tokens": max_tokens,
        "messages": messages,
        "tools": tools,
    }

    if container_id:
        request["container"] = container_id

    return request


# プログラマティック呼び出しに適したパターン例
BATCH_PROCESSING_EXAMPLE = '''
# バッチ処理パターン
regions = ["West", "East", "Central"]
results = {}
for region in regions:
    data = await query_database(f"SELECT * FROM sales WHERE region='{region}'")
    results[region] = sum(row["revenue"] for row in data)
print(json.dumps(results))
'''

EARLY_TERMINATION_EXAMPLE = '''
# 早期終了パターン
for endpoint in ["us-east", "eu-west", "ap-northeast"]:
    status = await check_health(endpoint)
    if status == "healthy":
        print(f"Found healthy endpoint: {endpoint}")
        break
else:
    print("No healthy endpoints found")
'''

DATA_FILTERING_EXAMPLE = '''
# データフィルタリングパターン
logs = await fetch_logs(server_id)
errors = [log for log in logs if "ERROR" in log]
print(f"Found {len(errors)} errors")
# Claudeは全ログではなく、エラーサマリーのみを受け取る
'''

PARALLEL_PROCESSING_EXAMPLE = '''
# 並列処理パターン
import asyncio

team = await get_team_members("engineering")
levels = list(set(m["level"] for m in team))
budget_results = await asyncio.gather(*[
    get_budget_by_level(level) for level in levels
])
total_budget = sum(budget_results)
print(f"Total budget: {total_budget}")
'''


# 使用例のツール定義
EXAMPLE_PROGRAMMATIC_TOOLS = [
    {
        "name": "query_database",
        "description": "Execute SQL queries. Returns JSON objects.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "SQL query to execute"},
            },
            "required": ["sql"],
        },
        "allowed_callers": [CODE_EXECUTION_TYPE],
    },
    {
        "name": "check_health",
        "description": "Check health status of an endpoint",
        "input_schema": {
            "type": "object",
            "properties": {
                "endpoint": {"type": "string"},
            },
            "required": ["endpoint"],
        },
        "allowed_callers": [CODE_EXECUTION_TYPE],
    },
    {
        "name": "fetch_logs",
        "description": "Fetch logs from a server",
        "input_schema": {
            "type": "object",
            "properties": {
                "server_id": {"type": "string"},
                "limit": {"type": "integer", "default": 1000},
            },
            "required": ["server_id"],
        },
        "allowed_callers": [CODE_EXECUTION_TYPE],
    },
    {
        "name": "get_team_members",
        "description": "Get team members for a department",
        "input_schema": {
            "type": "object",
            "properties": {
                "department": {"type": "string"},
            },
            "required": ["department"],
        },
        "allowed_callers": [CODE_EXECUTION_TYPE],
    },
    {
        "name": "get_budget_by_level",
        "description": "Get budget allocation for a level",
        "input_schema": {
            "type": "object",
            "properties": {
                "level": {"type": "string"},
            },
            "required": ["level"],
        },
        "allowed_callers": [CODE_EXECUTION_TYPE],
    },
]

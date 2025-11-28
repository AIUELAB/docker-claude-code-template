"""
Tool Search Tool Implementation

コンテキストウィンドウを85%削減する動的ツール検索機能。

特徴:
- defer_loading: trueでツールをオンデマンドロード
- RegexパターンまたはBM25自然言語検索
- 最大10,000ツールのカタログをサポート
- 3-5件の最も関連性の高いツールを返す

Usage:
    from src.advanced_tool_use import ToolSearchManager, create_deferred_tool

    manager = ToolSearchManager()

    # ツール検索ツールの取得
    search_tool = manager.get_search_tool(variant="regex")

    # 遅延読み込みツールの作成
    deferred_tool = create_deferred_tool(
        name="get_weather",
        description="Get current weather for a location",
        input_schema={...}
    )
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

BETA_HEADER = "advanced-tool-use-2025-11-20"
MCP_BETA_HEADER = "mcp-client-2025-11-20"


class SearchVariant(Enum):
    """ツール検索のバリエーション"""
    REGEX = "tool_search_tool_regex_20251119"
    BM25 = "tool_search_tool_bm25_20251119"


@dataclass
class ToolDefinition:
    """ツール定義"""
    name: str
    description: str
    input_schema: dict[str, Any]
    defer_loading: bool = False
    allowed_callers: list[str] | None = None
    input_examples: list[dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        """API用の辞書形式に変換"""
        result = {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }
        if self.defer_loading:
            result["defer_loading"] = True
        if self.allowed_callers:
            result["allowed_callers"] = self.allowed_callers
        if self.input_examples:
            result["input_examples"] = self.input_examples
        return result


@dataclass
class ToolSearchResult:
    """ツール検索結果"""
    tool_name: str
    relevance_score: float
    matched_fields: list[str]


@dataclass
class ToolSearchManager:
    """
    Tool Search Tool管理クラス

    コンテキストウィンドウの使用量を大幅に削減しながら、
    大規模なツールライブラリへのアクセスを維持します。

    効果:
    - 85%のコンテキスト削減（77K → 8.7Kトークン）
    - 精度向上: Opus 4 49% → 74%, Opus 4.5 79.5% → 88.1%
    """

    variant: SearchVariant = SearchVariant.REGEX
    always_loaded_tools: list[str] = field(default_factory=list)
    deferred_tools: list[ToolDefinition] = field(default_factory=list)
    max_tools: int = 10000
    max_query_length: int = 200

    def get_search_tool(self, variant: str | None = None) -> dict[str, Any]:
        """
        ツール検索ツールの定義を取得

        Args:
            variant: "regex" または "bm25"

        Returns:
            API用のツール定義
        """
        search_variant = SearchVariant.REGEX
        if variant:
            variant_lower = variant.lower()
            if variant_lower == "bm25":
                search_variant = SearchVariant.BM25
            elif variant_lower == "regex":
                search_variant = SearchVariant.REGEX

        return {
            "type": search_variant.value,
            "name": f"tool_search_tool_{variant_lower if variant else 'regex'}",
        }

    def add_deferred_tool(self, tool: ToolDefinition) -> None:
        """遅延読み込みツールを追加"""
        if len(self.deferred_tools) >= self.max_tools:
            raise ValueError(f"Maximum tool limit ({self.max_tools}) reached")
        tool.defer_loading = True
        self.deferred_tools.append(tool)

    def add_always_loaded_tool(self, tool_name: str) -> None:
        """常時ロードツールを追加（3-5個推奨）"""
        if len(self.always_loaded_tools) >= 5:
            print("Warning: More than 5 always-loaded tools may reduce efficiency")
        self.always_loaded_tools.append(tool_name)

    def get_tools_for_api(
        self,
        all_tools: list[ToolDefinition],
    ) -> list[dict[str, Any]]:
        """
        API呼び出し用のツールリストを生成

        Args:
            all_tools: すべてのツール定義

        Returns:
            search toolと遅延/非遅延ツールを含むリスト
        """
        tools: list[dict[str, Any]] = []

        # 検索ツールを追加
        tools.append(self.get_search_tool())

        # ツールを追加（常時ロードは defer_loading=False）
        for tool in all_tools:
            tool_dict = tool.to_dict()
            if tool.name not in self.always_loaded_tools:
                tool_dict["defer_loading"] = True
            tools.append(tool_dict)

        return tools

    def get_mcp_toolset_config(
        self,
        mcp_server_name: str,
        always_loaded_tools: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        MCP統合用の設定を生成

        Args:
            mcp_server_name: MCPサーバー名
            always_loaded_tools: 常時ロードするツール名のリスト

        Returns:
            MCP toolset設定
        """
        configs = {}
        if always_loaded_tools:
            for tool_name in always_loaded_tools:
                configs[tool_name] = {"defer_loading": False}

        return {
            "type": "mcp_toolset",
            "mcp_server_name": mcp_server_name,
            "default_config": {"defer_loading": True},
            "configs": configs,
        }

    def validate_regex_query(self, query: str) -> tuple[bool, str | None]:
        """
        正規表現クエリの検証

        Args:
            query: 検索クエリ

        Returns:
            (valid, error_message)
        """
        if len(query) > self.max_query_length:
            return False, f"Query exceeds maximum length ({self.max_query_length})"

        try:
            re.compile(query)
            return True, None
        except re.error as e:
            return False, f"Invalid regex pattern: {e}"

    def get_beta_headers(self, include_mcp: bool = False) -> dict[str, str]:
        """
        必要なベータヘッダーを取得

        Args:
            include_mcp: MCPクライアントヘッダーを含めるか

        Returns:
            ヘッダー辞書
        """
        headers = [BETA_HEADER]
        if include_mcp:
            headers.append(MCP_BETA_HEADER)
        return {"anthropic-beta": ",".join(headers)}

    def estimate_token_savings(
        self,
        total_tools: int,
        tokens_per_tool: int = 200,
    ) -> dict[str, Any]:
        """
        トークン節約量を推定

        Args:
            total_tools: 総ツール数
            tokens_per_tool: ツールあたりの平均トークン数

        Returns:
            節約量の統計
        """
        traditional_tokens = total_tools * tokens_per_tool
        # 検索ツール + 常時ロードツール（3-5個）
        search_tool_tokens = 500
        always_loaded_tokens = min(len(self.always_loaded_tools), 5) * tokens_per_tool
        optimized_tokens = search_tool_tokens + always_loaded_tokens

        saved_tokens = traditional_tokens - optimized_tokens
        reduction_percent = (saved_tokens / traditional_tokens * 100) if traditional_tokens > 0 else 0

        return {
            "traditional_tokens": traditional_tokens,
            "optimized_tokens": optimized_tokens,
            "saved_tokens": saved_tokens,
            "reduction_percent": round(reduction_percent, 1),
            "total_tools": total_tools,
            "always_loaded_count": len(self.always_loaded_tools),
        }


def create_deferred_tool(
    name: str,
    description: str,
    input_schema: dict[str, Any],
    allowed_callers: list[str] | None = None,
    input_examples: list[dict[str, Any]] | None = None,
) -> ToolDefinition:
    """
    遅延読み込みツールを作成するヘルパー関数

    Args:
        name: ツール名
        description: ツールの説明
        input_schema: 入力スキーマ
        allowed_callers: 許可された呼び出し元
        input_examples: 使用例

    Returns:
        ToolDefinition インスタンス

    Example:
        tool = create_deferred_tool(
            name="get_weather",
            description="Get current weather for a location",
            input_schema={
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}
                },
                "required": ["location"]
            }
        )
    """
    return ToolDefinition(
        name=name,
        description=description,
        input_schema=input_schema,
        defer_loading=True,
        allowed_callers=allowed_callers,
        input_examples=input_examples,
    )


def create_tool_search_api_request(
    model: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    max_tokens: int = 4096,
    include_mcp: bool = False,
    mcp_servers: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Tool Search Tool用のAPI リクエストを構築

    Args:
        model: モデル名
        messages: メッセージリスト
        tools: ツールリスト（search tool含む）
        max_tokens: 最大トークン数
        include_mcp: MCP統合を含めるか
        mcp_servers: MCPサーバー設定

    Returns:
        API リクエスト辞書
    """
    betas = [BETA_HEADER]
    if include_mcp:
        betas.append(MCP_BETA_HEADER)

    request = {
        "model": model,
        "betas": betas,
        "max_tokens": max_tokens,
        "messages": messages,
        "tools": tools,
    }

    if mcp_servers:
        request["mcp_servers"] = mcp_servers

    return request


# 使用例
EXAMPLE_TOOLS = [
    create_deferred_tool(
        name="get_weather",
        description="Get current weather for a location",
        input_schema={
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "City name or coordinates"},
                "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
            },
            "required": ["location"],
        },
    ),
    create_deferred_tool(
        name="search_database",
        description="Search records in the database",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "table": {"type": "string"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["query", "table"],
        },
    ),
    create_deferred_tool(
        name="send_email",
        description="Send an email to a recipient",
        input_schema={
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "subject", "body"],
        },
    ),
]

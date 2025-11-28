"""
Advanced Tool Client

3つの高度ツール使用機能を統合したクライアント:
- Tool Search Tool (85% コンテキスト削減)
- Programmatic Tool Calling (37% トークン削減)
- Tool Use Examples (72% → 90% 精度向上)

Usage:
    from src.advanced_tool_use import AdvancedToolClient

    # クライアント初期化
    client = AdvancedToolClient(api_key="your-api-key")

    # ツール検索を有効化
    client.enable_tool_search(
        always_loaded=["get_weather", "search_database"],
        variant="regex"
    )

    # プログラマティック呼び出しを有効化
    client.enable_programmatic_calling()

    # ツールを追加
    client.add_tool(
        name="query_database",
        description="Execute SQL queries",
        input_schema={...},
        examples=[{"sql": "SELECT * FROM users"}],
        defer_loading=True,
        programmatic=True
    )

    # API呼び出し
    response = await client.create_message(
        messages=[{"role": "user", "content": "Query the sales data"}]
    )
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False

from .tool_search import ToolSearchManager, SearchVariant, ToolDefinition
from .programmatic_calling import (
    ProgrammaticToolCaller,
    CodeExecutionContainer,
    CODE_EXECUTION_TYPE,
)
from .tool_examples import ToolExamplesManager, ToolWithExamples


BETA_HEADER = "advanced-tool-use-2025-11-20"
MCP_BETA_HEADER = "mcp-client-2025-11-20"


@dataclass
class AdvancedToolConfig:
    """高度ツール使用の設定"""

    # Tool Search
    tool_search_enabled: bool = False
    tool_search_variant: str = "regex"
    always_loaded_tools: list[str] = field(default_factory=list)

    # Programmatic Calling
    programmatic_enabled: bool = False
    container_id: str | None = None

    # MCP Integration
    mcp_enabled: bool = False
    mcp_servers: list[dict[str, Any]] = field(default_factory=list)

    # General
    model: str = "claude-sonnet-4-5-20250929"
    max_tokens: int = 4096

    def to_dict(self) -> dict[str, Any]:
        """辞書形式に変換"""
        return {
            "tool_search": {
                "enabled": self.tool_search_enabled,
                "variant": self.tool_search_variant,
                "always_loaded_tools": self.always_loaded_tools,
            },
            "programmatic_calling": {
                "enabled": self.programmatic_enabled,
                "container_id": self.container_id,
            },
            "mcp": {
                "enabled": self.mcp_enabled,
                "servers": self.mcp_servers,
            },
            "model": self.model,
            "max_tokens": self.max_tokens,
        }


@dataclass
class AdvancedTool:
    """統合ツール定義"""

    name: str
    description: str
    input_schema: dict[str, Any]
    examples: list[dict[str, Any]] | None = None
    defer_loading: bool = False
    programmatic: bool = False
    allow_direct: bool = True

    def to_api_dict(self) -> dict[str, Any]:
        """API用の辞書形式に変換"""
        result = {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }

        if self.examples:
            result["input_examples"] = self.examples

        if self.defer_loading:
            result["defer_loading"] = True

        if self.programmatic:
            callers = [CODE_EXECUTION_TYPE]
            if self.allow_direct:
                callers.insert(0, "direct")
            result["allowed_callers"] = callers

        return result


class AdvancedToolClient:
    """
    高度ツール使用統合クライアント

    3つの機能を組み合わせて最適化:
    1. Tool Search: 大規模ツールライブラリの効率的な検索
    2. Programmatic Calling: コード実行によるツールオーケストレーション
    3. Tool Examples: 使用例による精度向上

    統合効果:
    - コンテキスト使用量: 最大85%削減
    - トークン消費: 37%削減
    - 精度: 72% → 90%
    """

    def __init__(
        self,
        api_key: str | None = None,
        config: AdvancedToolConfig | None = None,
    ):
        """
        クライアントを初期化

        Args:
            api_key: Anthropic APIキー（環境変数から取得も可）
            config: 設定オブジェクト
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.config = config or AdvancedToolConfig()
        self.tools: list[AdvancedTool] = []

        # 内部マネージャー
        self._search_manager = ToolSearchManager()
        self._programmatic_caller = ProgrammaticToolCaller()
        self._examples_manager = ToolExamplesManager()

        # Anthropicクライアント
        self._client = None
        if HAS_ANTHROPIC and self.api_key:
            self._client = anthropic.Anthropic(api_key=self.api_key)

    def enable_tool_search(
        self,
        always_loaded: list[str] | None = None,
        variant: str = "regex",
    ) -> "AdvancedToolClient":
        """
        Tool Search Toolを有効化

        Args:
            always_loaded: 常時ロードするツール名（3-5個推奨）
            variant: 検索バリエーション（"regex" or "bm25"）

        Returns:
            self（メソッドチェーン用）
        """
        self.config.tool_search_enabled = True
        self.config.tool_search_variant = variant
        self.config.always_loaded_tools = always_loaded or []

        self._search_manager.always_loaded_tools = self.config.always_loaded_tools
        self._search_manager.variant = (
            SearchVariant.BM25 if variant == "bm25" else SearchVariant.REGEX
        )

        return self

    def enable_programmatic_calling(
        self,
        container_id: str | None = None,
    ) -> "AdvancedToolClient":
        """
        Programmatic Tool Callingを有効化

        Args:
            container_id: 既存コンテナID（状態を維持する場合）

        Returns:
            self（メソッドチェーン用）
        """
        self.config.programmatic_enabled = True
        self.config.container_id = container_id

        if container_id:
            self._programmatic_caller.container.set_container_id(container_id)

        return self

    def enable_mcp(
        self,
        servers: list[dict[str, Any]],
    ) -> "AdvancedToolClient":
        """
        MCP統合を有効化

        Args:
            servers: MCPサーバー設定リスト

        Returns:
            self（メソッドチェーン用）
        """
        self.config.mcp_enabled = True
        self.config.mcp_servers = servers
        return self

    def add_tool(
        self,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        examples: list[dict[str, Any]] | None = None,
        defer_loading: bool = False,
        programmatic: bool = False,
        allow_direct: bool = True,
    ) -> "AdvancedToolClient":
        """
        ツールを追加

        Args:
            name: ツール名
            description: ツールの説明
            input_schema: 入力スキーマ
            examples: 使用例（1-5個推奨）
            defer_loading: 遅延読み込みを有効化
            programmatic: プログラマティック呼び出し専用
            allow_direct: 直接呼び出しも許可（programmatic=True時）

        Returns:
            self（メソッドチェーン用）
        """
        tool = AdvancedTool(
            name=name,
            description=description,
            input_schema=input_schema,
            examples=examples,
            defer_loading=defer_loading,
            programmatic=programmatic,
            allow_direct=allow_direct,
        )
        self.tools.append(tool)
        return self

    def add_tools_from_list(
        self,
        tools: list[dict[str, Any]],
    ) -> "AdvancedToolClient":
        """
        辞書形式のツールリストから追加

        Args:
            tools: ツール定義のリスト

        Returns:
            self（メソッドチェーン用）
        """
        for tool_dict in tools:
            self.add_tool(
                name=tool_dict["name"],
                description=tool_dict.get("description", ""),
                input_schema=tool_dict.get("input_schema", {}),
                examples=tool_dict.get("input_examples"),
                defer_loading=tool_dict.get("defer_loading", False),
                programmatic="allowed_callers" in tool_dict
                and CODE_EXECUTION_TYPE in tool_dict.get("allowed_callers", []),
                allow_direct="allowed_callers" not in tool_dict
                or "direct" in tool_dict.get("allowed_callers", []),
            )
        return self

    def get_tools_for_api(self) -> list[dict[str, Any]]:
        """
        API呼び出し用のツールリストを生成

        Returns:
            最適化されたツールリスト
        """
        api_tools: list[dict[str, Any]] = []

        # Tool Search有効時は検索ツールを追加
        if self.config.tool_search_enabled:
            api_tools.append(
                self._search_manager.get_search_tool(self.config.tool_search_variant)
            )

        # Programmatic Calling有効時はコード実行ツールを追加
        if self.config.programmatic_enabled:
            api_tools.append(self._programmatic_caller.get_code_execution_tool())

        # ユーザー定義ツールを追加
        for tool in self.tools:
            tool_dict = tool.to_api_dict()

            # Tool Search有効時、always_loadedでなければdefer_loading
            if self.config.tool_search_enabled:
                if tool.name not in self.config.always_loaded_tools:
                    tool_dict["defer_loading"] = True
                else:
                    tool_dict.pop("defer_loading", None)

            api_tools.append(tool_dict)

        return api_tools

    def get_beta_headers(self) -> list[str]:
        """
        必要なベータヘッダーを取得

        Returns:
            ベータヘッダーのリスト
        """
        headers = [BETA_HEADER]
        if self.config.mcp_enabled:
            headers.append(MCP_BETA_HEADER)
        return headers

    def build_api_request(
        self,
        messages: list[dict[str, Any]],
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """
        APIリクエストを構築

        Args:
            messages: メッセージリスト
            max_tokens: 最大トークン数

        Returns:
            APIリクエスト辞書
        """
        request = {
            "model": self.config.model,
            "betas": self.get_beta_headers(),
            "max_tokens": max_tokens or self.config.max_tokens,
            "messages": messages,
            "tools": self.get_tools_for_api(),
        }

        if self.config.mcp_enabled and self.config.mcp_servers:
            request["mcp_servers"] = self.config.mcp_servers

        if self.config.container_id:
            request["container"] = self.config.container_id

        return request

    async def create_message(
        self,
        messages: list[dict[str, Any]],
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """
        メッセージを作成（APIコール）

        Args:
            messages: メッセージリスト
            max_tokens: 最大トークン数

        Returns:
            APIレスポンス

        Raises:
            RuntimeError: Anthropicクライアントが初期化されていない場合
        """
        if not self._client:
            raise RuntimeError(
                "Anthropic client not initialized. "
                "Install anthropic package and provide API key."
            )

        request = self.build_api_request(messages, max_tokens)

        # beta.messages.createを使用
        response = self._client.beta.messages.create(**request)

        # コンテナIDを保存（Programmatic Calling用）
        if hasattr(response, "container") and response.container:
            self._programmatic_caller.container.set_container_id(response.container)
            self.config.container_id = response.container

        return response

    def estimate_savings(self) -> dict[str, Any]:
        """
        最適化による節約量を推定

        Returns:
            節約量の統計
        """
        total_tools = len(self.tools)

        # Tool Search効果
        search_savings = {}
        if self.config.tool_search_enabled:
            search_savings = self._search_manager.estimate_token_savings(total_tools)

        # Programmatic Calling効果（仮定: 平均10回のツール呼び出し）
        programmatic_savings = {}
        if self.config.programmatic_enabled:
            programmatic_savings = self._programmatic_caller.estimate_token_savings(10)

        # 例付きツールの数
        tools_with_examples = sum(1 for t in self.tools if t.examples)

        return {
            "total_tools": total_tools,
            "tools_with_examples": tools_with_examples,
            "always_loaded_tools": len(self.config.always_loaded_tools),
            "tool_search_savings": search_savings,
            "programmatic_savings": programmatic_savings,
            "features_enabled": {
                "tool_search": self.config.tool_search_enabled,
                "programmatic_calling": self.config.programmatic_enabled,
                "mcp_integration": self.config.mcp_enabled,
            },
        }

    def get_config_json(self) -> str:
        """
        設定をJSON形式で取得

        Returns:
            JSON文字列
        """
        return json.dumps(self.config.to_dict(), indent=2)

    @classmethod
    def from_config_file(
        cls,
        config_path: str,
        api_key: str | None = None,
    ) -> "AdvancedToolClient":
        """
        設定ファイルからクライアントを作成

        Args:
            config_path: 設定ファイルのパス
            api_key: APIキー（オプション）

        Returns:
            AdvancedToolClientインスタンス
        """
        with open(config_path, "r") as f:
            config_dict = json.load(f)

        config = AdvancedToolConfig(
            tool_search_enabled=config_dict.get("tool_search", {}).get("enabled", False),
            tool_search_variant=config_dict.get("tool_search", {}).get("variant", "regex"),
            always_loaded_tools=config_dict.get("tool_search", {}).get(
                "always_loaded_tools", []
            ),
            programmatic_enabled=config_dict.get("programmatic_calling", {}).get(
                "enabled", False
            ),
            mcp_enabled=config_dict.get("mcp", {}).get("enabled", False),
            mcp_servers=config_dict.get("mcp", {}).get("servers", []),
            model=config_dict.get("model", "claude-sonnet-4-5-20250929"),
            max_tokens=config_dict.get("max_tokens", 4096),
        )

        client = cls(api_key=api_key, config=config)

        # ツールを読み込み
        if "tools" in config_dict:
            client.add_tools_from_list(config_dict["tools"])

        return client


# クイックスタート関数
def create_optimized_client(
    api_key: str | None = None,
    enable_search: bool = True,
    enable_programmatic: bool = True,
    always_loaded_tools: list[str] | None = None,
) -> AdvancedToolClient:
    """
    最適化されたクライアントを簡単に作成

    Args:
        api_key: APIキー
        enable_search: Tool Searchを有効化
        enable_programmatic: Programmatic Callingを有効化
        always_loaded_tools: 常時ロードするツール

    Returns:
        設定済みのAdvancedToolClient
    """
    client = AdvancedToolClient(api_key=api_key)

    if enable_search:
        client.enable_tool_search(
            always_loaded=always_loaded_tools or [],
            variant="regex",
        )

    if enable_programmatic:
        client.enable_programmatic_calling()

    return client


# 使用例
USAGE_EXAMPLE = '''
from src.advanced_tool_use import AdvancedToolClient, create_optimized_client

# 方法1: クイックスタート
client = create_optimized_client(
    enable_search=True,
    enable_programmatic=True,
    always_loaded_tools=["search_database", "get_weather"]
)

# ツールを追加
client.add_tool(
    name="query_database",
    description="Execute SQL queries. Returns JSON objects.",
    input_schema={
        "type": "object",
        "properties": {
            "sql": {"type": "string"}
        },
        "required": ["sql"]
    },
    examples=[
        {"sql": "SELECT * FROM users WHERE active = true"},
        {"sql": "SELECT COUNT(*) FROM orders WHERE date > '2025-01-01'"}
    ],
    defer_loading=True,
    programmatic=True
)

# APIリクエストを構築（デバッグ用）
request = client.build_api_request(
    messages=[{"role": "user", "content": "Get all active users"}]
)
print(json.dumps(request, indent=2))

# 節約量を推定
savings = client.estimate_savings()
print(f"Estimated savings: {savings}")

# 方法2: 詳細設定
from src.advanced_tool_use import AdvancedToolClient, AdvancedToolConfig

config = AdvancedToolConfig(
    tool_search_enabled=True,
    tool_search_variant="bm25",
    always_loaded_tools=["frequently_used_tool"],
    programmatic_enabled=True,
    model="claude-opus-4-5-20251101",
    max_tokens=8192
)

client = AdvancedToolClient(config=config)

# 方法3: 設定ファイルから
client = AdvancedToolClient.from_config_file("advanced_tools_config.json")
'''

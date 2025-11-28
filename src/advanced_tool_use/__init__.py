"""
Advanced Tool Use for Claude API

2025年11月リリースのClaude API高度ツール使用機能の統合実装:
- Tool Search Tool: コンテキストウィンドウ85%削減
- Programmatic Tool Calling: コード実行環境でのツール呼び出し
- Tool Use Examples: ツール使用例による精度向上

References:
- https://www.anthropic.com/engineering/advanced-tool-use
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/
"""

from .tool_search import ToolSearchManager, create_deferred_tool
from .programmatic_calling import ProgrammaticToolCaller, CodeExecutionContainer
from .tool_examples import ToolExamplesManager, create_tool_with_examples
from .advanced_tool_client import (
    AdvancedToolClient,
    AdvancedToolConfig,
    AdvancedTool,
    create_optimized_client,
)

__all__ = [
    "ToolSearchManager",
    "create_deferred_tool",
    "ProgrammaticToolCaller",
    "CodeExecutionContainer",
    "ToolExamplesManager",
    "create_tool_with_examples",
    "AdvancedToolClient",
    "AdvancedToolConfig",
    "AdvancedTool",
    "create_optimized_client",
]

__version__ = "1.0.0"
__beta_header__ = "advanced-tool-use-2025-11-20"

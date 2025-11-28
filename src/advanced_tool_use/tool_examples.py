"""
Tool Use Examples Implementation

ツール使用例による精度向上機能。

特徴:
- input_examplesでツールの正しい使用パターンを示す
- 複雑なネスト構造やオプションパラメータの精度向上
- 72% → 90%の精度向上（複雑なパラメータ処理時）
- 1-5個の例を推奨

Usage:
    from src.advanced_tool_use import ToolExamplesManager, create_tool_with_examples

    manager = ToolExamplesManager()

    # 例付きツールの作成
    tool = create_tool_with_examples(
        name="create_ticket",
        description="Create a support ticket",
        input_schema={...},
        examples=[
            {"title": "Login error", "priority": "critical"},
            {"title": "Feature request", "priority": "low"}
        ]
    )
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolExample:
    """ツール使用例"""
    input_values: dict[str, Any]
    description: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """入力値のみを返す（API仕様に準拠）"""
        return self.input_values


@dataclass
class ToolWithExamples:
    """例付きツール定義"""
    name: str
    description: str
    input_schema: dict[str, Any]
    input_examples: list[dict[str, Any]] = field(default_factory=list)
    defer_loading: bool = False
    allowed_callers: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        """API用の辞書形式に変換"""
        result = {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }
        if self.input_examples:
            result["input_examples"] = self.input_examples
        if self.defer_loading:
            result["defer_loading"] = True
        if self.allowed_callers:
            result["allowed_callers"] = self.allowed_callers
        return result


@dataclass
class ToolExamplesManager:
    """
    Tool Use Examples管理クラス

    ツール使用例を提供することで、Claudeがツールを
    正しく使用する精度を向上させます。

    効果:
    - 複雑なパラメータ処理: 72% → 90%
    - ネスト構造の正確な理解
    - ドメイン固有の規約への準拠
    """

    tools: list[ToolWithExamples] = field(default_factory=list)

    def create_tool(
        self,
        name: str,
        description: str,
        input_schema: dict[str, Any],
        examples: list[dict[str, Any]] | None = None,
        defer_loading: bool = False,
        allowed_callers: list[str] | None = None,
    ) -> ToolWithExamples:
        """
        例付きツールを作成

        Args:
            name: ツール名
            description: ツールの説明
            input_schema: 入力スキーマ
            examples: 使用例（1-5個推奨）
            defer_loading: 遅延読み込みを有効化
            allowed_callers: 許可された呼び出し元

        Returns:
            ToolWithExamplesインスタンス
        """
        tool = ToolWithExamples(
            name=name,
            description=description,
            input_schema=input_schema,
            input_examples=examples or [],
            defer_loading=defer_loading,
            allowed_callers=allowed_callers,
        )
        self.tools.append(tool)
        return tool

    def add_example_to_tool(
        self,
        tool_name: str,
        example: dict[str, Any],
    ) -> bool:
        """
        既存のツールに例を追加

        Args:
            tool_name: ツール名
            example: 追加する例

        Returns:
            成功時True
        """
        for tool in self.tools:
            if tool.name == tool_name:
                if len(tool.input_examples) >= 5:
                    print(f"Warning: Tool '{tool_name}' already has 5 examples (recommended max)")
                tool.input_examples.append(example)
                return True
        return False

    def get_tools_for_api(self) -> list[dict[str, Any]]:
        """
        API呼び出し用のツールリストを生成

        Returns:
            ツール定義のリスト
        """
        return [tool.to_dict() for tool in self.tools]

    def validate_example(
        self,
        example: dict[str, Any],
        input_schema: dict[str, Any],
    ) -> tuple[bool, list[str]]:
        """
        例がスキーマに適合するか検証

        Args:
            example: 検証する例
            input_schema: 入力スキーマ

        Returns:
            (valid, errors)
        """
        errors = []
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])

        # 必須フィールドのチェック
        for field in required:
            if field not in example:
                errors.append(f"Missing required field: {field}")

        # 型チェック（基本的な検証）
        for key, value in example.items():
            if key in properties:
                expected_type = properties[key].get("type")
                if expected_type:
                    if not self._check_type(value, expected_type):
                        errors.append(f"Type mismatch for '{key}': expected {expected_type}")
            else:
                # スキーマにないフィールドは警告
                errors.append(f"Unknown field in example: {key}")

        return len(errors) == 0, errors

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """型チェックヘルパー"""
        type_map = {
            "string": str,
            "integer": int,
            "number": (int, float),
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        expected = type_map.get(expected_type)
        if expected:
            return isinstance(value, expected)
        return True  # 不明な型は許可

    def generate_example_patterns(
        self,
        input_schema: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """
        スキーマから例パターンを自動生成

        Args:
            input_schema: 入力スキーマ

        Returns:
            生成された例のリスト（minimal, partial, full）
        """
        examples = []
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])

        # Minimal example: 必須フィールドのみ
        minimal = {}
        for field in required:
            if field in properties:
                minimal[field] = self._generate_sample_value(properties[field])
        if minimal:
            examples.append(minimal)

        # Full example: すべてのフィールド
        full = {}
        for key, prop in properties.items():
            full[key] = self._generate_sample_value(prop)
        if full and full != minimal:
            examples.append(full)

        return examples

    def _generate_sample_value(self, prop: dict[str, Any]) -> Any:
        """プロパティからサンプル値を生成"""
        prop_type = prop.get("type", "string")

        # enumがある場合は最初の値を使用
        if "enum" in prop:
            return prop["enum"][0]

        # デフォルト値がある場合
        if "default" in prop:
            return prop["default"]

        # 型に基づいてサンプル値を生成
        if prop_type == "string":
            return prop.get("example", "example_value")
        elif prop_type == "integer":
            return prop.get("example", 1)
        elif prop_type == "number":
            return prop.get("example", 1.0)
        elif prop_type == "boolean":
            return prop.get("example", True)
        elif prop_type == "array":
            return prop.get("example", [])
        elif prop_type == "object":
            return prop.get("example", {})
        return None


def create_tool_with_examples(
    name: str,
    description: str,
    input_schema: dict[str, Any],
    examples: list[dict[str, Any]],
    defer_loading: bool = False,
    allowed_callers: list[str] | None = None,
) -> dict[str, Any]:
    """
    例付きツールを作成するヘルパー関数

    Args:
        name: ツール名
        description: ツールの説明
        input_schema: 入力スキーマ
        examples: 使用例（1-5個推奨）
        defer_loading: 遅延読み込みを有効化
        allowed_callers: 許可された呼び出し元

    Returns:
        API用のツール定義辞書

    Example:
        tool = create_tool_with_examples(
            name="create_ticket",
            description="Create a support ticket",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "reporter": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "name": {"type": "string"}
                        }
                    }
                },
                "required": ["title"]
            },
            examples=[
                {
                    "title": "Login page error",
                    "priority": "critical",
                    "reporter": {"id": "USR-12345", "name": "Jane Smith"}
                }
            ]
        )
    """
    result = {
        "name": name,
        "description": description,
        "input_schema": input_schema,
        "input_examples": examples,
    }
    if defer_loading:
        result["defer_loading"] = True
    if allowed_callers:
        result["allowed_callers"] = allowed_callers
    return result


# ベストプラクティス
BEST_PRACTICES = """
## Tool Use Examples ベストプラクティス

### いつ使うべきか
- 複雑なネスト構造を持つツール
- 多くのオプションパラメータがあるツール
- ドメイン固有のAPI規約があるツール
- 類似したツールを区別する必要がある場合

### いつ避けるべきか
- シンプルな単一パラメータツール
- 標準フォーマット（URL、メール等）
- JSON Schemaで十分な検証が可能な場合

### 例の作成ガイドライン
1. リアルなデータを使用（実際の地名、妥当な値）
2. 1-5個の例を提供
3. minimal（最小）、partial（部分的）、full（完全）パターンを示す
4. 曖昧なパラメータにのみフォーカス
5. 説明的なコメントを含めない（値のみ）
"""


# 使用例
EXAMPLE_TOOLS_WITH_EXAMPLES = [
    create_tool_with_examples(
        name="create_ticket",
        description="Create a support ticket in the system",
        input_schema={
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Brief title of the issue",
                },
                "priority": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "critical"],
                    "description": "Ticket priority level",
                },
                "reporter": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string"},
                        "name": {"type": "string"},
                    },
                    "required": ["id"],
                    "description": "Person reporting the issue",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Labels for categorization",
                },
            },
            "required": ["title"],
        },
        examples=[
            # Minimal example
            {"title": "Button not responding"},
            # With priority
            {"title": "Login page error", "priority": "critical"},
            # Full example with nested object
            {
                "title": "Payment processing failed",
                "priority": "high",
                "reporter": {"id": "USR-12345", "name": "Jane Smith"},
                "tags": ["payment", "urgent", "customer-facing"],
            },
        ],
    ),
    create_tool_with_examples(
        name="schedule_meeting",
        description="Schedule a meeting with participants",
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "start_time": {
                    "type": "string",
                    "description": "ISO 8601 datetime format",
                },
                "duration_minutes": {"type": "integer"},
                "participants": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {"type": "string"},
                            "role": {"type": "string", "enum": ["required", "optional"]},
                        },
                    },
                },
                "recurrence": {
                    "type": "object",
                    "properties": {
                        "frequency": {"type": "string", "enum": ["daily", "weekly", "monthly"]},
                        "interval": {"type": "integer"},
                        "end_date": {"type": "string"},
                    },
                },
            },
            "required": ["title", "start_time", "duration_minutes"],
        },
        examples=[
            # Simple one-time meeting
            {
                "title": "Quick sync",
                "start_time": "2025-01-15T10:00:00Z",
                "duration_minutes": 30,
            },
            # Meeting with participants
            {
                "title": "Project review",
                "start_time": "2025-01-20T14:00:00Z",
                "duration_minutes": 60,
                "participants": [
                    {"email": "alice@example.com", "role": "required"},
                    {"email": "bob@example.com", "role": "optional"},
                ],
            },
            # Recurring meeting
            {
                "title": "Weekly standup",
                "start_time": "2025-01-13T09:00:00Z",
                "duration_minutes": 15,
                "participants": [{"email": "team@example.com", "role": "required"}],
                "recurrence": {"frequency": "weekly", "interval": 1, "end_date": "2025-06-30"},
            },
        ],
    ),
    create_tool_with_examples(
        name="query_analytics",
        description="Query analytics data with filters and aggregations",
        input_schema={
            "type": "object",
            "properties": {
                "metric": {
                    "type": "string",
                    "enum": ["page_views", "unique_visitors", "bounce_rate", "conversion_rate"],
                },
                "date_range": {
                    "type": "object",
                    "properties": {
                        "start": {"type": "string"},
                        "end": {"type": "string"},
                    },
                },
                "filters": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "operator": {"type": "string", "enum": ["eq", "ne", "gt", "lt", "contains"]},
                            "value": {},
                        },
                    },
                },
                "group_by": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["metric"],
        },
        examples=[
            # Simple query
            {"metric": "page_views"},
            # With date range
            {
                "metric": "unique_visitors",
                "date_range": {"start": "2025-01-01", "end": "2025-01-31"},
            },
            # Complex query with filters and grouping
            {
                "metric": "conversion_rate",
                "date_range": {"start": "2025-01-01", "end": "2025-01-31"},
                "filters": [
                    {"field": "country", "operator": "eq", "value": "JP"},
                    {"field": "device", "operator": "ne", "value": "bot"},
                ],
                "group_by": ["country", "device_type"],
            },
        ],
    ),
]

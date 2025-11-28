# Advanced Tool Use ガイド

2025年11月リリースのClaude API高度ツール使用機能の完全ガイド。

## 概要

このモジュールは3つの強力な機能を提供します：

| 機能 | 効果 | ユースケース |
|------|------|-------------|
| **Tool Search Tool** | コンテキスト85%削減 | 大規模ツールライブラリ（10+ツール） |
| **Programmatic Tool Calling** | トークン37%削減 | マルチツールワークフロー |
| **Tool Use Examples** | 精度72%→90%向上 | 複雑なパラメータ構造 |

## クイックスタート

### インストール

```bash
pip install anthropic  # 必須
```

### 基本的な使用方法

```python
from src.advanced_tool_use import AdvancedToolClient, create_optimized_client

# 簡単な初期化
client = create_optimized_client(
    enable_search=True,
    enable_programmatic=True,
    always_loaded_tools=["search_database", "get_weather"]
)

# ツールを追加
client.add_tool(
    name="query_database",
    description="Execute SQL queries",
    input_schema={
        "type": "object",
        "properties": {
            "sql": {"type": "string"}
        },
        "required": ["sql"]
    },
    examples=[{"sql": "SELECT * FROM users"}],  # Tool Use Examples
    defer_loading=True,  # Tool Search
    programmatic=True    # Programmatic Calling
)

# APIコール
response = await client.create_message(
    messages=[{"role": "user", "content": "Get all users"}]
)
```

## 機能詳細

### 1. Tool Search Tool

大規模ツールライブラリでコンテキストウィンドウを85%削減。

#### 仕組み

1. ツールを`defer_loading: true`でマーク
2. Claudeは最初に検索ツールと常時ロードツール（3-5個）のみを受信
3. 追加ツールが必要な場合、Claudeが検索ツールを呼び出し
4. APIが関連ツール（3-5件）を`tool_reference`として返却
5. 参照が自動的に完全なツール定義に展開

#### コード例

```python
from src.advanced_tool_use import ToolSearchManager, create_deferred_tool

manager = ToolSearchManager()

# 検索ツールを取得
search_tool = manager.get_search_tool(variant="regex")  # or "bm25"

# 遅延読み込みツールを作成
weather_tool = create_deferred_tool(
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

# 常時ロードツールを指定（3-5個推奨）
manager.add_always_loaded_tool("get_weather")

# トークン節約を推定
savings = manager.estimate_token_savings(total_tools=50)
print(f"削減率: {savings['reduction_percent']}%")
# 出力: 削減率: 85%
```

#### 検索バリエーション

| バリエーション | クエリ形式 | 例 |
|--------------|----------|-----|
| **Regex** | Python正規表現 | `"weather"`, `"get_.*_data"`, `"(?i)slack"` |
| **BM25** | 自然言語 | "weather information", "database queries" |

### 2. Programmatic Tool Calling

コード実行環境でツールを呼び出し、37%のトークン削減を実現。

#### 仕組み

1. `allowed_callers: ["code_execution_20250825"]`でツールをマーク
2. Claudeがコードを書いてツールを呼び出し
3. ツール結果はClaudeのコンテキストに追加されない
4. 最終的なコード出力のみがコンテキストに含まれる

#### コード例

```python
from src.advanced_tool_use import ProgrammaticToolCaller

caller = ProgrammaticToolCaller()

# コード実行ツールを取得
code_exec = caller.get_code_execution_tool()

# プログラマティック呼び出し専用ツール
db_tool = caller.create_programmatic_tool(
    name="query_database",
    description="Execute SQL queries. Returns JSON objects.",
    input_schema={
        "type": "object",
        "properties": {
            "sql": {"type": "string"}
        },
        "required": ["sql"]
    },
    allow_direct=False  # コード実行からのみ呼び出し可能
)
```

#### 適したパターン

```python
# バッチ処理
regions = ["West", "East", "Central"]
results = {}
for region in regions:
    data = await query_database(f"SELECT * FROM sales WHERE region='{region}'")
    results[region] = sum(row["revenue"] for row in data)

# 早期終了
for endpoint in ["us-east", "eu-west"]:
    status = await check_health(endpoint)
    if status == "healthy":
        break

# データフィルタリング
logs = await fetch_logs(server_id)
errors = [log for log in logs if "ERROR" in log]
# Claudeは全ログではなく、エラーサマリーのみを受け取る

# 並列処理
import asyncio
results = await asyncio.gather(*[
    get_budget_by_level(level) for level in levels
])
```

### 3. Tool Use Examples

使用例を提供して精度を72%→90%に向上。

#### コード例

```python
from src.advanced_tool_use import create_tool_with_examples

ticket_tool = create_tool_with_examples(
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
        # Minimal example
        {"title": "Button not responding"},
        # With priority
        {"title": "Login error", "priority": "critical"},
        # Full example
        {
            "title": "Payment failed",
            "priority": "high",
            "reporter": {"id": "USR-12345", "name": "Jane Smith"}
        }
    ]
)
```

#### ベストプラクティス

| 推奨 | 非推奨 |
|------|--------|
| 1-5個の例を提供 | 6個以上の例 |
| リアルなデータ値 | プレースホルダー値 |
| minimal/partial/fullパターン | 単一パターンのみ |
| 曖昧なパラメータにフォーカス | すべてのパラメータに例 |

## 統合クライアント

### AdvancedToolClient

3つの機能を統合したクライアント：

```python
from src.advanced_tool_use import AdvancedToolClient, AdvancedToolConfig

# 詳細設定
config = AdvancedToolConfig(
    tool_search_enabled=True,
    tool_search_variant="regex",
    always_loaded_tools=["search", "get_weather"],
    programmatic_enabled=True,
    model="claude-sonnet-4-5-20250929",
    max_tokens=4096
)

client = AdvancedToolClient(config=config)

# メソッドチェーンで設定
client = (
    AdvancedToolClient()
    .enable_tool_search(always_loaded=["search"])
    .enable_programmatic_calling()
    .add_tool(name="query", description="...", input_schema={...})
)

# 設定ファイルから読み込み
client = AdvancedToolClient.from_config_file("config.json")
```

### MCP統合

```python
client.enable_mcp(servers=[
    {
        "type": "url",
        "name": "database-server",
        "url": "https://mcp-db.example.com"
    }
])

# MCP toolsetの設定
mcp_config = manager.get_mcp_toolset_config(
    mcp_server_name="database-server",
    always_loaded_tools=["search_events"]
)
```

## API リファレンス

### ベータヘッダー

```python
# 基本
headers = {"anthropic-beta": "advanced-tool-use-2025-11-20"}

# MCP統合時
headers = {"anthropic-beta": "advanced-tool-use-2025-11-20,mcp-client-2025-11-20"}
```

### モデルサポート

| 機能 | Opus 4.5 | Sonnet 4.5 | Sonnet 4.0 | Haiku |
|------|----------|------------|------------|-------|
| Tool Search | ✅ | ✅ | ✅ | ❌ |
| Programmatic Calling | ✅ | ✅ | ❌ | ❌ |
| Tool Examples | ✅ | ✅ | ✅ | ✅ |

### 制限事項

| 項目 | 制限 |
|------|------|
| 最大ツール数 | 10,000 |
| 検索結果数 | 3-5件 |
| Regexクエリ長 | 200文字 |
| コンテナタイムアウト | 約4.5分 |
| 例の推奨数 | 1-5個 |

## 設定ファイル

`.superclaude.json`に以下を追加：

```json
{
  "advanced_tool_use": {
    "enabled": true,
    "tool_search": {
      "enabled": true,
      "variant": "regex",
      "always_loaded_tools": ["search_database", "get_weather"],
      "max_deferred_tools": 10000
    },
    "programmatic_calling": {
      "enabled": true,
      "container_reuse": true,
      "container_timeout_seconds": 270
    },
    "tool_examples": {
      "enabled": true,
      "max_examples_per_tool": 5,
      "auto_generate": false
    }
  }
}
```

## トラブルシューティング

### エラー: "At least one tool must be non-deferred"

すべてのツールを`defer_loading: true`にしないでください。最低1つは常時ロードが必要です。

```python
# ❌ 間違い
tools = [search_tool] + [create_deferred_tool(...) for _ in range(100)]

# ✅ 正しい
manager.add_always_loaded_tool("frequently_used_tool")
```

### エラー: "Tool reference has no corresponding tool definition"

検索結果に対応するツール定義が見つかりません。ツールリストを確認してください。

### コンテナタイムアウト

プログラマティック呼び出しでタイムアウトが発生した場合：

```python
# コンテナIDを再利用して状態を維持
client.enable_programmatic_calling(container_id="existing_container_id")
```

## パフォーマンスベンチマーク

### 内部テスト結果

| メトリック | 従来方式 | 最適化後 | 改善率 |
|----------|---------|---------|--------|
| コンテキストトークン | 77K | 8.7K | 85%削減 |
| API呼び出しトークン | 43,588 | 27,297 | 37%削減 |
| ツール選択精度（Opus 4） | 49% | 74% | +25pt |
| ツール選択精度（Opus 4.5） | 79.5% | 88.1% | +8.6pt |
| パラメータ精度 | 72% | 90% | +18pt |

## 参考リンク

- [Anthropic Engineering Blog: Advanced Tool Use](https://www.anthropic.com/engineering/advanced-tool-use)
- [Tool Search Tool Docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool)
- [Programmatic Tool Calling Docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)
- [Code Execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp)

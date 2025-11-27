# Codex MCP サーバー ガイド

## 概要

Codex MCPサーバーは、OpenAIのGPTモデルを使用してAIペアプログラミングを実現するMCPサーバーです。Claudeから直接Codexツールを呼び出すことで、複雑なコーディングタスクをAI支援で実行できます。

## インストール状況

✅ **インストール済み**
- Codex CLI v0.36.0
- MCP設定に追加済み
- OpenAI APIキー設定済み

## 主な機能

### 1. AIペアプログラミング
GPT-4oモデルを使用した対話的なコーディング支援

### 2. 自動コード生成
自然言語のプロンプトからコードを自動生成

### 3. MCPサーバー統合
Codex内から他のMCPサーバー（filesystem、github、brave-search）を利用可能

### 4. サンドボックス実行
安全な環境でコードを実行・テスト

## 使用方法

### Claude内からの使用

Claudeを再起動後、以下のように使用できます：

```
"Codexを使って、Pythonで素数判定関数を作成して"
"Codexでこのコードをリファクタリングして"
"Codexを使ってテストケースを生成して"
```

### コマンドラインからの使用

#### インタラクティブモード
```bash
# 標準モードで起動
codex

# 特定のプロファイルで起動
codex --profile powerful
```

#### 非インタラクティブモード（CI/CD用）
```bash
# 単一タスクの実行
codex exec --full-auto "update CHANGELOG for next release"

# 前回のセッションを再開
codex resume --last
```

## 設定プロファイル

### default（デフォルト）
- モデル: gpt-4o
- サンドボックス: workspace-write
- 承認ポリシー: on-failure

### safe（安全モード）
- モデル: gpt-4o
- サンドボックス: read-only
- 承認ポリシー: untrusted

### powerful（パワフルモード）
- モデル: gpt-4o
- サンドボックス: danger-full-access
- 承認ポリシー: never

## 設定ファイル

`~/.codex/config.toml`

```toml
# API設定
api_key = "your-openai-api-key"

# モデル設定
model = "gpt-4o"

# サンドボックス設定
sandbox = "workspace-write"

# 承認ポリシー
approval_policy = "on-failure"

# MCPサーバー
[mcp_servers.filesystem]
command = "npx"
args = ["-y", "@modelcontextprotocol/server-filesystem", "/Users/admin/Documents"]

[mcp_servers.github]
command = "npx"
args = ["-y", "@modelcontextprotocol/server-github"]
env = { GITHUB_PERSONAL_ACCESS_TOKEN = "your-github-token" }
```

## 実用例

### 例1: 関数の作成
```bash
codex exec "Create a Python function to validate email addresses"
```

### 例2: コードレビュー
```bash
codex exec "Review the code in main.py and suggest improvements"
```

### 例3: テスト生成
```bash
codex exec "Generate unit tests for the Calculator class"
```

### 例4: リファクタリング
```bash
codex exec --profile safe "Refactor this code to use async/await"
```

## トラブルシューティング

### Codexが起動しない場合
```bash
# 設定ファイルの確認
cat ~/.codex/config.toml

# ログの確認
tail -f ~/.codex/log/codex.log
```

### APIキーエラーの場合
```bash
# APIキーの再設定
echo 'api_key = "your-new-api-key"' >> ~/.codex/config.toml
```

### MCP接続エラーの場合
```bash
# MCPサーバーの再設定
codex mcp list
codex mcp add <name> -- <command>
```

## 高度な使い方

### カスタムベース指示
```toml
base_instructions = """
- 日本語でコメントを書く
- PEP 8に準拠したコードを書く
- 型ヒントを必ず含める
"""
```

### 環境変数の設定
```bash
export RUST_LOG=debug  # デバッグログを有効化
export CODEX_HOME=/custom/path  # カスタム設定ディレクトリ
```

### MCPインスペクターでのテスト
```bash
npx @modelcontextprotocol/inspector codex mcp serve
```

## セキュリティ注意事項

1. **APIキーの管理**: APIキーは環境変数または安全な場所に保管
2. **サンドボックスモード**: 本番環境では`read-only`または`workspace-write`を使用
3. **承認ポリシー**: 自動実行を避けるため`untrusted`または`on-failure`を推奨

## 参考リンク

- [Codex GitHub リポジトリ](https://github.com/openai/codex)
- [MCP Documentation](https://modelcontextprotocol.io/)
- [OpenAI API Documentation](https://platform.openai.com/docs)

## サポート

問題が発生した場合は、以下を確認してください：
1. Codexのバージョン: `codex --version`
2. 設定ファイル: `~/.codex/config.toml`
3. ログファイル: `~/.codex/log/codex.log`
4. MCPサーバー状態: `codex mcp list`

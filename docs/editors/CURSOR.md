# 🎯 Cursor IDEガイド

## 💡 Cursor固有のAI機能

### キーボードショートカット

| コマンド | 説明 |
|---------|------|
| `Cmd+K` | AIコード生成 |
| `Cmd+L` | AIチャット開始 |
| `Cmd+Shift+L` | コンテキスト付きチャット |
| `Cmd+Shift+P` | コマンドパレット |
| `Cmd+P` | ファイル検索 |
| `Cmd+Shift+F` | プロジェクト内検索 |

### AI機能の活用方法

**1. インラインコード生成（Cmd+K）**
```python
# Cmd+Kを押してプロンプト入力
# "Add type hints to this function"
# "Refactor using list comprehension"
```

**2. AIチャット（Cmd+L）**
```bash
# サイドバーでAIとの対話
"このコードを説明して"
"エラーを修正する方法は？"
```

**3. コンテキスト付きチャット（Cmd+Shift+L）**
```bash
# 選択範囲をコンテキストとしてAIに質問
# コード選択 → Cmd+Shift+L → 質問入力
```

## 🎨 推奨設定

### .vscode/settings.json

```json
{
  "editor.formatOnSave": true,
  "editor.defaultFormatter": "charliermarsh.ruff",
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "git.enableSmartCommit": true,
  "terminal.integrated.gpuAcceleration": "on"
}
```

### 推奨拡張機能

- **Ruff** - Pythonリント/フォーマット
- **Python** - Python言語サポート
- **GitLens** - Git統合強化

## 🔄 CursorとClaude Codeの連携

### 推奨ワークフロー

1. **Cursor AI**でコード生成・編集
2. **Claude Code**でMCPサーバー活用（高度な操作）
3. `make test`でテスト実行
4. `make format`でコードフォーマット

### 連携例

```bash
# Cursorターミナルで
claude  # Claude Code起動

# MCPサーバーを使用
"Serenaでcalculate_sum関数の定義を探して"
"GitHubで最新のPRをレビュー"
```

## 📚 関連リソース

- [Cursor Documentation](https://cursor.sh/docs)
- [Claude Code Documentation](https://docs.anthropic.com/claude-code)
- [プロジェクトREADME](../../README.md)

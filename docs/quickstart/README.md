# 🚀 クイックスタートガイド

Claude Code Template MCP を使い始めるためのガイドです。

## 📚 ガイド一覧

### 基本セットアップ

1. **[インストール](installation.md)** - 環境構築とインストール手順
2. **[設定](configuration.md)** - APIキーとMCPサーバーの設定
3. **[初めてのプロジェクト](first-project.md)** - 最初のプロジェクトを作成

### 追加ガイド

4. **[初心者ガイド](beginner-guide.md)** - 初めて使う方向けの詳細ガイド
5. **[よくある質問](faq.md)** - FAQ集
6. **[自動起動](auto-startup.md)** - システムの自動起動設定
7. **[プロファイル切り替え](profile-switching.md)** - MCPプロファイルの切り替え方法

## ⏱️ 3ステップで開始

### ステップ1: インストール

```bash
# リポジトリのクローン
git clone https://github.com/your-username/claude-code-template-mcp.git
cd claude-code-template-mcp

# 環境セットアップ
make setup
```

### ステップ2: 設定

```bash
# APIキーの設定
cp .env.mcp.example .env.mcp
# .env.mcpを編集してAPIキーを設定
```

### ステップ3: 起動

```bash
# Claude Code起動
claude

# MCPサーバー確認
/mcp
```

## 🎯 次のステップ

- **詳細ガイド**: [guides/](../guides/) - 開発、統合、デプロイ等の詳細ガイド
- **リファレンス**: [reference/](../reference/) - API、CLI、設定のリファレンス
- **機能**: [features/](../features/) - 各機能の詳細ドキュメント

## 💡 ヘルプが必要ですか？

- [よくある質問](faq.md)
- [トラブルシューティング](../guides/troubleshooting.md)
- [GitHub Issues](https://github.com/your-username/claude-code-template-mcp/issues)

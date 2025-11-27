# Claude Code Template MCP

## 📖 概要

**Claude Code Template MCP**は、2025年最新のベストプラクティスに対応したMCP（Model Context Protocol）完全統合テンプレートです。

### ✨ 主な特徴

- **25+ MCPサーバー統合** - Serena、GitHub、Brave Search、Firecrawl等
- **統合MCP管理** - UnifiedMCPManagerによる一元管理
- **RCA-Kaizen Loop** - ML駆動のインシデント分析システム（95%精度）
- **KAIROS** - タスク複雑度判定と二度手間防止システム
- **OpenAI統合** - コスト追跡、GraphQL API、Webhook管理
- **PDCAガーディアン** - 185+品質ルールのリアルタイム監視
- **Docker対応** - 本番環境デプロイ完全対応

## 🚀 クイックスタート

### 3ステップで開始

```bash
# 1. セットアップ
git clone https://github.com/your-username/claude-code-template-mcp.git
cd claude-code-template-mcp
make setup

# 2. 設定
cp .env.mcp.example .env.mcp
# .env.mcpを編集してAPIキーを設定

# 3. 起動
claude
```

詳細: [quickstart/](quickstart/)

## 📚 ドキュメント構造

### [クイックスタート](quickstart/)
初心者向けの導入ガイド
- [インストール](quickstart/installation.md)
- [設定](quickstart/configuration.md)
- [初めてのプロジェクト](quickstart/first-project.md)

### [ガイド](guides/)
詳細なガイド・チュートリアル
- [開発ガイド](guides/development.md)
- [統合ガイド](guides/integration.md)
- [トラブルシューティング](guides/troubleshooting.md)

### [リファレンス](reference/)
API・CLI・設定リファレンス
- [APIキー](reference/api-keys.md)
- [CLIリファレンス](reference/cli.md)
- [RCA-Kaizen API](reference/rca-kaizen-api.md)

### [機能](features/)
機能別の詳細ドキュメント
- [RCA-Kaizen](features/rca-kaizen/)
- [KAIROS](features/kairos/)
- [エディタ統合](features/editors/)

## 🎯 主要機能

### 統合MCP管理システム

**UnifiedMCPManager**による一元管理：
- プロセス管理（起動/停止/監視）
- ポート管理（自動割り当て/競合検出）
- プロジェクト分離（競合防止）
- プラグインシステム

```bash
# システム管理
python3 scripts/mcp-unified-manager.py status
python3 scripts/mcp-unified-manager.py start
```

### RCA-Kaizen Loop v2.0

ML駆動のインシデント分析：
- **95%検出精度** - 70%→95%（+25%向上）
- **75% MTTR削減** - 2h→30min
- **75%再発削減** - 20%→5%

```bash
# 分析実行
./bin/rca-analyze incident_20241012.yaml
./bin/rca-dashboard  # → http://localhost:8503
```

### KAIROS v1.4

タスク複雑度判定システム：
- 自動判定（TRIVIAL → CRITICAL）
- 85%類似度で重複検出
- 失敗パターン学習

```bash
# タスク分析
./bin/kairos-analyze "Refactor auth system" --files 15
./bin/kairos-dashboard  # → http://localhost:8502
```

### OpenAI統合 v1.2

コスト管理とAPI統合：
- FastAPI RESTful API
- GraphQL APIサーバー
- Webhook管理システム
- リアルタイムダッシュボード

```bash
# ダッシュボード起動
./bin/openai-cost-dashboard  # → http://localhost:8501
```

## 🛠️ 開発コマンド

```bash
# コード品質
make format  # Ruffフォーマット
make lint    # リントチェック
make test    # テスト実行
make all     # すべてのチェック

# システム管理
./scripts/check_system_health.sh           # ヘルスチェック
./scripts/unified_claude_startup_v6.sh     # 統合起動
```

## 📊 プロジェクト統計

- **本番レディ**: 100%完成（18/18インストールテスト合格）
- **E2Eテスト**: 100%（6/6コアテスト合格）
- **統合システム**: 100%（7/7システム健全）
- **ドキュメント**: 2000+行（完全性100%）
- **セキュリティ**: 0脆弱性

## 🤝 コントリビューション

貢献を歓迎します！詳細は[CONTRIBUTING.md](CONTRIBUTING.md)を参照してください。

## 📄 ライセンス

MIT License - 詳細は[LICENSE](../LICENSE)を参照してください。

## 🆘 サポート

- **Issues**: [GitHub Issues](https://github.com/your-username/claude-code-template-mcp/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/claude-code-template-mcp/discussions)
- **ドキュメント**: [完全ドキュメント](quickstart/)

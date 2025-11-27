# Remote MCP Servers Documentation 🌐

## 概要

リモートMCPサーバーは、クラウドホスト型のMCPサーバーで、ローカルインストール不要でエンタープライズサービスと統合できます。

## 特徴

- **🚀 ゼロインストール** - ローカルセットアップ不要
- **🔐 OAuth 2.0対応** - セキュアな認証
- **♻️ 自動更新** - ベンダー管理による常に最新の状態
- **⚡ SSE/HTTPトランスポート** - リアルタイム通信

## 🆕 2025年9月追加 - 新MCPサーバー

### Composio (Multi-service Integration Hub) ✅ ローカルパッケージ利用可能
**用途**: 100+サービスへの統合ハブ、OAuth自動管理

```bash
# ローカルMCPサーバー
npm install -g @composio/mcp

# 環境変数
COMPOSIO_API_KEY=your_composio_api_key_here
```

**APIキー取得**: https://composio.dev/api-keys

**主な機能**:
- Gmail, Linear, Notion, Jira等100+サービス統合
- OAuth/API Key/JWT認証の自動管理
- プリビルトコネクタで即座に統合
- ワンクリックセットアップ

### Excel (Spreadsheet Operations) ✅ ローカルパッケージ利用可能
**用途**: Excelファイル操作、データ分析

```bash
# ローカルMCPサーバー
npm install -g @negokaz/excel-mcp-server

# 環境変数不要（ローカルファイル操作のみ）
```

**主な機能**:
- Excelファイルの読み書き
- データ分析とレポート生成
- CSV/Excel形式の相互変換
- グラフとチャートの生成

## 利用可能なリモートMCPサーバー

### 1. Linear (Issue Tracking) 🔴 リモート設定必須
**用途**: 課題管理、プロジェクト追跡、ロードマップ計画

```bash
# セットアップ
./scripts/setup-remote-mcp.sh
# オプション1を選択してLinear APIキーを入力

# 環境変数
LINEAR_API_KEY=your_linear_api_key_here
```

**APIキー取得**: https://linear.app/settings/api

**主な機能**:
- Issue作成・更新・検索
- プロジェクト管理
- ロードマップ追跡
- チーム管理

**注意**: Linear用の公式MCPサーバーパッケージは存在しないため、リモートMCP設定が必要です。

### 2. Notion (Knowledge Base) ✅ ローカルパッケージ利用可能
**用途**: ナレッジベース、ワークスペース管理、ドキュメント作成

```bash
# ローカルMCPサーバー（推奨）
npm install -g @notionhq/notion-mcp-server

# 環境変数
NOTION_API_KEY=your_notion_api_key_here

# リモート設定（オプション）
NOTION_CLIENT_ID=your_notion_client_id_here
NOTION_CLIENT_SECRET=your_notion_client_secret_here
```

**インテグレーション作成**: https://www.notion.so/my-integrations

**主な機能**:
- データベースクエリ
- ページ作成・編集
- コンテンツ検索
- ワークスペース同期

**注意**: Notion用の公式MCPサーバー（@notionhq/notion-mcp-server）が利用可能です。

### 3. Sentry (Error Monitoring) 🔴 リモート設定必須
**用途**: エラー追跡、パフォーマンス監視、リリース管理

```bash
# セットアップ
./scripts/setup-remote-mcp.sh
# オプション3を選択してSentry Auth Tokenを入力

# 環境変数
SENTRY_AUTH_TOKEN=your_sentry_auth_token_here
```

**トークン取得**: https://sentry.io/settings/account/api/auth-tokens/

**主な機能**:
- エラー追跡
- パフォーマンスモニタリング
- リリース管理
- アラート設定

**注意**: Sentry用の公式MCPサーバーパッケージは存在しないため、リモートMCP設定が必要です。

### 4. Apidog (API Documentation) ✅ ローカルパッケージ利用可能
**用途**: API ドキュメント作成、テスト、モックサーバー

```bash
# ローカルMCPサーバー（推奨）
npm install -g apidog-mcp-server

# 環境変数
APIDOG_API_KEY=your_apidog_api_key_here
APIDOG_PROJECT_ID=your_apidog_project_id_here
```

**APIキー取得**: Apidogアカウント設定から取得

**主な機能**:
- APIドキュメント生成
- APIテスト実行
- モックサーバー作成
- スキーマ検証
- OpenAPI/Swagger仕様対応

**注意**: Apidog用の公式MCPサーバー（apidog-mcp-server）が利用可能です。

### 5. SimpleScraper (Web Scraping)
**用途**: Webスクレイピング、データ抽出、定期スクレイピング

```bash
# セットアップ
./scripts/setup-remote-mcp.sh
# オプション5を選択してSimpleScraper APIキーを入力

# 環境変数
SIMPLESCRAPER_API_KEY=your_simplescraper_api_key_here
```

**APIキー取得**: https://simplescraper.io/account/api

**主な機能**:
- Webページスクレイピング
- 構造化データ抽出
- スケジュール実行
- データ変換

## セットアップ手順

### 1. 初期設定
```bash
# リモートMCPサーバーのセットアップ
./scripts/setup-remote-mcp.sh

# すべてのサーバーを一括設定する場合
# オプション7を選択
```

### 2. 環境変数の設定
```bash
# .env.mcpファイルをコピー
cp mcp-config/.env.mcp.example .env.mcp

# 必要なAPIキーを編集
vim .env.mcp
```

### 3. サーバー管理
```bash
# サーバー一覧表示
./scripts/mcp-remote-manager.sh list

# 接続テスト
./scripts/mcp-remote-manager.sh test

# 特定サーバーのテスト
./scripts/mcp-remote-manager.sh test linear

# プロファイル適用
./scripts/mcp-remote-manager.sh profile hybrid
```

## プロファイル設定

### minimal
- ローカルサーバーのみ（Serena）
- 最高速パフォーマンス

### standard
- 基本的なローカルサーバーセット
- 一般的な開発用途

### remote
- リモートサーバーのみ
- クラウドネイティブ環境用

### hybrid ⭐推奨
- ローカル＋リモートサーバー
- 最もバランスの取れた構成

### full
- すべてのサーバーを有効化
- 最大機能セット

## トランスポートプロトコル

### SSE (Server-Sent Events)
- リアルタイム通信
- 自動再接続
- Linear、Sentry、SimpleScraper で使用

### HTTP
- RESTful API
- OAuth 2.0対応
- Notion、Apidog で使用

## セキュリティ設定

### OAuth 2.0認証フロー
```json
{
  "authentication": {
    "type": "oauth2",
    "clientId": "${NOTION_CLIENT_ID}",
    "clientSecret": "${NOTION_CLIENT_SECRET}",
    "scope": "read_content write_content",
    "authorizationUrl": "https://api.notion.com/v1/oauth/authorize",
    "tokenEndpoint": "https://api.notion.com/v1/oauth/token"
  }
}
```

### セキュリティ設定
- **TLS 1.2以上** を強制
- **DNSSECバリデーション** 有効
- **オリジン検証** 有効
- **自動トークンリフレッシュ** 対応

## トラブルシューティング

### 接続エラー
```bash
# すべてのサーバーの接続テスト
./scripts/mcp-remote-manager.sh test

# ログ確認
./scripts/mcp-remote-manager.sh logs

# 特定サーバーのログ
./scripts/mcp-remote-manager.sh logs linear
```

### 認証エラー
```bash
# トークンリフレッシュ
./scripts/mcp-remote-manager.sh auth refresh notion

# 認証状態確認
./scripts/mcp-remote-manager.sh auth list
```

### APIキーの更新
```bash
# 環境変数を更新
vim .env.mcp

# 設定を再読み込み
source .env.mcp

# サーバー再起動
./scripts/mcp-remote-manager.sh profile hybrid
```

## ベストプラクティス

### 1. APIキー管理
- `.env.mcp` をGitにコミットしない
- 定期的にキーをローテーション
- 最小権限の原則を適用

### 2. エラーハンドリング
- リトライポリシーを設定
- タイムアウトを適切に設定
- フォールバック戦略を実装

### 3. パフォーマンス最適化
- 適切なプロファイルを選択
- 不要なサーバーは無効化
- キャッシュを活用

## 使用例

### Linear でIssue作成
```python
# Claude Code内で使用
"LinearでバグレポートのIssueを作成して、優先度をHighに設定"
```

### Notion でページ検索
```python
# Claude Code内で使用
"NotionでAPI設計に関するドキュメントを検索"
```

### Sentry でエラー監視
```python
# Claude Code内で使用
"Sentryで過去24時間のエラーサマリーを取得"
```

## 関連ドキュメント

- [MCP Documentation](https://modelcontextprotocol.io/)
- [OAuth 2.0 Setup Guide](https://modelcontextprotocol.io/docs/auth)
- [Transport Protocols](https://modelcontextprotocol.io/docs/transports)
- [Claude Code Documentation](https://docs.anthropic.com/claude-code)

## サポート

問題が発生した場合：
1. ログを確認: `./scripts/mcp-remote-manager.sh logs`
2. 接続テスト: `./scripts/mcp-remote-manager.sh test`
3. ドキュメントを参照: この文書と公式ドキュメント
4. GitHubで issue を作成: [claude-code-template-mcp](https://github.com/your-repo)

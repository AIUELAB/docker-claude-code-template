# 統合MCP管理システム 完全ガイド

## 📋 概要

このプロジェクトの全53個のMCPサーバーを一元管理するシステムです。

### 主な機能

- ✅ **一元管理** - 全MCPサーバーを単一設定ファイルで管理
- ✅ **自動起動** - プロジェクト起動時に必要なサーバーを自動起動
- ✅ **ポート管理** - 自動ポート割り当てと競合検出
- ✅ **依存関係解決** - サーバー間の依存関係を自動処理
- ✅ **ヘルスチェック** - サービスの稼働状態を監視
- ✅ **簡単操作** - シェルスクリプトで直感的に管理

## 🚀 クイックスタート

### 1. ステータス確認

```bash
# 現在の稼働状況を確認
./scripts/mcp-admin.sh status
```

### 2. 全サービス起動

```bash
# 自動起動設定されているサービスを一括起動
./scripts/start_unified_mcp.sh
```

### 3. 個別サービス管理

```bash
# 個別起動
./scripts/mcp-admin.sh start serena

# 個別停止
./scripts/mcp-admin.sh stop codex

# 再起動
./scripts/mcp-admin.sh restart pdca_guardian
```

## 📊 管理対象サーバー

### 🤖 自動起動サーバー（6個）

| サーバー名 | タイプ | ポート | 説明 |
|-----------|--------|--------|------|
| serena | serena | 8000 | 高度なコード操作 |
| consultation_api | api_server | 8001 | AI協調分析API |
| consultation_monitor | consultation | - | 協議プロセス監視 |
| auto_consultation | consultation | - | 自動協議実行 |
| codex | codex | 8765 | AIペアプログラミング |
| pdca_guardian | guardian | - | 品質ルール監視 |

### 📦 手動起動サーバー（48個）

#### 基本ツール（10個）
- filesystem, github, fetch, context7, brave-search
- playwright, ide, firecrawl, memory, puppeteer

#### AI/思考ツール（3個）
- sequential-thinking, in-memoria, augments

#### 開発支援（4個）
- claude-debugs-for-you, docker-mcp, docker, kubernetes

#### API/サービス連携（9個）
- news-api, sonarqube, google-search, n8n, discord
- slack, gitlab, google-maps, composio

#### データベース（4個）
- postgres, supabase, firebase, sqlite

#### クラウド（3個）
- aws, gcp, azure

#### Swift/iOS開発（3個）
- xcodebuild, swift-sdk, simctl

#### その他（12個）
- smithery-cli, smithery-stdout, apidog, notion, excel
- tuist, periphery, swift-metrics, etc.

## 🎯 コマンドリファレンス

### 基本コマンド

```bash
# ステータス確認
./scripts/mcp-admin.sh status

# 全サービス起動
./scripts/mcp-admin.sh start

# 全サービス停止
./scripts/mcp-admin.sh stop

# 個別サービス起動
./scripts/mcp-admin.sh start <server_name>

# ログ表示（リアルタイム）
./scripts/mcp-admin.sh logs <server_name>
```

### 管理コマンド

```bash
# 全サーバー一覧表示
./scripts/mcp-admin.sh list

# 設定検証
./scripts/mcp-admin.sh validate

# ヘルスチェック
./scripts/mcp-admin.sh health

# サーバーレジストリ表示
./scripts/mcp-admin.sh registry
```

### サーバー管理

```bash
# 新しいサーバーを追加（対話型）
./scripts/mcp-admin.sh add

# サーバー有効化
./scripts/mcp-admin.sh enable <server_name>

# サーバー無効化
./scripts/mcp-admin.sh disable <server_name>
```

### メンテナンス

```bash
# Claude Desktop設定から移行
./scripts/mcp-admin.sh migrate

# プロジェクトから自動検出
./scripts/mcp-admin.sh discover
```

## 📁 設定ファイル

### mcp_unified_config.yaml

全MCPサーバーの設定を一元管理：

```yaml
project_name: 000-claude-code-template-mcp
project_root: /Users/admin/Documents/AIUELAB/000-claude-code-template-mcp

global_env:
  GITHUB_TOKEN: ${GITHUB_TOKEN}
  BRAVE_API_KEY: ${BRAVE_API_KEY}
  # ... その他の環境変数

mcp_servers:
  serena:
    name: serena
    type: serena
    enabled: true
    port: 8000
    command:
      - python3
      - scripts/start_serena_server.py
    auto_start: true
    depends_on: null

  # ... 他のサーバー設定
```

### 設定項目

| 項目 | 説明 | 例 |
|------|------|-----|
| name | サーバー識別名 | `serena` |
| type | サーバータイプ | `api_server`, `custom` |
| enabled | 有効/無効 | `true`/`false` |
| port | ポート番号 | `8000`（nullで自動割り当て） |
| command | 起動コマンド | `["python3", "server.py"]` |
| env | 環境変数 | `{"API_KEY": "${KEY}"}` |
| auto_start | 自動起動 | `true`/`false` |
| depends_on | 依存サーバー | `["serena"]` |

## 🔧 サーバータイプと推奨ポート範囲

| タイプ | ポート範囲 | 用途 |
|--------|-----------|------|
| api_server | 8000-8099 | REST APIサーバー |
| dashboard | 8100-8199 | Webダッシュボード |
| consultation | 8200-8299 | 協議システム |
| guardian | 8300-8399 | 品質監視 |
| serena | 8000-8099 | Serena専用 |
| codex | 8700-8799 | Codex専用 |
| custom | 9000-9999 | カスタムサーバー |

## 🆕 新しいMCPサーバーの追加

### 方法1: 対話型ウィザード（推奨）

```bash
./scripts/mcp-admin.sh add
```

5つのステップでサーバーを追加：
1. サーバー名入力
2. タイプ選択
3. ポート番号設定
4. 説明入力
5. 環境変数設定

### 方法2: 手動編集

`mcp_unified_config.yaml`に直接追加：

```yaml
mcp_servers:
  my_server:
    name: my_server
    type: custom
    enabled: true
    port: 9001
    command:
      - python3
      - servers/my_server.py
    env:
      MY_API_KEY: ${MY_API_KEY}
    auto_start: false
    depends_on: null
```

## 🔍 トラブルシューティング

### サービスが起動しない

1. **ログを確認**
   ```bash
   ./scripts/mcp-admin.sh logs <server_name>
   ```

2. **設定を検証**
   ```bash
   ./scripts/mcp-admin.sh validate
   ```

3. **ポート競合を確認**
   ```bash
   lsof -i :<port_number>
   ```

### 環境変数が設定されていない

エラーメッセージに表示された環境変数を`.env`または`.env.mcp`に追加：

```bash
# .env.mcp
GITHUB_TOKEN=your_token_here
BRAVE_API_KEY=your_key_here
```

### 依存関係エラー

依存サーバーを先に起動：

```bash
# 例: consultation_monitorはconsultation_apiに依存
./scripts/mcp-admin.sh start consultation_api
./scripts/mcp-admin.sh start consultation_monitor
```

## 📈 ベストプラクティス

### 1. 必要なサーバーのみ起動

```yaml
# auto_start: falseで手動起動に設定
auto_start: false
```

### 2. 環境変数の集中管理

```yaml
# global_envで共通設定を定義
global_env:
  GITHUB_TOKEN: ${GITHUB_TOKEN}
```

### 3. 依存関係の明示

```yaml
# depends_onで起動順序を制御
depends_on:
  - serena
  - consultation_api
```

### 4. ポート番号の体系化

- タイプ別にポート範囲を守る
- 競合を避けるため明示的に指定

### 5. 定期的なヘルスチェック

```bash
# cronで定期実行
*/5 * * * * /path/to/mcp-admin.sh health
```

## 🔄 Claude Desktop設定からの移行

既存のClaude Desktop設定を統合MCP管理システムに移行：

```bash
./scripts/mcp-admin.sh migrate
```

**移行内容:**
- 全MCPサーバーをYAML形式に変換
- ポート番号の自動割り当て
- タイプの自動推定
- 環境変数の統合

## 📊 統計情報

- **総MCPサーバー数**: 54個
- **自動起動**: 6個
- **手動起動**: 48個
- **無効化**: 9個（disabled設定）

## 🛠️ 技術仕様

### アーキテクチャ

```
統合MCP管理システム
├── UnifiedMCPManager (Python)
│   ├── プロセス管理
│   ├── ポート管理
│   └── ヘルスチェック
├── mcp_unified_config.yaml
│   └── サーバー設定
└── scripts/
    ├── mcp-admin.sh (管理CLI)
    ├── start_unified_mcp.sh
    └── migrate_claude_desktop_to_unified.py
```

### 依存関係

- Python 3.11+
- PyYAML
- psutil（プロセス管理）

## 📚 関連ドキュメント

- [統合MCP管理システム完了レポート](./UNIFIED_MCP_COMPLETION_REPORT.md)
- [プラグイン開発ガイド](../docs/PLUGIN_DEVELOPMENT_GUIDE.md)
- [MCPサーバー一覧](/tmp/mcp_summary.md)

## 🆘 サポート

問題が発生した場合：

1. `./scripts/mcp-admin.sh validate` で設定を確認
2. `./scripts/mcp-admin.sh logs <server>` でログを確認
3. GitHubリポジトリでIssueを作成

---

**最終更新**: 2025-10-05
**バージョン**: 1.0.0

# Azure MCP Server 展開ガイド

**最終更新**: 2025年10月20日
**対象バージョン**: Azure MCP Server v0.9.4以降
**推奨度**: 🟢 **高** - 自動承認候補（Quality: 82/100, Security: 95/100）

## 📊 評価サマリー

| 項目 | スコア | 詳細 |
|------|--------|------|
| **品質スコア** | **82/100** ✅ | Microsoft公式、高インストール数 |
| **セキュリティスコア** | **95/100** ✅ | 最高レベルの信頼性 |
| **インストール数** | 191,727 | 大規模ユーザーベース |
| **ユーザー評価** | 5.0/5.0 (6件) | 完璧な評価 |
| **パブリッシャー** | ms-azuretools | Microsoft公式 |
| **自動承認** | ✅ **APPROVED** | Quality≥70 AND Security≥70 |

**推奨理由**:
- Microsoft公式拡張機能（最高信頼度）
- 大規模ユーザーベース（19万インストール以上）
- 完璧なユーザー評価
- Azure統合に最適化

---

## 🎯 概要

Azure MCP ServerはMicrosoft Azureサービスとの統合を提供するMCP（Model Context Protocol）サーバーです。Claude CodeからAzureリソースへ直接アクセス・操作が可能になります。

### 主要機能

- **Azure Resource Management** - Azure リソースの作成・更新・削除
- **認証管理** - Azure AD統合、サービスプリンシパル認証
- **ストレージ操作** - Blob Storage、File Share、Queue Storage
- **データベース統合** - Cosmos DB、SQL Database、PostgreSQL
- **監視・ログ** - Azure Monitor、Application Insights統合
- **デプロイメント** - ARM Template、Bicep サポート

---

## 📋 前提条件

### 必須要件

1. **VS Code / Claude Code**: v1.80以降
2. **Azureアカウント**: 有効なAzureサブスクリプション
3. **Azure CLI**: v2.40以降（推奨）
4. **Node.js**: v18以降（一部機能で必要）

### 推奨環境

- **OS**: Windows 11, macOS 13+, Ubuntu 22.04+
- **メモリ**: 8GB以上
- **ディスク**: 500MB以上の空き容量

---

## 🚀 インストール手順

### ステップ1: VS Code Marketplaceからインストール

#### 方法A: GUI経由（推奨）

1. VS Code / Claude Codeを開く
2. 拡張機能ビュー（`Cmd+Shift+X` / `Ctrl+Shift+X`）を開く
3. 検索ボックスに `Azure MCP Server` と入力
4. **Publisher**: `ms-azuretools` を確認
5. **Install** ボタンをクリック

#### 方法B: コマンドライン経由

```bash
# VS Code CLIを使用
code --install-extension ms-azuretools.vscode-azure-mcp-server

# または直接ダウンロード
curl -L "https://marketplace.visualstudio.com/_apis/public/gallery/publishers/ms-azuretools/vsextensions/vscode-azure-mcp-server/latest/vspackage" -o azure-mcp.vsix
code --install-extension azure-mcp.vsix
```

### ステップ2: Azure認証設定

#### 認証方法1: Azure CLI認証（推奨）

```bash
# Azure CLIインストール（未インストールの場合）
# macOS
brew install azure-cli

# Windows
winget install Microsoft.AzureCLI

# Ubuntu/Debian
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# ログイン
az login

# サブスクリプション確認
az account show

# サブスクリプション切り替え（必要に応じて）
az account set --subscription <subscription-id>
```

#### 認証方法2: サービスプリンシパル認証

```bash
# サービスプリンシパル作成
az ad sp create-for-rbac --name "AzureMCPServer" --role Contributor

# 出力例（保存してください）:
# {
#   "appId": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
#   "displayName": "AzureMCPServer",
#   "password": "your-password",
#   "tenant": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
# }

# 環境変数設定（.env または .env.mcpに追加）
AZURE_CLIENT_ID=<appId>
AZURE_CLIENT_SECRET=<password>
AZURE_TENANT_ID=<tenant>
AZURE_SUBSCRIPTION_ID=<your-subscription-id>
```

### ステップ3: Claude Code設定

#### MCP設定ファイル（mcp-config/claude_desktop_config.json）

```json
{
  "mcpServers": {
    "azure": {
      "command": "azure-mcp-server",
      "args": [],
      "env": {
        "AZURE_SUBSCRIPTION_ID": "${AZURE_SUBSCRIPTION_ID}",
        "AZURE_TENANT_ID": "${AZURE_TENANT_ID}",
        "AZURE_CLIENT_ID": "${AZURE_CLIENT_ID}",
        "AZURE_CLIENT_SECRET": "${AZURE_CLIENT_SECRET}"
      }
    }
  }
}
```

#### 環境変数設定（.env.mcp）

```bash
# Azure認証情報
AZURE_SUBSCRIPTION_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
AZURE_CLIENT_SECRET=your-client-secret

# リージョン設定（オプション）
AZURE_REGION=eastus

# タグ設定（オプション）
AZURE_DEFAULT_TAGS={"Environment":"Development","Project":"MCPIntegration"}
```

---

## ✅ 動作確認

### 基本接続テスト

```bash
# Claude Codeを再起動

# MCPサーバー一覧確認
# Claude Codeのコマンドパレット（Cmd+Shift+P）を開く
# "MCP: List Servers" を実行

# Azure MCPサーバーが表示されることを確認
# - Name: azure
# - Status: Running
# - Tools: 15+ available
```

### 機能テスト

#### 1. リソースグループ一覧取得

Claude Codeで以下のプロンプトを実行:

```
"Azureのリソースグループを一覧表示してください"
```

期待される出力:
```
Resource Groups in Subscription:
1. rg-production-eastus
2. rg-development-westus
3. rg-testing-centralus
...
```

#### 2. ストレージアカウント作成（テスト）

```
"Azure Blob Storageアカウント 'testmcpsa001' を eastus リージョンに作成してください（Dry Run）"
```

期待される出力:
```
Dry Run - Storage Account Creation Plan:
- Name: testmcpsa001
- Region: eastus
- SKU: Standard_LRS
- Kind: StorageV2
- Estimated Cost: ~$0.02/GB/month
```

#### 3. Cosmos DB接続テスト

```
"Cosmos DBアカウント 'my-cosmosdb' のエンドポイント情報を取得してください"
```

---

## 🛠️ 使用例とベストプラクティス

### ユースケース1: Azure Blob Storageへのファイルアップロード

```
"Claude Code, 以下のファイルをAzure Blob Storageにアップロードしてください:
- ファイルパス: ./data/report.pdf
- ストレージアカウント: mystorageaccount
- コンテナー: reports
- Blob名: 2025/10/report_$(date +%Y%m%d).pdf
"
```

### ユースケース2: Azure Functions デプロイ

```
"Claude Code, Python Azure Functionをデプロイしてください:
- 関数名: mcp-data-processor
- ランタイム: Python 3.11
- トリガー: HTTP Trigger
- ソースディレクトリ: ./azure-functions/data-processor
- リソースグループ: rg-mcp-integration
"
```

### ユースケース3: Cosmos DB クエリ実行

```
"Claude Code, Cosmos DBからデータを取得してください:
- アカウント: my-cosmosdb-account
- データベース: ProductsDB
- コンテナー: Items
- クエリ: SELECT * FROM c WHERE c.category = 'Electronics' AND c.price < 500
"
```

### ベストプラクティス

#### 1. リソース命名規則

```bash
# リソースグループ: rg-<environment>-<region>
rg-production-eastus
rg-development-westus

# ストレージアカウント: <project><env>sa<number>
mcpintdevsa001
mcpprodsa001

# Cosmos DB: <project>-cosmosdb-<env>
mcp-cosmosdb-prod
mcp-cosmosdb-dev
```

#### 2. タグ管理

```json
{
  "Environment": "Production",
  "Project": "MCP Integration",
  "CostCenter": "Engineering",
  "Owner": "team@example.com",
  "ManagedBy": "Claude Code MCP"
}
```

#### 3. コスト管理

```
# コスト分析プロンプト例:
"Azure MCP, 先月のリソースグループ 'rg-production-eastus' の
コスト内訳を表示してください。上位5つのリソースを含めてください。"
```

---

## ⚠️ トラブルシューティング

### 問題1: 認証エラー "AADSTS50058"

**症状**: Azure ADログイン時にエラー

**解決策**:
```bash
# Azure CLIのトークンをクリア
az account clear

# 再ログイン
az login --use-device-code
```

### 問題2: サブスクリプション権限不足

**症状**: "Authorization failed" エラー

**解決策**:
```bash
# 現在のロール確認
az role assignment list --assignee <your-email>

# Contributor権限を付与（管理者に依頼）
az role assignment create \
  --role Contributor \
  --assignee <your-email> \
  --scope /subscriptions/<subscription-id>
```

### 問題3: MCPサーバーが起動しない

**症状**: Claude Codeで "Azure MCP Server: Not Running"

**診断**:
```bash
# ログ確認
tail -f ~/.claude/logs/mcp-azure.log

# 手動起動テスト
azure-mcp-server --config mcp-config/claude_desktop_config.json
```

**解決策**:
```bash
# 環境変数確認
echo $AZURE_SUBSCRIPTION_ID
echo $AZURE_TENANT_ID

# 不足している場合は .env.mcp に追加して再起動
```

### 問題4: リソース作成が失敗する

**症状**: "Conflict" または "ResourceExists" エラー

**解決策**:
```bash
# リソース名の重複確認
az resource list --name <resource-name>

# ユニークな名前で再試行
# 例: mystorage001 → mystorage$(uuidgen | cut -c1-8)
```

---

## 🔐 セキュリティのベストプラクティス

### 1. 最小権限の原則

```bash
# カスタムロール定義（推奨）
az role definition create --role-definition '{
  "Name": "MCP Server Limited",
  "Description": "Limited access for MCP Server operations",
  "Actions": [
    "Microsoft.Storage/storageAccounts/read",
    "Microsoft.Storage/storageAccounts/write",
    "Microsoft.DocumentDB/databaseAccounts/read"
  ],
  "NotActions": [
    "*/delete"
  ],
  "AssignableScopes": ["/subscriptions/<subscription-id>"]
}'

# ロール割り当て
az role assignment create \
  --role "MCP Server Limited" \
  --assignee <service-principal-id> \
  --scope /subscriptions/<subscription-id>
```

### 2. シークレット管理

```bash
# Azure Key Vaultを使用（推奨）
az keyvault create \
  --name mcp-keyvault \
  --resource-group rg-mcp-integration \
  --location eastus

# シークレット保存
az keyvault secret set \
  --vault-name mcp-keyvault \
  --name "AzureClientSecret" \
  --value "<your-secret>"

# MCP設定でKey Vault参照
# .env.mcp:
AZURE_CLIENT_SECRET="@Microsoft.KeyVault(SecretUri=https://mcp-keyvault.vault.azure.net/secrets/AzureClientSecret)"
```

### 3. ログ監視

```bash
# Azure Monitorでログ追跡
az monitor log-analytics workspace create \
  --resource-group rg-mcp-integration \
  --workspace-name mcp-logs

# MCP操作ログを送信
# claude_desktop_config.jsonに追加:
{
  "mcpServers": {
    "azure": {
      "env": {
        "AZURE_LOG_ANALYTICS_WORKSPACE_ID": "<workspace-id>",
        "AZURE_LOG_LEVEL": "INFO"
      }
    }
  }
}
```

---

## 📈 パフォーマンス最適化

### 1. リージョン選択

```bash
# レイテンシーテスト
az network watcher test-connectivity \
  --source-resource <your-vm> \
  --dest-resource <azure-service> \
  --protocol Tcp

# 推奨リージョン（日本からのアクセス）
# - Japan East (東日本)
# - Japan West (西日本)
# - Southeast Asia (シンガポール)
```

### 2. キャッシング

```json
// MCP設定でキャッシュ有効化
{
  "mcpServers": {
    "azure": {
      "env": {
        "AZURE_CACHE_ENABLED": "true",
        "AZURE_CACHE_TTL": "300"  // 5分
      }
    }
  }
}
```

### 3. バッチ操作

```
# 複数リソース一括作成プロンプト例:
"Azure MCP, 以下のストレージアカウントを一括作成してください:
- mcpdevsa001, mcpdevsa002, mcpdevsa003
- リージョン: eastus
- SKU: Standard_LRS
- 並列実行を有効化
"
```

---

## 🔄 更新とメンテナンス

### 拡張機能の更新

```bash
# VS Codeで自動更新を有効化（推奨）
# Settings > Extensions > Auto Update: All

# 手動更新確認
code --list-extensions | grep azure-mcp
code --install-extension ms-azuretools.vscode-azure-mcp-server --force

# 更新履歴確認
# VS Code > 拡張機能 > Azure MCP Server > Changelog
```

### 定期メンテナンス

```bash
# 月次チェックリスト:
# 1. 認証トークンの更新
az account get-access-token --query expiresOn

# 2. 未使用リソースのクリーンアップ
az resource list --resource-group rg-mcp-integration \
  --query "[?tags.ManagedBy=='Claude Code MCP' && provisioningState=='Succeeded']"

# 3. コスト分析
az consumption usage list \
  --start-date $(date -v-1m +%Y-%m-%d) \
  --end-date $(date +%Y-%m-%d)
```

---

## 📚 参考リンク

- **公式ドキュメント**: https://marketplace.visualstudio.com/items?itemName=ms-azuretools.vscode-azure-mcp-server
- **Azure MCP GitHub**: https://github.com/microsoft/vscode-azure-mcp-server
- **Azure SDK for JavaScript**: https://github.com/Azure/azure-sdk-for-js
- **MCP仕様書**: https://modelcontextprotocol.io/
- **Azure公式ドキュメント**: https://docs.microsoft.com/azure/

---

## 📝 フィードバック

本ガイドの改善提案や問題報告は以下へ:

- **Phase 4フィードバック**: `MCP_CANDIDATES_EVALUATION_REPORT.md` 参照
- **GitHub Issues**: Azure MCP Server リポジトリ
- **Microsoft Q&A**: https://learn.microsoft.com/answers/

---

**次のステップ**: [MEDIUM優先度候補の詳細評価](../MEDIUM_PRIORITY_EVALUATION.md) へ進む

**Phase 4実装計画**: [PHASE_4_IMPLEMENTATION_PLAN.md](../PHASE_4_IMPLEMENTATION_PLAN.md) 参照

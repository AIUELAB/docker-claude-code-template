# APIキー取得ガイド

**対象**: Claude Code Template MCP v2.0+
**最終更新**: 2025年10月12日

---

## 📖 目次

1. [APIキー管理の基本](#apiキー管理の基本)
2. [GitHub Token](#github-token)
3. [Brave Search API](#brave-search-api)
4. [Firecrawl API](#firecrawl-api)
5. [Smithery API](#smithery-api)
6. [OpenAI API](#openai-api)
7. [Anthropic API](#anthropic-api)
8. [リモートMCPサーバー](#リモートmcpサーバー)
9. [APIキーの設定方法](#apiキーの設定方法)
10. [セキュリティベストプラクティス](#セキュリティベストプラクティス)

---

## APIキー管理の基本

### 必要なAPIキー

| サービス | 必須度 | 用途 | 無料枠 |
|---------|--------|------|--------|
| GitHub Token | 高 | GitHub統合（Issue/PR/コード検索） | ✅ |
| Brave Search | 中 | Web/画像/ニュース/動画検索 | ✅ (2,000 req/月) |
| OpenAI API | 中 | GPT-5 Pro等のLLM利用 | ❌（従量課金） |
| Firecrawl | 低 | 高度なWebスクレイピング | ✅ (500 pages/月) |
| Smithery | 低 | MCPサーバー管理高度機能 | ✅ |

---

### .env.mcpファイル

APIキーは`.env.mcp`ファイルで管理します:

```bash
# .env.mcp.example をコピー
cp .env.mcp.example .env.mcp

# 取得したAPIキーを設定
vi .env.mcp
```

**テンプレート**:
```bash
# GitHub（必須）
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Brave Search（推奨）
BRAVE_API_KEY=BSA-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# OpenAI（コスト追跡・GPT-5 Pro使用時）
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Firecrawl（高度なスクレイピング時）
FIRECRAWL_API_KEY=fc-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# Smithery（高度なMCP管理時）
SMITHERY_API_KEY=sm_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

---

## GitHub Token

### 取得方法

#### ステップ1: GitHub Settingsにアクセス

1. GitHubにログイン
2. 右上のプロフィール画像をクリック
3. **Settings** を選択

---

#### ステップ2: Developer settingsに移動

1. 左サイドバーの一番下にある **Developer settings** をクリック

---

#### ステップ3: Personal access tokensを作成

1. **Personal access tokens** → **Tokens (classic)** を選択
2. **Generate new token** → **Generate new token (classic)** をクリック

---

#### ステップ4: トークンの設定

**Note**: `Claude Code MCP Template`（用途を記載）

**Expiration**: `90 days`（90日後に期限切れ、または`No expiration`で無期限）

**Select scopes**: 以下を選択
- ✅ `repo` - リポジトリへの完全アクセス
  - `repo:status` - コミットステータスへのアクセス
  - `repo_deployment` - デプロイステータスへのアクセス
  - `public_repo` - 公開リポジトリへのアクセス
  - `repo:invite` - リポジトリへの招待の受け入れ
- ✅ `workflow` - GitHub Actionsワークフローの更新
- ✅ `read:org` - 組織とチームのメンバーシップ読み取り
- ✅ `read:discussion` - ディスカッションの読み取り

---

#### ステップ5: トークンをコピー

1. **Generate token** をクリック
2. 表示されたトークン（`ghp_...`）をコピー
3. ⚠️ **警告**: ページを離れるとトークンは二度と表示されません

---

#### ステップ6: 設定ファイルに追加

```bash
# .env.mcpに追加
echo 'GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp

# または GITHUB_PAT（どちらでも可）
echo 'GITHUB_PAT=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### 検証

```bash
# GitHubAPIが正しく動作するか確認
curl -H "Authorization: token ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx" \
  https://api.github.com/user

# Claude Codeから確認
# Claude Codeで以下を入力:
# "GitHubでmy-userのリポジトリ一覧を取得して"
```

---

## Brave Search API

### 取得方法

#### ステップ1: Brave Search APIサイトにアクセス

<https://brave.com/search/api/>

---

#### ステップ2: アカウント作成

1. **Sign up** をクリック
2. メールアドレスとパスワードを入力
3. メール認証を完了

---

#### ステップ3: APIキーを生成

1. ダッシュボードにログイン
2. **API Keys** タブを選択
3. **Create New Key** をクリック
4. キー名を入力（例: `Claude Code MCP`）
5. **Create** をクリック

---

#### ステップ4: APIキーをコピー

1. 生成されたAPIキー（`BSA-...`）をコピー
2. 安全な場所に保存

---

#### ステップ5: 設定ファイルに追加

```bash
# .env.mcpに追加
echo 'BRAVE_API_KEY=BSA-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### 無料枠と料金

| プラン | リクエスト数 | 料金 |
|--------|-------------|------|
| Free | 2,000 req/月 | 無料 |
| Basic | 15,000 req/月 | $5/月 |
| Pro | 50,000 req/月 | $15/月 |

---

### 検証

```bash
# Brave Search APIが正しく動作するか確認
curl -H "X-Subscription-Token: BSA-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx" \
  "https://api.search.brave.com/res/v1/web/search?q=test"

# Claude Codeから確認
# "Brave Searchで'Python MCP tutorial'を検索して"
```

---

## Firecrawl API

### 取得方法

#### ステップ1: Firecrawlサイトにアクセス

<https://firecrawl.dev/>

---

#### ステップ2: アカウント作成

1. **Sign up** をクリック
2. GitHubまたはメールでサインアップ

---

#### ステップ3: ダッシュボードにアクセス

1. ログイン後、ダッシュボードに移動
2. **API Keys** セクションを表示

---

#### ステップ4: APIキーをコピー

1. デフォルトで生成されているAPIキー（`fc-...`）をコピー
2. または **Generate New Key** で新しいキーを作成

---

#### ステップ5: 設定ファイルに追加

```bash
# .env.mcpに追加
echo 'FIRECRAWL_API_KEY=fc-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### 無料枠と料金

| プラン | ページ数 | 料金 |
|--------|---------|------|
| Free | 500 pages/月 | 無料 |
| Starter | 5,000 pages/月 | $29/月 |
| Pro | 50,000 pages/月 | $249/月 |

---

### 検証

```bash
# Firecrawl APIが正しく動作するか確認
curl -X POST https://api.firecrawl.dev/v0/scrape \
  -H "Authorization: Bearer fc-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Claude Codeから確認
# "Firecrawlでhttps://example.comをスクレイピングして"
```

---

## Smithery API

### 取得方法

#### ステップ1: Smitheryサイトにアクセス

<https://smithery.ai/>

---

#### ステップ2: アカウント作成

1. **Sign up** をクリック
2. GitHubまたはメールでサインアップ

---

#### ステップ3: APIキーを生成

1. ダッシュボードにログイン
2. **Settings** → **API Keys** を選択
3. **Generate New Key** をクリック
4. キー名を入力（例: `Claude Code MCP`）

---

#### ステップ4: APIキーをコピー

1. 生成されたAPIキー（`sm_...`）をコピー

---

#### ステップ5: 設定ファイルに追加

```bash
# .env.mcpに追加
echo 'SMITHERY_API_KEY=sm_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### 検証

```bash
# Smithery MCPサーバーの使用（Claude Code内）
# "Smitheryでobsidian MCPサーバーを検索して"
```

---

## OpenAI API

### 取得方法

#### ステップ1: OpenAI Platformにアクセス

<https://platform.openai.com/>

---

#### ステップ2: アカウント作成

1. **Sign up** をクリック
2. メールアドレスまたはGoogleアカウントで登録

---

#### ステップ3: 支払い情報の登録

1. **Billing** → **Payment methods** を選択
2. クレジットカードを登録
3. 初回$5のクレジットが付与されます

---

#### ステップ4: APIキーを生成

1. **API keys** タブを選択
2. **Create new secret key** をクリック
3. キー名を入力（例: `Claude Code MCP`）
4. **Permissions**: `All`（または`Read/Write`）を選択

---

#### ステップ5: APIキーをコピー

1. 生成されたAPIキー（`sk-proj-...`）をコピー
2. ⚠️ **警告**: ページを離れるとキーは二度と表示されません

---

#### ステップ6: 設定ファイルに追加

```bash
# .env.mcpに追加
echo 'OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp

# または環境変数に設定（永続化）
echo 'export OPENAI_API_KEY="sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"' >> ~/.bashrc
source ~/.bashrc
```

---

### 料金（GPT-5 Pro）

| モデル | 入力 | 出力 |
|--------|------|------|
| GPT-5 Pro | $15/1M tokens | $60/1M tokens |
| GPT-4o | $2.50/1M tokens | $10/1M tokens |
| GPT-4o mini | $0.15/1M tokens | $0.60/1M tokens |

---

### 検証

```bash
# OpenAI APIが正しく動作するか確認
curl https://api.openai.com/v1/chat/completions \
  -H "Authorization: Bearer sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-5-pro",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'

# Python統合でコスト追跡
python -c "from src.openai_integration import get_openai_integration; openai = get_openai_integration(); print(openai.gpt5_pro('Hello!'))"
```

---

## Anthropic API

### 取得方法

#### ステップ1: Anthropic Consoleにアクセス

<https://console.anthropic.com/>

---

#### ステップ2: アカウント作成

1. **Sign up** をクリック
2. メールアドレスで登録

---

#### ステップ3: APIキーを生成

1. **API Keys** タブを選択
2. **Create Key** をクリック
3. キー名を入力（例: `Claude Code MCP`）

---

#### ステップ4: APIキーをコピー

1. 生成されたAPIキー（`sk-ant-...`）をコピー

---

#### ステップ5: 設定ファイルに追加

```bash
# .env.mcpに追加
echo 'ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### 料金（Claude 3.5 Sonnet）

| モデル | 入力 | 出力 |
|--------|------|------|
| Claude 3.5 Sonnet | $3/1M tokens | $15/1M tokens |
| Claude 3 Opus | $15/1M tokens | $75/1M tokens |
| Claude 3 Haiku | $0.25/1M tokens | $1.25/1M tokens |

---

## リモートMCPサーバー

### Linear API

#### 取得方法

1. <https://linear.app/settings/api> にアクセス
2. **Create new API key** をクリック
3. キー名を入力（例: `Claude Code MCP`）
4. **Create** をクリック
5. 生成されたAPIキーをコピー

```bash
# .env.mcpに追加
echo 'LINEAR_API_KEY=lin_api_xxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### Notion API

#### 取得方法

1. <https://www.notion.so/my-integrations> にアクセス
2. **New integration** をクリック
3. 名前を入力（例: `Claude Code MCP`）
4. **Submit** をクリック
5. **Internal Integration Token** をコピー

```bash
# .env.mcpに追加
echo 'NOTION_API_KEY=secret_xxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### Sentry API

#### 取得方法

1. <https://sentry.io/settings/account/api/auth-tokens/> にアクセス
2. **Create New Token** をクリック
3. トークン名を入力（例: `Claude Code MCP`）
4. **Scopes**: `project:read`, `event:read`, `issue:read` を選択
5. **Create Token** をクリック

```bash
# .env.mcpに追加
echo 'SENTRY_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

### Apidog API

#### 取得方法

1. Apidogダッシュボードにログイン
2. **Settings** → **API** を選択
3. **Generate API Key** をクリック

```bash
# .env.mcpに追加
echo 'APIDOG_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
```

---

## APIキーの設定方法

### 方法1: .env.mcpファイル（推奨）

```bash
# .env.mcpに設定
cat > .env.mcp << 'EOF'
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
BRAVE_API_KEY=BSA-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
FIRECRAWL_API_KEY=fc-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
SMITHERY_API_KEY=sm_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
EOF

# 権限を制限
chmod 600 .env.mcp
```

---

### 方法2: 環境変数（永続化）

```bash
# ~/.bashrc または ~/.zshrc に追加
cat >> ~/.bashrc << 'EOF'
export GITHUB_TOKEN="ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export BRAVE_API_KEY="BSA-xxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export OPENAI_API_KEY="sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
EOF

# 再読み込み
source ~/.bashrc
```

---

### 方法3: 専用ディレクトリ（プロジェクト推奨）

```bash
# /Users/admin/Documents/keyディレクトリに保存
mkdir -p /Users/admin/Documents/key
cat > /Users/admin/Documents/key/github.token << 'EOF'
ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
EOF

# 権限を制限
chmod 600 /Users/admin/Documents/key/*.token

# 自動ロードスクリプト
./scripts/load-keys.sh
```

---

### 設定の確認

```bash
# 環境変数を確認
echo $GITHUB_TOKEN
echo $BRAVE_API_KEY

# .env.mcpから読み込み
source .env.mcp
echo $GITHUB_TOKEN
```

---

## セキュリティベストプラクティス

### 1. APIキーを絶対にコミットしない

```bash
# .gitignoreに追加済み
.env
.env.mcp
*.token
*.key
```

---

### 2. 権限を最小限に

- GitHubトークン: 必要なスコープのみ選択
- OpenAI APIキー: 必要なPermissionsのみ付与

---

### 3. 定期的にローテーション

- GitHub Token: 90日ごと
- OpenAI API Key: 6ヶ月ごと
- その他: 必要に応じて

---

### 4. 漏洩時の対応

#### ステップ1: 即座に無効化

1. 該当サービスのダッシュボードにアクセス
2. 漏洩したキーを削除・無効化

---

#### ステップ2: 新しいキーを生成

1. 新しいAPIキーを生成
2. `.env.mcp`ファイルを更新

---

#### ステップ3: Gitから削除

```bash
# Git履歴から削除（BFG Repo-Cleaner使用）
bfg --delete-files .env.mcp

# または git filter-branch（非推奨）
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch .env.mcp" \
  --prune-empty --tag-name-filter cat -- --all
```

---

### 5. シークレット検出ツール

```bash
# Gitleaksでスキャン
gitleaks detect --source . --verbose

# プロジェクト独自のチェックスクリプト
python scripts/check_no_secrets.py
```

---

## 関連ドキュメント

- [README.md](../README.md) - プロジェクト概要
- [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md) - 開発ガイド
- [TROUBLESHOOTING_GUIDE.md](TROUBLESHOOTING_GUIDE.md) - トラブルシューティング

---

**最終更新**: 2025年10月12日
**バージョン**: 1.0.0

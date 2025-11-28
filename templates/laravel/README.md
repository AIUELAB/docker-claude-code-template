# Laravel Boost

Claude Code + MCP連携に最適化されたLaravel開発テンプレート

---

## 🤖 Claude Codeで開発効率10倍！

このテンプレートは **Claude Code** と組み合わせると最強です。

### Claude Codeとは？

AIアシスタントがターミナルで対話形式で開発をサポートしてくれるCLIツールです。
「新しいCRUD機能を作って」と言うだけで、Controller, Model, Migration, Testが自動生成されます。

### 📥 Claude Codeの導入（3ステップ）

**Step 1: インストール**

```bash
# macOS/Linux/WSL
curl -fsSL https://claude.ai/install.sh | bash

# Windows PowerShell
irm https://claude.ai/install.ps1 | iex

# Homebrew (macOS)
brew install --cask claude-code
```

**Step 2: 確認**

```bash
claude doctor
```

**Step 3: このプロジェクトで起動**

```bash
cd /path/to/this-project
claude
```

### 🚀 セットアップ（Claude Code使用）

Claude Codeに話しかけるだけ：

```
セットアップして
```

または `/setup` コマンドを実行

---

## Features

- **Laravel 11 + PHP 8.3** - 最新のLaravelフレームワーク
- **Claude Code統合** - AI支援開発に最適化されたCLAUDE.md
- **🆕 Laravel Boost** - プロジェクト構成を自動検出し、動的にガイドライン生成
- **MCP連携** - filesystem, GitHub, Context7, Supabase対応
- **Docker環境** - 開発環境を即座に構築
- **カスタムスラッシュコマンド** - `/artisan`, `/make-feature`, `/test`, `/migrate`, `/deploy`, `/boost`
- **CI/CD** - GitHub Actions による自動テスト・デプロイ
- **Clean Architecture** - Repository + Service パターン

## 🚀 Laravel Boost（自動構成検出）

パッケージをインストールした後、`/boost` コマンドを実行すると：

1. **Laravelバージョン検出**: 10.x / 11.x / 12.x
2. **パッケージ検出**: Livewire, Inertia, Filament, Pest など
3. **動的ガイドライン生成**: 検出されたパッケージに最適化されたCLAUDE.mdセクション

```bash
# プレビュー
./scripts/laravel-boost.sh --dry-run

# 実行
./scripts/laravel-boost.sh --backup
```

対応パッケージ:
- 認証: Breeze, Jetstream, Sanctum, Passport
- フロントエンド: Livewire, Inertia.js, Vue.js, React
- 管理画面: Filament, Nova
- 開発ツール: Pest, Larastan, Debugbar, Horizon, Telescope

## 📖 手動セットアップ（Claude Codeを使わない場合）

### 前提条件

- Docker & Docker Compose
- Git

### Quick Start

```bash
# リポジトリをクローン
git clone https://github.com/AIUELAB/laravel-claude-code-template.git my-project
cd my-project

# 環境変数をコピー
cp .env.example .env

# Docker起動
docker compose up -d

# 依存関係インストール
docker compose exec app composer install

# アプリケーションキー生成
docker compose exec app php artisan key:generate

# マイグレーション実行
docker compose exec app php artisan migrate
```

### アクセス

| Service | URL |
|---------|-----|
| Application | http://localhost:8080 |
| Mailpit | http://localhost:8025 |
| MySQL | localhost:3306 |
| Redis | localhost:6379 |

## Project Structure

```
.
├── .claude/
│   └── commands/           # カスタムスラッシュコマンド
│       ├── artisan.md      # Artisan実行
│       ├── make-feature.md # 機能生成
│       ├── test.md         # テスト実行
│       ├── migrate.md      # マイグレーション
│       └── deploy.md       # デプロイチェックリスト
├── .github/
│   └── workflows/          # GitHub Actions CI/CD
├── app/
│   ├── Http/               # Controllers, Requests, Resources
│   ├── Domain/             # Business logic
│   │   ├── Models/
│   │   ├── Services/
│   │   └── Repositories/
│   └── Infrastructure/     # External services
├── docker/                 # Docker設定
├── mcp-config/
│   └── profiles/           # MCPプロファイル
└── CLAUDE.md               # Claude Code指示書
```

## Slash Commands

| Command | Description |
|---------|-------------|
| `/artisan` | Artisanコマンドを実行 |
| `/make-feature` | 完全な機能を生成（Controller, Service, Repository, Tests） |
| `/test` | PHPUnitテストを実行 |
| `/migrate` | マイグレーションを実行（安全チェック付き） |
| `/deploy` | デプロイチェックリストを表示 |
| `/boost` | 🆕 プロジェクト構成を検出し、動的にCLAUDE.mdを更新 |

## MCP Profiles

| Profile | Tokens | MCPs |
|---------|--------|------|
| `minimal` | ~600 | filesystem |
| `standard` | ~1,800 | filesystem, github, context7 |
| `full` | ~3,500 | + postgres, brave-search, supabase |

## Development

### テスト実行

```bash
docker compose exec app php artisan test
```

### コードスタイル

```bash
# フォーマット
docker compose exec app ./vendor/bin/pint

# 静的解析
docker compose exec app ./vendor/bin/phpstan analyse
```

### 新機能追加

```bash
# Claude Codeで /make-feature Product を実行すると：
# - Model + Migration + Factory + Seeder
# - Controller (API Resource)
# - Form Requests
# - Repository Interface + Implementation
# - Service
# - Tests
# が自動生成されます
```

## Docker Commands

```bash
# 起動
docker compose up -d

# 停止
docker compose down

# ログ確認
docker compose logs -f app

# コンテナに入る
docker compose exec app bash

# キャッシュクリア
docker compose exec app php artisan optimize:clear
```

## ❓ 困ったら

Claude Codeに聞いてみてください：
- 「新しいCRUD機能を追加したい」
- 「APIエンドポイントを作りたい」
- 「このエラーの意味を教えて」

**初心者の質問大歓迎です！**

## License

MIT License

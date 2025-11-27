# Claude Code テンプレートガイド

このドキュメントは、Claude Code + MCP連携に最適化されたプロジェクトテンプレートの使用方法を説明します。

## 利用可能なテンプレート

| テンプレート | 用途 | 主要技術 |
|-------------|------|---------|
| [ios-template](../ios-template/) | iOSアプリ開発 | Swift 6, SwiftUI, MVVM |
| [laravel-template](../laravel-template/) | Webバックエンド | PHP 8.3, Laravel 11, Docker |
| [nextjs-template](../nextjs-template/) | Webフルスタック | Next.js 15, TypeScript, React 19 |

## クイックスタート

### 1. テンプレートをコピー

```bash
# 例: Next.jsプロジェクトを作成
cp -r nextjs-template ~/Projects/my-new-app
cd ~/Projects/my-new-app
```

### 2. 初期セットアップ

```bash
# 対話式セットアップを実行
make init
```

これにより以下が行われます：
1. プロジェクト名の入力
2. `.env`ファイルの生成
3. APIキーの自動読み込み（~/Documents/key/ から）
4. 依存関係のインストール
5. 環境変数の検証

### 3. 開発開始

```bash
make run
```

## テンプレート共通構造

各テンプレートには以下の共通ファイルが含まれます：

```
template/
├── .claude/
│   └── commands/          # スラッシュコマンド
├── scripts/
│   ├── setup-project.sh   # 初期セットアップスクリプト
│   └── validate-env.py    # 環境変数検証スクリプト
├── mcp-config/
│   └── claude_desktop_config.json  # MCP設定
├── .env.example           # 環境変数テンプレート
├── .env.mcp.example       # MCP環境変数テンプレート
├── .gitignore             # Git除外設定
├── CLAUDE.md              # Claude Code開発ガイド
├── Makefile               # 統一コマンド
├── README.md              # プロジェクト概要
└── SETUP.md               # セットアップガイド
```

## 環境変数の管理

### セキュリティ設計

テンプレートは以下の安全設計を採用しています：

1. **CHANGE_ME プレースホルダー**
   - 重要な設定項目に `CHANGE_ME` を設定
   - 変更されていない場合は検証スクリプトがエラーを出力

2. **環境変数の完全分離**
   - `.env` / `.env.local` は `.gitignore` に含まれる
   - コミットされるのは `.env.example` のみ

3. **実行時検証**
   - `make validate` で環境変数の形式を検証
   - APIキーの形式チェック（`sk-ant-`, `sk-`, `ghp_` など）

### 環境変数ファイル

| ファイル | 用途 | Git管理 |
|---------|------|--------|
| `.env.example` | テンプレート | ✅ コミットする |
| `.env` | 本番設定 | ❌ コミットしない |
| `.env.local` | Next.js用 | ❌ コミットしない |
| `.env.mcp` | MCP設定 | ❌ コミットしない |

### 共有APIキーの自動読み込み

`~/Documents/key/` に以下のファイルがある場合、セットアップ時に自動読み込みされます：

```
~/Documents/key/
├── anthropic_api_key.txt      # Anthropic APIキー
├── OPENAI_API_KEY.txt         # OpenAI APIキー
├── GITHUB_PAT_key.txt         # GitHub Token
└── ...
```

## Makefileコマンド

すべてのテンプレートで共通のコマンドが利用可能です：

```bash
make help         # コマンド一覧を表示
make init         # 初回セットアップ（対話式）
make setup        # 依存関係をインストール
make setup-fast   # 高速インストール（uv/pnpm使用）
make validate     # 環境変数を検証
make test         # テストを実行
make lint         # リントを実行
make format       # コードフォーマット
make run          # 開発サーバーを起動
make clean        # キャッシュを削除
make info         # プロジェクト情報を表示
```

## スラッシュコマンド

各テンプレートには、開発を効率化するスラッシュコマンドが用意されています。

### 共通コマンド

| コマンド | 説明 |
|---------|------|
| `/test` | テストを実行 |
| `/lint` | リント＆フォーマット |

### テンプレート固有コマンド

**iOS**:
- `/add-screen` - 新しい画面を追加
- `/build` - Xcodeビルド

**Laravel**:
- `/artisan` - Artisanコマンド実行
- `/make-feature` - 機能一式を作成
- `/migrate` - マイグレーション実行

**Next.js**:
- `/add-page` - 新しいページを追加
- `/add-api` - APIルートを追加
- `/add-component` - コンポーネントを追加

## MCPプロファイル

各テンプレートは、用途に応じたMCPプロファイルを提供しています：

| プロファイル | 有効なMCP | 用途 |
|-------------|----------|------|
| `minimal` | filesystem, GitHub | 最小構成・最速 |
| `standard` | + Context7 | ドキュメント参照あり |
| `full` | + Supabase, Playwright | フル機能 |

## Supabase使用時の注意

⚠️ **重要**: Supabaseを使用する場合は、必ず新しいプロジェクトを作成してください。

テンプレートのSupabaseキーを流用すると：
- データの混在が発生
- 他プロジェクトのデータにアクセス可能になる
- セキュリティリスクが増大

**正しい手順**:
1. [Supabase Dashboard](https://supabase.com/dashboard)で新規プロジェクト作成
2. 生成されたURL・キーを`.env`に設定
3. `make validate`で検証

## トラブルシューティング

### CHANGE_MEが残っている

```
❌ PROJECT_NAME がプレースホルダーのままです
```

→ `.env`ファイルで該当項目を実際の値に変更

### APIキー形式エラー

```
⚠️ ANTHROPIC_API_KEY: "sk-ant-" で始まる必要があります
```

→ 正しい形式のAPIキーを設定

### 仮想環境が見つからない

```bash
# Python仮想環境を作成
make setup

# または高速版（uvが必要）
make setup-fast
```

### make: *** No rule to make target

→ 対応するターゲットがテンプレート固有のMakefileで未定義。`make help`で確認

## 新しいテンプレートの作成

1. `shared/`から共通ファイルをコピー
2. `CLAUDE.md`をプロジェクト固有に編集
3. `.env.example`に必要な環境変数を追加
4. `Makefile`でプロジェクト固有のターゲットを追加
5. `scripts/validate-env.py`で必須変数を定義
6. スラッシュコマンドを追加（`.claude/commands/`）

## 参考リンク

- [Claude Code Documentation](https://docs.anthropic.com/claude-code)
- [MCP Protocol](https://modelcontextprotocol.io/)
- [AIUELAB GitHub](https://github.com/AIUELAB)

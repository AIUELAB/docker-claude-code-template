# AIUELAB Template CLI

Claude Code + MCP最適化プロジェクトを簡単に作成するCLIツール。

## インストール

```bash
# グローバルインストール（推奨）
./install.sh

# または直接実行
./create-project.py
```

## 使用方法

### インタラクティブモード

```bash
aiuelab
# または
./create-project.py
```

対話式でテンプレート選択、プロジェクト名、パスを入力。

### コマンドラインモード

```bash
# テンプレート一覧
aiuelab list

# プロジェクト作成
aiuelab new nextjs my-app
aiuelab new laravel my-api
aiuelab new swift-ios MyApp --path ~/Projects/MyApp
aiuelab new python-cli my-tool
```

### エイリアス

短縮名でも指定可能：

```bash
aiuelab new ios MyApp      # → swift-ios
aiuelab new python my-tool # → python-cli
aiuelab new next my-app    # → nextjs
```

## 利用可能なテンプレート

| テンプレート | 説明 | 技術スタック |
|-------------|------|-------------|
| `swift-ios` | iOSアプリ | Swift 6, SwiftUI, Supabase, XcodeGen |
| `laravel` | Webバックエンド | PHP 8.3, Laravel 11, Supabase, Docker |
| `nextjs` | Webフルスタック | Next.js 15, TypeScript, React 19, TailwindCSS |
| `python-cli` | CLIツール | Python 3.11+, uv, Ruff, pytest |

## プロジェクト作成後

```bash
cd my-app

# テンプレート別の初期化
make init              # swift-ios, laravel
npm install            # nextjs
./scripts/setup.sh     # python-cli
```

## 機能

- ✅ ローカルテンプレートから高速コピー
- ✅ プロジェクト名のプレースホルダー自動置換
- ✅ 新規gitリポジトリを自動初期化
- ✅ 不要ファイル（.git, node_modules, venv等）を除外
- ✅ Claude Codeスラッシュコマンド設定済み

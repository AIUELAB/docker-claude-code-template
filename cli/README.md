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
aiuelab new ios MyApp --path ~/Projects/MyApp
```

## 利用可能なテンプレート

| テンプレート | 説明 | 技術スタック |
|-------------|------|-------------|
| `nextjs` | Webフルスタック | Next.js 15, TypeScript, React 19, TailwindCSS |
| `laravel` | Webバックエンド | PHP 8.3, Laravel 11, MySQL, Docker |
| `ios` | iOSアプリ | Swift 6, SwiftUI, MVVM, XcodeGen |

## プロジェクト作成後

```bash
cd my-app
make init    # 対話式セットアップ
make run     # 開発サーバー起動
```

## 機能

- ✅ GitHubから最新テンプレートをクローン
- ✅ 新規gitリポジトリを自動初期化
- ✅ 対話式セットアップスクリプト連携
- ✅ CHANGE_MEプレースホルダーで安全な環境変数管理

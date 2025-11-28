# Next.js + Claude Code テンプレート

Claude Code + MCP連携に最適化されたNext.js 15テンプレートです。

---

## 🤖 Claude Codeで開発効率10倍！

このテンプレートは **Claude Code** と組み合わせると最強です。

### Claude Codeとは？

AIアシスタントがターミナルで対話形式で開発をサポートしてくれるCLIツールです。
「新しいページを追加して」と言うだけで、ページ、コンポーネント、APIルートが自動生成されます。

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

## 特徴

- **Next.js 15** - App Router、Server Components、Server Actions
- **TypeScript** - 型安全な開発
- **TailwindCSS 4** - ユーティリティファーストCSS
- **Claude Code最適化** - MCP連携、スラッシュコマンド対応
- **テスト環境** - Vitest + Playwright

## 📖 手動セットアップ（Claude Codeを使わない場合）

### 前提条件

- Node.js 18以上
- npm または yarn

**Node.jsバージョン確認:**
```bash
node --version
```

### クイックスタート

```bash
# 1. テンプレートをクローン
git clone https://github.com/AIUELAB/nextjs-claude-code-template.git my-app
cd my-app

# 2. セットアップ
make init

# 3. 開発サーバー起動
make run
```

詳細は [SETUP.md](./SETUP.md) を参照してください。

## ディレクトリ構造

```
src/
├── app/                # Next.js App Router
├── components/         # UIコンポーネント
├── lib/               # ユーティリティ、フック
├── services/          # 外部API連携
└── types/             # TypeScript型定義
```

## コマンド

```bash
make run          # 開発サーバー起動
make build        # 本番ビルド
make test         # テスト実行
make lint         # リント
make format       # フォーマット
```

## Claude Code連携

このテンプレートはClaude Codeとの連携に最適化されています：

- **CLAUDE.md** - 開発ガイドライン
- **スラッシュコマンド** - `/add-page`, `/add-api`, `/test`
- **MCPプロファイル** - minimal/standard/full

## ❓ 困ったら

Claude Codeに聞いてみてください：
- 「新しいページを追加したい」
- 「APIルートを作りたい」
- 「このエラーの意味を教えて」

**初心者の質問大歓迎です！**

## ライセンス

MIT

# Next.js + Claude Code テンプレート

Claude Code + MCP連携に最適化されたNext.js 15テンプレートです。

## 特徴

- **Next.js 15** - App Router、Server Components、Server Actions
- **TypeScript** - 型安全な開発
- **TailwindCSS 4** - ユーティリティファーストCSS
- **Claude Code最適化** - MCP連携、スラッシュコマンド対応
- **テスト環境** - Vitest + Playwright

## クイックスタート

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

## ライセンス

MIT

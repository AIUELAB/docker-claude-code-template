# Next.js プロジェクト セットアップガイド

このドキュメントは、Next.jsテンプレートから新しいプロジェクトを作成する際のセットアップ手順を説明します。

## 前提条件

- **Node.js** 18.17以降
- **npm** 9以降（または pnpm 8以降）

## クイックスタート

```bash
# 1. セットアップスクリプトを実行
make init

# 2. .env.local を編集（.env.exampleをコピー）
cp .env.example .env.local
# CHANGE_ME を変更

# 3. 開発サーバーを起動
make run

# 4. ブラウザでアクセス
open http://localhost:3000
```

## 詳細セットアップ

### ステップ 1: 環境変数の設定

```bash
# 対話式セットアップ（推奨）
make init

# または手動で
cp .env.example .env.local
```

**注意**: Next.jsは`.env.local`を使用します（`.env`ではなく）

### ステップ 2: 依存関係のインストール

```bash
# npm（標準）
make setup

# pnpm（高速）- 推奨
make setup-fast
```

### ステップ 3: 開発サーバーの起動

```bash
make run
# または
npm run dev
```

http://localhost:3000 にアクセス

---

## セットアップチェックリスト

### 必須項目

- [ ] `.env.local`ファイルを作成した
- [ ] `PROJECT_NAME`を設定した
- [ ] `NEXT_PUBLIC_APP_URL`を確認した
- [ ] `make validate`がエラーなしで通過した
- [ ] `npm run dev`で開発サーバーが起動する

### オプション項目（使用する機能に応じて）

- [ ] **Supabase**: プロジェクトを作成し、URLとキーを設定
- [ ] **NextAuth**: `NEXTAUTH_SECRET`を生成
- [ ] **Stripe**: APIキーを設定
- [ ] **Vercel**: プロジェクトをリンク

---

## 利用可能なコマンド

### セットアップ

```bash
make init           # 初回セットアップ（対話式）
make setup          # npm install
make setup-fast     # pnpm install（高速）
make validate       # 環境変数検証
```

### 開発

```bash
make run            # 開発サーバー起動
make dev            # run のエイリアス
make build          # 本番ビルド
make start          # 本番サーバー起動
make preview        # ビルド + プレビュー
```

### テスト

```bash
make test           # ユニットテスト（Vitest）
make test-watch     # ウォッチモード
make test-coverage  # カバレッジ付き
make test-e2e       # E2Eテスト（Playwright）
make test-e2e-ui    # E2E UIモード
```

### コード品質

```bash
make lint           # ESLint
make lint-fix       # ESLint 自動修正
make format         # Prettier
make typecheck      # TypeScript型チェック
make check          # lint + typecheck
```

### データベース（Prisma使用時）

```bash
make db-push        # スキーマをDBにプッシュ
make db-migrate     # マイグレーション作成・実行
make db-studio      # Prisma Studio起動
make db-seed        # シードデータ投入
make db-reset       # DBリセット
```

### クリーンアップ

```bash
make clean          # .next削除
make clean-all      # node_modulesも削除
```

---

## プロジェクト構造

```
src/
├── app/                    # Next.js App Router
│   ├── (auth)/            # 認証ページグループ
│   ├── (dashboard)/       # ダッシュボードグループ
│   ├── api/               # API Routes
│   ├── layout.tsx         # ルートレイアウト
│   └── page.tsx           # ホームページ
├── components/
│   ├── ui/                # 再利用可能UIコンポーネント
│   └── features/          # 機能別コンポーネント
├── lib/
│   ├── actions/           # Server Actions
│   ├── hooks/             # カスタムフック
│   ├── utils/             # ユーティリティ関数
│   └── validations/       # Zodスキーマ
├── services/              # 外部APIクライアント
└── types/                 # TypeScript型定義
```

---

## MCP連携（Claude Code使用時）

### 推奨MCPプロファイル

| プロファイル | 用途 |
|-------------|------|
| **minimal** | filesystem + GitHub のみ |
| **standard** | + Context7 (ドキュメント参照) |
| **full** | + Playwright + Supabase |

### 使用例

```
// Claude Codeで
"新しいページを /about に追加して"
"ログインフォームをServer Actionsで実装して"
"E2Eテストを追加して"
```

---

## トラブルシューティング

### よくある問題

#### 1. 環境変数が読み込まれない

```bash
# .env.local を使用しているか確認
ls -la .env*

# NEXT_PUBLIC_ プレフィックスを確認（クライアント側で使う場合）
```

#### 2. ビルドエラー

```bash
# キャッシュをクリア
make clean

# 型チェック
make typecheck

# 依存関係を再インストール
make clean-all && make setup
```

#### 3. ポートが使用中

```bash
# 3000番ポートを使用中のプロセスを確認
lsof -i :3000

# 別のポートで起動
npm run dev -- -p 3001
```

#### 4. TypeScriptエラー

```bash
# 型定義を確認
npx tsc --noEmit

# node_modules/.cache をクリア
rm -rf node_modules/.cache
```

---

## Vercelへのデプロイ

```bash
# Vercel CLIをインストール
npm i -g vercel

# プロジェクトをリンク
vercel link

# 環境変数を設定
vercel env pull

# デプロイ
vercel deploy
```

---

## 次のステップ

1. **CLAUDE.md**を確認 - Next.js開発ガイドライン
2. **README.md**を確認 - プロジェクト概要
3. `make run`で開発サーバー起動
4. Claude Codeで開発を開始！

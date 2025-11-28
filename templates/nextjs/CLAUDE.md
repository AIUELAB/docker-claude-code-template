# Claude Code Next.js開発 指示書

## 🌐 言語設定
**重要**: すべての応答は**日本語**で行ってください。

---

## 🚀 初回起動ガイド（重要）

### このプロジェクトを初めて開いた時

**Claude Codeは以下の手順でユーザーを対話的にガイドしてください：**

#### ステップ1: 歓迎メッセージ
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚡ Next.js プロジェクトへようこそ！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

React + Next.jsで、モダンなWebアプリを作りましょう！
サーバーサイドレンダリング、API Routes、
最新のReact 19機能が使えます。

初心者の方でも大丈夫。一緒に一歩ずつ進めていきます。
```

#### ステップ2: プロジェクト情報の収集（AskUserQuestionツールを使用）

1. **プロジェクト名**
   - 「プロジェクトの名前を教えてください」
   - 例: `my-portfolio`, `blog-app`

2. **何を作りたい？**
   - 「どんなサイト/アプリを作りたいですか？」
   - 例: ポートフォリオ、ブログ、ダッシュボード、ECサイト

3. **React/Next.js経験**
   - 「React/Next.jsの経験はどのくらいですか？」
   - 選択肢: 初心者 / 少し経験あり / 経験豊富

4. **バックエンド（データ保存）**
   - 「データをどこに保存しますか？」
   - 選択肢: Supabase / Firebase / 独自API / 未定

#### ステップ3: 環境セットアップ

```bash
# 1. パッケージをインストール
npm install

# 2. 開発サーバーを起動
npm run dev
```

**初心者向け説明：**
- 「npm install」= 必要なライブラリをダウンロード
- 「npm run dev」= 開発用サーバーを起動（自動リロード付き）

#### ステップ4: 動作確認

```bash
# ブラウザで開く
open http://localhost:3000
```

#### ステップ5: 完了メッセージ

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ セットアップ完了！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🌐 開発サーバー: http://localhost:3000

🎯 次にやること：
1. src/app/page.tsx を編集してトップページを変更
2. src/app/about/page.tsx を作成して新しいページを追加
3. 困ったらいつでも聞いてください！

💡 よく使うコマンド：
- npm run dev      # 開発サーバー起動
- npm run build    # 本番ビルド
- npm test         # テスト実行
- npm run lint     # コードチェック
```

---

## 📁 プロジェクト構造

```
src/
├── app/                    # App Router（ページ定義）
│   ├── page.tsx            # トップページ (/)
│   ├── layout.tsx          # 共通レイアウト
│   ├── about/
│   │   └── page.tsx        # /about ページ
│   └── api/                # APIエンドポイント
│       └── hello/route.ts  # /api/hello
├── components/
│   ├── ui/                 # 汎用UIコンポーネント
│   │   └── Button.tsx
│   └── features/           # 機能別コンポーネント
│       └── Header.tsx
├── lib/
│   ├── actions/            # Server Actions
│   ├── hooks/              # カスタムフック
│   └── utils/              # ユーティリティ関数
└── types/                  # TypeScript型定義
```

### 各フォルダの役割（初心者向け）

| フォルダ | 役割 | 編集頻度 |
|----------|------|----------|
| `app/` | ページを定義 | よく編集 |
| `components/` | 再利用可能なUI部品 | よく編集 |
| `lib/` | 共通ロジック | 機能追加時 |
| `types/` | TypeScriptの型 | 必要時 |

### ルーティングの仕組み

```
app/page.tsx          →  /
app/about/page.tsx    →  /about
app/blog/[slug]/page.tsx  →  /blog/記事名
app/api/hello/route.ts    →  /api/hello
```

**フォルダ名 = URL**になる、とてもシンプルな仕組みです！

---

## 🛠️ 開発コマンド

### 基本コマンド（コピペでOK）

```bash
# 🚀 開発サーバー起動
npm run dev

# 🔨 本番用ビルド
npm run build

# 🧪 テスト実行
npm test

# ✨ コードチェック
npm run lint

# 🎨 コード整形
npm run format
```

---

## 📝 コーディング規約

### ページの書き方

```tsx
// ✅ 良い例：シンプルなページ（Server Component）
// src/app/about/page.tsx

export default function AboutPage() {
  return (
    <main className="container mx-auto p-4">
      <h1 className="text-2xl font-bold">About</h1>
      <p>このサイトについての説明...</p>
    </main>
  );
}
```

### クライアントコンポーネントの書き方

```tsx
// ✅ 良い例：ボタンなどインタラクティブな要素
// src/components/ui/Counter.tsx
'use client';  // ← これが必要！

import { useState } from 'react';

export function Counter() {
  const [count, setCount] = useState(0);

  return (
    <button onClick={() => setCount(count + 1)}>
      クリック数: {count}
    </button>
  );
}
```

### Server Actionの書き方

```tsx
// ✅ 良い例：フォーム送信処理
// src/lib/actions/contact.ts
'use server';

export async function submitContact(formData: FormData) {
  const name = formData.get('name');
  const email = formData.get('email');

  // データベースに保存など...

  return { success: true };
}
```

---

## 🔑 重要な概念（初心者向け）

### Server Component vs Client Component

| 種類 | 特徴 | 使い所 |
|------|------|--------|
| Server Component | サーバーで実行、デフォルト | データ取得、SEO重要なページ |
| Client Component | ブラウザで実行、`'use client'`必要 | ボタン、フォーム、useState |

```tsx
// Server Component（デフォルト）
export default function Page() {
  // データベースから直接取得できる！
  const data = await fetchData();
  return <div>{data}</div>;
}

// Client Component
'use client';
export function Button() {
  // useState, onClickなどが使える
  const [clicked, setClicked] = useState(false);
  return <button onClick={() => setClicked(true)}>Click</button>;
}
```

---

## ❓ よくある質問

### Q: 'use client'って何？
ブラウザで動くコンポーネントに付ける印。useState、onClickなどを使う時に必要です。

### Q: Server Actionsって何？
フォーム送信などをサーバー側で処理する新しい方法。APIルートを作らなくてもOK！

### Q: TailwindCSSって何？
CSSを書かずにクラス名でスタイルを当てるツール。
```tsx
// 従来のCSS
<div style={{ padding: '16px', backgroundColor: 'blue' }}>

// Tailwind
<div className="p-4 bg-blue-500">
```

### Q: 新しいページを追加するには？
`app/`フォルダに新しいフォルダを作り、その中に`page.tsx`を作成するだけ！

```bash
# /contact ページを作る
mkdir -p src/app/contact
touch src/app/contact/page.tsx
```

---

## 🆘 困ったら

いつでも以下のように聞いてください：
- 「新しいページを追加したい」
- 「ボタンを押したら〇〇したい」
- 「APIを作りたい」
- 「このエラーの意味を教えて」

**初心者の質問大歓迎です！**

---

## 📚 参考リンク

- [Next.js公式ドキュメント](https://nextjs.org/docs)
- [React公式ドキュメント](https://react.dev)
- [TailwindCSS](https://tailwindcss.com/docs)
- [Vercel（デプロイ）](https://vercel.com)

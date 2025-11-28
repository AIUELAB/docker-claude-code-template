# 初回セットアップコマンド

Next.jsプロジェクトの初回セットアップを開始します。

## 実行手順

### 1. 歓迎メッセージを表示

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚡ Next.js セットアップウィザード
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

React + Next.jsでモダンなWebアプリを作りましょう！
```

### 2. ユーザーに質問（AskUserQuestionツールを使用）

**質問1: プロジェクト名**
- header: "プロジェクト名"
- question: "プロジェクトの名前を教えてください（例: my-portfolio, blog-app）"

**質問2: サイトの種類**
- header: "種類"
- question: "どんなサイト/アプリを作りたいですか？"
- options:
  - label: "ポートフォリオ"
    description: "自己紹介サイト"
  - label: "ブログ"
    description: "記事投稿サイト"
  - label: "ダッシュボード"
    description: "管理画面"
  - label: "その他"
    description: "上記以外"

**質問3: React/Next.js経験**
- header: "経験レベル"
- question: "React/Next.jsの経験はどのくらいですか？"
- options:
  - label: "初心者"
    description: "Reactを始めたばかり"
  - label: "少し経験あり"
    description: "簡単なサイトは作れる"
  - label: "経験豊富"
    description: "本格的な開発経験がある"

**質問4: バックエンド**
- header: "データ保存"
- question: "データをどこに保存しますか？"
- options:
  - label: "Supabase"
    description: "PostgreSQL + 認証（推奨）"
  - label: "Firebase"
    description: "Googleのサービス"
  - label: "独自API"
    description: "自分でAPIを作る"
  - label: "未定"
    description: "後で決める"

### 3. 環境セットアップ

```bash
# パッケージをインストール
npm install

# 開発サーバーを起動
npm run dev
```

**初心者向け説明を必ず行う：**
- 「npm install」= 必要なライブラリをダウンロード
- 「npm run dev」= 開発サーバーを起動（変更が自動反映）

### 4. 動作確認

```bash
open http://localhost:3000
```

### 5. 完了メッセージ

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ セットアップが完了しました！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🌐 開発サーバー: http://localhost:3000

🎯 次にやること：
1. src/app/page.tsx を編集してトップページを変更
2. src/app/about/page.tsx を作成して新しいページを追加

💡 困ったらいつでも聞いてください！
```

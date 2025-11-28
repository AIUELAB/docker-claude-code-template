# 初回セットアップコマンド

Laravelプロジェクトの初回セットアップを開始します。

## 実行手順

### 1. 歓迎メッセージを表示

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 Laravel セットアップウィザード
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PHPの人気フレームワーク「Laravel」で
Webアプリケーションを作りましょう！
```

### 2. ユーザーに質問（AskUserQuestionツールを使用）

**質問1: プロジェクト名**
- header: "プロジェクト名"
- question: "プロジェクトの名前を教えてください（例: my-blog, task-manager）"

**質問2: アプリの種類**
- header: "種類"
- question: "どんなアプリを作りたいですか？"
- options:
  - label: "Webサイト"
    description: "HTMLを返すWebアプリ"
  - label: "API"
    description: "JSONを返すAPIサーバー"
  - label: "両方"
    description: "Web + API"
  - label: "その他"
    description: "上記以外"

**質問3: PHP/Laravel経験**
- header: "経験レベル"
- question: "PHP/Laravelの経験はどのくらいですか？"
- options:
  - label: "初心者"
    description: "PHPを始めたばかり"
  - label: "少し経験あり"
    description: "簡単なサイトは作れる"
  - label: "経験豊富"
    description: "本格的な開発経験がある"

**質問4: データベース**
- header: "データベース"
- question: "使用するデータベースは？"
- options:
  - label: "MySQL"
    description: "最も一般的（推奨）"
  - label: "PostgreSQL"
    description: "高機能なDB"
  - label: "SQLite"
    description: "開発用（ファイルベース）"

### 3. 環境セットアップ

```bash
# Dockerコンテナを起動
docker compose up -d

# 依存関係をインストール
docker compose exec app composer install

# 環境設定
cp .env.example .env
docker compose exec app php artisan key:generate

# データベースセットアップ
docker compose exec app php artisan migrate
```

**初心者向け説明を必ず行う：**
- 「Docker」= 開発環境をパッケージ化したもの
- 「Composer」= PHPのパッケージ管理ツール
- 「migrate」= データベースのテーブルを作成するコマンド

### 4. 動作確認

```bash
open http://localhost:8080
```

### 5. 完了メッセージ

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ セットアップが完了しました！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🌐 アプリURL: http://localhost:8080

🎯 次にやること：
1. routes/web.php を編集してルートを追加
2. php artisan make:controller で新しいコントローラを作成

💡 困ったらいつでも聞いてください！
```

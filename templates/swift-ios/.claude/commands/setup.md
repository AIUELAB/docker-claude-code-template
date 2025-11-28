# 初回セットアップコマンド

iOSプロジェクトの初回セットアップを開始します。

## 実行手順

### 1. 歓迎メッセージを表示

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🍎 iOS アプリ セットアップウィザード
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SwiftUIを使って、iOSアプリを作りましょう！
初心者の方でも大丈夫、一歩ずつ進めましょう。
```

### 2. ユーザーに質問（AskUserQuestionツールを使用）

**質問1: アプリ名**
- header: "アプリ名"
- question: "アプリの名前を教えてください（例: MyTodoApp, PhotoGallery）"

**質問2: アプリの目的**
- header: "目的"
- question: "どんなアプリを作りたいですか？"
- options:
  - label: "ToDoリスト"
    description: "タスク管理アプリ"
  - label: "メモ・ノート"
    description: "テキストを保存するアプリ"
  - label: "写真・画像"
    description: "写真を管理・編集するアプリ"
  - label: "その他"
    description: "上記以外のアプリ"

**質問3: Swift/SwiftUI経験**
- header: "経験レベル"
- question: "Swift/SwiftUIの経験はどのくらいですか？"
- options:
  - label: "初心者"
    description: "Swiftを始めたばかり"
  - label: "少し経験あり"
    description: "簡単なアプリは作れる"
  - label: "経験豊富"
    description: "本格的な開発経験がある"

**質問4: データ保存**
- header: "バックエンド"
- question: "データをどこに保存しますか？"
- options:
  - label: "ローカルのみ"
    description: "端末内にだけ保存"
  - label: "Supabase"
    description: "クラウドデータベース（推奨）"
  - label: "Firebase"
    description: "Googleのサービス"
  - label: "未定"
    description: "後で決める"

### 3. 環境セットアップ

```bash
# XcodeGenでプロジェクト生成
cd App && xcodegen generate

# Xcodeで開く
open App/MyApp.xcodeproj
```

**初心者向け説明を必ず行う：**
- 「XcodeGen」= プロジェクト設定をファイルで管理するツール
- 「.xcodeproj」= Xcodeで開くためのファイル

### 4. 完了メッセージ

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ セットアップが完了しました！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 次にやること：
1. Xcodeで ▶️ ボタンを押してシミュレータで実行
2. App/Sources/Features/Home/HomeView.swift を編集

💡 困ったらいつでも聞いてください！
```

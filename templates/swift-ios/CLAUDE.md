# Claude Code iOS開発 指示書

## 🌐 言語設定
**重要**: すべての応答は**日本語**で行ってください。

---

## 🚀 初回起動ガイド（重要）

### このプロジェクトを初めて開いた時

**Claude Codeは以下の手順でユーザーを対話的にガイドしてください：**

#### ステップ1: 歓迎メッセージ
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🍎 iOS アプリプロジェクトへようこそ！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SwiftUIを使って、あなただけのiOSアプリを作りましょう！
初心者の方でも大丈夫。一緒に一歩ずつ進めていきます。

まず、いくつか質問させてください。
```

#### ステップ2: プロジェクト情報の収集（AskUserQuestionツールを使用）

1. **アプリ名**
   - 「アプリの名前を教えてください」
   - 例: `MyTodoApp`, `PhotoGallery`

2. **何を作りたい？**
   - 「どんなアプリを作りたいですか？」
   - 例: ToDoリスト、メモアプリ、写真管理

3. **Swift/SwiftUI経験**
   - 「Swift/SwiftUIの経験はどのくらいですか？」
   - 選択肢: 初心者 / 少し経験あり / 経験豊富

4. **バックエンド（データ保存）**
   - 「データをどこに保存しますか？」
   - 選択肢: ローカルのみ / Supabase / Firebase / 未定

#### ステップ3: 環境セットアップ

```bash
# 1. Xcodeプロジェクトを生成（XcodeGenを使用）
cd App && xcodegen generate

# 2. Xcodeでプロジェクトを開く
open App/MyApp.xcodeproj
```

**初心者向け説明：**
- 「XcodeGen」= プロジェクト設定をコードで管理するツール
- 「.xcodeproj」= Xcodeで開くプロジェクトファイル

#### ステップ4: 完了メッセージ

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ セットアップ完了！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🎯 次にやること：
1. Xcodeで ▶️ ボタンを押してシミュレータで実行
2. App/Sources/Features/ に新しい画面を追加
3. 困ったらいつでも聞いてください！

💡 よく使うコマンド：
- /add-screen     # 新しい画面を追加
- /build          # ビルド
- /run-tests      # テスト実行
```

---

## 📁 プロジェクト構造

```
App/Sources/
├── App/                    # アプリのエントリーポイント
│   └── AppMain.swift       # @main（アプリの起動点）
├── Features/               # 機能ごとのフォルダ
│   ├── Home/               # ホーム画面
│   │   ├── HomeView.swift      # 見た目（View）
│   │   └── HomeViewModel.swift # ロジック（ViewModel）
│   └── Settings/           # 設定画面
├── Core/
│   ├── Models/             # データの型定義
│   ├── Services/           # API通信など
│   └── Repositories/       # データ取得の抽象化
└── Resources/              # 画像、色などのアセット
```

### 各フォルダの役割（初心者向け）

| フォルダ | 役割 | 例 |
|----------|------|-----|
| `Features/` | 画面ごとのコード | Home, Settings |
| `Models/` | データの形を定義 | User, Item |
| `Services/` | 外部通信 | API呼び出し |
| `Repositories/` | データ取得 | ローカル/リモート切り替え |

---

## 🏗️ MVVM + Repository パターン

### 図解

```
┌─────────────────┐
│      View       │  ← 見た目だけ（HomeView.swift）
│   (SwiftUI)     │
└────────┬────────┘
         │ binds to（データをつなぐ）
┌────────▼────────┐
│   ViewModel     │  ← ロジック（HomeViewModel.swift）
│  (@Observable)  │
└────────┬────────┘
         │ calls（呼び出す）
┌────────▼────────┐
│   Repository    │  ← データ取得（どこから取るか隠す）
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
 ローカル   リモート（API）
```

### 初心者向け説明

- **View**: 画面の見た目。ボタンやテキストを配置
- **ViewModel**: 「何を表示するか」のロジック。Viewから呼び出される
- **Repository**: データをどこから取るか。ローカルかAPIかを隠す

---

## 🛠️ 開発コマンド

### 基本コマンド

```bash
# 🔨 ビルド
xcodebuild -scheme MyApp build

# 🧪 テスト実行
xcodebuild test -scheme MyApp -destination 'platform=iOS Simulator,name=iPhone 15'

# ✨ SwiftLint（コードチェック）
swiftlint
```

### Xcodeでの操作

| 操作 | ショートカット |
|------|---------------|
| ビルド＆実行 | `⌘ + R` |
| ビルドのみ | `⌘ + B` |
| テスト実行 | `⌘ + U` |
| クリーン | `⌘ + Shift + K` |

---

## 📝 コーディング規約

### SwiftUIの基本

```swift
// ✅ 良い例：シンプルなView
struct HomeView: View {
    @State private var items: [Item] = []

    var body: some View {
        List(items) { item in
            Text(item.name)
        }
    }
}
```

```swift
// ✅ 良い例：ViewModelを使う場合
@Observable
final class HomeViewModel {
    var items: [Item] = []
    var isLoading = false

    func loadItems() async {
        isLoading = true
        // データを取得...
        isLoading = false
    }
}
```

### 命名規則

| 種類 | 規則 | 例 |
|------|------|-----|
| View | 〜View | `HomeView`, `SettingsView` |
| ViewModel | 〜ViewModel | `HomeViewModel` |
| Model | 名詞 | `User`, `Item` |
| Service | 〜Service | `AuthService` |

---

## ❓ よくある質問

### Q: @Stateと@Observableの違いは？

**@State**: View内で完結する簡単な状態管理
```swift
@State private var count = 0  // このView内だけで使う
```

**@Observable**: 複数のViewで共有する状態（ViewModel向け）
```swift
@Observable
class SharedData {
    var user: User?  // 複数の画面で使う
}
```

### Q: シミュレータが遅い

1. Xcodeメニュー → Product → Clean Build Folder
2. シミュレータをリセット: `xcrun simctl erase all`

### Q: ビルドエラーが出た

まず以下を試してください：
1. `⌘ + Shift + K` でクリーン
2. Xcodeを再起動
3. それでもダメなら聞いてください！

---

## 🆘 困ったら

いつでも以下のように聞いてください：
- 「新しい画面を追加したい」
- 「ボタンを押したら〇〇したい」
- 「データを保存したい」
- 「このエラーの意味を教えて」

**初心者の質問大歓迎です！**

---

## 📚 参考リンク

- [SwiftUI公式ドキュメント](https://developer.apple.com/documentation/swiftui)
- [Swift言語ガイド](https://docs.swift.org/swift-book/)
- [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)

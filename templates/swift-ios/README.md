# Claude Code + MCP 連携 iOS アプリ開発テンプレート

Claude Code と MCP（Model Context Protocol）サーバーを活用した、個人開発者向けの iOS アプリ開発テンプレートです。

## 特徴

- **MVVM + Repository パターン** - SwiftUI に最適化されたアーキテクチャ
- **MCP サーバー最適化** - コンテキストトークンを節約しつつ必要な機能を提供
- **スラッシュコマンド** - 画面追加、テスト実行などを簡単に実行
- **GitHub Actions CI** - プルリクエスト時の自動テスト

## 必要環境

- macOS 14+ (Sonoma)
- Xcode 15+
- Node.js 18+
- Claude Code CLI

## クイックスタート

### 1. テンプレートのセットアップ

```bash
# このテンプレートをコピー
git clone <このリポジトリ> my-ios-app
cd my-ios-app

# セットアップスクリプトを実行
./scripts/setup.sh MyAppName
```

### 2. 環境変数の設定

セットアップスクリプトが `/Users/admin/Documents/key/` からキーを自動読み込みします。

**自動読み込みされるキー**:
- `GITHUB_PAT_key.txt` → GITHUB_TOKEN
- `Brave Search API Key 3.txt` → BRAVE_API_KEY
- `anthropic_api_key.txt` → ANTHROPIC_API_KEY
- `OPENAI_API_KEY.txt` → OPENAI_API_KEY

**手動でキーを再生成する場合**:
```bash
./scripts/generate-env-mcp.sh
```

### Supabase の設定（バックエンド連携時）

⚠️ **重要**: Supabaseキーは**セキュリティのため自動読み込みされません**。
各プロジェクトは独自のSupabaseプロジェクトを使用してください。

**設定手順**:
1. [Supabase](https://supabase.com) で新しいプロジェクトを作成
2. Project Settings → API からURLとキーを取得
3. `.env.mcp` を編集してキーを設定:

```bash
# .env.mcp を開いて以下の行のコメントを解除し、値を設定
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.your_key
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.your_key
```

**なぜ手動設定が必要？**
- 異なるプロジェクト間でのデータ汚染を防止
- 誤って他プロジェクトのDBに接続するリスクを排除
- セキュリティのベストプラクティス

**環境変数を現在のシェルに読み込む場合**:
```bash
source ./scripts/load-keys.sh
```

### 3. Claude Code を起動

```bash
claude
```

### 4. プロジェクトをビルド

Claude Code 内で：
```
/build
```

## ディレクトリ構成

```
my-ios-app/
├── .claude/                     # Claude Code 設定
│   └── commands/               # スラッシュコマンド
├── App/                        # Xcode プロジェクト
│   ├── Sources/
│   │   ├── App/               # エントリーポイント
│   │   ├── Features/          # 機能別モジュール
│   │   │   ├── Home/
│   │   │   └── Settings/
│   │   └── Core/              # 共通コンポーネント
│   │       ├── Models/
│   │       ├── Repositories/
│   │       └── Extensions/
│   └── Tests/                 # ユニットテスト
├── mcp-config/                 # MCP 設定
│   └── profiles/              # minimal / standard / full
├── scripts/                    # ユーティリティスクリプト
└── .github/workflows/          # CI/CD
```

## MCP プロファイル

コンテキストトークンを節約するため、3つのプロファイルを用意しています：

| プロファイル | トークン消費 | 含まれる MCP | 用途 |
|-------------|-------------|-------------|------|
| **minimal** | ~800 | XcodeBuildMCP | 最高速。ビルド・テストのみ |
| **standard** | ~2,600 | + GitHub, Context7 | 推奨。日常開発に最適 |
| **full** | ~4,500 | + Supabase, Brave Search | バックエンド連携時 |

### プロファイルの切り替え

```bash
./scripts/switch-mcp-profile.sh minimal   # 最小構成
./scripts/switch-mcp-profile.sh standard  # 標準構成（推奨）
./scripts/switch-mcp-profile.sh full      # フル構成
```

切り替え後は Claude Code を再起動してください。

## スラッシュコマンド

| コマンド | 説明 |
|---------|------|
| `/add-screen ProfileScreen` | 新しい画面を追加（View + ViewModel） |
| `/add-feature Authentication` | 新しい機能モジュールを追加 |
| `/build` | プロジェクトをビルド |
| `/build release` | リリースビルド |
| `/run-tests` | ユニットテストを実行 |
| `/lint` | SwiftLint でコード品質チェック |

## 代表的なワークフロー

### 新しい画面を追加する

```
/add-screen Profile
```

これにより、以下のファイルが生成されます：
- `App/Sources/Features/Profile/ProfileView.swift`
- `App/Sources/Features/Profile/ProfileViewModel.swift`
- `App/Tests/ProfileViewModelTests.swift`

### API 連携を追加する

1. モデルを定義
```swift
// Core/Models/User.swift
struct User: Codable, Identifiable {
    let id: String
    let name: String
    let email: String
}
```

2. Repository を作成
```swift
// Core/Repositories/UserRepository.swift
protocol UserRepositoryProtocol {
    func fetchCurrentUser() async throws -> User
}
```

3. ViewModel で使用
```swift
@Observable
class ProfileViewModel {
    private let repository: UserRepositoryProtocol

    func loadUser() async {
        user = try? await repository.fetchCurrentUser()
    }
}
```

### バックエンド連携（Supabase）

このテンプレートには **Supabase Swift SDK** が組み込まれています。

#### ステップ1: 環境変数を設定

`.env.mcp` に Supabase の設定を追加：

```bash
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_ANON_KEY=eyJhbGci...
```

#### ステップ2: Supabase でテーブルを作成

```sql
CREATE TABLE items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Row Level Security を有効化
ALTER TABLE items ENABLE ROW LEVEL SECURITY;
```

#### ステップ3: SupabaseItemRepository を使用

```swift
// ItemRepository から SupabaseItemRepository に切り替え
let repository = SupabaseItemRepository()
let items = try await repository.fetchItems()
```

#### ファイル構成

| ファイル | 役割 |
|---------|------|
| `SupabaseService.swift` | Supabase クライアントのシングルトン |
| `SupabaseItemRepository.swift` | Supabase を使った Item CRUD 操作 |

#### Info.plist での設定（オプション）

環境変数の代わりに Info.plist でも設定可能：

```xml
<key>SUPABASE_URL</key>
<string>https://xxxxx.supabase.co</string>
<key>SUPABASE_ANON_KEY</key>
<string>$(SUPABASE_ANON_KEY)</string>
```

#### 注意事項

- ⚠️ **Service Role Key はサーバーサイドでのみ使用**
- クライアントアプリでは **Anon Key** を使用してください
- Row Level Security (RLS) を必ず有効化してください

### リアルタイム同期（Supabase Realtime）

複数デバイス間でデータをリアルタイム同期できます。

#### ステップ1: Supabase でリアルタイムを有効化

Supabase ダッシュボードで:
1. Database → Replication に移動
2. `items` テーブルの Realtime を有効化

#### ステップ2: RealtimeHomeView を使用

```swift
// ContentView.swift で RealtimeHomeView を使用
TabView {
    RealtimeHomeView()  // リアルタイム対応版
        .tabItem {
            Label("Home", systemImage: "house")
        }
}
```

#### ファイル構成

| ファイル | 役割 |
|---------|------|
| `RealtimeService.swift` | Realtime 購読管理 |
| `RealtimeItemRepository.swift` | CRUD + リアルタイム更新 |
| `RealtimeHomeViewModel.swift` | リアルタイム対応 ViewModel |
| `RealtimeHomeView.swift` | 接続状態表示付きUI |

#### 機能

| 機能 | 説明 |
|-----|------|
| **自動同期** | 他のクライアントの変更を自動受信 |
| **接続状態表示** | 緑/赤インジケーターで接続状態を表示 |
| **楽観的更新** | 即座にUIを更新、失敗時はロールバック |
| **再接続** | 切断時に手動で再接続可能 |

#### 使用例

```swift
// ViewModelでリアルタイムを開始
await viewModel.startRealtime()

// アイテム追加（自動で他のクライアントにも反映）
viewModel.addItem()

// リアルタイムを停止
await viewModel.stopRealtime()
```

### ソーシャルログイン（Apple/Google）

Apple ID や Google アカウントでのログインに対応しています。

#### Sign in with Apple のセットアップ

1. **Apple Developer Console**:
   - Identifiers → App IDs で Sign in with Apple を有効化
   - Keys で Sign in with Apple Key を作成

2. **Supabase Dashboard**:
   - Authentication → Providers → Apple を有効化
   - Service ID と Secret Key を設定

3. **Xcode**:
   - Signing & Capabilities → Sign in with Apple を追加
   - `MyApp.entitlements` は自動生成されます

#### Sign in with Google のセットアップ

1. **Google Cloud Console**:
   - OAuth 2.0 Client ID を作成
   - Authorized redirect URIs に `https://your-project.supabase.co/auth/v1/callback` を追加

2. **Supabase Dashboard**:
   - Authentication → Providers → Google を有効化
   - Client ID と Client Secret を設定

3. **URL Scheme**:
   - `project.yml` で `myapp://` スキームが設定済み

#### ファイル構成

| ファイル | 役割 |
|---------|------|
| `SocialAuthService.swift` | Apple/Google認証処理 |
| `SocialAuthButtons.swift` | ソーシャルログインボタンUI |
| `MyApp.entitlements` | Sign in with Apple権限 |

#### 使用例

```swift
// Sign in with Apple
try await SocialAuthService.shared.signInWithApple()

// Sign in with Google
try await SocialAuthService.shared.signInWithGoogle()

// OAuth コールバック処理（AppMain.swiftで自動処理）
try await SocialAuthService.shared.handleOAuthCallback(url)
```

## LLM 活用のヒント

### 効果的なプロンプト例

**機能追加**
```
Settings 画面に「通知設定」セクションを追加してください。
- プッシュ通知の ON/OFF トグル
- 通知頻度の選択（毎日/毎週/なし）
MVVM パターンに従い、テストも追加してください。
```

**リファクタリング**
```
HomeViewModel を Repository パターンを使うようにリファクタリングしてください。
現在は直接 URLSession を呼んでいます。
ItemRepositoryProtocol を作成して、DI できるようにしてください。
```

**デバッグ**
```
この SwiftUI View が更新されません。
データは変更されているはずですが、UI に反映されません。
コードを分析して問題を特定してください。

[コードを貼り付け]
```

## CI/CD（GitHub Actions）

プルリクエスト時に自動でビルド・テストが実行されます。

### ワークフロー

| ジョブ | 内容 | 実行タイミング |
|-------|------|--------------|
| **Build and Test** | ビルド + 40テスト実行 | Push/PR |
| **SwiftLint** | コード品質チェック | Push/PR |
| **Code Quality** | TODO/FIXME検出、統計 | Push/PR |
| **Release Build** | Releaseビルド確認 | PRのみ |

### 自動更新（Dependabot）

毎週月曜日に依存関係の更新PRが自動作成されます：
- Swift Package Manager パッケージ
- GitHub Actions バージョン

### バッジ

```markdown
![CI](https://github.com/your-username/your-repo/actions/workflows/ci.yml/badge.svg)
```

### ローカルでCIを再現

```bash
# XcodeGenでプロジェクト生成
cd App
xcodegen generate

# ビルド
xcodebuild build \
  -project MyApp.xcodeproj \
  -scheme MyApp \
  -destination 'platform=iOS Simulator,name=iPhone 15' \
  CODE_SIGNING_ALLOWED=NO

# テスト実行
xcodebuild test \
  -project MyApp.xcodeproj \
  -scheme MyApp \
  -destination 'platform=iOS Simulator,name=iPhone 15' \
  CODE_SIGNING_ALLOWED=NO

# SwiftLint
swiftlint lint --config .swiftlint.yml
```

## トラブルシューティング

### ビルドエラーが発生する

```bash
# Derived Data をクリア
rm -rf ~/Library/Developer/Xcode/DerivedData

# クリーンビルド
/build clean
```

### MCP サーバーが認識されない

```bash
# MCP 設定を再適用
./mcp-config/setup-mcp.sh standard

# Claude Code を再起動
```

### シミュレータが起動しない

```bash
# シミュレータをリセット
xcrun simctl erase all

# 利用可能なシミュレータを確認
xcrun simctl list devices
```

## 参考リンク

- [Swift API Design Guidelines](https://swift.org/documentation/api-design-guidelines/)
- [SwiftUI Documentation](https://developer.apple.com/documentation/swiftui)
- [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)
- [Claude Code Documentation](https://docs.anthropic.com/claude-code)

## ライセンス

MIT License

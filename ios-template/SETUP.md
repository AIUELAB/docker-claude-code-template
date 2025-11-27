# iOS プロジェクト セットアップガイド

このドキュメントは、iOSテンプレートから新しいプロジェクトを作成する際のセットアップ手順を説明します。

## 前提条件

- **macOS** 14.0以降
- **Xcode** 16.0以降
- **Swift** 6.0以降
- **Apple Developer Program** メンバーシップ（実機テスト・配布用）

## クイックスタート

```bash
# 1. セットアップスクリプトを実行
make init

# 2. .envファイルを編集
#    - BUNDLE_IDENTIFIER を変更
#    - APPLE_TEAM_ID を設定

# 3. ビルド & 実行
make run
```

## 詳細セットアップ

### ステップ 1: 環境変数の設定

```bash
# 対話式セットアップ（推奨）
make init

# または手動で
cp .env.example .env
```

**必須項目**:

| 変数 | 説明 | 例 |
|-----|------|-----|
| `PROJECT_NAME` | プロジェクト名 | `my-awesome-app` |
| `BUNDLE_IDENTIFIER` | Bundle ID | `com.yourcompany.myapp` |
| `APPLE_TEAM_ID` | Apple Team ID | `ABCD1234EF` |

### ステップ 2: Xcodeプロジェクトの設定

1. **Xcode**で`.xcodeproj`を開く
2. **Signing & Capabilities**で：
   - Team を選択
   - Bundle Identifier を変更
3. **General**で：
   - Display Name を変更
   - Version/Build を確認

### ステップ 3: Swift Package依存関係の解決

```bash
make setup
```

または Xcode で自動解決されます。

### ステップ 4: ビルド & 実行

```bash
# シミュレータでビルド & 実行
make run

# ビルドのみ
make build

# テスト実行
make test
```

---

## セットアップチェックリスト

### 必須項目

- [ ] `.env`ファイルを作成した
- [ ] `PROJECT_NAME`を設定した
- [ ] `BUNDLE_IDENTIFIER`を設定した
- [ ] `APPLE_TEAM_ID`を設定した（実機テスト用）
- [ ] Xcodeで署名設定を完了した
- [ ] `make build`が成功する

### オプション項目

- [ ] SwiftLintをインストール（`brew install swiftlint`）
- [ ] swift-formatをインストール（`brew install swift-format`）
- [ ] xcbeautifyをインストール（`brew install xcbeautify`）

---

## 利用可能なコマンド

### セットアップ

```bash
make init           # 初回セットアップ（対話式）
make setup          # Swift Package依存関係を解決
make validate       # 環境変数検証
```

### ビルド

```bash
make build          # シミュレータ用ビルド
make build-release  # リリース用ビルド
make archive        # アーカイブ作成
```

### テスト

```bash
make test           # ユニットテスト実行
make test-coverage  # カバレッジ付きテスト
```

### コード品質

```bash
make lint           # SwiftLintでリント
make lint-fix       # SwiftLint自動修正
make format         # swift-formatでフォーマット
```

### シミュレータ

```bash
make run            # ビルド & シミュレータで起動
make simulator-list # 利用可能なシミュレータ一覧
make simulator-boot # シミュレータ起動
make simulator-shutdown # シミュレータ終了
```

### クリーンアップ

```bash
make clean          # ビルドキャッシュクリア
make clean-all      # 全キャッシュ削除
```

---

## プロジェクト構造

```
MyApp/
├── App/                    # アプリエントリーポイント
│   └── MyAppApp.swift
├── Features/               # 機能モジュール
│   ├── Auth/              # 認証機能
│   │   ├── Models/
│   │   ├── ViewModels/
│   │   └── Views/
│   └── Home/              # ホーム機能
├── Core/                   # コア機能
│   ├── Network/           # ネットワーク層
│   ├── Storage/           # データ永続化
│   └── Extensions/        # Swift拡張
├── Resources/              # リソース
│   ├── Assets.xcassets
│   └── Localizable.strings
└── Supporting Files/       # サポートファイル
    └── Info.plist
```

---

## MCP連携（Claude Code使用時）

### 推奨MCPサーバー

| MCP | 用途 |
|-----|------|
| **xcodebuild** | Xcodeプロジェクト操作 |
| **simctl** | シミュレータ制御 |
| **GitHub** | バージョン管理 |
| **filesystem** | ファイル操作 |

### 使用例

```
// Claude Codeで
"make buildを実行して"
"SignInViewにApple Sign Inボタンを追加して"
"シミュレータでアプリを起動して"
```

---

## トラブルシューティング

### よくある問題

#### 1. 署名エラー

```
Signing for "MyApp" requires a development team.
```

**解決策**: Xcodeで Signing & Capabilities > Team を設定

#### 2. Bundle ID重複

```
The bundle identifier "com.example.myapp" is used by another application.
```

**解決策**: ユニークなBundle IDに変更（例: `com.yourcompany.myapp`）

#### 3. シミュレータが見つからない

```bash
# 利用可能なシミュレータを確認
make simulator-list

# Makefileの SIMULATOR_NAME を変更
SIMULATOR_NAME := iPhone 15 Pro
```

#### 4. Swift Package解決エラー

```bash
# キャッシュをクリアして再試行
make clean-all
make setup
```

---

## Apple Developer Portal設定

### App ID作成

1. [Apple Developer Portal](https://developer.apple.com)にログイン
2. **Certificates, IDs & Profiles** > **Identifiers**
3. **+** をクリックして App ID を登録
4. Bundle IDを入力（`.env`の`BUNDLE_IDENTIFIER`と一致させる）

### 署名証明書

1. **Certificates** > **+** で開発証明書を作成
2. Xcodeで自動管理を有効にするか、手動でインポート

---

## 次のステップ

1. **CLAUDE.md**を確認 - iOS開発ガイドライン
2. **README.md**を確認 - プロジェクト概要
3. `make run`でシミュレータ起動
4. Claude Codeで開発を開始！

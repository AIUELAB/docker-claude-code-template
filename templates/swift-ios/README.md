# Claude Code + MCP 連携 iOS アプリ開発テンプレート

Claude Code と MCP（Model Context Protocol）サーバーを活用した、個人開発者向けの iOS アプリ開発テンプレートです。

---

## 🤖 Claude Codeで開発効率10倍！

このテンプレートは **Claude Code** と組み合わせると最強です。

### Claude Codeとは？

AIアシスタントがターミナルで対話形式で開発をサポートしてくれるCLIツールです。
「新しい画面を追加して」と言うだけで、View、ViewModel、Testが自動生成されます。

### 📥 Claude Codeの導入（3ステップ）

**Step 1: インストール**

```bash
# macOS
curl -fsSL https://claude.ai/install.sh | bash

# または Homebrew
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

- **MVVM + Repository パターン** - SwiftUI に最適化されたアーキテクチャ
- **MCP サーバー最適化** - コンテキストトークンを節約しつつ必要な機能を提供
- **スラッシュコマンド** - 画面追加、テスト実行などを簡単に実行
- **GitHub Actions CI** - プルリクエスト時の自動テスト

## 📖 手動セットアップ（Claude Codeを使わない場合）

### 必要環境

- macOS 14+ (Sonoma)
- Xcode 15+
- Node.js 18+（MCP使用時）

### クイックスタート

```bash
# このテンプレートをコピー
git clone <このリポジトリ> my-ios-app
cd my-ios-app

# セットアップスクリプトを実行
./scripts/setup.sh MyAppName
```

### 環境変数の設定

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

**設定手順**:
1. [Supabase](https://supabase.com) で新しいプロジェクトを作成
2. Project Settings → API からURLとキーを取得
3. `.env.mcp` を編集してキーを設定

### Claude Code を起動

```bash
claude
```

### プロジェクトをビルド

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

## スラッシュコマンド

| コマンド | 説明 |
|---------|------|
| `/add-screen ProfileScreen` | 新しい画面を追加（View + ViewModel） |
| `/add-feature Authentication` | 新しい機能モジュールを追加 |
| `/build` | プロジェクトをビルド |
| `/build release` | リリースビルド |
| `/run-tests` | ユニットテストを実行 |
| `/lint` | SwiftLint でコード品質チェック |

## ❓ 困ったら

Claude Codeに聞いてみてください：
- 「新しい画面を追加したい」
- 「データを保存したい」
- 「このエラーの意味を教えて」

**初心者の質問大歓迎です！**

## 参考リンク

- [Swift API Design Guidelines](https://swift.org/documentation/api-design-guidelines/)
- [SwiftUI Documentation](https://developer.apple.com/documentation/swiftui)
- [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)
- [Claude Code Documentation](https://docs.anthropic.com/claude-code)

## ライセンス

MIT License

# MCP 使用ガイド

## MCP とは

MCP（Model Context Protocol）は、Claude Code が外部ツールと連携するための標準プロトコルです。iOS 開発では、Xcode プロジェクトの操作や GitHub との連携に活用します。

## このテンプレートの MCP 戦略

### コンテキストトークン節約の重要性

MCP サーバーはそれぞれ 500〜1,000 トークンを消費します。Claude の最大コンテキスト（200,000 トークン）の中で、MCP だけで大きな割合を占めると：

- レスポンスが遅くなる
- コードの理解が浅くなる
- コストが増加する

**解決策**: 必要最小限の MCP のみ有効化

## プロファイル詳細

### minimal（~800 トークン）

```json
{
  "mcpServers": {
    "xcodebuild": { ... }
  }
}
```

**含まれる MCP**:
- **XcodeBuildMCP** - Xcode プロジェクトのビルド、テスト、シミュレータ制御

**推奨シーン**:
- 最高速のレスポンスが必要な時
- 単純なビルド・テストの繰り返し
- コンテキストが逼迫している時

### standard（~2,600 トークン） 📌 推奨

```json
{
  "mcpServers": {
    "xcodebuild": { ... },
    "github": { ... },
    "context7": { ... }
  }
}
```

**含まれる MCP**:
- **XcodeBuildMCP** - Xcode 操作
- **GitHub** - Issue/PR 管理、コード検索
- **Context7** - SwiftUI/UIKit ドキュメント参照

**推奨シーン**:
- 日常の開発作業
- ドキュメントを参照しながらコーディング
- GitHub との連携が必要な時

### full（~4,500 トークン）

```json
{
  "mcpServers": {
    "xcodebuild": { ... },
    "github": { ... },
    "context7": { ... },
    "supabase": { ... },
    "brave-search": { ... },
    "fetch": { ... }
  }
}
```

**含まれる MCP**:
- **XcodeBuildMCP** - Xcode 操作
- **GitHub** - Issue/PR 管理
- **Context7** - ドキュメント参照
- **Supabase** - バックエンド連携
- **Brave Search** - Web 検索
- **Fetch** - URL からコンテンツ取得

**推奨シーン**:
- バックエンド連携の実装
- 外部ライブラリの調査
- 複雑な問題の調査

## プロファイルの切り替え方法

### コマンドで切り替え

```bash
# minimal に切り替え
./scripts/switch-mcp-profile.sh minimal

# standard に切り替え（推奨）
./scripts/switch-mcp-profile.sh standard

# full に切り替え
./scripts/switch-mcp-profile.sh full
```

### 手動で切り替え

1. `mcp-config/profiles/` から目的のプロファイルをコピー
2. `.claude/mcp-config.json` に配置
3. Claude Code を再起動

```bash
cp mcp-config/profiles/standard.json .claude/mcp-config.json
```

## 各 MCP の使い方

### XcodeBuildMCP

**プロジェクトをビルド**
```
App ターゲットをデバッグビルドして
```

**テストを実行**
```
HomeViewModelTests のユニットテストを実行して
```

**シミュレータにデプロイ**
```
iPhone 15 シミュレータでアプリを実行して
```

### GitHub MCP

**Issue を作成**
```
「ログイン機能の実装」という Issue を作成して
```

**PR を作成**
```
現在のブランチで PR を作成して。
タイトル: Add profile screen
```

**コード検索**
```
このリポジトリで fetchItems を使っている箇所を検索して
```

### Context7 MCP

**SwiftUI ドキュメント参照**
```
SwiftUI の NavigationStack の使い方を教えて
```

**API リファレンス**
```
URLSession の data(from:) メソッドの仕様を確認して
```

### Supabase MCP

**テーブル操作**
```
users テーブルのスキーマを確認して
```

**クエリ実行**
```
items テーブルから created_at が今日のレコードを取得して
```

## トークン消費の確認

Claude Code 内で `/context` コマンドを実行すると、現在のトークン消費を確認できます：

```
/context
```

出力例：
```
Context Usage:
- System prompt: 2,500 tokens
- MCP servers: 2,600 tokens  ← ここをチェック
- Conversation: 15,000 tokens
- Total: 20,100 / 200,000 tokens
```

## ベストプラクティス

### 1. 必要な時だけ有効化

```
作業開始時: minimal
↓
GitHub連携が必要: standard
↓
バックエンド実装: full
↓
作業完了: minimal に戻す
```

### 2. 大きなファイルを扱う時は minimal

大きなファイルを読み込む時は MCP のトークン消費を抑えましょう：

```bash
# 大きなファイルを扱う前に
./scripts/switch-mcp-profile.sh minimal
```

### 3. Context7 は公式ドキュメント参照に

Web 検索（Brave Search）よりも Context7 の方が正確なドキュメントを返します：

```
❌ SwiftUI NavigationStack の使い方をネットで検索して
✅ Context7 で NavigationStack のドキュメントを参照して
```

## トラブルシューティング

### MCP サーバーが認識されない

```bash
# 設定を再適用
./mcp-config/setup-mcp.sh standard

# Claude Code を再起動
# （Claude Code のウィンドウを閉じて再度開く）
```

### 「API key not found」エラー

`.env.mcp` ファイルに必要な API キーが設定されているか確認：

```bash
cat .env.mcp
```

必要なキー：
- `GITHUB_TOKEN` - GitHub MCP に必須
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` - Supabase MCP に必要
- `BRAVE_API_KEY` - Brave Search MCP に必要

### トークン消費が多すぎる

1. `/context` でトークン消費を確認
2. 不要な MCP を含むプロファイルを使っていないか確認
3. `minimal` プロファイルに切り替え

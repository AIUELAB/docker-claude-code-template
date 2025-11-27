# 📤 コントリビューションガイド

## このテンプレートへの貢献方法

### 1. 開発環境のセットアップ

```bash
# リポジトリをフォーク
# GitHubでForkボタンをクリック

# クローンしてセットアップ
git clone https://github.com/YOUR_USERNAME/claude-code-template-mcp.git
cd claude-code-template-mcp
make setup
```

### 2. ブランチの作成

```bash
# 機能ブランチを作成
git checkout -b feature/your-feature-name

# または修正ブランチ
git checkout -b fix/issue-description
```

### 3. 変更の実施

```bash
# コードフォーマット
make format

# リントチェック
make lint

# テスト実行
make test

# すべてのチェック
make all
```

### 4. プルリクエストの作成

```bash
# 変更をコミット
git add .
git commit -m "feat: add new feature"

# フォークにプッシュ
git push origin feature/your-feature-name

# GitHubでプルリクエストを作成
```

## テンプレートとして使用する方法

### GitHubテンプレートリポジトリとして

**このテンプレートを使用して新しいプロジェクトを開始**:

1. 「Use this template」ボタンをクリック
2. 新しいリポジトリ名を入力
3. クローンしてセットアップ:

```bash
git clone https://github.com/YOU/your-new-project.git
cd your-new-project
make setup
```

### 独自テンプレートとして共有

**自分のテンプレートを公開する場合**:

```bash
# 1. GitHubで新規リポジトリ作成
# Repository name: my-custom-template
# Description: Custom Claude Code Template
# Public repository を選択

# 2. ローカルからプッシュ
git remote add origin https://github.com/YOUR_USERNAME/my-custom-template.git
git branch -M main
git push -u origin main

# 3. GitHubでテンプレート化
# Settings → General → Template repository ✓
```

## リリース手順

### バージョンタグの作成

```bash
# バージョンタグ作成
git tag -a v1.0.0 -m "Release v1.0.0: Initial stable release"
git push origin v1.0.0
```

### GitHubリリース作成

1. GitHub → Releases → "Create a new release"
2. Tag: `v1.0.0`
3. Title: `Claude Code Template v1.0.0`
4. Description: リリースノートを記載

**リリースノート例**:
```markdown
## 🎉 Claude Code Template v1.0.0

### Features
- ✅ 25+ MCP servers pre-configured
- ✅ Slash commands support
- ✅ Docker isolation
- ✅ GitHub Actions CI/CD

### Quick Start
1. Use template button
2. `make setup`
3. Configure `.env.mcp`
4. Run `claude`

### Requirements
- Python 3.11+
- Node.js 18+
```

## コミュニティ共有

### 推奨共有先

- **GitHub Marketplace** - テンプレート登録
- **Awesome Lists** - Awesome Claude, Awesome MCP
- **Dev.to / Medium** - テンプレート紹介記事
- **X (Twitter)** - #ClaudeCode #MCP
- **Reddit** - r/ClaudeAI, r/Python

### README バッジ追加

```markdown
![Claude Code](https://img.shields.io/badge/Claude_Code-Ready-blue)
![MCP](https://img.shields.io/badge/MCP-25%2B_Servers-green)
![Tests](https://img.shields.io/badge/Tests-Passing-success)
![License](https://img.shields.io/badge/License-MIT-yellow)
```

## 共有前チェックリスト

- [ ] `.env.mcp`が.gitignoreに含まれている
- [ ] APIキーがコミットされていない
- [ ] 個人情報が含まれていない
- [ ] SECURITYポリシーが記載されている
- [ ] テストが全て成功している
- [ ] ドキュメントが最新である

## コーディング規約

### Python

- **PEP 8準拠** - Ruffでフォーマット
- **型ヒント必須** - すべての関数に型アノテーション
- **Docstrings** - Google Styleで記載
- **テストカバレッジ** - 70%以上を維持

### コミットメッセージ

**Conventional Commits形式**:
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type**:
- `feat`: 新機能
- `fix`: バグ修正
- `docs`: ドキュメント
- `style`: フォーマット
- `refactor`: リファクタリング
- `test`: テスト追加
- `chore`: ビルド・ツール

**例**:
```
feat(mcp): add Serena MCP server integration

- Add Serena server configuration
- Update documentation
- Add integration tests

Closes #123
```

## 質問・サポート

- **Issues**: バグ報告や機能リクエスト
- **Discussions**: 質問や議論
- **Pull Requests**: コード貢献

## ライセンス

MIT License - オープンソースとして自由に使用・共有可能

詳細: [LICENSE](../LICENSE)

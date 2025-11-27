# CLIツールリファレンス

**bin/ディレクトリの全コマンドラインツール一覧**

## 📋 概要

このプロジェクトには複数のシステムを操作するCLIツールが`bin/`ディレクトリに配置されています。

### ツールカテゴリ

| カテゴリ | ツール数 | 説明 |
|---------|---------|------|
| **KAIROS** | 3 | タスク複雑度分析・ダッシュボード・レポート |
| **RCA-Kaizen** | 4 | 失敗パターン分析・Postmortem・回帰テスト |
| **OpenAI統合** | 6 | APIコスト追跡・通知・GraphQL・Webhook |
| **GitHub MCP** | 2 | GitHubネイティブMCP |
| **CI/CD** | 2 | CI/CD統合・プロンプト更新 |

---

## 🎯 KAIROSツール

### kairos-analyze

**タスク複雑度分析CLI**

```bash
# 基本的な使い方
./bin/kairos-analyze "Fix typo in README"

# 詳細なコンテキスト指定
./bin/kairos-analyze "Refactor auth system with OAuth 2.0" \
  --files 15 \
  --dirs 5 \
  --deps flask sqlalchemy redis

# JSON出力
./bin/kairos-analyze "Deploy to production" \
  --files 10 \
  --output json
```

**機能**:
- タスク複雑度判定（TRIVIAL → CRITICAL）
- エージェント委譲推奨
- 人間が読みやすいレポート/JSON出力

---

### kairos-dashboard

**Webダッシュボード起動**

```bash
# ダッシュボード起動
./bin/kairos-dashboard

# ブラウザで http://localhost:8502 にアクセス
```

**機能**:
- 5ページ構成のStreamlitダッシュボード
- セッション一覧と詳細表示
- Phase 1-5統計とグラフ
- 統合システムステータス
- レポート生成とダウンロード

---

### kairos-report

**セッションレポート生成CLI**

```bash
# セッション一覧表示
./bin/kairos-report --list

# Markdownレポート生成（標準出力）
./bin/kairos-report --session 20251011_143000

# HTMLレポート生成
./bin/kairos-report --session 20251011_143000 --format html

# ファイルに保存
./bin/kairos-report --session 20251011_143000 --output report.md

# プロジェクトルート指定
./bin/kairos-report --list --project-root /path/to/project
```

**オプション**:
- `--list, -l` - セッション一覧表示
- `--session, -s <id>` - セッションID指定
- `--format, -f <markdown|html>` - レポート形式（デフォルト: markdown）
- `--output, -o <file>` - 出力ファイル（デフォルト: 標準出力）
- `--project-root, -p <path>` - プロジェクトルート（デフォルト: .）

---

## 🔄 RCA-Kaizenツール

### rca-analyze

**失敗パターン分析CLI**

```bash
# ログファイルから失敗パターンを検出
./bin/rca-analyze --log application.log

# 特定のカテゴリーのみ検出
./bin/rca-analyze --log app.log --category database

# JSON出力
./bin/rca-analyze --log app.log --output json
```

**機能**:
- 6カテゴリーの失敗パターン自動検出
- ML/AI分析（95%精度）
- 知識グラフ生成
- Postmortem推奨

---

### rca-dashboard

**RCA-Kaizen Webダッシュボード起動**

```bash
# ダッシュボード起動
./bin/rca-dashboard

# ブラウザで http://localhost:8501 にアクセス
```

**機能**:
- 失敗検出統計
- ML分析結果可視化
- Postmortem一覧
- 回帰テスト管理

---

### new-postmortem

**Postmortem作成支援**

```bash
# インタラクティブなPostmortem作成
./bin/new-postmortem

# プロンプトに従って情報を入力
# → docs/postmortems/にPostmortems作成
```

**機能**:
- テンプレートベースのPostmortem作成
- 5W1H分析ガイド
- Markdown形式出力

---

### new-regression

**回帰テスト生成**

```bash
# 失敗パターンから回帰テストを生成
./bin/new-regression --failure-id 12345

# Postmortemから回帰テスト生成
./bin/new-regression --postmortem docs/postmortems/2025-10-01_database_outage.md
```

**機能**:
- 自動テストケース生成
- pytest形式出力
- tests/regressions/に配置

---

## 💰 OpenAI統合ツール

### openai-cost-dashboard

**OpenAI APIコストダッシュボード**

```bash
# ダッシュボード起動
./bin/openai-cost-dashboard

# ブラウザで http://localhost:8501 にアクセス
```

**機能**:
- リアルタイムコスト追跡（USD/JPY）
- 6種類のグラフ可視化
- 予算アラート
- プロジェクト別分析

---

### openai-export

**データエクスポート**

```bash
# CSVエクスポート（全データ）
./bin/openai-export --format csv --output costs.csv

# JSONエクスポート（期間指定）
./bin/openai-export --format json --start 2025-01-01 --end 2025-01-31 -o january.json

# モデルフィルタ
./bin/openai-export --format csv --model gpt-5-pro -o gpt5_costs.csv
```

**オプション**:
- `--format <csv|json>` - 出力形式
- `--start <date>` - 開始日（YYYY-MM-DD）
- `--end <date>` - 終了日（YYYY-MM-DD）
- `--model <name>` - モデルフィルタ
- `--output, -o <file>` - 出力ファイル

---

### openai-slack

**Slack通知統合**

```bash
# 日次サマリー送信
./bin/openai-slack daily

# 週次サマリー送信
./bin/openai-slack weekly

# 予算アラートテスト
./bin/openai-slack alert --percentage 85
```

**環境変数必須**:
- `SLACK_WEBHOOK_URL` - Slack Webhook URL

---

### openai-api

**FastAPI RESTful APIサーバー**

```bash
# APIサーバー起動（環境変数必須: OPENAI_COST_API_KEY）
export OPENAI_COST_API_KEY=your-secret-key
./bin/openai-api --port 8100

# ドキュメント確認
open http://localhost:8100/docs
```

**主なエンドポイント**:
- `POST /usage` - 使用記録作成
- `GET /usage` - 使用記録一覧
- `GET /summary` - コストサマリー
- `GET /projects` - プロジェクト一覧

---

### openai-graphql

**GraphQL APIサーバー**

```bash
# GraphQLサーバー起動
./bin/openai-graphql --port 8101

# GraphQL Playground
open http://localhost:8101/graphql
```

**主なクエリ**:
- `projects` - プロジェクト一覧
- `costSummary` - コストサマリー
- `modelStats` - モデル別統計
- `dailyCostTrend` - 日次コスト推移

---

### openai-webhook

**Webhook管理システム**

```bash
# 利用可能なイベント一覧
./bin/openai-webhook events

# Webhook作成
./bin/openai-webhook create https://your-server.com/webhook \
  --events "usage.created,budget.warning" \
  --secret "your-secret-key" \
  --description "本番環境通知" \
  --retry 3

# Webhook一覧
./bin/openai-webhook list

# テスト配信
./bin/openai-webhook test 1 --event usage.created

# 配信履歴確認
./bin/openai-webhook history --id 1 --limit 10

# Webhook更新（非アクティブ化）
./bin/openai-webhook update 1 --deactivate

# Webhook削除
./bin/openai-webhook delete 1
```

**利用可能なイベント**:
- `usage.created` - 使用記録作成時
- `budget.warning` - 予算警告（75%）
- `budget.danger` - 予算危険（90%）
- `budget.critical` - 予算超過（100%）
- `daily.summary` - 日次サマリー
- `weekly.summary` - 週次サマリー

---

### openai-github

**GitHub統合（Issue/PR自動作成）**

```bash
# 予算超過時にIssue自動作成
./bin/openai-github create-issue \
  --title "OpenAI API Budget Exceeded" \
  --budget-percentage 110

# 月次レポートのPR作成
./bin/openai-github create-pr \
  --title "OpenAI Cost Report - January 2025" \
  --report-path reports/january_2025.md
```

---

## 🐙 GitHub MCPツール

### github-mcp-server

**GitHubネイティブMCPサーバー（バイナリ）**

```bash
# インストール確認
./bin/github-mcp-server --version

# 環境変数設定
export GITHUB_TOKEN=your_github_token
export OPENAI_API_KEY=your_openai_key

# サーバー起動（通常はMCP設定から自動起動）
./bin/github-mcp-server
```

---

### github-mcp-wrapper.sh

**GitHub MCPラッパースクリプト**

```bash
# MCP設定検証
./bin/github-mcp-wrapper.sh --validate

# テスト実行
./bin/github-mcp-wrapper.sh --test
```

---

## 🔧 CI/CDツール

### ci

**CI/CD統合スクリプト**

```bash
# 全チェック実行
./bin/ci

# 特定のチェックのみ
./bin/ci --lint-only
./bin/ci --test-only
```

**実行内容**:
- Ruff linting
- Format check
- Type checking
- Unit tests
- Integration tests

---

### update-prompts

**プロンプトテンプレート更新**

```bash
# プロンプトテンプレート更新
./bin/update-prompts

# 特定のプロンプトのみ更新
./bin/update-prompts --template rca-analysis
```

---

## 🚀 Phase 7予定ツール

### unified-dashboard（予定）

**統合分析ダッシュボード**

```bash
# 統合ダッシュボード起動
./bin/unified-dashboard

# ブラウザで http://localhost:8500 にアクセス
```

**機能（予定）**:
- RCA-Kaizen + KAIROS + OpenAI Cost統合ビュー
- クロスシステム相関分析
- 統一レポート生成

---

### unified-analytics（予定）

**統合分析CLI**

```bash
# 全システムのサマリー
./bin/unified-analytics summary

# 相関分析
./bin/unified-analytics correlate --metric failure_rate

# 統合レポート生成
./bin/unified-analytics report --format pdf --output monthly_report.pdf
```

---

## 📚 使用例シナリオ

### シナリオ1: タスク分析 → ダッシュボード確認

```bash
# 1. タスク複雑度分析
./bin/kairos-analyze "Implement new feature" --files 20

# 2. ダッシュボードで履歴確認
./bin/kairos-dashboard

# 3. セッションレポート生成
./bin/kairos-report --session 20251011_143000 --output report.md
```

### シナリオ2: 失敗検出 → Postmortem作成

```bash
# 1. ログから失敗パターン検出
./bin/rca-analyze --log application.log

# 2. Postmortem作成
./bin/new-postmortem

# 3. 回帰テスト生成
./bin/new-regression --postmortem docs/postmortems/2025-10-11_auth_failure.md
```

### シナリオ3: OpenAIコスト監視 → アラート

```bash
# 1. ダッシュボードで現在のコスト確認
./bin/openai-cost-dashboard

# 2. データエクスポート
./bin/openai-export --format csv --output costs.csv

# 3. Slack通知設定
./bin/openai-slack weekly

# 4. Webhook設定
./bin/openai-webhook create https://example.com/hook \
  --events "budget.warning,budget.critical"
```

---

## 🔗 関連ドキュメント

- [KAIROS README](kairos/README.md)
- [RCA-Kaizen クイックスタート](RCA_KAIZEN_QUICKSTART.md)
- [OpenAI統合ガイド](OPENAI_INTEGRATION_GUIDE.md)
- [ダッシュボード統合ガイド](DASHBOARD_INTEGRATION_GUIDE.md)

---

**作成日**: 2025-10-11
**総ツール数**: 21ツール（現在）+ 2ツール（Phase 7予定）
**カテゴリ**: 5カテゴリ

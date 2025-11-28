# 🚀 AIUELAB Claude Code テンプレート & Tech Auto-Adopter

## 🤖 Claude Codeとは？

**Claude Code**は、AIアシスタントがターミナルで対話形式で開発をサポートしてくれるCLIツールです。

「テストを書いて」「バグを直して」と自然言語で指示するだけで、コードを理解し、編集し、実行してくれます。

### 📥 Claude Codeの導入（3ステップ）

**Step 1: インストール**

```bash
# macOS/Linux/WSL
curl -fsSL https://claude.ai/install.sh | bash

# Windows PowerShell
irm https://claude.ai/install.ps1 | iex

# Homebrew (macOS)
brew install --cask claude-code
```

**Step 2: 確認**

```bash
claude doctor
```

**Step 3: プロジェクトで起動**

```bash
cd /path/to/your-project
claude
```

> **Note**: Claude Code利用には[Anthropic Console](https://console.anthropic.com/)アカウント、または Claude Pro/Max サブスクリプションが必要です。

---

## 📦 Claude Code プロジェクトテンプレート

AI支援開発に最適化されたプロジェクトテンプレート集です。各テンプレートには**CLAUDE.md**（Claude Code用の指示書）が含まれており、Claude Codeと組み合わせることで開発効率が大幅に向上します。

| テンプレート | 用途 | 主要技術 |
|-------------|------|---------|
| [swift-ios](./templates/swift-ios/) | iOSアプリ開発 | Swift 6, SwiftUI, Supabase, XcodeGen |
| [laravel](./templates/laravel/) | Webバックエンド | PHP 8.3, Laravel 11, Supabase, Docker |
| [nextjs](./templates/nextjs/) | Webフルスタック | Next.js 15, TypeScript, TailwindCSS |
| [python-cli](./templates/python-cli/) | CLIツール | Python 3.11+, uv, Ruff, pytest |

### クイックスタート

#### 方法1: CLI ツール（推奨）

```bash
# CLIをインストール
cd cli && ./install.sh

# プロジェクト作成（インタラクティブ）
aiuelab

# または直接指定
aiuelab new nextjs my-app
aiuelab new laravel my-api
aiuelab new swift-ios MyApp
aiuelab new python-cli my-tool

# エイリアスも使用可能
aiuelab new ios MyApp      # → swift-ios
aiuelab new python my-tool # → python-cli
```

#### 方法2: 手動コピー

```bash
# 1. テンプレートをコピー
cp -r templates/nextjs ~/Projects/my-new-app
cd ~/Projects/my-new-app

# 2. セットアップ
npm install           # nextjs
make init             # swift-ios, laravel
./scripts/setup.sh    # python-cli

# 3. 開発開始
npm run dev           # nextjs
make run              # swift-ios, laravel
```

### テンプレートの特徴

- ✅ **安全な環境変数管理** - `CHANGE_ME`プレースホルダー + 検証スクリプト
- ✅ **統一コマンド** - すべてのテンプレートで`make init/run/test/lint`
- ✅ **MCP連携対応** - Serena, GitHub, Context7等の設定済み
- ✅ **スラッシュコマンド** - `/test`, `/lint`, テンプレート固有コマンド

📖 **詳細ガイド**: [docs/TEMPLATE_GUIDE.md](./docs/TEMPLATE_GUIDE.md)

---

## 🔧 Tech Auto-Adopter

### 最新技術を自動発見・評価・採用する完全自動化システム

## 📋 概要

Tech Auto-Adopterは、GitHub、PyPI、NPMなどから最新技術を自動発見し、評価・テスト・PRまで全自動で実行するシステムです。

## ✅ 実装状況（Week 3完了）

### Week 1-2: バックエンド基盤

- ✅ FastAPI + SQLAlchemy 2.0（非同期）
- ✅ WebSocket リアルタイム通知
- ✅ Alembic データベースマイグレーション
- ✅ 21個のRESTful API エンドポイント

### Week 3-A: データベース統合

- ✅ 3テーブル（discoveries, candidates, pull_requests）
- ✅ 12インデックスによるクエリ最適化
- ✅ 外部キー制約（CASCADE削除）
- ✅ Eager Loading（N+1問題解決）

### Week 3-B: フロントエンド実装

- ✅ React 18.3.1 + TypeScript 5.2.2
- ✅ Vite 5.3.1（高速HMR）
- ✅ Tailwind CSS 3.4.4
- ✅ WebSocket統合リアルタイムダッシュボード

### Week 3-C: 定期実行システム

- ✅ cronジョブ（毎日9:00 AM実行）
- ✅ APScheduler統合スケジューラー
- ✅ ログローテーション（30日保持）
- ✅ 自動統計取得

## 🎯 主要機能

### 1. 自動技術発見

- GitHub Trending監視
- PyPI最新パッケージ取得
- NPMトレンド追跡
- Reddit技術コミュニティ監視

### 2. 評価システム

- **人気度スコア** (30%) - GitHubスター数、ダウンロード数
- **品質スコア** (30%) - テスト、ドキュメント、CI有無
- **セキュリティスコア** (20%) - 脆弱性カウント
- **互換性スコア** (20%) - Pythonバージョン対応

### 3. 自動テスト

- 依存関係チェック
- ユニットテスト実行
- 統合テスト実行
- 信頼度スコア算出

### 4. 自動PR作成

- 変更内容自動生成
- テスト結果添付
- レビュー依頼

## 🚀 クイックスタート

### 必要環境

- Python 3.11+
- Node.js 18+
- SQLite 3

### 1. インストール

```bash
# 仮想環境作成
python3 -m venv venv
source venv/bin/activate  # macOS/Linux

# Python依存関係
pip install -r requirements.txt

# フロントエンド依存関係
cd frontend
npm install
cd ..
```

### Claude Code テンプレート用 venv について

- このリポジトリでは、ルート直下に `venv/` ディレクトリを作成し、上記コマンドと同じ手順でセットアップ済みです。
- 端末を開いたあと、次のコマンドでClaude Code用のPython環境を有効化できます:

```bash
cd /Users/admin/Documents/AIUELAB/000-docker-claude-code-template
source venv/bin/activate
```

> メモ: `mcp_use` ライブラリは内部で `websockets` に依存しており、Pythonのバージョンやライブラリ側の変更によっては追加調整が必要になる場合があります。その場合は、エラー内容を共有してもらえれば一緒に対処方法を検討できます。

### 2. データベースセットアップ

```bash
# マイグレーション実行
alembic upgrade head
```

### 3. サーバー起動

```bash
# バックエンド（ターミナル1）
python3 -m uvicorn src.tech_auto_adopter.web.app:app --reload --port 8002

# フロントエンド（ターミナル2）
cd frontend
npm run dev
```

### 4. アクセス

- **フロントエンド**: <http://localhost:3000>
- **バックエンドAPI**: <http://localhost:8002>
- **API ドキュメント**: <http://localhost:8002/docs>

### 5. 環境変数設定

フロントエンド／バックエンド連携や翻訳機能を正しく動かすには、以下の環境変数を設定してください（`.env` またはシェルにエクスポート）。

| 変数名 | 用途 | 例 | 備考 |
| ------ | ---- | --- | ---- |
| `VITE_API_BASE_URL` | フロントエンドが参照する API のベース URL | `http://localhost:8002` | 未設定時はページのオリジンを使用 |
| `VITE_WS_BASE_URL`  | WebSocket の接続先 | `ws://localhost:8002` | 設定しない場合は `VITE_API_BASE_URL` からプロトコルを変換 |
| `ANTHROPIC_API_KEY` | Claude 翻訳 API のキー | `sk-ant-***` | 未設定時は翻訳エンドポイントがフォールバックし原文を返却 |
| `ANTHROPIC_TRANSLATE_MODEL` | 翻訳で使用するモデル名 | `claude-3-5-sonnet-20241022` | 省略時は上記デフォルトを使用 |

> `.env` 例についてはリポジトリ直下の `.env.example` を参照してください。

### 6. 開発ユーティリティ

- Storybook: `cd frontend && npm run storybook`
  モックデータで UI コンポーネントを検証できます。終了時は `Ctrl + C`。
- Storybookビルド: `npm run storybook:build`
  静的ドキュメントを `frontend/storybook-static/` に出力します。
- UIスモークテスト (Playwright): `PLAYWRIGHT_BASE_URL=http://localhost:3000 npm run test:ui`
  事前に `npm run dev` 等でアプリを起動しておいてください。

## ⏰ 定期実行設定

### 方法1: APScheduler（推奨）

```bash
# スケジューラー起動
./scripts/start-scheduler.sh

# 状態確認
./scripts/check-scheduler.sh

# 停止
./scripts/stop-scheduler.sh
```

### 方法2: cron

```bash
# crontab設定
crontab -e

# 以下を追加（毎日9:00 AM実行）
0 9 * * * /path/to/scripts/tech-discover-daily.sh

# 確認
crontab -l | grep tech-discover
```

## 📊 API エンドポイント

### 統計情報

- `GET /api/stats` - 全体統計

### 技術発見

- `GET /api/discoveries` - 発見一覧
- `GET /api/discoveries/{id}` - 詳細取得
- `POST /api/discoveries` - 手動追加
- `PUT /api/discoveries/{id}` - 更新
- `DELETE /api/discoveries/{id}` - 削除

### 候補技術

- `GET /api/candidates` - 候補一覧
- `POST /api/candidates` - 候補追加
- `POST /api/candidates/{id}/test` - テスト実行

### Pull Request

- `GET /api/pull-requests` - PR一覧
- `POST /api/pull-requests` - PR作成
- `POST /api/pull-requests/{id}/merge` - PRマージ

### WebSocket

- `ws://localhost:8002/ws/realtime` - リアルタイム通知

## 📁 プロジェクト構造

```text
tech-auto-adopter/
├── src/tech_auto_adopter/
│   ├── web/                      # FastAPI アプリケーション
│   │   ├── app.py               # メインアプリ
│   │   ├── database.py          # DB接続
│   │   ├── models_db.py         # SQLAlchemyモデル
│   │   ├── schemas.py           # Pydanticスキーマ
│   │   └── routes/              # APIルート
│   │       ├── discoveries.py
│   │       ├── candidates.py
│   │       └── pull_requests.py
│   ├── cli/                      # CLIツール
│   │   └── discover.py          # 技術発見CLI
│   ├── discovery/                # 発見エンジン
│   │   └── sources.py           # ソース取得
│   ├── evaluation/               # 評価システム
│   │   └── scorer.py            # スコアリング
│   └── scheduler/                # スケジューラー
│       └── scheduler.py         # APScheduler
├── frontend/                     # React フロントエンド
│   ├── src/
│   │   ├── App.tsx              # メインコンポーネント
│   │   └── main.tsx             # エントリーポイント
│   └── vite.config.ts           # Vite設定
├── scripts/                      # ユーティリティ
│   ├── tech-discover-daily.sh   # cron実行スクリプト
│   ├── start-scheduler.sh       # スケジューラー起動
│   ├── stop-scheduler.sh        # スケジューラー停止
│   └── check-scheduler.sh       # 状態確認
├── migrations/                   # Alembicマイグレーション
├── logs/                         # ログファイル
└── tech_auto_adopter.db         # SQLiteデータベース
```

## 🧪 テスト実行

```bash
# 手動発見実行
python3 src/tech_auto_adopter/cli/discover.py --mode daily

# 統計確認
curl http://localhost:8002/api/stats | python3 -m json.tool

# ログ確認
tail -f logs/tech-discover-*.log
tail -f logs/scheduler.log
```

## 📝 ログ管理

### ログファイル

- `logs/tech-discover-YYYYMMDD.log` - 日次発見ログ
- `logs/scheduler.log` - スケジューラーログ

### ログローテーション

- 30日以上前のログは自動削除

## 🔧 トラブルシューティング

### バックエンドが起動しない

```bash
# ポート確認
lsof -i :8002

# データベース確認
sqlite3 tech_auto_adopter.db ".tables"
alembic current
```

### フロントエンドが起動しない

```bash
# node_modules再インストール
cd frontend
rm -rf node_modules
npm install
```

### スケジューラーが動作しない

```bash
# 状態確認
./scripts/check-scheduler.sh

# 再起動
./scripts/stop-scheduler.sh
./scripts/start-scheduler.sh
```

## 🎓 技術スタック

### バックエンド

- **FastAPI** 0.115.0 - 高速WebAPIフレームワーク
- **SQLAlchemy** 2.0 - 非同期ORM
- **Alembic** 1.14.0 - データベースマイグレーション
- **Pydantic** 2.10.0 - データバリデーション
- **APScheduler** 3.11.0 - タスクスケジューリング

### フロントエンド

- **React** 18.3.1 - UIライブラリ
- **TypeScript** 5.2.2 - 型安全性
- **Vite** 5.3.1 - ビルドツール
- **Tailwind CSS** 3.4.4 - CSSフレームワーク
- **Axios** 1.7.2 - HTTPクライアント

## 📈 今後の予定（Week 4-5）

### Week 4: テスト自動化

- [ ] ユニットテスト実装
- [ ] 統合テスト実装
- [ ] E2Eテスト（Playwright）
- [ ] カバレッジ90%達成

### Week 5: デプロイ・運用

- [ ] Docker化
- [ ] CI/CD（GitHub Actions）
- [ ] プロダクション環境構築
- [ ] 監視・アラート設定

## 📊 Crash Resilience System

### AIUELAB全体の安定性を守るクラッシュ対策システム（常時稼働）

### システム概要

このプロジェクトには、AIUELAB全体のCursor/Claude Codeクラッシュを防ぐ6層の防御システムが統合されています。

### リアルタイムダッシュボード

**アクセス方法**:

```bash
# ダッシュボード起動（バックグラウンド、ブラウザ自動起動）
bash /Users/admin/Documents/AIUELAB/.sre/scripts/start-dashboard.sh

# ブラウザ自動起動なし
bash /Users/admin/Documents/AIUELAB/.sre/scripts/start-dashboard.sh --no-browser

# フォアグラウンド起動（デバッグ用）
bash /Users/admin/Documents/AIUELAB/.sre/scripts/start-dashboard.sh --foreground

# ダッシュボード停止
bash /Users/admin/Documents/AIUELAB/.sre/scripts/stop-dashboard.sh

# 状態確認
if [ -f /Users/admin/Documents/AIUELAB/.sre/telemetry/dashboard.pid ]; then
  echo "✅ Dashboard running (PID: $(cat /Users/admin/Documents/AIUELAB/.sre/telemetry/dashboard.pid))"
else
  echo "❌ Dashboard not running"
fi
```

**URL**:

- WebSocket: `ws://localhost:8765`
- HTML Dashboard: `file:///Users/admin/Documents/AIUELAB/.sre/dashboard/index.html`

### メトリクス閾値

| メトリクス | 正常 (緑) | 警告 (黄) | 危険 (赤) |
|-----------|----------|----------|----------|
| **CPU使用率** | <60% | 60-80% | >80% |
| **メモリ使用率** | <70% | 70-85% | >85% |
| **Cursorプロセス数** | <10個 | 10-20個 | >20個 |

### ダッシュボードの見方

**システムステータス**（4つの緑ライト）:

- ✅ テレメトリ: 60秒間隔でメトリクス収集中
- ✅ 自動スナップショット: 60秒間隔で作業状態を自動保存
- ✅ Git Hooks: 8リポジトリにpost-commit/pre-push hook設置
- ✅ 週次自動化: 毎週月曜9:00に週次レポート生成

**リアルタイムメトリクス**:

- CPU/メモリ使用率 - プログレスバーと数値で表示
- プロセス数 - Cursor/Code関連プロセスの数
- 最近のメトリクス - 直近10サンプルの履歴テーブル

### クラッシュからの復旧

```bash
# 最新スナップショットから復旧（30秒以下）
bash /Users/admin/Documents/AIUELAB/scripts/recover.sh \
  /Users/admin/Documents/AIUELAB/aiuelab-template
```

### トラブルシューティング

**ダッシュボードが起動しない**:

```bash
# ポート8765の競合確認
lsof -i :8765

# PIDファイルのクリーンアップ
rm -f /Users/admin/Documents/AIUELAB/.sre/telemetry/dashboard.pid

# 再起動
bash /Users/admin/Documents/AIUELAB/.sre/scripts/start-dashboard.sh
```

**メトリクスが表示されない**:

```bash
# テレメトリコレクター稼働確認
pgrep -f "telemetry/collector.py"

# 今日のメトリクスファイル確認
ls -lh /Users/admin/Documents/AIUELAB/.sre/telemetry/metrics/metrics-$(date +%Y%m%d).jsonl
```

### 詳細ドキュメント

完全な使い方とトラブルシューティングは以下を参照:

- **ユーザーガイド**: `/Users/admin/Documents/AIUELAB/SRE/Crash-Resilience/USER_GUIDE.md`
- **技術レポート**: `/Users/admin/Documents/AIUELAB/SRE/Crash-Resilience/REPORT.md`

---

## 📄 ライセンス

MIT License

## 👥 作者

AIUELAB Development Team

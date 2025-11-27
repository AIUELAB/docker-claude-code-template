# ダッシュボード統合ガイド

**3つの独立したダッシュボードとPhase 7統合計画**

## 📊 現在の構成（Phase 1-6）

このプロジェクトには3つの独立したWebダッシュボードが実装されています。

### 1. RCA-Kaizen Dashboard（失敗パターン分析）

**ポート**: 8501
**起動コマンド**: `./bin/rca-dashboard`
**アクセス**: http://localhost:8501

#### 主な機能

- **失敗検出統計** - 6カテゴリーの失敗パターン自動検出
- **ML分析結果** - 95%精度のAI/ML分析
- **知識グラフ可視化** - 失敗パターン間の関連性
- **Postmortem一覧** - 作成済みPostmortems
- **回帰テスト管理** - 自動生成されたテストケース

#### 推奨利用シーン

- 失敗パターンの分析と可視化
- Postmortem/回帰テストの管理
- チームでの失敗知識共有

---

### 2. KAIROS Dashboard（タスク複雑度・オーケストレーション）

**ポート**: 8502
**起動コマンド**: `./bin/kairos-dashboard`
**アクセス**: http://localhost:8502

#### 主な機能（5ページ構成）

1. **Overview** - KPIサマリー（総セッション数、タスク数、重複率）
2. **Sessions** - セッション一覧と詳細（日数フィルタ対応）
3. **Phase Statistics** - Phase 1-5の詳細統計とグラフ
4. **Integration Status** - Serena/PDCA/RCA-Kaizen接続状態
5. **Reports** - Markdown/HTMLレポート生成・ダウンロード

#### 推奨利用シーン

- タスク複雑度とエージェント利用状況の確認
- 二度手間検出率の監視
- リスク評価履歴の確認
- セッションレポート生成

---

### 3. OpenAI Cost Dashboard（APIコスト追跡）

**ポート**: 8501（RCA-Kaizenと同じ）⚠️
**起動コマンド**: `./bin/openai-cost-dashboard`
**アクセス**: http://localhost:8501

#### 主な機能

- **リアルタイムコスト追跡** - API呼び出しごとのコスト計算（USD/JPY）
- **予算アラート** - 3段階アラート（75%/90%/100%）
- **6種類のグラフ** - コスト推移、モデル別、プロジェクト別等
- **CSV/JSONエクスポート** - データ抽出機能
- **Slack統合** - 日次/週次サマリー自動送信

#### 推奨利用シーン

- OpenAI APIコストの監視
- 予算管理とアラート
- プロジェクト別コスト分析
- コストレポート生成

---

## ⚠️ 現在の課題

### 1. ポート競合

- RCA-Kaizen（8501）とOpenAI Cost（8501）が同じポートを使用
- 同時起動できない

### 2. データ分離

- 各ダッシュボードが独立したデータソースを使用
- クロスシステム分析ができない
- 3つのダッシュボードを切り替える必要がある

### 3. 統一されたビューの欠如

- 失敗パターン × タスク複雑度 × コストの相関が見えない
- 統合レポート生成ができない
- 一元化されたKPIビューがない

---

## 🚀 Phase 7: 統合分析プラットフォーム（計画）

### 統一ダッシュボード

**ポート**: 8500
**起動コマンド**: `./bin/unified-dashboard`（予定）
**アクセス**: http://localhost:8500

#### 6ページ構成（予定）

1. **Unified Overview** - 全システムのKPI統合ビュー
   - 総セッション数、総タスク数、総失敗数、総コスト
   - 重要なアラートと警告
   - システムヘルスステータス

2. **RCA-Kaizen Analytics** - 失敗パターン分析（既存ダッシュボードの統合）
   - 失敗検出統計
   - ML分析結果
   - Postmortem一覧

3. **KAIROS Analytics** - タスク複雑度分析（既存ダッシュボードの統合）
   - タスク分析統計
   - エージェント利用状況
   - リスク評価履歴

4. **OpenAI Cost Analytics** - コスト追跡（既存ダッシュボードの統合）
   - コスト推移グラフ
   - モデル別・プロジェクト別分析
   - 予算アラート

5. **Cross-System Correlation** - 横断分析 🆕
   - 失敗率 × タスク複雑度の相関
   - 高コストタスクと失敗パターンの関連性
   - 複雑度が高いタスクの失敗予測

6. **Unified Reports** - 統合レポート生成 🆕
   - 3システムのデータを統合したレポート
   - 週次/月次自動レポート
   - エグゼクティブサマリー形式

### 統一API

**エンドポイント**: http://localhost:8500/api

- `GET /health` - 3システムのヘルスチェック
- `GET /metrics/summary` - 統合メトリクスサマリー
- `GET /analytics/correlation` - クロスシステム相関分析
- `POST /reports/generate` - 統合レポート生成

---

## 📋 使い分けガイド（Phase 6現在）

### シナリオ1: 失敗パターンの分析

1. **RCA-Kaizen Dashboard**を起動（`./bin/rca-dashboard`）
2. 失敗検出統計を確認
3. Postmortems/回帰テストを管理

### シナリオ2: タスク複雑度の監視

1. **KAIROS Dashboard**を起動（`./bin/kairos-dashboard`）
2. セッション一覧でタスク分析履歴を確認
3. リスク評価とエージェント利用状況を監視

### シナリオ3: OpenAI APIコストの管理

1. **OpenAI Cost Dashboard**を起動（`./bin/openai-cost-dashboard`）
2. コスト推移グラフを確認
3. 予算アラートを設定

### シナリオ4: 総合的な分析（Phase 7で実現予定）

1. **Unified Dashboard**を起動（`./bin/unified-dashboard`）
2. Unified Overviewで全システムのKPIを一覧
3. Cross-System Correlationで相関分析
4. Unified Reportsで統合レポート生成

---

## 🎯 Phase 7での改善

### Before（Phase 6）

```
ユーザー
  ↓
RCA-Kaizen Dashboard (8501) ← 失敗パターン分析
  ↓
KAIROS Dashboard (8502)     ← タスク複雑度分析
  ↓
OpenAI Cost Dashboard (8501) ← コスト管理

❌ ポート競合
❌ データ分離
❌ 切り替えが必要
```

### After（Phase 7）

```
ユーザー
  ↓
Unified Dashboard (8500)
  ├─ RCA-Kaizen Analytics
  ├─ KAIROS Analytics
  ├─ OpenAI Cost Analytics
  ├─ Cross-System Correlation 🆕
  └─ Unified Reports 🆕

✅ 統一ポート
✅ データ統合
✅ 単一インターフェース
✅ クロスシステム分析
```

---

## 📚 関連ドキュメント

- [RCA-Kaizen クイックスタート](RCA_KAIZEN_QUICKSTART.md)
- [KAIROS README](kairos/README.md)
- [OpenAI統合ガイド](OPENAI_INTEGRATION_GUIDE.md)
- [CLIリファレンス](CLI_REFERENCE.md)

---

**作成日**: 2025-10-11
**バージョン**: Phase 6
**次のステップ**: Phase 7統合ダッシュボード実装

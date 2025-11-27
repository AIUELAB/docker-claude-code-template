# ML Predictions Dashboard Guide

## 📋 概要

ML予測システムのWebダッシュボード - リアルタイムで予測結果、監視メトリクス、アラートを可視化します。

## 🎯 主な機能

- **リアルタイム予測表示** - 失敗予測、コスト予測、リスク評価、異常検知
- **モデル監視ダッシュボード** - パフォーマンスメトリクス、ヘルスステータス
- **アラート管理UI** - アラート履歴、重要度別フィルタリング
- **レポート生成** - HTML/JSON形式でのレポート出力
- **インタラクティブチャート** - Chart.jsによる6種類のグラフ
- **レスポンシブデザイン** - PC/タブレット/モバイル対応

## 🚀 クイックスタート

### 1. ダッシュボード起動

```bash
# デフォルト設定（http://127.0.0.1:8300）
./bin/ml-dashboard

# カスタムポート
./bin/ml-dashboard --port 8080

# 外部アクセス許可
./bin/ml-dashboard --host 0.0.0.0 --port 8300

# 開発モード（ホットリロード）
./bin/ml-dashboard --reload

# 本番環境（複数ワーカー）
./bin/ml-dashboard --host 0.0.0.0 --port 8300 --workers 4
```

### 2. ダッシュボードにアクセス

```
ホームページ:     http://localhost:8300/
予測ダッシュボード: http://localhost:8300/predictions
監視ダッシュボード: http://localhost:8300/monitoring
アラート管理:      http://localhost:8300/alerts
```

### 3. APIエンドポイント

```bash
# 失敗予測
curl http://localhost:8300/api/predictions/failures?steps=7

# コスト予測
curl http://localhost:8300/api/predictions/costs?steps=14

# リスク評価
curl http://localhost:8300/api/predictions/risks?steps=5

# 異常検知
curl http://localhost:8300/api/predictions/anomalies?method=iqr&top_n=5

# 監視ヘルスチェック
curl http://localhost:8300/api/monitoring/health?predictor_name=failure_predictor

# アラートサマリー
curl http://localhost:8300/api/alerts/summary?hours=24

# レポート生成
curl http://localhost:8300/api/reports/generate?format=html
```

## 📊 ダッシュボードページ

### ホームページ

**URL**: `/`

**機能**:
- システム概要サマリー
- 4つの主要メトリクスカード（失敗予測、コスト予測、リスク評価、異常検知）
- 最新の失敗予測とコストトレンドのクイックチャート
- システムステータス（Scheduler, Monitor, Alerts, Dashboard）
- クイックアクション（データ更新、レポート生成、監視表示）

**自動更新**: 30秒ごと

### 予測ダッシュボード

**URL**: `/predictions`

**セクション**:

1. **失敗予測 (Failure Predictions)**
   - 時系列チャート（折れ線グラフ）
   - 統計情報（平均、最大値、最小値、トレンド）
   - ステップ数調整（1-30日）

2. **コスト予測 (Cost Predictions)**
   - 棒グラフ
   - 統計情報（総コスト、平均/日、ピークコスト、予算アラート）
   - ステップ数調整（1-60日）

3. **リスク評価 (Risk Assessment)**
   - 横棒グラフ（リスクスコア）
   - リスクエリア詳細テーブル（重要度、スコア）
   - ステップ数調整（1-20）

4. **異常検知 (Anomaly Detection)**
   - 異常カードグリッド表示
   - 検知手法選択（IQR、Z-Score、Isolation Forest）
   - 表示件数調整（1-20）

**インタラクティブ機能**:
- リアルタイム更新ボタン
- パラメータ調整
- チャートホバーで詳細表示

### 監視ダッシュボード

**URL**: `/monitoring`

**セクション**:

1. **System Health Status**
   - 総合ヘルス（Healthy/Warning）
   - モデルステータス（Loaded/Not Loaded）
   - データ品質（Sufficient/Insufficient）
   - パフォーマンス（Good/Degraded）

2. **Performance Metrics**
   - MAE (Mean Absolute Error)
   - MSE (Mean Squared Error)
   - RMSE (Root Mean Squared Error)
   - R² (決定係数)

3. **Performance Charts**
   - エラーメトリクス時系列
   - 予測精度ドーナツチャート

4. **Model Information**
   - プレディクター名
   - モデルタイプ
   - バージョン
   - 最終更新日時
   - 学習サンプル数

5. **Recent Activity**
   - アクティビティログ
   - 成功/警告アイコン
   - タイムスタンプ

**プレディクター選択**:
- failure_predictor
- cost_predictor
- risk_predictor
- anomaly_detector

**自動更新**: 30秒ごと

### アラート管理

**URL**: `/alerts`

**セクション**:

1. **Alert Summary**
   - Critical（🔴）
   - Error（🟠）
   - Warning（🟡）
   - Info（🔵）

2. **Alert Timeline**
   - 時間帯別アラート発生グラフ

3. **Alert Distribution**
   - 重要度別分布（ドーナツチャート）
   - プレディクター別分布（棒グラフ）

4. **Recent Alerts**
   - アラート一覧（重要度順）
   - フィルタリング機能（重要度別）
   - 詳細情報（ルール名、メッセージ、プレディクター、メトリクス）

**時間範囲選択**:
- Last 1 hour
- Last 6 hours
- Last 24 hours（デフォルト）
- Last 7 days

**自動更新**: 30秒ごと

## 🎨 インタラクティブチャート

### チャート種類

1. **折れ線グラフ (Line Chart)** - 時系列データ表示
2. **棒グラフ (Bar Chart)** - カテゴリ別比較
3. **横棒グラフ (Horizontal Bar)** - リスクスコア表示
4. **ドーナツチャート (Doughnut Chart)** - 割合表示
5. **エリアチャート (Area Chart)** - トレンド強調
6. **散布図 (Scatter Plot)** - 異常値検出（将来実装）

### Chart.js機能

- **ホバー**: データポイントの詳細表示
- **ズーム**: チャートのズームイン/アウト（プラグインで追加可能）
- **レスポンシブ**: 画面サイズに自動調整
- **アニメーション**: スムーズなトランジション

## 🔔 レポート生成

### レポート形式

**HTML形式**:
```bash
curl -X GET "http://localhost:8300/api/reports/generate?format=html"
```

生成場所: `reports/ml_report_YYYYMMDD_HHMMSS.html`

**JSON形式**:
```bash
curl -X GET "http://localhost:8300/api/reports/generate?format=json"
```

生成場所: `reports/ml_report_YYYYMMDD_HHMMSS.json`

### レポート内容

- 生成日時
- 失敗予測データ
- コスト予測データ
- リスク評価データ
- システムメトリクス

## 🌐 WebSocket対応（オプション）

### リアルタイム更新

```javascript
// WebSocket接続
const ws = new DashboardWebSocket('ws://localhost:8300/ws/predictions');

// メッセージ受信
ws.onMessage(data => {
    console.log('Received:', data);
    updateCharts(data);
});

// 接続
ws.connect();

// 切断
ws.disconnect();
```

## 🛠️ カスタマイズ

### テーマ変更

```javascript
// ダークモード切り替え
DashboardAPI.toggleTheme();
```

### チャートエクスポート

```javascript
// チャート画像保存
DashboardAPI.exportChartAsImage('failuresChart', 'failures.png');

// データCSVエクスポート
DashboardAPI.exportDataAsCSV(data, 'predictions.csv');
```

### APIラッパー利用

```javascript
// 失敗予測取得
const failures = await DashboardAPI.getFailurePredictions(7);

// コスト予測取得
const costs = await DashboardAPI.getCostPredictions(14);

// リスク評価取得
const risks = await DashboardAPI.getRiskPredictions(5);

// 異常検知取得
const anomalies = await DashboardAPI.getAnomalies('iqr', 5);
```

## 📱 レスポンシブデザイン

### ブレークポイント

- **Desktop**: > 768px - フルレイアウト
- **Tablet**: 481px - 768px - 2カラムレイアウト
- **Mobile**: <= 480px - 1カラムレイアウト

### モバイル最適化

- タッチフレンドリーなボタンサイズ
- スワイプジェスチャー対応（将来実装）
- 簡略化されたナビゲーション

## 🔒 セキュリティ

### 推奨設定

**本番環境**:
```bash
# 特定IPのみアクセス許可
./bin/ml-dashboard --host 0.0.0.0 --port 8300

# Nginx リバースプロキシ経由
# nginx.confで認証設定
```

**開発環境**:
```bash
# ローカルホストのみ
./bin/ml-dashboard --host 127.0.0.1 --port 8300 --reload
```

### CORS設定（必要に応じて）

```python
# dashboard_app.py に追加
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## 🧪 トラブルシューティング

### ダッシュボードが起動しない

```bash
# 依存関係確認
pip install fastapi uvicorn jinja2

# ポート確認
lsof -i :8300

# ログレベル上げて再起動
./bin/ml-dashboard --log-level debug
```

### チャートが表示されない

```bash
# ブラウザコンソールでエラー確認
# Chart.js読み込み確認
# API エンドポイント疎通確認
curl http://localhost:8300/api/predictions/failures
```

### データが更新されない

```bash
# スケジューラー確認
ps aux | grep ml_scheduler

# モデル再学習
./bin/ml-predict failures --retrain
./bin/ml-predict costs --retrain
```

### WebSocketエラー

```bash
# uvicorn バージョン確認
pip show uvicorn

# WebSocketサポート確認
pip install "uvicorn[standard]"
```

## 📊 パフォーマンス最適化

### キャッシング

```python
# 予測結果をキャッシュ（推奨: Redis）
from functools import lru_cache

@lru_cache(maxsize=100)
def get_cached_predictions(steps: int):
    return predictor.predict(steps)
```

### ワーカー数最適化

```bash
# CPU コア数 × 2 + 1
# 4コア → 9ワーカー
./bin/ml-dashboard --workers 9
```

### データベース統合（オプション）

```python
# PostgreSQL でログ管理
DATABASE_URL = "postgresql://user:pass@localhost/ml_predictions"
```

## 🔗 関連ドキュメント

- [Phase 8 Completion Report](../claudedocs/PHASE_8_COMPLETION_REPORT.md)
- [ML Production Deployment Guide](./ML_PRODUCTION_DEPLOYMENT.md)
- [ML Testing Guide](../tests/ML_TESTING_GUIDE.md)
- [ML API Reference](./ML_API_REFERENCE.md)

---

**作成日**: 2025年10月11日
**バージョン**: 1.0.0
**メンテナンス**: ML予測システムチーム

# YouTube API Quota管理システム

## 📋 概要

YouTube Data API v3のデイリークオータ（10,000 units/day）を効率的に管理し、APIレート制限超過を防ぐシステムです。

## 🎯 目的

- **API使用量の可視化**: リアルタイムで使用量を追跡
- **レート制限の防止**: 自動的にクオータ超過を検出してスキップ
- **段階的アラート**: 70%/85%/95%の閾値で警告
- **操作コストの記録**: 操作別の使用量を詳細に記録

## 🏗️ アーキテクチャ

### コンポーネント

1. **QuotaManager** (`src/tech_auto_adopter/quota_manager.py`)
   - クオータ追跡エンジン
   - 操作コスト管理
   - 統計情報生成

2. **YouTubeMonitor統合** (`src/tech_auto_adopter/discovery/youtube_monitor.py`)
   - API呼び出し前のクオータチェック
   - 成功後のクオータ記録
   - 統計情報のロギング

### データフロー

```
YouTubeMonitor
    ↓
QuotaManager.can_perform_operation() → チェック
    ↓
YouTube Data API呼び出し
    ↓
QuotaManager.record_operation() → 記録
    ↓
.tech_cache/youtube_quota.json に保存
```

## 📊 クオータシステム

### YouTube Data API操作コスト

| 操作 | コスト（units） | 説明 |
|------|----------------|------|
| `SEARCH` | 100 | チャンネル動画検索 |
| `CHANNEL_SEARCH` | 100 | チャンネルID解決 |
| `VIDEO_DETAILS` | 1 | 動画詳細取得 |
| `VIDEO_STATISTICS` | 1 | 動画統計取得 |
| `CHANNEL_DETAILS` | 1 | チャンネル詳細取得 |
| `PLAYLIST_ITEMS` | 1 | プレイリストアイテム |
| `COMMENT_THREADS` | 1 | コメント取得 |

### クオータレベル

| レベル | 使用率 | 動作 |
|--------|--------|------|
| **SAFE** | 0-69% | 通常動作 |
| **CAUTION** | 70-84% | 警告ログ |
| **WARNING** | 85-94% | 重要警告 |
| **CRITICAL** | 95-100% | API呼び出しスキップ |

### リセット時刻

- **タイムゾーン**: PST (Pacific Standard Time)
- **リセット時刻**: PST 0:00 = UTC 8:00 = JST 17:00
- **自動リセット**: 24時間ごとに自動的にクオータをリセット

## 🚀 使用方法

### 基本的な使用

```python
from src.tech_auto_adopter.quota_manager import QuotaManager, QuotaOperation

# QuotaManager初期化
manager = QuotaManager(cache_dir=".tech_cache")

# 操作実行前にチェック
if manager.can_perform_operation(QuotaOperation.SEARCH):
    # YouTube API呼び出し
    response = youtube.search().list(...).execute()

    # 成功後に記録
    manager.record_operation(
        QuotaOperation.SEARCH,
        count=1,
        metadata={"channel_id": "...", "query": "..."}
    )
else:
    print("Quota limit reached!")
```

### YouTubeMonitor統合

```python
from src.tech_auto_adopter.discovery.youtube_monitor import YouTubeMonitor

# YouTubeMonitor初期化（QuotaManagerは自動初期化）
monitor = YouTubeMonitor(project_root)

# チャンネルチェック（quota追跡は自動）
discoveries = await monitor.check_all_channels(hours_back=24)

# Quota統計は自動的にログ出力
# 📊 YouTube API Quota Status: 200/10000 units (2.0%) - Level: SAFE
```

### 統計情報の取得

```python
# 統計情報取得
stats = manager.get_statistics()
print(f"使用量: {stats['quota_used']}/{stats['quota_limit']}")
print(f"使用率: {stats['usage_percentage']}%")
print(f"レベル: {stats['quota_level']}")
print(f"次回リセット: {stats['time_until_reset']}")

# 操作別サマリー
summary = manager.get_operation_summary()
for operation, data in summary.items():
    print(f"{operation}: {data['count']}回, {data['total_cost']} units")
```

## 🧪 テスト

### テストスクリプト実行

```bash
# QuotaManager + YouTubeMonitor統合テスト
python3 scripts/test-youtube-quota.py
```

**テスト内容:**
1. QuotaManager基本機能テスト
   - 初期状態確認
   - 操作記録テスト
   - 統計情報取得
   - 実行可能チェック

2. YouTubeMonitor統合テスト
   - Quota初期状態
   - チャンネルチェック実行
   - Quota最終状態
   - 操作サマリー

### 期待される出力

```
🚀 YouTube API Quota Manager - 統合テスト

📊 QuotaManager基本機能テスト
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1️⃣ 初期状態:
   残りQuota: 10000 units
   使用率: 0.0%
   レベル: safe

2️⃣ 操作記録テスト:
   - SEARCH操作 (100 units) を記録...
   残りQuota: 9900 units

   - CHANNEL_DETAILS操作 (1 unit) を5回記録...
   残りQuota: 9895 units

3️⃣ 統計情報:
   quota_used: 105
   quota_remaining: 9895
   quota_limit: 10000
   usage_percentage: 1.05
   quota_level: safe
   operations_today: 2

✅ QuotaManagerテスト完了

🎬 YouTubeMonitor統合テスト
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ YouTubeMonitor初期化成功

📊 Quota初期状態:
   使用量: 105/10000 units (1.05%)
   レベル: SAFE

🔍 チャンネルチェック実行中...
✅ 発見: 3件の新着動画

📊 Quota最終状態:
   使用量: 505/10000 units (5.05%)
   レベル: SAFE
   今日の操作: 6回

📈 操作サマリー:
   SEARCH: 4回, 400 units
   CHANNEL_DETAILS: 5回, 5 units

✅ YouTubeMonitor統合テスト完了
```

## 📁 データ保存

### ファイルパス

```
.tech_cache/youtube_quota.json
```

### データ構造

```json
{
  "quota_used": 500,
  "last_reset": "2025-10-29T08:00:00+00:00",
  "last_updated": "2025-10-29T12:34:56+00:00",
  "operation_history": [
    {
      "timestamp": "2025-10-29T12:34:56+00:00",
      "operation": "SEARCH",
      "cost": 100,
      "count": 1,
      "total_used": 500,
      "metadata": {
        "channel_id": "UCsBjURrPoezykLs9EqgamOA",
        "channel_name": "Fireship"
      }
    }
  ]
}
```

**保持件数**: 最新100件の操作履歴を保持

## ⚙️ 設定

### 環境変数

```bash
# YouTube Data API Key
YOUTUBE_API_KEY=your_youtube_api_key_here

# または Google API Key（同義）
GOOGLE_API_KEY=your_google_api_key_here
```

### QuotaManager設定

```python
# デイリークオータ上限（デフォルト: 10,000）
QuotaManager.DAILY_QUOTA_LIMIT = 10000

# リセット時刻（UTC、デフォルト: 8）
QuotaManager.QUOTA_RESET_HOUR_UTC = 8

# アラート閾値
QuotaManager.ALERT_THRESHOLDS = {
    QuotaLevel.SAFE: 0.0,      # 0%
    QuotaLevel.CAUTION: 0.70,  # 70%
    QuotaLevel.WARNING: 0.85,  # 85%
    QuotaLevel.CRITICAL: 0.95, # 95%
}
```

## 🔍 トラブルシューティング

### Quotaファイルが見つからない

**症状**: `youtube_quota.json`が存在しない

**解決策**:
```bash
# キャッシュディレクトリを作成
mkdir -p .tech_cache

# YouTubeMonitorを初めて実行
python3 scripts/test-youtube-quota.py
```

### Quota超過エラー

**症状**: `Quota limit reached (100.0%). Skipping channel ...`

**解決策**:
1. 次回リセット時刻（JST 17:00）まで待つ
2. 手動でquotaファイルを削除（強制リセット）:
   ```bash
   rm .tech_cache/youtube_quota.json
   ```

### 統計情報が正しくない

**症状**: 使用量が実際と異なる

**解決策**:
```bash
# Quotaファイルを確認
cat .tech_cache/youtube_quota.json | python3 -m json.tool

# 必要に応じて削除して再初期化
rm .tech_cache/youtube_quota.json
```

## 📈 実装フェーズ

### Phase 1: Quota追跡システム ✅ 完了

- [x] QuotaManagerクラス実装
- [x] 操作別コスト定義
- [x] YouTubeMonitor統合
- [x] リアルタイム追跡
- [x] 統計情報生成

### Phase 2: 監視・アラートシステム ✅ 完了

- [x] NotificationManager統合
- [x] 段階的アラート通知
  - 70%到達時: WARNING通知（Slack/Email）
  - 85%到達時: WARNING通知（重要度高）
  - 95%到達時: CRITICAL緊急通知
- [x] クオータリセット通知
- [x] レベル遷移検出（重複通知防止）
- [x] 統合テストスクリプト更新

#### Phase 2実装詳細

**NotificationManager統合**:
- `QuotaManager.__init__()`: `notification_manager`パラメータ追加
- `QuotaManager.previous_level`: レベル遷移追跡
- `QuotaManager._send_quota_alert()`: レベル別通知送信

**通知トリガー**:
- `record_operation()`: レベル変化時に自動通知
- `_reset_quota_data()`: リセット時に前日サマリー通知

**通知タイプ**:
- `QUOTA_ALERT`: Quota関連通知の識別子
- 3つの通知メソッド:
  - `notify_quota_warning()`: 70-94%
  - `notify_quota_critical()`: 95%以上
  - `notify_quota_reset()`: デイリーリセット

**テスト**:
- `test-youtube-quota.py`: Phase 2対応
- レベル遷移テスト（70%→85%→95%）
- 通知履歴確認機能

### Phase 3: 優先度制御 ✅ 完了

- [x] チャンネル優先度設定
- [x] 優先度ベース実行制御
- [x] 低優先度チャンネルのスキップ
- [x] アダプティブスキャン間隔

#### Phase 3実装詳細

**チャンネル優先度設定**:
- `youtube_channels.json`: 各チャンネルに`priority`フィールド追加（1-5、5が最高）
- デフォルト優先度: 3（中程度）
- 優先度順ソート機能

**優先度制御ルール**:
```
CRITICAL (95%+): 優先度5未満をスキップ
WARNING (85-94%): 優先度4未満をスキップ
CAUTION (70-84%): 優先度3未満をスキップ
SAFE (0-69%): すべて実行
```

**アダプティブスキャン間隔**:
```
優先度5: 常に10件（フル）
優先度4: 5-10件（Quota状況に応じて）
優先度3以下: 3-5件（制限的）
```

**実装メソッド**:
- `YouTubeMonitor._should_skip_channel()`: スキップ判定
- `YouTubeMonitor._get_adaptive_max_results()`: maxResults動的調整
- `YouTubeMonitor.check_all_channels()`: 優先度順実行とスキップサマリー

**テスト**:
- `test-youtube-quota.py`: Phase 3対応
- 各Quotaレベルでのスキップ判定テスト
- アダプティブmaxResults決定テスト

### Phase 4: 分析・可視化システム ✅ 完了

- [x] 統計分析モジュール（QuotaStatsAnalyzer）
- [x] 予測システム（QuotaPredictor）
- [x] パフォーマンス分析（ChannelPerformanceAnalyzer）
- [x] 異常検出システム（AnomalyDetector）
- [x] 包括的分析テストスクリプト

#### Phase 4実装詳細

**1. QuotaStatsAnalyzer（統計分析エンジン）**:
- 現在の統計情報取得
- 操作別/チャンネル別/時間帯別使用内訳
- コスト効率計算
- トレンド分析（24時間ベース）
- 包括的レポート生成

**2. QuotaPredictor（予測システム）**:
- 1日使用量予測（サンプリング期間可変）
- Quota上限到達時間予測
- チャンネル別将来使用量予測
- 使用トレンド分析（N日間）
- 予測ベース推奨事項生成

**3. ChannelPerformanceAnalyzer（パフォーマンス分析）**:
- チャンネル別ROI計算
- 活動状況分析（動画数、アップロード頻度、視聴数）
- チャンネル総合比較とランキング
- 高価値チャンネル特定
- 低パフォーマンスチャンネル検出
- 最適化提案生成

**4. AnomalyDetector（異常検出システム）**:
- 使用量急増検出（時間帯別）
- 異常な操作パターン検出
- 失敗操作検出
- Quotaの無駄遣い検出
- レート制限リスク分析
- 包括的異常サマリー

**実装ファイル**:
- `src/tech_auto_adopter/analytics/__init__.py`: モジュール初期化
- `src/tech_auto_adopter/analytics/stats_analyzer.py`: 統計分析（223行）
- `src/tech_auto_adopter/analytics/predictor.py`: 予測システム（267行）
- `src/tech_auto_adopter/analytics/performance_analyzer.py`: パフォーマンス分析（275行）
- `src/tech_auto_adopter/analytics/anomaly_detector.py`: 異常検出（275行）

**テスト**:
- `scripts/test-youtube-analytics.py`: Phase 4包括的テストスクリプト
- 全モジュールの統合テスト
- 包括的分析レポート生成（`.tech_cache/analytics_report.json`）

**使用方法**:
```python
from src.tech_auto_adopter.analytics import (
    QuotaStatsAnalyzer,
    QuotaPredictor,
    ChannelPerformanceAnalyzer,
    AnomalyDetector
)

# 統計分析
analyzer = QuotaStatsAnalyzer(".tech_cache/youtube_quota.json")
stats = analyzer.generate_report()

# 予測
predictor = QuotaPredictor(".tech_cache/youtube_quota.json")
forecast = predictor.generate_forecast_report()

# パフォーマンス分析
performance = ChannelPerformanceAnalyzer(
    ".tech_cache/youtube_quota.json",
    ".tech_cache/youtube_discoveries.jsonl"
)
perf_report = performance.generate_performance_report()

# 異常検出
detector = AnomalyDetector(".tech_cache/youtube_quota.json")
anomalies = detector.detect_all_anomalies()
```

**テスト実行**:
```bash
python3 scripts/test-youtube-analytics.py
```

## 🔗 関連ドキュメント

- [YouTube Data API v3 - Quota Usage](https://developers.google.com/youtube/v3/determine_quota_cost)
- [YouTube Monitor システム](./YOUTUBE_DISCOVERY_DEPLOYMENT.md)
- [通知システム](./NOTIFICATION_SYSTEM.md)

## 🆕 バージョン履歴

### v4.0.0 (2025-10-29)

- ✨ Phase 4実装完了
- ✅ QuotaStatsAnalyzer - 統計分析エンジン（223行）
- ✅ QuotaPredictor - 予測システム（267行）
- ✅ ChannelPerformanceAnalyzer - パフォーマンス分析（275行）
- ✅ AnomalyDetector - 異常検出システム（275行）
- ✅ 包括的分析テストスクリプト（test-youtube-analytics.py）
- 📊 統合分析レポート生成機能
- 🧪 全モジュールの統合テスト完了
- 📝 ドキュメント更新

### v3.0.0 (2025-10-29)

- ✨ Phase 3実装完了
- ✅ チャンネル優先度設定（1-5）
- ✅ 優先度ベース実行制御（Quota状況に応じた自動スキップ）
- ✅ 低優先度チャンネルの自動スキップ
- ✅ アダプティブスキャン間隔（maxResults動的調整）
- 🧪 統合テストスクリプト更新（Phase 3対応）
- 📝 ドキュメント更新

### v2.0.0 (2025-10-29)

- ✨ Phase 2実装完了
- ✅ NotificationManager統合
- ✅ 段階的アラートシステム（70%/85%/95%）
- ✅ クオータリセット通知
- ✅ レベル遷移検出機能
- 🧪 統合テストスクリプト更新
- 📝 ドキュメント更新

### v1.0.0 (2025-10-29)

- ✨ Phase 1実装完了
- ✅ QuotaManager基本機能
- ✅ YouTubeMonitor統合
- ✅ テストスクリプト作成
- 📝 ドキュメント作成

---

**最終更新**: 2025-10-29
**ステータス**: Phase 4完了、全機能実装完了（統計/予測/分析/異常検出）

### Phase 5: Webダッシュボード（可視化UI） ✅ 完了

リアルタイムQuota監視Webダッシュボードの実装

- [x] FastAPI Webサーバー
- [x] RESTful APIエンドポイント（統計/予測/分析/異常検出/包括レポート）
- [x] HTMLダッシュボードUI（Tailwind CSS + Chart.js）
- [x] Chart.jsによるデータ可視化（4種類のチャート）
- [x] リアルタイム更新機能（SSE）
- [x] 統合テストスクリプト

**実装ファイル**:
- `src/tech_auto_adopter/dashboard/__init__.py`: モジュール初期化
- `src/tech_auto_adopter/dashboard/app.py`: FastAPIアプリケーション（230行）
- `src/tech_auto_adopter/dashboard/templates/dashboard.html`: HTMLテンプレート（200行）
- `src/tech_auto_adopter/dashboard/static/js/dashboard.js`: フロントエンドロジック（400行）

**APIエンドポイント**:
- `GET /`: メインダッシュボード画面
- `GET /health`: ヘルスチェック
- `GET /api/statistics`: 統計情報（QuotaStatsAnalyzer）
- `GET /api/predictions`: 予測情報（QuotaPredictor）
- `GET /api/performance`: パフォーマンス分析（ChannelPerformanceAnalyzer）
- `GET /api/anomalies`: 異常検出（AnomalyDetector）
- `GET /api/report`: 包括的レポート（全モジュール統合）
- `GET /api/stream`: SSEリアルタイム更新ストリーム

**ダッシュボード機能**:
- **リアルタイム統計カード**: Quota使用率、操作回数、予測使用量、異常検出数
- **Quota使用トレンドチャート**: 時系列での使用量推移（Line Chart）
- **操作別内訳**: SEARCH/VIDEO_DETAILS別のコスト分布（Doughnut Chart）
- **チャンネル別ROI**: ROIスコア上位10チャンネル（Horizontal Bar Chart）
- **時間帯別使用量**: 24時間別の使用パターン（Bar Chart）
- **推奨事項リスト**: AI生成の最適化提案（レベル別色分け）
- **異常検出詳細**: レート制限リスク、使用量急増、無駄遣い検出

**使用方法**:
```bash
# ダッシュボード起動
./scripts/start-tech-dashboard.sh

# または直接起動
python3 -m src.tech_auto_adopter.dashboard.app

# ブラウザで開く
open http://127.0.0.1:8100
```

**テスト実行**:
```bash
# 統合テスト（7つのテスト）
python3 scripts/test-youtube-dashboard.py

# テスト内容:
# 1. ヘルスチェックエンドポイント
# 2. 統計情報エンドポイント
# 3. 予測情報エンドポイント
# 4. パフォーマンス分析エンドポイント
# 5. 異常検出エンドポイント
# 6. 包括的レポートエンドポイント
# 7. SSEストリーム
```

**技術スタック**:
- **バックエンド**: FastAPI + Uvicorn + Python 3.11+
- **フロントエンド**: HTML5 + Tailwind CSS + Chart.js 4.4.0
- **リアルタイム通信**: Server-Sent Events (SSE)
- **データ可視化**: Chart.js（Line/Bar/Doughnut/Horizontal Bar）
- **レスポンシブデザイン**: モバイル対応UI

**パフォーマンス**:
- **初回ロード**: 並列APIリクエスト（4エンドポイント同時）
- **リアルタイム更新**: 30秒間隔でSSE自動更新
- **手動更新**: ワンクリック全データ再取得
- **エラーリカバリ**: SSE切断時60秒後自動再接続


### v5.0.0 (2025-10-29)

- ✨ Phase 5実装完了 - Webダッシュボード
- ✅ FastAPI Webサーバー（230行）
- ✅ RESTful API（8エンドポイント）
- ✅ HTMLダッシュボードUI（Tailwind CSS + Chart.js）
- ✅ データ可視化（4種類のチャート）
- ✅ リアルタイム更新（SSE）
- 🧪 統合テストスクリプト（7テスト）
- 📊 包括的なダッシュボード機能
- 📝 ドキュメント更新

---

**最終更新**: 2025-10-29
**ステータス**: Phase 5完了、全システム実装完了（Quota管理/分析/予測/異常検出/Web可視化）


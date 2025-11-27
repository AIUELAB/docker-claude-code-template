# データストレージ設計 - YouTubeチャンネル分析システム

## 📋 概要

このドキュメントでは、YouTubeチャンネル分析システムのデータストレージ設計を説明します。

**設計日**: 2025-10-29
**ステータス**: ✅ 実装完了

---

## 🗂️ データフロー全体像

```
┌─────────────────────────┐
│ YouTube Data API v3     │
└───────────┬─────────────┘
            │ (API呼び出し)
            ↓
┌─────────────────────────┐
│ youtube_client.py       │ ← データ収集モジュール
└───────────┬─────────────┘
            │
            ├─→ youtube_channel_data.json   (チャンネル統計)
            ├─→ youtube_discoveries.jsonl   (動画発見履歴)
            └─→ youtube_quota.json          (Quota追跡)

            ↓ (分析)
┌─────────────────────────┐
│ performance_analyzer.py │ ← ROI計算エンジン
└───────────┬─────────────┘
            │
            ↓ (可視化)
┌─────────────────────────┐
│ Dashboard (Phase 5)     │
└─────────────────────────┘
```

---

## 📁 データファイル仕様

### 1. youtube_channel_data.json

**目的**: チャンネルの統計情報と動画データを保存
**形式**: JSON
**場所**: `.tech_cache/youtube_channel_data.json`

#### スキーマ

```json
{
  "version": "1.0",
  "collected_at": "2025-10-29T10:50:00+00:00",
  "total_channels": 4,
  "total_videos": 200,
  "channels": {
    "<channel_id>": {
      "channel_id": "UC8butISFwT-Wl7EV0hUK0BQ",
      "channel_name": "freeCodeCamp.org",
      "description": "Learn to code for free.",
      "subscriber_count": 9800000,
      "video_count": 1500,
      "view_count": 600000000,
      "published_at": "2014-12-18T18:46:58Z",
      "fetched_at": "2025-10-29T10:50:00+00:00",
      "category": "tutorial",
      "priority": "high",
      "videos": [
        {
          "video_id": "abc123",
          "title": "Python Tutorial",
          "published_at": "2025-10-20T10:00:00Z",
          "view_count": 100000,
          "like_count": 5000,
          "comment_count": 1000
        }
      ],
      "video_statistics": {
        "total_views": 10000000,
        "total_likes": 500000,
        "average_views_per_video": 50000
      }
    }
  },
  "collection_metadata": {
    "category_filter": null,
    "priority_filter": null,
    "enrichment_enabled": true
  }
}
```

#### フィールド説明

| フィールド | 型 | 説明 | 必須 |
|-----------|-------|------|------|
| `version` | string | データスキーマバージョン | ✅ |
| `collected_at` | ISO 8601 | 収集日時 | ✅ |
| `total_channels` | integer | 収集チャンネル総数 | ✅ |
| `total_videos` | integer | 収集動画総数 | ✅ |
| `channels.<channel_id>` | object | チャンネルデータ | ✅ |
| `channel_id` | string | YouTubeチャンネルID | ✅ |
| `channel_name` | string | チャンネル名 | ✅ |
| `subscriber_count` | integer | 登録者数 | ✅ |
| `video_count` | integer | 動画総数 | ✅ |
| `view_count` | integer | 総視聴回数 | ✅ |
| `videos` | array | 動画リスト（最大50件） | ❌ |
| `video_statistics` | object | 動画統計サマリー | ❌ |

---

### 2. youtube_discoveries.jsonl

**目的**: 動画発見履歴を時系列で保存（ROI計算用）
**形式**: JSONL（1行1動画）
**場所**: `.tech_cache/youtube_discoveries.jsonl`

#### スキーマ（1行あたり）

```json
{
  "type": "youtube",
  "video_id": "r6jVezXnBMQ",
  "title": "How to package yourself as a problem solver",
  "url": "https://www.youtube.com/watch?v=r6jVezXnBMQ",
  "description": "Companies want devs who can hit the ground running...",
  "channel": "freeCodeCamp",
  "category": "tutorial",
  "tags": [],
  "thumbnail": "https://i.ytimg.com/vi/r6jVezXnBMQ/hqdefault.jpg",
  "published_at": "2025-10-27T23:05:26Z",
  "discovered_at": "2025-10-28T07:27:22.530962+00:00",
  "source": "youtube:freeCodeCamp"
}
```

#### フィールド説明

| フィールド | 型 | 説明 | 必須 |
|-----------|-------|------|------|
| `video_id` | string | YouTube動画ID | ✅ |
| `title` | string | 動画タイトル | ✅ |
| `channel` | string | チャンネル名（ROI計算で使用） | ✅ |
| `published_at` | ISO 8601 | 動画公開日時 | ✅ |
| `discovered_at` | ISO 8601 | 発見日時 | ✅ |
| `category` | string | カテゴリ | ❌ |

---

### 3. youtube_quota.json

**目的**: YouTube Data API v3のQuota使用量を追跡
**形式**: JSON
**場所**: `.tech_cache/youtube_quota.json`

#### スキーマ

```json
{
  "quota_used": 9600,
  "last_reset": "2025-10-29T00:35:11.826432+00:00",
  "last_updated": "2025-10-29T00:40:49.141149+00:00",
  "operation_history": [
    {
      "timestamp": "2025-10-29T00:35:11.826871+00:00",
      "operation": "SEARCH",
      "cost": 100,
      "count": 1,
      "total_used": 100,
      "metadata": {
        "channel_name": "freeCodeCamp",
        "source": "collect-channel-data.py"
      }
    },
    {
      "timestamp": "2025-10-29T00:35:25.036662+00:00",
      "operation": "CHANNEL_COLLECTION",
      "cost": 204,
      "count": 1,
      "total_used": 304,
      "metadata": {
        "channel_count": 4,
        "video_count": 200,
        "source": "collect-channel-data.py"
      }
    }
  ]
}
```

#### フィールド説明

| フィールド | 型 | 説明 | 必須 |
|-----------|-------|------|------|
| `quota_used` | integer | 累計Quota使用量 | ✅ |
| `last_reset` | ISO 8601 | 最終リセット日時（太平洋時間0時） | ✅ |
| `last_updated` | ISO 8601 | 最終更新日時 | ✅ |
| `operation_history` | array | 操作履歴 | ✅ |
| `operation_history[].operation` | string | 操作種別（SEARCH/CHANNEL_COLLECTION等） | ✅ |
| `operation_history[].cost` | integer | Quotaコスト | ✅ |
| `operation_history[].metadata` | object | 追加情報（channel_name等） | ❌ |

---

## 🔄 データ統合戦略

### 既存システムとの互換性

#### 問題

- **既存**: `performance_analyzer.py`は動画発見データ（JSONL）を使用してROI計算
- **新規**: チャンネル統計データ（JSON）が追加

#### 解決策

**段階的統合アプローチ**:

1. **Phase 1（現在）**: 独立したデータファイル
   - `youtube_channel_data.json`: チャンネル統計
   - `youtube_discoveries.jsonl`: 動画発見（既存）
   - 両方のデータを保持し、後方互換性を維持

2. **Phase 2（将来）**: 統合アダプター作成
   ```python
   class ChannelDataAdapter:
       """チャンネル統計データをperformance_analyzerに統合"""

       def enrich_roi_with_channel_stats(self, roi_data, channel_data):
           """ROI計算にチャンネル統計を追加"""
           # subscriber_count, video_count等を追加
           pass
   ```

3. **Phase 3（将来）**: 統一データモデル
   - チャンネル統計と動画発見を統合したデータベース設計

---

## 💾 データ永続化戦略

### ストレージ選択

| データ種別 | 現在 | 将来検討 |
|-----------|------|---------|
| チャンネル統計 | JSON | SQLite/PostgreSQL |
| 動画発見履歴 | JSONL | SQLite/PostgreSQL |
| Quota追跡 | JSON | Redis（リアルタイム追跡） |

### データ更新頻度

| データ | 更新頻度 | 理由 |
|-------|---------|------|
| チャンネル統計 | 週1回 | 登録者数等は頻繁に変わらない |
| 動画発見 | 日1回 | 新しい動画を毎日チェック |
| Quota追跡 | リアルタイム | API呼び出しごとに更新 |

### データ保持期間

| データ | 保持期間 | 理由 |
|-------|---------|------|
| チャンネル統計 | 最新のみ | 履歴は不要（必要なら追加可能） |
| 動画発見 | 90日 | ROI計算に十分な期間 |
| Quota追跡 | 30日 | トラブルシューティング用 |

---

## 🔍 データクエリパターン

### ユースケース1: ROI計算

```python
from src.tech_auto_adopter.analytics.performance_analyzer import ChannelPerformanceAnalyzer

analyzer = ChannelPerformanceAnalyzer(
    quota_file=".tech_cache/youtube_quota.json",
    discovery_file=".tech_cache/youtube_discoveries.jsonl"
)

roi_data = analyzer.calculate_channel_roi()
# → {channel_name: {roi_score, total_cost, discoveries_count, ...}}
```

### ユースケース2: チャンネル統計取得

```python
import json

with open(".tech_cache/youtube_channel_data.json") as f:
    channel_data = json.load(f)

# 特定チャンネルの統計
channel_id = "UC8butISFwT-Wl7EV0hUK0BQ"
stats = channel_data["channels"][channel_id]
print(f"登録者数: {stats['subscriber_count']:,}")
print(f"動画数: {stats['video_count']}")
```

### ユースケース3: Quota残量確認

```python
import json

with open(".tech_cache/youtube_quota.json") as f:
    quota_data = json.load(f)

used = quota_data["quota_used"]
remaining = 10000 - used  # デフォルト10,000
print(f"残りQuota: {remaining} / 10,000")
```

---

## 🔒 データ整合性保証

### トランザクション管理

- **JSON書き込み**: 一時ファイル → アトミックリネーム
  ```python
  import os, json
  tmp_file = f"{output_file}.tmp"
  with open(tmp_file, 'w') as f:
      json.dump(data, f)
  os.rename(tmp_file, output_file)  # アトミック
  ```

- **JSONL追記**: ファイルロック不要（追記のみ）

### バックアップ戦略

- **自動バックアップ**: データ収集前に既存ファイルをバックアップ
  ```bash
  cp youtube_channel_data.json youtube_channel_data.json.bak
  ```

- **バージョン管理**: 収集日時をファイル名に含める（オプション）
  ```bash
  youtube_channel_data_20251029.json
  ```

---

## 📊 データ分析パイプライン

### 標準フロー

```
1. データ収集
   ├─ collect-channel-data.py
   └─ youtube_channel_data.json生成

2. ROI計算
   ├─ performance_analyzer.py
   └─ ROI結果生成

3. ダッシュボード表示
   ├─ Dashboard API
   └─ リアルタイム表示
```

### バッチ処理（将来）

```bash
# Cronジョブで定期実行
0 9 * * * /path/to/collect-channel-data.py --priority high
0 10 * * * /path/to/analyze-performance.py
```

---

## 🧪 テストデータ生成

### モックデータ作成

```python
# テスト用のチャンネルデータ
mock_channel_data = {
    "version": "1.0",
    "collected_at": "2025-10-29T10:00:00+00:00",
    "total_channels": 1,
    "total_videos": 10,
    "channels": {
        "TEST_CHANNEL_ID": {
            "channel_id": "TEST_CHANNEL_ID",
            "channel_name": "Test Channel",
            "subscriber_count": 10000,
            "video_count": 100,
            "view_count": 1000000,
            "videos": [],
            "category": "test",
            "priority": "high"
        }
    }
}
```

---

## 📝 変更履歴

| 日付 | バージョン | 変更内容 |
|------|-----------|---------|
| 2025-10-29 | 1.0 | 初版作成 - チャンネルデータ収集システム完成 |

---

**作成者**: Claude Code
**最終更新**: 2025-10-29
**関連ドキュメント**:
- [チャンネルデータ収集ガイド](CHANNEL_DATA_COLLECTION_GUIDE.md)
- [Phase 5検証レポート](PHASE5_VERIFICATION_REPORT.md)

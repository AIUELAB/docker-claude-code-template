# YouTubeチャンネルデータ収集システム - 使用ガイド

## 📋 概要

このガイドでは、YouTube Data API v3を使用したチャンネルデータ収集システムの使用方法を説明します。

**目的**: YouTube チャンネルの統計情報（登録者数、動画数、視聴回数等）を収集し、パフォーマンス分析とROI計算に活用します。

**実装状況**: ✅ 完成（2025-10-29）

---

## 🚀 クイックスタート

### 1. 前提条件

- Python 3.11+
- YouTube Data API v3 キー（環境変数`YOUTUBE_API_KEY`に設定）
- 必要なパッケージ: `httpx`

```bash
# API Key確認
echo $YOUTUBE_API_KEY

# API Keyが未設定の場合
export YOUTUBE_API_KEY="your_api_key_here"
```

### 2. Dry-run（動作確認）

実際にAPIを呼び出さずに、設定ファイルの読み込みと処理計画を確認します：

```bash
python3 scripts/collect-channel-data.py --dry-run
```

**期待される出力**:
```
📋 設定ファイルを読み込み中: config/youtube_channels.json
🔍 DRY-RUN モード: 実際には実行しません

カテゴリ: web_dev
  優先度: high
  チャンネルID数: 2
  検索クエリ数: 0
...
✅ Dry-run完了
```

### 3. データ収集実行

```bash
# 全カテゴリ収集（動画情報含む）
python3 scripts/collect-channel-data.py

# 特定カテゴリのみ
python3 scripts/collect-channel-data.py --category tutorial

# 動画情報なし（Quota節約）
python3 scripts/collect-channel-data.py --no-enrichment

# 優先度フィルタ
python3 scripts/collect-channel-data.py --priority high
```

---

## 📁 ファイル構成

### 主要ファイル

| ファイル | 説明 | 場所 |
|---------|------|------|
| `youtube_client.py` | YouTube Data API v3クライアント | `src/tech_auto_adopter/` |
| `collect-channel-data.py` | データ収集スクリプト | `scripts/` |
| `youtube_channels.json` | チャンネル設定ファイル | `config/` |
| `youtube_channel_data.json` | 収集データ（出力） | `.tech_cache/` |
| `youtube_quota.json` | Quota使用量追跡 | `.tech_cache/` |

### データフロー

```
config/youtube_channels.json
         ↓
scripts/collect-channel-data.py
         ↓ (YouTube API v3呼び出し)
.tech_cache/youtube_channel_data.json
         ↓
src/tech_auto_adopter/analytics/performance_analyzer.py
         ↓
Dashboard表示
```

---

## ⚙️ 設定ファイル形式

### 既存形式（config/youtube_channels.json）

```json
[
  {
    "channel_id": "UC8butISFwT-Wl7EV0hUK0BQ",
    "name": "freeCodeCamp",
    "category": "tutorial",
    "priority": 4
  },
  {
    "channel_id": "UCsBjURrPoezykLs9EqgamOA",
    "name": "Fireship",
    "category": "web_dev",
    "priority": 5
  }
]
```

**注意**: 既存の配列形式は自動的に内部形式に変換されます。

### 拡張形式（将来対応）

```json
{
  "version": "1.0",
  "channels": {
    "programming_education": {
      "description": "プログラミング教育系チャンネル",
      "channel_ids": ["UC8butISFwT-Wl7EV0hUK0BQ"],
      "search_queries": ["programming tutorial"],
      "priority": "high",
      "collection_frequency": "daily"
    }
  },
  "collection_settings": {
    "max_videos_per_channel": 50,
    "include_video_statistics": true,
    "quota_limit_per_run": 1000
  }
}
```

---

## 📊 出力データ形式

### youtube_channel_data.json

```json
{
  "version": "1.0",
  "collected_at": "2025-10-29T10:50:00+00:00",
  "total_channels": 4,
  "total_videos": 200,
  "channels": {
    "UC8butISFwT-Wl7EV0hUK0BQ": {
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
          "video_id": "...",
          "title": "...",
          "view_count": 100000,
          "like_count": 5000,
          "published_at": "2025-10-20T10:00:00Z"
        }
      ],
      "video_statistics": {
        "total_views": 10000000,
        "total_likes": 500000,
        "average_views_per_video": 50000
      }
    }
  }
}
```

---

## 💰 Quota管理

### Quota コスト

| 操作 | コスト | 説明 |
|------|--------|------|
| `channels.list` | 1 | チャンネル情報取得 |
| `videos.list` | 1 | 動画情報取得 |
| `search.list` | 100 | チャンネル検索 |
| `playlistItems.list` | 1 | プレイリスト取得 |

### Quota制限

- **デフォルト**: 1日あたり10,000ユニット
- **リセット時刻**: 太平洋標準時（PST）午前0時

### 推定使用量

```bash
# チャンネル4つ + 動画50件/チャンネル = 約204 Quota
python3 scripts/collect-channel-data.py

# チャンネル4つのみ（動画情報なし） = 約4 Quota
python3 scripts/collect-channel-data.py --no-enrichment
```

### Quota超過時の対処

```bash
# エラーメッセージ例
HTTP error 403: quotaExceeded

# 対処方法
1. 24時間待つ（自動リセット）
2. --no-enrichment オプションでQuota節約
3. --category オプションで収集対象を限定
4. Google Cloud Consoleで増枠申請
```

---

## 🔧 コマンドラインオプション

### 基本オプション

```bash
--config PATH          # 設定ファイルパス（デフォルト: config/youtube_channels.json）
--category NAME        # 特定カテゴリのみ収集
--priority LEVEL       # 優先度フィルタ（high/medium/low）
--no-enrichment        # 動画情報をスキップ（Quota節約）
--output PATH          # 出力ファイルパス
--dry-run              # 実行せずに確認のみ
```

### 使用例

```bash
# 1. 高優先度のチャンネルのみ
python3 scripts/collect-channel-data.py --priority high

# 2. tutorialカテゴリ、動画情報なし
python3 scripts/collect-channel-data.py --category tutorial --no-enrichment

# 3. カスタム出力パス
python3 scripts/collect-channel-data.py --output /tmp/channel_data.json

# 4. Dry-run（安全確認）
python3 scripts/collect-channel-data.py --dry-run
```

---

## 🧪 テストとデバッグ

### ログレベル変更

```bash
# デバッグモード
export LOGLEVEL=DEBUG
python3 scripts/collect-channel-data.py
```

### Quota使用量確認

```bash
# 現在のQuota使用量
cat .tech_cache/youtube_quota.json | jq '.quota_used'

# 操作履歴
cat .tech_cache/youtube_quota.json | jq '.operation_history[-5:]'
```

### エラーハンドリング

スクリプトは以下のエラーを適切に処理します：

- ✅ **Quota超過**: 403エラーをキャッチし、ログ出力
- ✅ **チャンネル不存在**: 警告を出力して継続
- ✅ **ネットワークエラー**: リトライ不要（明示的エラー）
- ✅ **API Key無効**: 起動時に検証

---

## 📈 次のステップ

### 1. データ検証

```bash
# 収集データ確認
cat .tech_cache/youtube_channel_data.json | jq '.total_channels'

# チャンネルリスト表示
cat .tech_cache/youtube_channel_data.json | jq '.channels | keys'
```

### 2. パフォーマンス分析統合

```python
from src.tech_auto_adopter.analytics.performance_analyzer import ChannelPerformanceAnalyzer

# チャンネルROI計算
analyzer = ChannelPerformanceAnalyzer(
    quota_file=".tech_cache/youtube_quota.json",
    discovery_file=".tech_cache/youtube_channel_data.json"
)

roi_data = analyzer.calculate_channel_roi()
print(roi_data)
```

### 3. ダッシュボード統合

収集したデータは Phase 5 ダッシュボードで自動的に表示されます。

---

## ❓ トラブルシューティング

### Q1: Quota超過エラーが出る

**A**: 24時間待つか、`--no-enrichment`オプションでQuota使用量を削減してください。

### Q2: チャンネルIDが正しいか確認したい

**A**: YouTubeチャンネルURLから確認：
- URL形式: `https://www.youtube.com/channel/CHANNEL_ID`
- または: `https://www.youtube.com/@handle` → チャンネルページで"About"から取得

### Q3: 動画情報が古い

**A**: 再度スクリプトを実行してデータを更新してください。キャッシュは自動的に上書きされます。

### Q4: 特定チャンネルのみ収集したい

**A**: 設定ファイルで該当チャンネルのみを残すか、カテゴリを分けて`--category`オプションで指定してください。

---

## 📚 参考リソース

- [YouTube Data API v3 Documentation](https://developers.google.com/youtube/v3)
- [Quota Management Guide](https://developers.google.com/youtube/v3/getting-started#quota)
- [API Key取得方法](https://console.cloud.google.com/)

---

## 📝 更新履歴

| 日付 | バージョン | 変更内容 |
|------|-----------|---------|
| 2025-10-29 | 1.0 | 初版リリース |

---

**作成者**: Claude Code
**最終更新**: 2025-10-29

# YouTube全履歴バックフィル完全ガイド 📺

## 📋 概要

このガイドでは、**YouTubeチャンネルの全アップロード履歴**をTech Auto-Adopter Dashboardに取り込む手順を説明します。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🎯 目的

1. **YouTubeチャンネルの全履歴を取得** - uploads プレイリスト全体を取得
2. **ダッシュボードで進捗を可視化** - 「どこまで見たか」が一目で分かる
3. **再現性のある運用** - 同じ手順で何度でも実行可能

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🚀 クイックスタート

### 1. 通常運用（増分取得・24時間分）

```bash
# デフォルトモード - 過去24時間の新着動画のみ取得
./scripts/youtube-sync.sh
```

**ユースケース**: 日次自動実行、cronジョブ

### 2. 全履歴バックフィル（初回セットアップ）

```bash
# 全履歴取得モード - チャンネルあたり500件（デフォルト）
FULL_HISTORY=true ./scripts/youtube-sync.sh
```

**ユースケース**: 初回セットアップ、履歴補完

### 3. 件数制限付きバックフィル

```bash
# チャンネルあたり1000件まで取得
FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=1000 ./scripts/youtube-sync.sh
```

**ユースケース**: クォータ節約、段階的取り込み

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📊 システムフロー全体図

```
【増分取得フロー（通常運用）】
youtube_monitor.py: check_all_channels(hours_back=24)
    ↓ 24時間分の新着のみ取得
.tech_cache/youtube_discoveries.jsonl（追記）
    ↓ youtube-sync.sh → import_youtube_to_db.py
discoveries テーブル（source='youtube'）
    ↓ 翻訳実行（NEW: Step 4）
batch_translate_descriptions.py（説明文翻訳）
batch_translate_missing_summaries.py（要約生成）
    ↓ description_ja, description_summary_ja 自動生成
discoveries テーブル（翻訳済み）
    ↓ Dashboard API: /api/discoveries?source=youtube
Dashboard UI: selectedCategory='youtube'
    ↓ フィルタ・ページネーション
表示: ▶️ YouTube | 合計 500 件中 21〜40 件を表示 (2 / 25)
    （すべて日本語で表示）

【全履歴バックフィルフロー（初回・補完）】
youtube_monitor.py: backfill_all_channels(max_videos_per_channel=500)
    ↓ uploads プレイリスト全履歴取得
.tech_cache/youtube_discoveries.jsonl（大量追記）
    ↓ （以降は増分取得と同じ）
DB → 翻訳 → Dashboard（すべて日本語化）
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🔧 詳細手順

### Step 1: 環境確認

```bash
# 1. YouTube API Keyの確認
echo $YOUTUBE_API_KEY
# または
echo $GOOGLE_API_KEY

# 2. チャンネル設定の確認
cat config/youtube_channels.json
```

**必須**: YouTube Data API v3のAPIキーが必要です。

### Step 2: クォータ確認

```bash
# 現在のクォータ使用状況
cat .tech_cache/youtube_quota.json
```

**重要**: YouTube Data API のデフォルト日次クォータは **10,000 units** です。

| 操作 | コスト（units） |
|------|----------------|
| channels.list | 1 |
| playlistItems.list | 1 |
| videos.list | 1 |

**例**: 4チャンネル × 500件の場合
- チャンネル情報取得: 4 × 1 = 4 units
- プレイリスト取得: 4 × (500 / 50) × 1 = 40 units（50件ずつページング）
- 動画詳細取得: 4 × (500 / 50) × 1 = 40 units
- **合計**: 約 84 units（余裕で実行可能）

### Step 3: バックフィル実行

```bash
# 1. 全履歴バックフィル（推奨: チャンネルあたり500件）
FULL_HISTORY=true ./scripts/youtube-sync.sh

# 2. ログ確認
tail -f logs/youtube-sync-$(date +%Y%m%d).log
```

**実行例のログ**:
```
[2025-01-15 10:30:00] ℹ️  Step 1/4: YouTube Discovery実行中...
[2025-01-15 10:30:00] ℹ️  🔄 全履歴バックフィルモードで実行
[2025-01-15 10:30:00] ℹ️  📊 チャンネルあたり最大 500 件取得
[2025-01-15 10:30:05] ✅ YouTube 全履歴バックフィル完了
[2025-01-15 10:30:05] ℹ️  Step 2/4: キャッシュファイル確認中...
[2025-01-15 10:30:05] ℹ️  キャッシュデータ: 2000件
[2025-01-15 10:30:05] ✅ キャッシュファイル確認完了
[2025-01-15 10:30:05] ℹ️  Step 3/4: データベースインポート実行中...
[2025-01-15 10:30:10] ✅ データベースインポート完了
[2025-01-15 10:30:10] ℹ️  Step 4/4: AI評価実行中...
[2025-01-15 10:30:20] ✅ AI評価完了
[2025-01-15 10:30:20] ✅ データベース内YouTube動画数: 2000件（評価済み: 150件）
[2025-01-15 10:30:20] ✅ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[2025-01-15 10:30:20] ✅ YouTube同期完了！
```

### Step 4: データベース確認

```bash
# YouTube動画の総件数確認
sqlite3 tech_auto_adopter.db "SELECT COUNT(*) FROM discoveries WHERE source='youtube';"

# チャンネル別の件数確認
sqlite3 tech_auto_adopter.db "
  SELECT package_name, COUNT(*) as count
  FROM discoveries
  WHERE source='youtube'
  GROUP BY package_name
  ORDER BY count DESC;
"

# 最新10件の確認
sqlite3 tech_auto_adopter.db "
  SELECT title, package_name, discovered_at
  FROM discoveries
  WHERE source='youtube'
  ORDER BY discovered_at DESC
  LIMIT 10;
"
```

### Step 5: ダッシュボード確認

```bash
# Tech Dashboardにアクセス
open http://localhost:8100
```

**確認項目**:

1. **ソースフィルタで「YouTube」を選択**
   - ボタンが紫色にハイライトされる
   - YouTubeソースのみが表示される

2. **フッター表示の確認**
   ```
   ▶️ YouTube | 合計 2000 件中 1〜20 件を表示
   1 / 100
   ```

3. **ページ送り動作**
   - 「次へ」ボタンでページが進む
   - 「前へ」ボタンでページが戻る
   - ページ番号が正しく更新される

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## ⚙️ 環境変数リファレンス

| 環境変数 | デフォルト | 説明 |
|----------|-----------|------|
| `FULL_HISTORY` | `false` | `true` で全履歴バックフィルモード |
| `MAX_VIDEOS_PER_CHANNEL` | `500` | チャンネルあたりの最大取得件数 |
| `YOUTUBE_API_KEY` | - | YouTube Data API Key（必須） |
| `GOOGLE_API_KEY` | - | YouTube API Keyの別名 |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🔍 トラブルシューティング

### 問題: クォータ超過エラー

**症状**:
```
❌ YouTube API Quota超過（403 quotaExceeded）: 今日のクォータ上限に達しました
```

**解決策**:
1. **翌日まで待つ** - クォータは日次でリセットされます
2. **件数を減らす** - `MAX_VIDEOS_PER_CHANNEL=100` などで制限
3. **複数日に分けて実行** - 段階的にバックフィル

```bash
# Day 1: 100件ずつ取得
FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=100 ./scripts/youtube-sync.sh

# Day 2: さらに100件（累計200件）
FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=200 ./scripts/youtube-sync.sh
```

### 問題: 重複データが保存される

**症状**: 同じ動画が複数回DBに保存される

**解決策**: **自動的に防止されています**

```python
# import_youtube_to_db.py:52-61 で重複チェック
result = await session.execute(
    select(Discovery).where(Discovery.url == url)
)
if existing:
    skipped += 1  # 既存データはスキップ
    continue
```

### 問題: ダッシュボードに表示されない

**症状**: バックフィル実行後もダッシュボードに表示されない

**解決策**:

1. **DBインポート確認**
   ```bash
   sqlite3 tech_auto_adopter.db "SELECT COUNT(*) FROM discoveries WHERE source='youtube';"
   ```

2. **ブラウザキャッシュクリア**
   - Cmd+Shift+R（Mac）でハードリロード

3. **Tech Dashboard再起動**
   ```bash
   python3 scripts/mcp-unified-manager.py restart tech_dashboard
   ```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📚 ベストプラクティス

### 1. 初回セットアップ時

```bash
# Step 1: 少数チャンネルでテスト（50件）
FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=50 ./scripts/youtube-sync.sh

# Step 2: 結果確認
sqlite3 tech_auto_adopter.db "SELECT COUNT(*) FROM discoveries WHERE source='youtube';"

# Step 3: 本番実行（500件）
FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=500 ./scripts/youtube-sync.sh
```

### 2. 定期運用

```bash
# cronで毎日6:00に増分取得
0 6 * * * cd /path/to/project && ./scripts/youtube-sync.sh >> logs/youtube-cron.log 2>&1
```

### 3. クォータ節約

```bash
# 週次で100件ずつ補完
0 0 * * 0 cd /path/to/project && FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=100 ./scripts/youtube-sync.sh
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🎓 技術詳細

### バックフィル処理の内部動作

#### 1. チャンネル情報取得

```python
# youtube_monitor.py:580-608
channels_response = await self._fetch_with_retry(
    lambda: self.youtube.channels().list(
        part="contentDetails",
        id=channel_id,
        maxResults=1,
    ).execute(),
    "channels"
)

uploads_playlist_id = (
    channels_response["items"][0]
    ["contentDetails"]["relatedPlaylists"]["uploads"]
)
```

**コスト**: 1 unit per channel

#### 2. uploads プレイリストのページング

```python
# youtube_monitor.py:614-665
while True:
    playlist_response = await self._fetch_with_retry(
        lambda: self.youtube.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=50,  # API上限
            pageToken=next_page_token,
        ).execute(),
        "playlistItems"
    )
    # video_ids 収集
    # max_videos 到達 or nextPageToken なし → break
```

**コスト**: 1 unit per 50 videos

#### 3. 動画詳細のバッチ取得

```python
# youtube_monitor.py:673-682
for i in range(0, len(video_ids), 50):
    batch_ids = video_ids[i : i + 50]
    videos_response = await self._fetch_with_retry(
        lambda: self.youtube.videos().list(
            part="snippet",
            id=",".join(batch_ids),
            maxResults=len(batch_ids),
        ).execute(),
        "videos"
    )
```

**コスト**: 1 unit per 50 videos

### エラー処理とリトライ

```python
# youtube_monitor.py:346-396
if status_code == 429:  # レート制限
    wait_time = base_delay * (2 ** attempt)  # 1, 2, 4秒
    await asyncio.sleep(wait_time)
    continue

elif "quotaExceeded" in error_details:  # クォータ超過
    self.quota_used_today = self.quota_limit  # 即座に停止
    return None
```

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📝 関連ファイル

| ファイル | 役割 |
|---------|------|
| `src/tech_auto_adopter/discovery/youtube_monitor.py` | YouTubeモニター本体 |
| `scripts/youtube-sync.sh` | 同期スクリプト（増分・バックフィル） |
| `scripts/import_youtube_to_db.py` | DBインポート |
| `frontend/src/pages/Dashboard.tsx` | ダッシュボードUI |
| `.tech_cache/youtube_discoveries.jsonl` | キャッシュファイル |
| `.tech_cache/youtube_quota.json` | クォータ追跡ファイル |
| `config/youtube_channels.json` | 監視対象チャンネル設定 |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🚀 まとめ

### ✅ 完了事項

- ✅ 全履歴バックフィル機能の実装（youtube_monitor.py）
- ✅ バックフィルモードの追加（youtube-sync.sh）
- ✅ ダッシュボードのYouTubeフィルタ表示（Dashboard.tsx）
- ✅ クォータ管理とエラー処理
- ✅ 重複防止機能
- ✅ 包括的なドキュメント

### 📊 実行方法まとめ

```bash
# 増分取得（デフォルト）
./scripts/youtube-sync.sh

# 全履歴バックフィル
FULL_HISTORY=true ./scripts/youtube-sync.sh

# 件数制限付き
FULL_HISTORY=true MAX_VIDEOS_PER_CHANNEL=1000 ./scripts/youtube-sync.sh
```

### 🎯 次のステップ

1. **初回実行**: 少数チャンネルでテスト（50件）
2. **結果確認**: ダッシュボードで表示確認
3. **本番実行**: 全チャンネルでバックフィル（500件）
4. **定期運用**: cronで毎日増分取得

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

**完成日**: 2025-01-15
**作成者**: Claude Code (上級フルスタックエンジニア)

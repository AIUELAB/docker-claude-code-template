# YouTube自動同期ガイド

YouTube動画の発見からダッシュボード表示までを自動化するシステムのセットアップガイドです。

## 📊 システム概要

```
YouTube API → キャッシュ → データベース → ダッシュボード
     ↓            ↓            ↓              ↓
youtube_monitor  .jsonl    tech_auto_     localhost:8100
                          adopter.db
```

## 🚀 クイックスタート

### 1. 手動実行テスト

```bash
# YouTube同期を今すぐ実行
./scripts/youtube-sync.sh
```

**実行内容:**
- YouTube API から新規動画を発見
- キャッシュファイル (`.tech_cache/youtube_discoveries.jsonl`) に保存
- データベース (`tech_auto_adopter.db`) にインポート
- 結果を表示

**期待される出力:**
```
✅ YouTube同期完了！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
データベース内YouTube動画数: 16件
ログファイル: logs/youtube-sync-20251104.log
ダッシュボードで確認: http://localhost:8100
```

### 2. 自動実行設定

**方法A: launchd（macOS推奨）**

```bash
# インタラクティブセットアップ
./scripts/setup-launchd.sh

# オプション1を選択: インストール（毎日朝6時に実行）
```

**方法B: cron（Linux互換）**

```bash
# インタラクティブセットアップ
./scripts/setup-youtube-cron.sh

# 推奨: オプション1を選択（毎日朝6時）
```

### 3. ダッシュボードで確認

```bash
# Tech Dashboardを起動（起動していない場合）
python3 src/tech_auto_adopter/web/app.py

# ブラウザで確認
open http://localhost:8100
```

## 📁 ファイル構成

```
scripts/
├── youtube-sync.sh                 # 統合同期スクリプト（メイン）
├── setup-launchd.sh                # launchd自動実行設定（macOS推奨）
├── setup-youtube-cron.sh           # cron自動実行設定（Linux互換）
└── import_youtube_to_db.py         # データベースインポート単体

config/
└── com.aiuelab.youtube-sync.plist  # launchd設定ファイル

logs/
├── youtube-sync-20251104.log       # 手動実行ログ
├── youtube-sync-cron.log           # cron実行ログ
└── youtube-sync-launchd.log        # launchd実行ログ

.tech_cache/
└── youtube_discoveries.jsonl       # キャッシュファイル（22件）
```

## 🛠️ スクリプト詳細

### `youtube-sync.sh` - 統合同期スクリプト

**機能:**
1. YouTube Discovery実行（`youtube-discovery-wrapper.sh`）
2. キャッシュファイル確認（`.tech_cache/youtube_discoveries.jsonl`）
3. データベースインポート（`import_youtube_to_db.py`）
4. 結果確認（sqlite3クエリ）

**実行例:**
```bash
./scripts/youtube-sync.sh
```

**ログ:**
- 実行ログ: `logs/youtube-sync-YYYYMMDD.log`
- カラー付き出力で進捗を表示

### `setup-launchd.sh` - launchd設定（macOS推奨）

**機能:**
- LaunchAgentのインストール/アンインストール
- ステータス確認
- テスト実行

**使い方:**
```bash
./scripts/setup-launchd.sh

# 選択メニュー:
# 1) インストール（毎日朝6時に実行）
# 2) アンインストール（自動実行を停止）
# 3) ステータス確認
# 4) 今すぐ実行（テスト）
```

**ステータス確認:**
```bash
./scripts/setup-launchd.sh
# → オプション3を選択

# または直接コマンド
launchctl list | grep youtube-sync
```

**ログ確認:**
```bash
tail -f logs/youtube-sync-launchd.log
```

### `setup-youtube-cron.sh` - cron設定（Linux互換）

**機能:**
- cron自動実行の設定/削除
- 複数のスケジュールオプション

**スケジュールオプション:**
1. 毎日朝6時（推奨）
2. 毎日夜12時
3. 12時間ごと（6時と18時）
4. 6時間ごと（0時、6時、12時、18時）
5. カスタム（cron形式）
6. 無効化（cron削除）

**使い方:**
```bash
./scripts/setup-youtube-cron.sh

# cron確認
crontab -l | grep youtube-sync
```

**ログ確認:**
```bash
tail -f logs/youtube-sync-cron.log
```

### `import_youtube_to_db.py` - データベースインポート

**機能:**
- キャッシュファイルからYouTube動画をインポート
- URL重複チェック
- Discovery モデルにマッピング

**直接実行:**
```bash
python3 scripts/import_youtube_to_db.py
```

**出力例:**
```
✅ Database initialized
📊 Found 22 YouTube discoveries in cache
✅ Import: How to brand your form controls...
✅ Import: 【2025年11月版】AIニュース厳選7選！...
⏭️  Skip (exists): Complete Python Course...

📦 Summary:
   Imported: 2
   Skipped: 20
   Total: 22
```

## 📊 データベーススキーマ

**Discovery テーブルマッピング:**
```python
Discovery(
    id=str(uuid.uuid4()),
    title=video_data['title'],
    url=video_data['url'],
    source='youtube',                    # sourceGroupsの'youtube'に対応
    category='dev_tool',                 # デフォルトカテゴリ
    description=video_data['description'],
    package_name=video_data['channel'],  # チャンネル名
    discovered_at=datetime.fromisoformat(video_data['discovered_at']),
    status='discovered'
)
```

## 🔧 トラブルシューティング

### YouTube Discovery失敗（エラーコード: 5）

**原因:** `.tech_cache/auto_adopted_urls.json` のフォーマットエラー

**解決策:** キャッシュデータが存在すれば続行するため、通常は問題なし

**確認:**
```bash
ls -lh .tech_cache/youtube_discoveries.jsonl
```

### データベースにYouTube動画が表示されない

**確認手順:**

1. キャッシュファイル確認:
```bash
wc -l .tech_cache/youtube_discoveries.jsonl
```

2. データベース確認:
```bash
sqlite3 tech_auto_adopter.db "SELECT COUNT(*) FROM discoveries WHERE source='youtube';"
```

3. 手動インポート:
```bash
python3 scripts/import_youtube_to_db.py
```

### launchd/cronが動作しない

**launchdステータス確認:**
```bash
./scripts/setup-launchd.sh
# → オプション3: ステータス確認

launchctl list | grep youtube-sync
```

**cronステータス確認:**
```bash
crontab -l | grep youtube-sync
```

**ログ確認:**
```bash
# launchd
tail -f logs/youtube-sync-launchd.log
tail -f logs/youtube-sync-launchd.error.log

# cron
tail -f logs/youtube-sync-cron.log
```

## 🎯 推奨設定

### 開発環境

**手動実行のみ（自動実行なし）:**
```bash
# 必要な時に手動実行
./scripts/youtube-sync.sh
```

### 本番環境

**launchd（macOS）:**
```bash
./scripts/setup-launchd.sh
# → オプション1: インストール
```

**スケジュール:** 毎日朝6時（デフォルト）

**理由:**
- macOS推奨の方式
- ログ管理が簡単
- システム再起動後も自動実行

## 📝 監視チャンネル

**設定ファイル:** `config/youtube_channels.json`

**現在の設定（6チャンネル）:**
- Fireship
- Fireship Main
- freeCodeCamp
- Theo - t3.gg
- ai_masaou（Claude TIPS）
- AILABS-393（Claude TIPS）

**追加方法:**
1. `config/youtube_channels.json` を編集
2. YouTube同期を実行

## 🚀 次のステップ

1. **自動実行設定:**
   ```bash
   ./scripts/setup-launchd.sh  # macOS推奨
   # または
   ./scripts/setup-youtube-cron.sh  # Linux互換
   ```

2. **ダッシュボード確認:**
   ```bash
   open http://localhost:8100
   # → YouTubeタブで動画一覧を確認
   ```

3. **定期的な監視:**
   ```bash
   # ログ確認
   tail -f logs/youtube-sync-*.log
   ```

## 🎉 完了チェックリスト

- [ ] `./scripts/youtube-sync.sh` が正常に実行される
- [ ] データベースにYouTube動画が保存される（16件以上）
- [ ] ダッシュボードでYouTubeタブにデータが表示される
- [ ] 自動実行（launchd/cron）が設定されている
- [ ] ログファイルが正常に記録される

## 📚 関連ドキュメント

- [Tech Auto-Adopter Dashboard完成レポート](../TECH_AUTO_ADOPTER_DASHBOARD_COMPLETION_REPORT.md)
- [YouTube Discovery設定](../config/youtube_channels.json)
- [LaunchAgent設定](../config/com.aiuelab.youtube-sync.plist)

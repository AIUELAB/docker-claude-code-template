# Tech Auto-Adopter 継続運用ガイド

## 📅 作成日時
2025-11-04 10:30

## 🎯 目的
Tech Auto-Adopter システムの継続的な運用を自動化し、高品質なデータ収集と分析を維持する

## 📋 目次
1. [自動クローリングシステム](#自動クローリングシステム)
2. [データ品質監視](#データ品質監視)
3. [高スコア技術通知](#高スコア技術通知)
4. [運用監視とメンテナンス](#運用監視とメンテナンス)
5. [トラブルシューティング](#トラブルシューティング)

---

## 自動クローリングシステム

### 概要

Tech Auto-Adopterの技術情報を自動的に収集し、評価するシステムです。

### セットアップ

#### 初回セットアップ

```bash
# 自動クローリングシステムのセットアップ
bash scripts/setup-auto-crawling.sh
```

**対話型ウィザードで以下を設定:**

1. **スケジュールプロファイル選択**
   - 推奨設定（初めての方向け）
   - 高頻度設定（積極的な情報収集）
   - 低頻度設定（軽量運用）
   - カスタム設定

2. **自動実行内容**
   - ニュース記事クローリング
   - YouTube動画同期
   - 評価実行

### スケジュールプロファイル

#### 1. 推奨設定（デフォルト）

```
• ニュース記事: 毎日朝9時
• YouTube動画: 毎日朝6時
• 評価実行: 毎日夜10時
```

**推奨理由:**
- バランスの取れた情報収集
- システム負荷の分散
- 日次で最新情報をキャッチアップ

#### 2. 高頻度設定

```
• ニュース記事: 6時間ごと (0,6,12,18時)
• YouTube動画: 12時間ごと (6,18時)
• 評価実行: 8時間ごと (2,10,18時)
```

**適用ケース:**
- 最新情報を即座に把握したい
- リソースに余裕がある環境

#### 3. 低頻度設定

```
• ニュース記事: 週1回（月曜9時）
• YouTube動画: 週1回（月曜6時）
• 評価実行: 週1回（月曜22時）
```

**適用ケース:**
- リソース制限がある環境
- 軽量な運用を希望

### 設定確認

```bash
# 現在のcron設定確認
crontab -l | grep -A 3 "Tech Auto-Adopter"

# 設定ファイル確認
cat .auto-crawling-config.json
```

### ログファイル

```
logs/
├── tech-discover-cron.log     # ニュース記事クローリングログ
├── youtube-sync-cron.log      # YouTube動画同期ログ
└── youtube-eval-cron.log      # 評価実行ログ
```

**ログ確認コマンド:**

```bash
# 最新のログを確認
tail -50 logs/tech-discover-cron.log
tail -50 logs/youtube-sync-cron.log
tail -50 logs/youtube-eval-cron.log

# エラーのみ抽出
grep -i "error\|fail" logs/tech-discover-cron.log
```

---

## データ品質監視

### 概要

収集したデータの品質を定期的にチェックし、問題を早期検出します。

### 実行方法

```bash
# 手動実行
python3 scripts/monitor-data-quality.py

# cron登録（毎日12時に実行）
(crontab -l 2>/dev/null; echo "0 12 * * * cd /path/to/project && python3 scripts/monitor-data-quality.py >> logs/quality-monitor.log 2>&1") | crontab -
```

### 監視項目

#### 1. データベースヘルスチェック

- **news_articles.db**: ニュース記事データベース
- **discoveries.db**: 統合データベース

**チェック内容:**
- データベースファイルの存在確認
- テーブル構造の検証
- レコード数の確認

#### 2. キャッシュファイルチェック

- **youtube_discoveries.jsonl**: YouTube動画キャッシュ
- **auto_evaluations.jsonl**: 評価データキャッシュ
- **adoption_history.jsonl**: 採用履歴

**チェック内容:**
- ファイルの存在確認
- JSON整合性検証
- 無効行の検出

#### 3. データ新鮮度チェック

**閾値:**
- 24時間以内: ✅ 正常
- 24時間以上: ⚠️ 警告

**対象:**
- ニュース記事の最終更新日時
- YouTube動画の最終更新日時

#### 4. 評価カバレッジチェック

**閾値:**
- 50%以上: ✅ 正常
- 50%未満: ⚠️ 警告

**計算式:**
```
カバレッジ = (評価済み数 / Discoveries総数) × 100
```

### レポート出力

```bash
# 最新のレポート確認
cat .tech_cache/quality_report_latest.json | python3 -m json.tool
```

**レポート内容:**
```json
{
  "timestamp": "2025-11-04T10:30:00",
  "health_score": 100,
  "databases": {
    "news_articles": {"exists": true, "tables": ["articles"], "table_stats": {"articles": 1928}},
    "discoveries": {"exists": true, "tables": ["discoveries"], "table_stats": {"discoveries": 2802}}
  },
  "cache_files": {
    "youtube_discoveries": {"exists": true, "count": 34, "invalid_count": 0}
  },
  "freshness": {
    "news_articles": {"latest": "2025-11-04T09:15:00Z", "age_hours": 1.25}
  },
  "coverage": {
    "coverage": {"total": 2802, "evaluated": 2627, "percentage": 93.75}
  },
  "issues": [],
  "warnings": []
}
```

### 健康スコア評価

| スコア | 評価 | アクション |
|--------|------|-----------|
| 100 | ✅ 優良 | 問題なし |
| 80-99 | ⚠️ 注意 | 警告を確認 |
| <80 | ❌ 要修正 | 即座に対応が必要 |

---

## 高スコア技術通知

### 概要

一定スコア以上の技術発見を自動的に通知します。

### 実行方法

```bash
# デフォルト閾値（70点）で実行
python3 scripts/notify-high-score-discoveries.py

# カスタム閾値で実行
python3 scripts/notify-high-score-discoveries.py 80

# cron登録（毎日18時に実行）
(crontab -l 2>/dev/null; echo "0 18 * * * cd /path/to/project && python3 scripts/notify-high-score-discoveries.py >> logs/high-score-notify.log 2>&1") | crontab -
```

### スコア閾値

| 閾値 | 推奨用途 |
|------|----------|
| 60 | 幅広い情報収集 |
| **70** | **推奨（デフォルト）** |
| 80 | 厳選された高品質情報のみ |
| 90 | 超高品質のみ（稀） |

### 通知形式

通知は以下の形式でログファイルに記録されます:

```
===============================================================================
🌟 高スコア技術発見通知
日時: 2025-11-04T18:00:00
===============================================================================
タイトル: Ruff - 超高速Python Linter & Formatter
URL: https://github.com/astral-sh/ruff
ソース: github
カテゴリ: python
総合スコア: 92.5/100
  - 人気度: 95.0
  - 品質: 90.0
  - セキュリティ: 92.0
  - 互換性: 93.0
説明: Rust製の超高速PythonリンターとフォーマッターRuffは従来のツール...
発見日時: 2025-11-04T09:00:00
===============================================================================
```

### 通知履歴

```bash
# 通知履歴確認
cat .tech_cache/notification_history.jsonl | tail -10

# 今日の通知一覧
cat logs/high-score-discoveries-$(date +%Y%m%d).txt
```

### 通知の重複防止

システムは通知履歴を自動的に管理し、同じ発見に対して複数回通知しません。

**通知履歴ファイル:**
```
.tech_cache/notification_history.jsonl
```

**形式:**
```json
{
  "discovery_id": "uuid-here",
  "title": "技術名",
  "total_score": 92.5,
  "notified_at": "2025-11-04T18:00:00",
  "notification_type": "high_score_discovery"
}
```

---

## 運用監視とメンテナンス

### 日次チェックリスト

#### 1. システムステータス確認

```bash
# ダッシュボードアクセス確認
curl -I http://localhost:8100

# データ品質チェック
python3 scripts/monitor-data-quality.py

# 高スコア通知確認
cat logs/high-score-discoveries-$(date +%Y%m%d).txt
```

#### 2. ログローテーション

古いログファイルは自動的に削除されますが、手動で確認することも可能です:

```bash
# 30日以上前のログを削除
find logs/ -name "*.log" -mtime +30 -delete

# ディスク使用量確認
du -sh logs/
```

#### 3. データベース最適化

```bash
# SQLiteデータベースの最適化（月1回推奨）
python3 scripts/optimize_database_indexes.py
```

### 週次チェックリスト

#### 1. 評価カバレッジ確認

```bash
# カバレッジレポート
python3 scripts/monitor-data-quality.py | grep "カバレッジ"
```

#### 2. 新規高スコア技術の確認

```bash
# 今週の高スコア技術一覧
cat .tech_cache/notification_history.jsonl | jq -r 'select(.notified_at > "2025-11-01") | "\(.total_score) - \(.title)"' | sort -rn
```

#### 3. システムパフォーマンス確認

```bash
# データベースサイズ確認
ls -lh .tech_cache/*.db

# キャッシュファイルサイズ確認
ls -lh .tech_cache/*.jsonl
```

### 月次チェックリスト

#### 1. データベース最適化

```bash
# インデックス最適化
python3 scripts/optimize_database_indexes.py
```

#### 2. 設定の見直し

```bash
# 現在の設定確認
cat .auto-crawling-config.json

# 必要に応じて再設定
bash scripts/setup-auto-crawling.sh
```

#### 3. バックアップ

```bash
# データベースバックアップ
mkdir -p backups
cp .tech_cache/*.db backups/backup-$(date +%Y%m%d)/
```

---

## トラブルシューティング

### 問題1: クローリングが実行されない

**症状:**
- ログファイルが更新されない
- 新しいデータが追加されない

**確認事項:**

```bash
# cron設定確認
crontab -l | grep "Tech Auto-Adopter"

# cronログ確認
grep CRON /var/log/system.log  # macOS
tail -f /var/log/syslog         # Linux
```

**解決策:**

```bash
# cron再設定
bash scripts/setup-auto-crawling.sh

# 手動実行テスト
python3 scripts/tech-discover.py discover --limit 10
```

### 問題2: 評価が実行されない

**症状:**
- Discoveries総数は増えるが、評価済み数が増えない

**確認事項:**

```bash
# 評価スクリプト手動実行
python3 scripts/evaluate_youtube_videos.py

# エラーログ確認
tail -50 logs/youtube-eval-cron.log
```

**解決策:**

```bash
# API Key確認
grep "ANTHROPIC_API_KEY\|OPENAI_API_KEY" .env

# 評価システム再起動
python3 scripts/evaluate_youtube_videos.py --force
```

### 問題3: データ品質スコアが低い

**症状:**
- 健康スコアが80未満

**確認事項:**

```bash
# 品質レポート詳細確認
python3 scripts/monitor-data-quality.py

# レポートJSON確認
cat .tech_cache/quality_report_latest.json | python3 -m json.tool
```

**解決策:**

```bash
# データベース整合性チェック
sqlite3 .tech_cache/news_articles.db "PRAGMA integrity_check;"
sqlite3 .tech_cache/discoveries.db "PRAGMA integrity_check;"

# 破損データの修復
python3 scripts/repair-database.py  # (作成予定)
```

### 問題4: 高スコア通知が届かない

**症状:**
- スコアの高い発見があるのに通知されない

**確認事項:**

```bash
# 通知履歴確認
tail -20 .tech_cache/notification_history.jsonl

# スコア閾値確認
grep "threshold" scripts/notify-high-score-discoveries.py
```

**解決策:**

```bash
# 閾値を下げて再実行
python3 scripts/notify-high-score-discoveries.py 60

# 通知履歴をクリア（注意: すべての通知が再送されます）
mv .tech_cache/notification_history.jsonl .tech_cache/notification_history.jsonl.backup
```

---

## コマンドクイックリファレンス

### セットアップ

```bash
# 自動クローリングセットアップ
bash scripts/setup-auto-crawling.sh

# YouTube同期セットアップ
bash scripts/setup-youtube-cron.sh
```

### 手動実行

```bash
# ニュース記事クローリング
python3 scripts/tech-discover.py discover --limit 50

# YouTube動画同期
bash scripts/youtube-sync.sh

# YouTube動画評価
python3 scripts/evaluate_youtube_videos.py

# データ品質チェック
python3 scripts/monitor-data-quality.py

# 高スコア通知
python3 scripts/notify-high-score-discoveries.py
```

### 監視

```bash
# cron設定確認
crontab -l

# ログ確認
tail -f logs/tech-discover-cron.log
tail -f logs/youtube-sync-cron.log
tail -f logs/youtube-eval-cron.log

# ダッシュボードアクセス
open http://localhost:8100
```

### メンテナンス

```bash
# ログクリーンアップ
find logs/ -name "*.log" -mtime +30 -delete

# データベース最適化
python3 scripts/optimize_database_indexes.py

# バックアップ
mkdir -p backups && cp .tech_cache/*.db backups/
```

---

## 関連ドキュメント

- [Tech Dashboard起動ガイド](TECH_DASHBOARD_STARTUP_GUIDE.md)
- [Dashboard v2移行報告](DASHBOARD_V2_MIGRATION_REPORT.md)
- [クローリングデータ統合報告](CRAWLING_DATA_INTEGRATION_REPORT.md)
- [YouTube自動同期ガイド](YOUTUBE_AUTO_SYNC_GUIDE.md)

---

## まとめ

このガイドに従って継続運用システムを設定することで:

✅ **自動データ収集** - 毎日自動的に最新の技術情報を収集
✅ **品質管理** - データ品質を継続的に監視
✅ **高品質情報の通知** - 重要な技術発見を見逃さない
✅ **安定運用** - 問題の早期検出と対応

**次回から手動作業は不要になり、常に最新の高品質な技術情報が自動的に集まります。** 🎉

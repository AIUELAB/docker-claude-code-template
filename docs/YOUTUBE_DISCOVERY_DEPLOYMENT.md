# YouTube Discovery System - Production Deployment Guide

本番環境でYouTube監視システムを自動実行するためのデプロイメントガイドです。

## 📋 目次

1. [前提条件](#前提条件)
2. [デプロイメント手順](#デプロイメント手順)
3. [設定のカスタマイズ](#設定のカスタマイズ)
4. [監視と保守](#監視と保守)
5. [トラブルシューティング](#トラブルシューティング)

## 🎯 前提条件

### 必須要件

- ✅ YouTube Data API v3キーの取得と設定（`.env`）
- ✅ Python 3.11+ 仮想環境
- ✅ 全テストが成功していること（16/16 unit tests）
- ✅ システムヘルスチェック合格（60%以上）

### 環境変数

`.env`ファイルに以下を設定：

```bash
# YouTube Data API
YOUTUBE_API_KEY=your_youtube_api_key_here

# Anthropic API（AI評価用）
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# OpenAI API（オプション：代替AI評価）
OPENAI_API_KEY=your_openai_api_key_here
```

## 🚀 デプロイメント手順

### Step 1: システム稼働確認

```bash
# システムヘルスチェック
./scripts/check_system_health.sh

# 必要に応じて再起動
./scripts/unified_claude_startup_v5.sh
```

### Step 2: 手動テスト実行

```bash
# Dry-runモードでテスト（自動採用なし）
python3 run_youtube_discovery.py --dry-run --verbose

# 本番モードでテスト（1件のみ評価）
python3 run_youtube_discovery.py --hours 1 --threshold 80.0
```

### Step 3: ログローテーション設定

```bash
# ログローテーションをインストール
./scripts/setup-logrotate.sh install

# 設定確認
./scripts/setup-logrotate.sh status
```

### Step 4: Cronジョブのインストール

```bash
# Cronジョブをインストール（毎日9:00 AM実行）
./scripts/setup-youtube-cron.sh install

# 設定確認
./scripts/setup-youtube-cron.sh status

# Cronジョブの一覧表示
crontab -l
```

### Step 5: 初回実行の監視

```bash
# ログをリアルタイムで監視
tail -f logs/tech-discover-cron.log

# または、最新のログを確認
ls -lt logs/tech-discover-*.log | head -1 | awk '{print $NF}' | xargs tail -50
```

## ⚙️ 設定のカスタマイズ

### 実行スケジュールの変更

`scripts/setup-youtube-cron.sh`を編集：

```bash
# デフォルト: 毎日9:00 AM
CRON_SCHEDULE="0 9 * * *"

# 変更例: 毎日6:00 AMと18:00 PM
CRON_SCHEDULE="0 6,18 * * *"

# 変更例: 平日のみ9:00 AM
CRON_SCHEDULE="0 9 * * 1-5"
```

### 監視時間範囲の変更

`scripts/tech-discover-daily.sh`または環境変数で設定：

```bash
# デフォルト: 24時間
export HOURS_BACK=24

# 変更例: 12時間（より頻繁な実行向け）
export HOURS_BACK=12

# 変更例: 48時間（週末など、実行間隔が空く場合）
export HOURS_BACK=48
```

### 自動採用スコア閾値の変更

```bash
# デフォルト: 70.0
export THRESHOLD=70.0

# 変更例: 厳格な採用基準
export THRESHOLD=80.0

# 変更例: より寛容な採用基準
export THRESHOLD=60.0
```

### ログレベルの変更

```bash
# 詳細ログを有効化
export VERBOSE=true

# 標準ログ（デフォルト）
export VERBOSE=false
```

## 📊 監視と保守

### ログファイルの確認

```bash
# 最新のデイリーログ
tail -100 logs/tech-discover-$(date +%Y%m%d).log

# Cronジョブのログ
tail -100 logs/tech-discover-cron.log

# エラーログ
tail -50 logs/youtube-discovery-errors.log
```

### 統計情報の確認

```bash
# 評価履歴
tail -10 .tech_cache/youtube_evaluations.jsonl | jq .

# 高スコア候補
tail -10 .tech_cache/youtube_high_score_candidates.jsonl | jq .

# 自動採用済みURL
jq '.urls | length' .tech_cache/auto_adopted_urls.json
```

### 手動ログローテーション

```bash
# 手動でログをローテーション
./scripts/rotate-youtube-logs.sh

# アーカイブの確認
ls -lh logs/archive/
```

### システムヘルスチェック

```bash
# 定期的なヘルスチェック（週次推奨）
./scripts/check_system_health.sh

# プロセスの確認
ps aux | grep -E "(serena|codex|pdca)"

# ポートの確認
lsof -i :8000 -i :8401 -i :8001
```

## 🔍 トラブルシューティング

### よくある問題と解決策

#### 1. YouTube API Quota Exceeded

**症状**: `quotaExceeded` エラー

**原因**: YouTube Data API v3の1日の割当量（10,000ユニット）を超過

**解決策**:
```bash
# 24時間待つ（翌日PST 00:00にリセット）
# または、監視範囲を狭める
export HOURS_BACK=12

# または、実行頻度を減らす（1日1回→2日に1回）
# crontab: 0 9 */2 * *
```

#### 2. Cronジョブが実行されない

**確認手順**:
```bash
# cronジョブの確認
crontab -l

# システムログの確認（macOS）
log show --predicate 'eventMessage contains "cron"' --last 1h

# スクリプトが実行可能か確認
ls -l scripts/tech-discover-daily.sh
```

**解決策**:
```bash
# スクリプトに実行権限を付与
chmod +x scripts/tech-discover-daily.sh

# cronジョブを再インストール
./scripts/setup-youtube-cron.sh uninstall
./scripts/setup-youtube-cron.sh install
```

#### 3. AI評価が失敗する

**症状**: `evaluation_errors` カウンタが増加

**確認手順**:
```bash
# エラーログの確認
grep "ERROR" logs/youtube-discovery-errors.log

# Consultation APIの確認
curl http://localhost:8001/health

# プロセスの確認
ps aux | grep consultation_api
```

**解決策**:
```bash
# Consultation APIの再起動
python3 scripts/mcp-unified-manager.py restart consultation

# または、システム全体を再起動
./scripts/unified_claude_startup_v5.sh
```

#### 4. ログファイルが肥大化

**症状**: ディスク容量が不足

**確認手順**:
```bash
# ログディレクトリのサイズ確認
du -sh logs/

# 大きいログファイルの特定
du -sh logs/* | sort -h
```

**解決策**:
```bash
# 手動でログをローテーション
./scripts/rotate-youtube-logs.sh

# 古いログを削除
find logs/ -name "*.log" -mtime +30 -delete

# ログローテーション設定を確認
./scripts/setup-logrotate.sh status
```

#### 5. 仮想環境が見つからない

**症状**: `Virtual environment not found` エラー

**解決策**:
```bash
# scripts/youtube-discovery-wrapper.sh のVENV_PATHを確認
VENV_PATH="/Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/venv"

# 正しいパスに修正
nano scripts/youtube-discovery-wrapper.sh
```

## 📈 パフォーマンス最適化

### YouTube API割当量の最適化

1. **キャッシュの活用**: 既に評価済みの動画は再評価しない
2. **監視範囲の調整**: `HOURS_BACK`を適切に設定
3. **チャンネル数の管理**: `config/youtube_channels.json`で監視チャンネルを厳選

### AI評価の最適化

1. **バッチサイズの調整**: 一度に評価する動画数を調整
2. **閾値の最適化**: 高スコア候補のみを評価
3. **キャッシュの利用**: 過去の評価結果を参照

### リソース使用量の監視

```bash
# CPU使用率
ps aux | grep python3 | awk '{print $3}'

# メモリ使用量
ps aux | grep python3 | awk '{print $4}'

# ディスク使用量
df -h | grep /
```

## 🔐 セキュリティ考慮事項

### APIキーの管理

- ✅ `.env`ファイルを`.gitignore`に追加
- ✅ 定期的なキーのローテーション
- ✅ 最小権限の原則（必要なスコープのみ）

### ログファイルのセキュリティ

```bash
# ログファイルのパーミッション設定
chmod 640 logs/*.log

# ログディレクトリのパーミッション
chmod 750 logs/
```

### 自動更新の推奨

```bash
# 定期的な依存関係の更新（月次推奨）
pip install --upgrade -r requirements.txt

# セキュリティパッチの適用
pip install --upgrade requests httpx youtube-transcript-api
```

## 📚 関連ドキュメント

- [YouTube Discovery Pipeline Integration](../README.md)
- [Tech Auto-Adopter Documentation](../docs/TECH_AUTO_ADOPTER.md)
- [System Health Check Guide](../docs/SYSTEM_HEALTH.md)
- [MCP Unified Management](../docs/UNIFIED_MCP_GUIDE.md)

## 🆘 サポート

問題が解決しない場合：

1. システムヘルスチェック: `./scripts/check_system_health.sh`
2. ログの確認: `logs/youtube-discovery-errors.log`
3. Issue報告: GitHub Issuesで報告
4. Slackチャンネル: #tech-auto-adopter

---

**最終更新**: 2025-10-29
**バージョン**: 1.0.0

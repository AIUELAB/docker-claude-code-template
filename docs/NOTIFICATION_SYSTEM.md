# Tech Auto-Adopter Notification System

Tech Auto-Adopter通知システムは、高スコア候補や自動採用の重要なイベントをSlack/Emailで通知します。

## 📋 目次

1. [概要](#概要)
2. [機能](#機能)
3. [セットアップ](#セットアップ)
4. [使用方法](#使用方法)
5. [通知タイプ](#通知タイプ)
6. [設定](#設定)
7. [トラブルシューティング](#トラブルシューティング)

## 🎯 概要

通知システムは以下のタイミングで通知を送信します：

- 🌟 **高スコア候補検出** - YouTube動画やその他のソースで高スコア（デフォルト70点以上）の候補を発見
- ✅ **自動採用完了** - should_adopt=trueとなり、自動的に採用された技術
- ❌ **エラーアラート** - システムエラーや異常の発生
- 📊 **デイリーサマリー** - 1日の活動サマリー（評価数、採用数など）

## ✨ 機能

### 対応チャンネル

- **Slack** - Incoming Webhooks経由での通知
- **Email** - SMTPプロトコル経由での通知

### 通知レベル

| レベル | 用途 | 色 |
|--------|------|-----|
| `INFO` | 情報 | 青/緑 |
| `SUCCESS` | 成功 | 濃い緑 |
| `WARNING` | 警告 | オレンジ |
| `ERROR` | エラー | 赤 |
| `CRITICAL` | 重大 | 濃い赤 |

### 通知フォーマット

- **Slack**: Attachments形式でカラフルな通知
- **Email**: HTMLメールで見やすい通知

## 🚀 セットアップ

### Step 1: 環境変数の設定

`.env`ファイルを編集して通知設定を追加します：

```bash
# Slack通知設定
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
SLACK_CHANNEL=#tech-alerts
SLACK_USERNAME=Tech Auto-Adopter
SLACK_ICON_EMOJI=:robot_face:

# Email通知設定（Gmail例）
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-specific-password
SMTP_USE_TLS=true
NOTIFICATION_FROM_EMAIL=your-email@gmail.com
NOTIFICATION_EMAILS=receiver1@example.com,receiver2@example.com

# 通知レベル設定
NOTIFICATION_MIN_LEVEL=info
HIGH_SCORE_THRESHOLD=70.0
DAILY_SUMMARY_ENABLED=true
```

### Step 2: Slack Webhook URLの取得

1. [Slack App Directory](https://api.slack.com/messaging/webhooks)にアクセス
2. 新しいアプリを作成または既存のアプリを選択
3. "Incoming Webhooks"を有効化
4. "Add New Webhook to Workspace"をクリック
5. 通知を送信するチャンネルを選択
6. Webhook URLをコピーして`.env`に設定

### Step 3: Email設定（Gmail例）

**2段階認証が有効な場合:**

1. [Googleアカウント設定](https://myaccount.google.com/)にアクセス
2. "セキュリティ" → "2段階認証プロセス"
3. "アプリパスワード"を選択
4. アプリ（例: Tech Auto-Adopter）を選択
5. 生成されたパスワードを`SMTP_PASSWORD`に設定

**2段階認証が無効な場合:**

1. [安全性の低いアプリへのアクセス](https://myaccount.google.com/lesssecureapps)を有効化
2. Gmailのパスワードを`SMTP_PASSWORD`に設定

### Step 4: 動作確認

テストスクリプトを実行して通知が届くか確認：

```bash
python3 scripts/test-notification-system.py
```

成功すると、Slack/Emailに4種類のテスト通知が届きます。

## 📚 使用方法

### Python APIから使用

```python
import asyncio
from src.tech_auto_adopter.notifications import NotificationManager

async def main():
    # 通知マネージャーを初期化
    manager = NotificationManager()

    # 高スコア候補通知
    await manager.notify_high_score_candidate(
        title="Advanced Python Techniques",
        url="https://www.youtube.com/watch?v=ABC123",
        score=85.5,
        category="Programming",
        source="YouTube"
    )

    # 自動採用通知
    await manager.notify_auto_adopted(
        title="New AI Framework",
        url="https://github.com/example/ai-framework",
        score=92.0,
        reason="高スコア（自動採用基準を満たす）"
    )

    # エラー通知
    await manager.notify_error(
        title="API Connection Failed",
        error_message="Connection timeout after 30s",
        component="YouTube API"
    )

    # デイリーサマリー
    await manager.notify_daily_summary(
        total_evaluations=25,
        high_score_count=8,
        auto_adopted_count=3,
        average_score=71.5
    )

    # クリーンアップ
    await manager.close()

asyncio.run(main())
```

### カスタム通知の送信

```python
from src.tech_auto_adopter.notifications import (
    NotificationManager,
    Notification,
    NotificationLevel,
    NotificationType,
)

async def custom_notification():
    manager = NotificationManager()

    notification = Notification(
        title="カスタム通知",
        message="これはカスタム通知です",
        level=NotificationLevel.INFO,
        notification_type=NotificationType.SYSTEM_STATUS,
        metadata={
            "custom_field": "value",
            "another_field": 42,
        }
    )

    await manager.send_notification(notification)
    await manager.close()
```

## 📬 通知タイプ

### 1. 高スコア候補検出

YouTube動画などで高スコアの候補を発見した時に送信されます。

**トリガー条件:**
- `total_score >= HIGH_SCORE_THRESHOLD`（デフォルト: 70.0）

**通知内容:**
- タイトル
- スコア
- カテゴリ
- URL

### 2. 自動採用完了

自動採用基準を満たし、技術が採用された時に送信されます。

**トリガー条件:**
- `should_adopt == true`

**通知内容:**
- タイトル
- スコア
- 採用理由
- URL

### 3. エラーアラート

システムエラーや異常が発生した時に送信されます。

**トリガー条件:**
- 例外発生
- API障害
- データ処理エラー

**通知内容:**
- エラータイトル
- エラーメッセージ
- コンポーネント名

### 4. デイリーサマリー

1日の活動をサマリーとして送信します（デフォルト有効）。

**送信タイミング:**
- Cronジョブ実行後
- 手動実行時

**通知内容:**
- 総評価数
- 高スコア候補数
- 自動採用数
- 平均スコア

## ⚙️ 設定

### 環境変数

| 変数名 | デフォルト | 説明 |
|--------|-----------|------|
| `SLACK_WEBHOOK_URL` | - | Slack Webhook URL |
| `SLACK_CHANNEL` | - | Slackチャンネル（省略時はWebhookデフォルト） |
| `SLACK_USERNAME` | Tech Auto-Adopter | Slackボット名 |
| `SLACK_ICON_EMOJI` | :robot_face: | Slackアイコン |
| `SMTP_HOST` | - | SMTPホスト |
| `SMTP_PORT` | 587 | SMTPポート |
| `SMTP_USER` | - | SMTPユーザー |
| `SMTP_PASSWORD` | - | SMTPパスワード |
| `SMTP_USE_TLS` | true | TLS使用 |
| `NOTIFICATION_FROM_EMAIL` | - | 送信元メールアドレス |
| `NOTIFICATION_EMAILS` | - | 送信先メールアドレス（カンマ区切り） |
| `NOTIFICATION_MIN_LEVEL` | info | 最小通知レベル |
| `HIGH_SCORE_THRESHOLD` | 70.0 | 高スコア閾値 |
| `DAILY_SUMMARY_ENABLED` | true | デイリーサマリー有効化 |

### 通知レベルフィルタリング

`NOTIFICATION_MIN_LEVEL`で最小通知レベルを設定できます：

```bash
# INFOレベル以上のすべての通知を送信（デフォルト）
NOTIFICATION_MIN_LEVEL=info

# ERRORレベル以上のみ送信（警告無視）
NOTIFICATION_MIN_LEVEL=error

# CRITICALレベルのみ送信
NOTIFICATION_MIN_LEVEL=critical
```

## 🔍 トラブルシューティング

### Slack通知が届かない

1. **Webhook URLの確認**
   ```bash
   curl -X POST -H 'Content-type: application/json' \
     --data '{"text":"Test"}' \
     YOUR_WEBHOOK_URL
   ```

2. **環境変数の確認**
   ```bash
   echo $SLACK_WEBHOOK_URL
   ```

3. **ログの確認**
   ```bash
   tail -50 logs/tech_dashboard.log | grep -i slack
   ```

### Email通知が届かない

1. **SMTP接続テスト**
   ```python
   import smtplib
   server = smtplib.SMTP('smtp.gmail.com', 587)
   server.starttls()
   server.login('your-email@gmail.com', 'your-password')
   server.quit()
   ```

2. **Gmailの設定確認**
   - 2段階認証が有効な場合はアプリパスワードを使用
   - "安全性の低いアプリ"のアクセスを許可（非推奨）

3. **ログの確認**
   ```bash
   tail -50 logs/tech_dashboard.log | grep -i email
   ```

### 通知が多すぎる

1. **最小通知レベルを上げる**
   ```bash
   NOTIFICATION_MIN_LEVEL=warning  # WARNINGレベル以上のみ
   ```

2. **デイリーサマリーを無効化**
   ```bash
   DAILY_SUMMARY_ENABLED=false
   ```

3. **高スコア閾値を上げる**
   ```bash
   HIGH_SCORE_THRESHOLD=80.0  # より厳格な基準
   ```

## 📊 統計情報

通知システムのメトリクス:

```python
from src.tech_auto_adopter.notifications import NotificationManager

manager = NotificationManager()

# 設定確認
print(f"Slack有効: {manager.config.slack.enabled}")
print(f"Email有効: {manager.config.email.enabled}")
print(f"最小レベル: {manager.config.min_level}")
print(f"高スコア閾値: {manager.config.high_score_threshold}")
```

## 🔄 Cron統合（自動化）

### デイリーサマリーの自動送信

毎日18:00（夕方6時）にデイリーサマリーを自動送信するCronジョブをセットアップできます。

#### セットアップ手順

```bash
# Cronジョブをインストール
./scripts/setup-daily-summary-cron.sh install

# 状態確認
./scripts/setup-daily-summary-cron.sh status

# テスト実行（手動）
./scripts/setup-daily-summary-cron.sh test

# アンインストール
./scripts/setup-daily-summary-cron.sh uninstall
```

#### Cronジョブの詳細

| 項目 | 設定 |
|------|------|
| スケジュール | 毎日18:00（6:00 PM） |
| スクリプト | `scripts/send-daily-summary.py` |
| ログ | `logs/daily-summary-cron.log` |
| 通知内容 | 総評価数、高スコア候補数、自動採用数、平均スコア |

#### デイリーサマリーのカスタマイズ

送信時刻を変更する場合は、Cron設定を編集します：

```bash
# Crontab編集
crontab -e

# 例: 毎日21:00に変更
0 21 * * * cd /path/to/project && python3 scripts/send-daily-summary.py >> logs/daily-summary-cron.log 2>&1

# 例: 毎週月曜9:00に変更
0 9 * * 1 cd /path/to/project && python3 scripts/send-daily-summary.py >> logs/daily-summary-cron.log 2>&1
```

## 📦 評価システムとの統合

通知システムは自動的にTech Auto-Adopter評価システムと統合されています。

### 自動通知トリガー

| イベント | 通知タイプ | 条件 |
|----------|-----------|------|
| 高スコア候補検出 | HIGH_SCORE_CANDIDATE | スコア ≥ 70点 |
| 自動採用完了 | AUTO_ADOPTED | should_adopt = true |
| エラー発生 | ERROR_ALERT | AI評価エラー（5回ごと） |
| デイリーサマリー | DAILY_SUMMARY | Cronジョブ実行時 |

### 統合コード例

```python
from src.tech_auto_adopter.evaluator import TechEvaluator
from src.tech_auto_adopter.models import TechArticle, TechCategory

# 評価システム初期化（通知機能有効）
evaluator = TechEvaluator(enable_notifications=True)

# 技術記事を評価
article = TechArticle(
    title="新しいMCPサーバー",
    url="https://github.com/example/mcp-server",
    category=TechCategory.MCP_SERVER,
    tags=["mcp", "claude", "automation"]
)

# 評価実行 → 高スコアなら自動通知
evaluation = await evaluator.evaluate(article)

# 統計情報確認
stats = evaluator.get_stats()
print(f"通知送信数: {stats['notifications_sent']}")

# クリーンアップ
await evaluator.close()
```

### 通知無効化

通知を無効化したい場合：

```python
# 通知機能を無効化
evaluator = TechEvaluator(enable_notifications=False)
```

または環境変数でグローバルに無効化：

```bash
# .envファイル
SLACK_WEBHOOK_URL=
SMTP_HOST=
# ↑ 両方空にすると通知が送信されない
```

## 🌐 Webダッシュボード統合

通知システムはTech Auto-Adopter Webダッシュボード（ポート8100）と統合されており、通知履歴をブラウザで確認できます。

### 📊 通知履歴API

すべての送信された通知は`.tech_cache/notification_history.jsonl`に自動的に記録され、REST APIで取得できます。

#### エンドポイント一覧

| エンドポイント | メソッド | 説明 | パラメータ |
|---------------|---------|------|-----------|
| `/api/notifications/history` | GET | 通知履歴を取得 | `limit` (1-100), `offset` (ページネーション) |
| `/api/notifications/stats` | GET | 通知統計情報を取得 | なし |
| `/api/notifications/recent` | GET | 最近の通知を取得 | `limit` (1-50) |
| `/api/notifications/count` | GET | 通知総数を取得 | なし |

#### 使用例

```bash
# Webダッシュボードを起動
python -m src.tech_auto_adopter.web.app

# ブラウザでアクセス
open http://localhost:8100

# APIエンドポイント例
curl http://localhost:8100/api/notifications/history?limit=10
curl http://localhost:8100/api/notifications/stats
curl http://localhost:8100/api/notifications/recent?limit=5
```

#### レスポンス例

**GET /api/notifications/history**

```json
{
  "total": 25,
  "items": [
    {
      "timestamp": "2025-10-29T10:30:15.123456+00:00",
      "title": "🌟 高スコア候補検出: Advanced Python Async Patterns",
      "message": "YouTubeから高スコアの候補が見つかりました。\n\nタイトル: Advanced Python Async Patterns\nスコア: 85.5点\nカテゴリ: Programming\nURL: https://www.youtube.com/watch?v=test123",
      "level": "success",
      "type": "high_score_candidate",
      "metadata": {
        "url": "https://www.youtube.com/watch?v=test123",
        "score": 85.5,
        "category": "Programming",
        "source": "YouTube"
      },
      "sent_to_slack": false,
      "sent_to_email": false
    }
  ],
  "has_more": true
}
```

**GET /api/notifications/stats**

```json
{
  "total_notifications": 25,
  "by_level": {
    "info": 10,
    "success": 8,
    "warning": 5,
    "error": 2
  },
  "by_type": {
    "high_score_candidate": 8,
    "auto_adopted": 3,
    "error_alert": 2,
    "system_status": 10,
    "daily_summary": 2
  },
  "slack_success_rate": 0.0,
  "email_success_rate": 0.0,
  "last_24h_count": 15
}
```

### 🧪 通知履歴のテスト

通知履歴機能をテストするための統合テストスクリプトが用意されています：

```bash
# テストスクリプトを実行
python3 scripts/test-notification-history.py

# 実行内容:
# 1. サンプル通知を5件作成（高スコア、自動採用、警告、エラー、INFO）
# 2. 履歴ファイル（.tech_cache/notification_history.jsonl）を確認
# 3. APIエンドポイントをテスト（Webダッシュボード起動が必要）
```

### 📈 Swagger UI

通知履歴APIの詳細な仕様は、Swagger UIで確認できます：

```bash
# Swagger UIにアクセス
open http://localhost:8100/api/docs

# ReDocにアクセス
open http://localhost:8100/api/redoc
```

### 🎨 カスタムフロントエンド

通知履歴APIを使用して、カスタムフロントエンドを構築できます：

```javascript
// React例
const fetchNotificationHistory = async () => {
  const response = await fetch('http://localhost:8100/api/notifications/history?limit=20');
  const data = await response.json();

  console.log(`Total notifications: ${data.total}`);
  data.items.forEach(notification => {
    console.log(`[${notification.level}] ${notification.title}`);
  });
};

// 統計情報の取得
const fetchStats = async () => {
  const response = await fetch('http://localhost:8100/api/notifications/stats');
  const stats = await response.json();

  console.log(`Slack success rate: ${stats.slack_success_rate.toFixed(1)}%`);
  console.log(`Notifications in last 24h: ${stats.last_24h_count}`);
};
```

## 🔗 関連ドキュメント

- [YouTube Discovery Deployment](YOUTUBE_DISCOVERY_DEPLOYMENT.md)
- [Tech Auto-Adopter Documentation](TECH_AUTO_ADOPTER.md)
- [System Health Check Guide](SYSTEM_HEALTH.md)

---

**最終更新**: 2025-10-29
**バージョン**: 1.2.0

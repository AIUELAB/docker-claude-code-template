# Phase 3: Real-time Alert System - 設計ドキュメント

**バージョン**: 3.0.0-alpha
**日付**: 2025-10-12
**ステータス**: 🚧 設計中

---

## 📋 概要

Phase 3では、UnifiedFailureDatabase にリアルタイムアラートシステムを実装し、失敗発生時に複数のチャネル（Slack、Discord、Email）を通じて即座に通知する機能を追加します。

### 目標

- **即時通知**: 重大な失敗を検出したら即座にアラート送信
- **柔軟な設定**: ルールベースのアラートフィルタリング
- **複数チャネル対応**: Slack、Discord、Email同時送信
- **履歴管理**: アラート送信履歴の記録と追跡
- **重複防止**: 同じ失敗に対する重複アラートを防止

---

## 🏗️ アーキテクチャ

```
┌─────────────────────────────────────────────────────────┐
│                  UnifiedFailureDatabase                  │
└─────────────────┬───────────────────────────────────────┘
                  │
                  │ 新規失敗検出
                  ▼
┌─────────────────────────────────────────────────────────┐
│                    AlertManager                          │
│  ┌─────────────────────────────────────────────────┐   │
│  │  1. ルール評価 (AlertRule)                      │   │
│  │     - 重要度フィルタ                             │   │
│  │     - ソースフィルタ                             │   │
│  │     - パターンマッチング                         │   │
│  │     - 時間条件                                   │   │
│  └─────────────────────────────────────────────────┘   │
│                        │                                 │
│                        ▼                                 │
│  ┌─────────────────────────────────────────────────┐   │
│  │  2. 重複チェック                                 │   │
│  │     - 同一失敗の再アラート防止                   │   │
│  │     - クールダウン期間管理                       │   │
│  └─────────────────────────────────────────────────┘   │
│                        │                                 │
│                        ▼                                 │
│  ┌─────────────────────────────────────────────────┐   │
│  │  3. アラート送信 (AlertChannel)                  │   │
│  │     - Slack送信                                  │   │
│  │     - Discord送信                                │   │
│  │     - Email送信                                  │   │
│  └─────────────────────────────────────────────────┘   │
│                        │                                 │
│                        ▼                                 │
│  ┌─────────────────────────────────────────────────┐   │
│  │  4. 履歴記録 (AlertHistory)                      │   │
│  │     - 送信日時記録                               │   │
│  │     - 送信先記録                                 │   │
│  │     - ステータス記録                             │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
                        │
                        ▼
        ┌───────────────┴───────────────┐
        │                               │
        ▼                               ▼
┌──────────────┐              ┌──────────────┐
│   Slack API  │              │ Discord API  │
└──────────────┘              └──────────────┘
        │                               │
        └───────────────┬───────────────┘
                        ▼
                ┌──────────────┐
                │  SMTP Server │
                └──────────────┘
```

---

## 📦 コンポーネント設計

### 1. AlertManager

**責務**: アラートシステムの中核、全体の制御とオーケストレーション

**主要メソッド**:
```python
class AlertManager:
    def __init__(self, database: UnifiedFailureDatabase, config: AlertConfig)

    async def process_failure(self, failure: UnifiedFailureEntry) -> List[AlertResult]
    """失敗を処理し、必要に応じてアラート送信"""

    async def send_alert(self, alert: Alert, channels: List[str]) -> AlertResult
    """指定されたチャネルにアラート送信"""

    def add_rule(self, rule: AlertRule) -> None
    """アラートルールを追加"""

    def remove_rule(self, rule_id: str) -> None
    """アラートルールを削除"""

    def get_history(self, limit: int = 100) -> List[AlertHistoryEntry]
    """アラート履歴を取得"""
```

**設定**:
```python
@dataclass
class AlertConfig:
    enabled: bool = True
    cooldown_seconds: int = 300  # 同じ失敗への再アラート防止期間
    max_retries: int = 3
    retry_delay_seconds: int = 5
    default_channels: List[str] = field(default_factory=list)
```

---

### 2. AlertRule

**責務**: アラート送信条件の定義とマッチング

**データモデル**:
```python
@dataclass
class AlertRule:
    id: str
    name: str
    description: str

    # フィルタ条件
    sources: Optional[List[SourceSystem]] = None
    severities: Optional[List[FailureSeverity]] = None
    failure_types: Optional[List[str]] = None
    tag_patterns: Optional[List[str]] = None

    # 時間条件
    time_ranges: Optional[List[TimeRange]] = None  # 例: 営業時間外のみ

    # アクション
    channels: List[str] = field(default_factory=list)  # ["slack", "discord", "email"]
    priority: int = 0  # 優先度（高いほど優先）
    enabled: bool = True

    # 追加オプション
    cooldown_seconds: Optional[int] = None  # ルール固有のクールダウン
    custom_message_template: Optional[str] = None
```

**マッチング例**:
```python
# Critical失敗のみ、Slackに送信
rule = AlertRule(
    id="critical_slack",
    name="Critical Failures to Slack",
    severities=[FailureSeverity.CRITICAL],
    channels=["slack"],
    priority=100
)

# 営業時間外のMEDIUM以上をメール送信
rule = AlertRule(
    id="after_hours_email",
    name="After Hours to Email",
    severities=[FailureSeverity.MEDIUM, FailureSeverity.HIGH, FailureSeverity.CRITICAL],
    time_ranges=[TimeRange(start="18:00", end="09:00")],
    channels=["email"]
)
```

---

### 3. AlertChannel (抽象基底クラス)

**責務**: 各通知チャネルの共通インターフェース

```python
class AlertChannel(ABC):
    def __init__(self, config: Dict[str, Any])

    @abstractmethod
    async def send(self, alert: Alert) -> bool
    """アラート送信、成功/失敗を返す"""

    @abstractmethod
    async def test_connection(self) -> bool
    """接続テスト"""

    @abstractmethod
    def format_message(self, alert: Alert) -> str
    """チャネル固有のメッセージフォーマット"""
```

#### 3.1 SlackChannel

**設定**:
```python
@dataclass
class SlackConfig:
    webhook_url: str
    channel: str = "#alerts"
    username: str = "UnifiedFailureDB Bot"
    icon_emoji: str = ":rotating_light:"
    mention_users: List[str] = field(default_factory=list)  # ["@user1", "@user2"]
```

**メッセージフォーマット**:
```json
{
  "channel": "#alerts",
  "username": "UnifiedFailureDB Bot",
  "icon_emoji": ":rotating_light:",
  "attachments": [
    {
      "color": "danger",
      "title": "🚨 CRITICAL Failure Detected",
      "fields": [
        {
          "title": "Source",
          "value": "KAIROS",
          "short": true
        },
        {
          "title": "Type",
          "value": "port_conflict",
          "short": true
        },
        {
          "title": "Description",
          "value": "Port 8000 is already in use by another service"
        },
        {
          "title": "Timestamp",
          "value": "2025-10-12T10:30:00Z"
        }
      ],
      "footer": "UnifiedFailureDatabase",
      "ts": 1697097000
    }
  ]
}
```

#### 3.2 DiscordChannel

**設定**:
```python
@dataclass
class DiscordConfig:
    webhook_url: str
    username: str = "UnifiedFailureDB Bot"
    avatar_url: Optional[str] = None
    mention_roles: List[str] = field(default_factory=list)  # ["@role1"]
```

**メッセージフォーマット** (Discord Embed):
```json
{
  "username": "UnifiedFailureDB Bot",
  "embeds": [
    {
      "title": "🚨 CRITICAL Failure Detected",
      "color": 15158332,
      "fields": [
        {
          "name": "Source",
          "value": "KAIROS",
          "inline": true
        },
        {
          "name": "Type",
          "value": "port_conflict",
          "inline": true
        },
        {
          "name": "Description",
          "value": "Port 8000 is already in use by another service"
        }
      ],
      "timestamp": "2025-10-12T10:30:00Z",
      "footer": {
        "text": "UnifiedFailureDatabase"
      }
    }
  ]
}
```

#### 3.3 EmailChannel

**設定**:
```python
@dataclass
class EmailConfig:
    smtp_host: str
    smtp_port: int = 587
    smtp_username: str
    smtp_password: str
    from_address: str
    to_addresses: List[str]
    cc_addresses: List[str] = field(default_factory=list)
    use_tls: bool = True
```

**メッセージフォーマット** (HTML Email):
```html
<!DOCTYPE html>
<html>
<head>
    <style>
        body { font-family: Arial, sans-serif; }
        .alert { border-left: 4px solid #ef4444; padding: 20px; margin: 20px 0; }
        .critical { border-color: #ef4444; background: #fef2f2; }
        .high { border-color: #f97316; background: #fff7ed; }
        .field { margin: 10px 0; }
        .label { font-weight: bold; }
    </style>
</head>
<body>
    <div class="alert critical">
        <h2>🚨 CRITICAL Failure Detected</h2>
        <div class="field">
            <span class="label">Source:</span> KAIROS
        </div>
        <div class="field">
            <span class="label">Type:</span> port_conflict
        </div>
        <div class="field">
            <span class="label">Description:</span> Port 8000 is already in use
        </div>
        <div class="field">
            <span class="label">Timestamp:</span> 2025-10-12 10:30:00
        </div>
    </div>
</body>
</html>
```

---

### 4. AlertHistory

**責務**: アラート送信履歴の記録と管理

**データモデル**:
```python
@dataclass
class AlertHistoryEntry:
    id: str
    failure_id: str
    rule_id: str
    channel: str
    status: AlertStatus  # SUCCESS, FAILED, RETRYING
    sent_at: datetime
    error_message: Optional[str] = None
    retry_count: int = 0
```

**永続化**: SQLiteデータベースに保存
```sql
CREATE TABLE alert_history (
    id TEXT PRIMARY KEY,
    failure_id TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    status TEXT NOT NULL,
    sent_at TEXT NOT NULL,
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    FOREIGN KEY (failure_id) REFERENCES failures(id)
);

CREATE INDEX idx_alert_history_failure_id ON alert_history(failure_id);
CREATE INDEX idx_alert_history_sent_at ON alert_history(sent_at);
```

---

### 5. Alert (データモデル)

**アラートメッセージの構造**:
```python
@dataclass
class Alert:
    id: str
    failure: UnifiedFailureEntry
    rule: AlertRule
    severity: FailureSeverity
    title: str
    message: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_slack_format(self) -> Dict[str, Any]:
        """Slack用にフォーマット"""

    def to_discord_format(self) -> Dict[str, Any]:
        """Discord用にフォーマット"""

    def to_email_format(self) -> Tuple[str, str]:
        """Email用にフォーマット (subject, html_body)"""
```

---

## 🔧 API エンドポイント

### アラート管理

```http
# アラートルール一覧取得
GET /api/alerts/rules

# アラートルール作成
POST /api/alerts/rules
{
  "name": "Critical Failures",
  "severities": ["CRITICAL"],
  "channels": ["slack", "email"]
}

# アラートルール更新
PUT /api/alerts/rules/{rule_id}

# アラートルール削除
DELETE /api/alerts/rules/{rule_id}

# アラートルール有効/無効切り替え
PATCH /api/alerts/rules/{rule_id}/toggle
```

### アラート履歴

```http
# アラート履歴取得
GET /api/alerts/history?limit=100&channel=slack

# 特定の失敗のアラート履歴
GET /api/alerts/history/failure/{failure_id}

# アラート統計
GET /api/alerts/statistics
```

### チャネル管理

```http
# チャネル設定取得
GET /api/alerts/channels

# チャネル設定更新
PUT /api/alerts/channels/{channel_name}

# チャネル接続テスト
POST /api/alerts/channels/{channel_name}/test
```

### テストアラート

```http
# テストアラート送信
POST /api/alerts/test
{
  "channel": "slack",
  "message": "Test alert from UnifiedFailureDatabase"
}
```

---

## 🔐 セキュリティ考慮事項

### 1. 認証情報の保護

- **環境変数**: Webhook URL、APIキー、SMTPパスワードは環境変数で管理
- **暗号化**: データベースに保存する場合は暗号化
- **アクセス制御**: 設定変更は管理者権限のみ

### 2. レート制限

- **送信制限**: 1分間に最大10アラート
- **クールダウン**: 同じ失敗には5分間再送信しない
- **バースト保護**: 短時間に大量のアラート防止

### 3. データプライバシー

- **機密情報フィルタ**: パスワード、APIキー等を自動マスク
- **個人情報保護**: ユーザー名、メールアドレス等を適切に扱う

---

## 📊 設定ファイル例

### alert_config.yaml

```yaml
# アラートシステム設定
alert_system:
  enabled: true
  cooldown_seconds: 300
  max_retries: 3
  retry_delay_seconds: 5

# Slack設定
slack:
  enabled: true
  webhook_url: "${SLACK_WEBHOOK_URL}"
  channel: "#alerts"
  username: "UnifiedFailureDB Bot"
  icon_emoji: ":rotating_light:"
  mention_users:
    - "@oncall"

# Discord設定
discord:
  enabled: true
  webhook_url: "${DISCORD_WEBHOOK_URL}"
  username: "UnifiedFailureDB Bot"

# Email設定
email:
  enabled: true
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  smtp_username: "${SMTP_USERNAME}"
  smtp_password: "${SMTP_PASSWORD}"
  from_address: "alerts@example.com"
  to_addresses:
    - "team@example.com"
    - "oncall@example.com"
  use_tls: true

# アラートルール
rules:
  - id: "critical_all_channels"
    name: "Critical Failures - All Channels"
    severities: ["CRITICAL"]
    channels: ["slack", "discord", "email"]
    priority: 100
    enabled: true

  - id: "high_slack_only"
    name: "High Failures - Slack Only"
    severities: ["HIGH"]
    channels: ["slack"]
    priority: 50
    enabled: true

  - id: "kairos_port_conflicts"
    name: "KAIROS Port Conflicts"
    sources: ["KAIROS"]
    failure_types: ["port_conflict"]
    channels: ["slack"]
    priority: 30
    enabled: true
```

---

## 🧪 テスト戦略

### 1. ユニットテスト

- AlertManager各メソッド
- AlertRuleマッチング
- Alert フォーマット変換
- チャネル固有ロジック

### 2. 統合テスト

- 実際のWebhook送信（モック使用）
- SMTP送信（mailhog使用）
- エンドツーエンドフロー
- エラーハンドリング

### 3. パフォーマンステスト

- 大量アラート送信（100件/分）
- 並列送信
- リトライメカニズム

---

## 📈 メトリクス

### 収集する指標

- **送信成功率**: チャネル別、ルール別
- **平均送信時間**: チャネル別
- **失敗率**: エラー原因別
- **アラート数**: 時間帯別、重要度別

### ダッシュボード追加項目

- アラート送信状況（リアルタイム）
- チャネル別成功率グラフ
- 最近のアラート履歴
- アラートルール一覧

---

## 🚀 実装フェーズ

### Phase 3.1: コアシステム（Week 1）

- [ ] AlertManager実装
- [ ] AlertRule実装
- [ ] AlertHistory実装
- [ ] 基本的なテスト

### Phase 3.2: チャネル実装（Week 1）

- [ ] SlackChannel実装
- [ ] DiscordChannel実装
- [ ] EmailChannel実装
- [ ] 接続テスト機能

### Phase 3.3: API統合（Week 2）

- [ ] REST API実装
- [ ] WebSocket統合（リアルタイムアラート表示）
- [ ] ダッシュボードUI追加

### Phase 3.4: テストと文書化（Week 2）

- [ ] 統合テスト作成
- [ ] パフォーマンステスト
- [ ] ドキュメント作成
- [ ] 運用ガイド作成

---

## 🔮 将来の拡張

- **カスタムチャネル**: PagerDuty、OpsGenie等
- **アラートグループ化**: 類似アラートをまとめる
- **エスカレーション**: 未解決アラートの段階的通知
- **スマートアラート**: ML による重要度判定
- **モバイルプッシュ**: iOS/Android通知

---

**設計ステータス**: ✅ レビュー待ち
**実装開始予定**: 2025-10-12
**完了予定**: 2025-10-26 (2週間)

# AIUELAB システム クイックリファレンス

**最終更新**: 2025-10-29

## 📚 ドキュメント索引

| ドキュメント | 内容 | 参照タイミング |
|-------------|------|---------------|
| **CLAUDE.md** | プロジェクト全体説明 | 初回セットアップ時 |
| **SYSTEM_STATUS.md** | 全システム稼働状況 | 状態確認時 |
| **PHASE_COMPLETION_REPORT.md** | 最新フェーズ完了レポート | 進捗確認時 |
| **QUICK_REFERENCE.md** (本書) | コマンドリファレンス | 日常利用時 |
| **.session/RESUME_INSTRUCTIONS.md** | セッション復元手順 | クラッシュ後 |
| **.aiuelab/thresholds.yaml** | 閾値設定 | カスタマイズ時 |

## 🚀 基本コマンド

### システム起動
```bash
# 統合起動（推奨）
./scripts/unified_claude_startup_v5.sh

# ステータス確認のみ
python3 scripts/mcp-unified-manager.py status

# ヘルスチェックのみ
python3 scripts/mcp-unified-manager.py health
```

### システム停止
```bash
# 全サービス停止
./scripts/stop_ai_collaboration.sh

# 個別サービス停止
python3 scripts/mcp-unified-manager.py stop <service_name>
```

## 🛡️ Cursor Guardian

```bash
# 起動前安全性チェック
python3 scripts/cursor-guardian.py check

# 詳細ステータス表示
python3 scripts/cursor-guardian.py status

# リアルタイム監視（2秒間隔）
python3 scripts/cursor-guardian.py monitor

# 最適化推奨表示
python3 scripts/cursor-guardian.py optimize

# 高負荷プロセスTOP 10
python3 scripts/cursor-guardian.py top --limit 10
```

## 📊 Project Resource Manager (PRM)

```bash
# 現在のシステム状態
./bin/prm status

# 状態をログに保存
./bin/prm snapshot

# プロジェクト起動可能か判定
./bin/prm can-start .

# リアルタイム監視（3秒間隔）
./bin/prm monitor
```

## 🎯 KAIROS CLI

```bash
# バージョン確認
./bin/kairos version

# タスク複雑度分析
./bin/kairos analyze "複雑なリファクタリングタスク"

# サブエージェント委譲
./bin/kairos delegate "セキュリティ監査を実行"

# 統計情報表示
./bin/kairos stats
```

## 🎨 Code Conductor

```bash
# コードレビュー実行
./bin/code-conductor run

# テストモード
./bin/code-conductor test

# ログ表示
./bin/code-conductor logs

# ログクリーンアップ
./bin/code-conductor clean
```

## ⚡ Auto Optimizer

```bash
# システム状態チェック（最適化は実行しない）
./bin/auto-optimizer check

# システム状態チェックして最適化実行
./bin/auto-optimizer optimize

# 継続的な監視と自動最適化（5分間隔）
./bin/auto-optimizer monitor

# 継続的な監視（1分間隔）
./bin/auto-optimizer monitor 60
```

## 🎯 Unified Dashboard

```bash
# ダッシュボード起動
./bin/dashboard start

# ブラウザで開く
./bin/dashboard open

# ステータス確認
./bin/dashboard status

# ダッシュボード停止
./bin/dashboard stop

# 直接アクセス
# URL: http://localhost:8100
```

### Phase 5機能

**サービス制御**:
- ワンクリックでサービスの起動/停止/再起動
- 各サービスにStart/Stop/Restartボタン
- リアルタイム状態更新

**ログビューアー**:
- 各サービスの「📋 Logs」ボタンをクリック
- モーダルウィンドウで100行のログを表示
- 「🔄 更新」ボタンでリアルタイム更新
- ESCキーまたは外クリックで閉じる

**通知トースト**:
- 操作成功/失敗を右下に通知
- 自動的に3秒後に消える
- 成功: 緑、エラー: 赤、情報: 青

**ダークモード**:
- 右上の「🌙 ダーク」ボタンでトグル
- LocalStorageに保存（次回も維持）
- ライトモード ⇄ ダークモード

### Phase 6機能（NEW）⚡

**WebSocketリアルタイム通信**:
- ポーリングからWebSocketへ完全移行
- 3秒間隔でメトリクスを自動プッシュ
- 接続断時の自動再接続（最大5回）
- フォールバック機能（ポーリングモードに自動切替）

**リアルタイムログストリーミング**:
- `tail -f` をWebSocketで実現
- ログモーダルを開くと自動ストリーミング開始
- 新しいログ行がリアルタイムで表示
- 自動スクロール機能

**ブラウザ通知システム**:
- 右上の「🔔 通知OFF」ボタンで有効化
- CPU/メモリ/ディスク使用率の警告通知
- サービス失敗時の通知
- 通知は5分間隔（スパム防止）

**アラート閾値**:
- CPU: 90%以上で警告
- メモリ: 90%以上で警告
- ディスク: 95%以上で警告
- サービス失敗: 即座に通知

### Phase 7機能🎛️

**サービス制御機能**:
- 各サービスにStart/Stop/Restartボタン
- ダッシュボードから直接サービスを制御
- 確認ダイアログで誤操作を防止
- 実行結果を即座にトースト通知

**メトリクス履歴保存**:
- システムメトリクスを自動保存（最新1000件）
- `.cache/metrics_history.json`に永続化
- 3秒間隔で自動記録
- 起動時に履歴を自動読み込み

**トレンドグラフ表示**:
- 過去のメトリクス履歴を可視化
- 1時間/6時間/24時間の切り替え
- CPU/メモリ/ディスク使用率のトレンド
- リアルタイムグラフとは別の履歴専用グラフ

**API機能追加**:
- `POST /api/services/{name}/start` - サービス起動
- `POST /api/services/{name}/stop` - サービス停止
- `POST /api/services/{name}/restart` - サービス再起動
- `GET /api/history?hours=24` - メトリクス履歴取得

### Phase 8機能🤖

**異常検知システム**:
- Isolation Forestによる機械学習ベースの異常検知
- 自動ベースライン学習（最小30サンプル）
- CPU/メモリ/ディスク使用率の総合分析
- 異常スコアと深刻度評価（critical/warning/info/normal）

**予測アラートシステム**:
- 線形回帰による30分先のリソース予測
- 閾値超過の事前警告（CPU 90%、メモリ 90%、ディスク 95%）
- ブラウザ通知との統合
- リアルタイム予測更新

**異常検知UI**:
- 🤖 モデルステータス表示（学習状態、ベースライン統計）
- 🔍 異常検知結果表示（スコア、深刻度、メッセージ）
- ⚡ 予測アラート表示（将来予測、警告通知）
- ワンクリック操作（学習/検知/予測）

**API機能追加**:
- `POST /api/anomaly/train` - モデル学習
- `GET /api/anomaly/detect` - 異常検知実行
- `GET /api/anomaly/predict?minutes=30` - 将来予測
- `GET /api/anomaly/status` - モデルステータス取得

### Phase 9機能（NEW）🚨

**カスタム閾値設定**:
- CPU/メモリ/ディスクの閾値をスライダーで調整
- Warning/Critical の2段階設定
- 設定の即座の保存と適用
- デフォルト値へのワンクリックリセット

**アラート履歴管理**:
- すべてのアラートを`.cache/alert_history.jsonl`に永続化
- 最新500件をメモリに保持
- タイムスタンプ、種類、深刻度、メッセージを記録
- アラート履歴のクリア機能（全削除/期間指定削除）

**通知ルール管理**:
- アラート種類ごとに通知ON/OFF設定
  - 異常検知アラート
  - 予測アラート
  - 閾値アラート
- 最小深刻度フィルタリング（info/warning/critical）
- クールダウン期間設定（5分間隔）

**アラートダッシュボード**:
- 📊 アラート統計（24時間）
  - 総アラート数
  - 深刻度別集計（critical/warning/info）
  - 種類別集計
- 🔔 最近のアラート一覧（最新50件）
  - 深刻度フィルタリング（すべて/critical/warning/info）
  - タイムスタンプ表示
  - 色分け表示（深刻度に応じた視覚化）

**API機能追加**:
- `GET /api/alerts/recent?limit=50&severity=warning` - 最近のアラート取得
- `GET /api/alerts/statistics?hours=24` - アラート統計取得
- `GET /api/alerts/config` - アラート設定取得
- `POST /api/alerts/config/thresholds` - 閾値更新
- `POST /api/alerts/config/notification-rules` - 通知ルール更新
- `POST /api/alerts/config/reset` - 設定をデフォルトに戻す
- `DELETE /api/alerts/history?hours=24` - アラート履歴クリア

### Phase 10機能（NEW）📊

**アラート分析ダッシュボード**:
- 📈 トレンド分析 - 時系列でアラートの傾向を可視化
- 🔍 パターン検出 - 異常な時間帯と繰り返しアラートを特定
- 📄 レポート生成 - 週次/月次の自動レポート作成

**トレンド分析機能**:
- 期間選択（24/48/72時間）
- 集計間隔調整（30分/1時間/2時間）
- 総アラート数、ピーク時刻、トレンド方向を表示
- 深刻度別グラフ表示（Total/Critical/Warning/Info）
- 線形回帰によるトレンド判定（増加/減少/安定）

**パターン検出機能**:
- 24時間の時間帯別分布分析
- 統計的異常検出（平均+2σ以上）
- 繰り返し発生アラートの検出（3回以上）
- アラート種類と深刻度の相関分析
- 異常時間帯の視覚化（バーグラフで赤表示）

**レポート生成機能**:
- 週次レポート（7日間）
- 月次レポート（30日間）
- JSON形式とMarkdown形式の両方で出力
- アラート統計、メトリクス統計、推奨事項を含む
- `.cache/reports/`ディレクトリに保存
- ダッシュボードから直接ダウンロード可能

**自動推奨事項**:
- Criticalアラート多数（>5件）→ システム健全性確認を推奨
- 異常検知アラート多数（>10件）→ ベースライン閾値見直しを推奨
- CPU平均高負荷（>70%）→ パフォーマンス最適化を推奨
- メモリ平均高使用（>80%）→ メモリリーク確認を推奨
- ディスク平均高使用（>85%）→ ディスク容量拡張を推奨

**API機能追加**:
- `GET /api/analytics/trends?hours=24&interval=60` - トレンド分析取得
- `GET /api/analytics/patterns?hours=24` - 異常パターン検出
- `POST /api/analytics/reports/generate` - レポート生成（weekly/monthly）
- `GET /api/analytics/reports?limit=10` - レポート一覧取得
- `GET /api/analytics/reports/{filename}` - レポートダウンロード

**使い方**:
1. ダッシュボード右上の「📊 分析・レポート」ボタンをクリック
2. 3つのタブから選択：
   - 📈 トレンド分析：時系列グラフで傾向を確認
   - 🔍 パターン検出：異常な時間帯と繰り返しパターンを特定
   - 📄 レポート生成：週次/月次レポートを作成・ダウンロード
3. 各タブで期間や間隔を調整して詳細分析
4. レポートはJSON（API用）とMarkdown（人間用）両方で取得可能

### Phase 11機能（NEW）⚙️

**アクション自動対応システム**:
- 📋 ルール管理 - if-then形式のアクションルール設定
- 🔗 Webhook連携 - Slack/Discord等への自動通知
- ⚡ スクリプト実行 - カスタムスクリプト自動実行
- 🔄 サービス制御 - MCPサービスの自動再起動
- 📊 実行履歴 - アクション実行の完全な監査ログ
- 🧪 テスト実行 - ルールのドライラン検証

**アクション管理UI**: ダッシュボード右上の「⚙️ アクション管理」ボタンからアクセス

**アクションタイプ**:
1. **webhook** - Slack/Discord/カスタムWebhook送信
   - `provider`: slack, discord, custom
   - `url`: Webhook URL
   - `method`: POST（固定）

2. **script** - スクリプト自動実行
   - `script_path`: 実行スクリプトのパス
   - `timeout_seconds`: タイムアウト時間（デフォルト30秒、最大300秒）
   - 環境変数経由でアラート情報を渡す（ALERT_TYPE, ALERT_SEVERITY等）

3. **service_control** - MCPサービス制御
   - `service_name`: サービス名（serena, codex等）
   - `operation`: restart, stop, start

**ルール条件**:

*基本条件*:
- `severity`: 深刻度フィルター（info/warning/critical/*）
- `type`: アラートタイプフィルター（カンマ区切り、*ですべて）
- `message_pattern`: 正規表現によるメッセージマッチング（オプション）
- `cooldown_minutes`: 連続実行防止のクールダウン時間（0-1440分）

*Phase 12: 高度な条件* 🆕:
- `time_range`: ⏰ 時間帯フィルター
  - HH:MM形式で開始/終了時刻を指定
  - 日跨ぎ対応（例: 22:00-06:00 = 夜間のみ実行）
  - タイムゾーン: システムローカル時刻
- `weekdays`: 📅 曜日フィルター
  - 実行する曜日を選択（monday-sunday）
  - プリセット: 平日（月〜金）、週末（土日）
- `counter`: 🔢 カウンターベース条件
  - N回発生で実行（threshold: 1-100）
  - 自動リセット（reset_minutes: 1-1440分）
  - ルールIDとアラートタイプで個別管理
- `frequency_limit`: ⚡ 頻度制限
  - 1時間あたりの実行上限（per_hour: 0=無制限）
  - 1日あたりの実行上限（per_day: 0=無制限）
  - 古いエントリーは自動クリーンアップ

**API機能**:

*ルール管理*:
- `GET /api/actions/rules` - 全ルール取得
- `GET /api/actions/rules/{rule_id}` - 特定ルール取得
- `POST /api/actions/rules` - 新規ルール作成
- `PUT /api/actions/rules/{rule_id}` - ルール更新
- `DELETE /api/actions/rules/{rule_id}` - ルール削除
- `POST /api/actions/rules/{rule_id}/toggle` - 有効/無効切り替え
- `POST /api/actions/test` - テスト実行
- `GET /api/actions/history?limit=100` - 実行履歴取得

*Phase 12: カウンター・頻度管理* 🆕:
- `POST /api/actions/counters/reset?rule_id=...&alert_type=...` - カウンターリセット
- `GET /api/actions/counters?rule_id=...` - カウンター状態取得（全てまたは特定ルール）
- `GET /api/actions/frequency?rule_id=...` - 頻度統計取得（全てまたは特定ルール）

**ルール例（Slack通知）**:
```json
{
  "id": "rule_critical_slack",
  "name": "Critical Alert → Slack",
  "enabled": true,
  "conditions": {
    "severity": ["critical"],
    "type": ["*"]
  },
  "actions": [{
    "type": "webhook",
    "config": {
      "url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
      "provider": "slack"
    }
  }],
  "cooldown_minutes": 5,
  "description": "Criticalアラート発生時にSlack通知"
}
```

**ルール例（スクリプト実行）**:
```json
{
  "id": "rule_restart_on_failure",
  "name": "Failure → Auto Restart",
  "enabled": true,
  "conditions": {
    "type": ["failure"],
    "message_pattern": ".*connection.*"
  },
  "actions": [{
    "type": "script",
    "config": {
      "script_path": "/path/to/restart_service.sh",
      "timeout_seconds": 60
    }
  }],
  "cooldown_minutes": 10
}
```

**Phase 12 ルール例（営業時間のみ実行）** 🆕:
```json
{
  "id": "rule_business_hours_only",
  "name": "Business Hours Alert",
  "enabled": true,
  "conditions": {
    "severity": ["critical"],
    "type": ["*"],
    "time_range": {
      "enabled": true,
      "start_time": "09:00",
      "end_time": "18:00"
    },
    "weekdays": {
      "enabled": true,
      "days": ["monday", "tuesday", "wednesday", "thursday", "friday"]
    }
  },
  "actions": [{
    "type": "webhook",
    "config": {
      "url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
      "provider": "slack"
    }
  }],
  "cooldown_minutes": 5,
  "description": "平日9-18時のみCriticalアラートを通知"
}
```

**Phase 12 ルール例（3回発生で実行）** 🆕:
```json
{
  "id": "rule_after_3_occurrences",
  "name": "Alert After 3 Failures",
  "enabled": true,
  "conditions": {
    "type": ["error"],
    "counter": {
      "enabled": true,
      "threshold": 3,
      "reset_minutes": 60
    },
    "frequency_limit": {
      "enabled": true,
      "per_hour": 5,
      "per_day": 20
    }
  },
  "actions": [{
    "type": "webhook",
    "config": {
      "url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
      "provider": "slack"
    }
  }],
  "cooldown_minutes": 10,
  "description": "1時間以内に3回エラー発生で通知（1時間5回、1日20回まで）"
}
```

### Phase 13: 通知テンプレートシステム 🆕

**概要**: カスタマイズ可能な通知テンプレートシステムにより、Slack/Discord/汎用Webhookの通知メッセージを柔軟にデザインできます。

**主な機能**:
- 📝 **テンプレートエンジン**: Jinja2ライクな変数展開・条件分岐・フィルター
- 🎨 **プロバイダー対応**: Slack Markdown、Discord Embed、汎用JSON
- 👁️ **ライブプレビュー**: テンプレート作成時にリアルタイムで結果を確認
- 🔧 **プリセット管理**: プロバイダーごとのデフォルトテンプレート
- 🔄 **後方互換性**: template_idを省略すると従来のペイロード生成を使用

**テンプレート構文**:
```
変数展開: {{variable}}
フィルター: {{variable|filter}}
条件分岐: {% if condition %}...{% endif %}
```

**利用可能なフィルター**:
- `upper`, `lower`, `title` - テキスト変換
- `datetime('%Y-%m-%d %H:%M:%S')` - 日時フォーマット
- `severity_emoji` - 深刻度の絵文字（🔴 critical, ⚠️ warning, ℹ️ info）
- `severity_color` - Discord色コード（赤、オレンジ、青など）
- `default('デフォルト値')` - 値がない場合のデフォルト
- `truncate(50)` - 文字列切り詰め

**利用可能な変数**:
```javascript
alert.type          // アラートタイプ
alert.severity      // 深刻度（critical/warning/info）
alert.message       // メッセージ本文
alert.timestamp     // ISO形式のタイムスタンプ
alert.source        // 発生源

rule.id             // ルールID
rule.name           // ルール名
rule.description    // ルール説明

counter.count       // 現在のカウント（Phase 12統合）
counter.threshold   // 閾値
```

**API エンドポイント**:
- `GET /api/templates` - テンプレート一覧取得（?provider=slack でフィルター可能）
- `GET /api/templates/{template_id}` - 特定テンプレート取得
- `POST /api/templates` - 新規テンプレート作成
- `PUT /api/templates/{template_id}` - テンプレート更新
- `DELETE /api/templates/{template_id}` - テンプレート削除
- `POST /api/templates/preview` - テンプレートプレビュー（テストコンテキスト使用）

**テンプレート例（Slack標準）**:
```markdown
{{alert.severity|severity_emoji}} *{{rule.name}}*

> {{alert.message}}

*発生時刻:* {{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}
*アラートタイプ:* {{alert.type}}
*深刻度:* {{alert.severity|upper}}
```

**テンプレート例（Slack詳細 + Phase 12統合）**:
```markdown
{{alert.severity|severity_emoji}} *{{rule.name}}*

{% if alert.severity == 'critical' %}
🚨 *緊急対応が必要です* 🚨
{% endif %}

*詳細情報:*
• メッセージ: {{alert.message}}
• 発生時刻: {{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}
• アラートタイプ: {{alert.type}}
• 深刻度: {{alert.severity|upper}}
• 発生源: {{alert.source|default('Unknown')}}

{% if counter.count %}
*カウンター情報:*
• 発生回数: {{counter.count}}/{{counter.threshold}}
{% endif %}

_自動通知 by {{rule.name}}_
```

**テンプレート例（Discord Embed）**:
```json
{
  "embeds": [{
    "title": "{{rule.name}}",
    "description": "{{alert.message}}",
    "color": {{alert.severity|severity_color}},
    "fields": [
      {
        "name": "深刻度",
        "value": "{{alert.severity|upper}}",
        "inline": true
      },
      {
        "name": "タイプ",
        "value": "{{alert.type}}",
        "inline": true
      },
      {
        "name": "発生時刻",
        "value": "{{alert.timestamp|datetime('%Y-%m-%d %H:%M:%S')}}",
        "inline": false
      }
    ],
    "timestamp": "{{alert.timestamp}}"
  }]
}
```

**ルール例（Phase 13テンプレート使用）**:
```json
{
  "id": "rule_custom_template",
  "name": "Custom Template Alert",
  "enabled": true,
  "conditions": {
    "severity": ["critical"],
    "type": ["*"]
  },
  "actions": [{
    "type": "webhook",
    "config": {
      "url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
      "provider": "slack",
      "template_id": "slack_detailed"
    }
  }],
  "cooldown_minutes": 5,
  "description": "カスタムテンプレートを使用したCriticalアラート通知"
}
```

**UI操作**:
1. ダッシュボードで「⚙️ アクション自動対応管理」を開く
2. 「📝 テンプレート管理」タブに切り替え
3. 「➕ 新規テンプレート作成」をクリック
4. テンプレート名、プロバイダー、フォーマットを選択
5. テンプレート内容を入力（構文ヘルプ参照）
6. 「🔄 更新」でライブプレビュー確認
7. 「💾 保存」でテンプレート保存
8. ルール作成時にWebhook設定でテンプレートを選択

## Phase 14: Webhook配信統計・再送システム 📡

**概要**: Webhook送信の信頼性向上、配信ログ記録、自動再送、配信統計の可視化

### 主な機能

#### 1. 配信ログ記録
- **送信結果の記録**: HTTPステータス、レスポンス本文、レスポンスタイム
- **エラー分類**: タイムアウト、ネットワーク、認証、レート制限、4xx/5xx系
- **永続化**: `.tech_cache/webhook_delivery_log.jsonl` (JSONL形式)

#### 2. 自動再送システム
- **再送条件**: 5xx系エラー、タイムアウト、429 Rate Limitのみ
- **指数バックオフ**: 1分→5分→15分→1時間（5倍ずつ増加）
- **最大再送回数**: 3回（設定可能）
- **再送キュー**: `.tech_cache/webhook_retry_queue.json` で管理
- **バックグラウンド処理**: 別スレッドで自動実行

#### 3. 配信統計ダッシュボード
- **統計サマリー**: 総配信数、成功率、失敗数、平均レスポンスタイム
- **エラー分類**: エラー原因別の件数と割合
- **配信履歴**: 時系列での配信結果一覧
- **フィルター**: 成功/失敗、期間（24時間/7日/30日）

### API エンドポイント

```bash
# 配信履歴取得
GET /api/webhook/deliveries?limit=50&success_only=false&hours=24

# 配信統計取得
GET /api/webhook/stats?hours=24

# 手動再送
POST /api/webhook/retry/{delivery_id}

# 再送キュー状態
GET /api/webhook/retry-queue
```

### データ構造

**配信ログエントリ**:
```json
{
  "id": "delivery_20251029_170000_abc123",
  "timestamp": "2025-10-29T17:00:00.123456",
  "rule_id": "rule_001",
  "rule_name": "エラーアラート",
  "webhook_url": "https://hooks.slack.com/...",
  "provider": "slack",
  "payload": {...},
  "template_id": "slack_detailed",
  "http_status": 200,
  "response_body": "ok",
  "response_time_ms": 345,
  "success": true,
  "error_type": null,
  "error_message": null,
  "retry_count": 0
}
```

**再送キューアイテム**:
```json
{
  "delivery_id": "delivery_20251029_170000_abc123",
  "rule_id": "rule_001",
  "webhook_url": "https://hooks.slack.com/...",
  "payload": {...},
  "retry_count": 1,
  "max_retries": 3,
  "next_retry_at": "2025-10-29T17:05:00",
  "backoff_seconds": 300,
  "last_error": "HTTPError: 503 Service Unavailable"
}
```

### エラー分類

| エラータイプ | 説明 | 再送 |
|------------|------|-----|
| `timeout` | タイムアウト | ✅ Yes |
| `network_error` | ネットワークエラー | ✅ Yes |
| `auth_error` | 認証エラー（401/403） | ❌ No |
| `not_found` | 404 Not Found | ❌ No |
| `rate_limit` | 429 Rate Limit | ✅ Yes |
| `client_error` | 4xx系クライアントエラー | ❌ No |
| `server_error` | 5xx系サーバーエラー | ✅ Yes |
| `unknown_error` | 不明なエラー | ❌ No |

### UI操作ガイド

#### 配信統計の確認
1. ダッシュボード右上の「⚙️ アクション管理」ボタンをクリック
2. 「📡 配信統計」タブを選択
3. 統計サマリーカードで全体像を確認
   - 総配信数、成功率、失敗数、平均レスポンスタイム
4. エラー分類セクションで失敗原因を分析
5. フィルターで期間や成功/失敗を絞り込み
   - 過去24時間 / 7日間 / 30日間
   - すべて / 成功のみ / 失敗のみ
6. 配信履歴テーブルで個別の配信を確認

#### 手動再送
1. 配信履歴テーブルで失敗した配信（❌ 失敗）を確認
2. 「🔄 再送」ボタンをクリック
3. 確認ダイアログで「OK」を選択
4. 再送結果がトースト通知で表示される
5. 配信履歴テーブルが自動更新される

#### 自動再送の確認
- 再送キューの状態は自動的に処理される
- 再送ワーカーがバックグラウンドで10秒ごとにキューをチェック
- 再送履歴は配信ログに記録される（`retry_count`フィールド）

### Phase 11-14統合

**統合フロー**:
```
Phase 11: ルールトリガー
    ↓
Phase 12: カウンター判定
    ↓
Phase 13: テンプレート適用
    ↓
Phase 14: Webhook送信 → ログ記録 → 失敗時は再送キュー追加
```

**統合例**:
```json
{
  "rule_id": "rule_error_alert",
  "rule_name": "エラーアラート（Phase 11）",
  "counter": {"count": 3, "threshold": 3},  // Phase 12
  "template_id": "slack_detailed",           // Phase 13
  "delivery_id": "delivery_20251029_...",    // Phase 14
  "http_status": 200,
  "success": true,
  "response_time_ms": 234
}
```

### トラブルシューティング

**問題**: 配信が失敗し続ける
- **確認**: エラー分類で失敗原因を特定
- **対応**:
  - `auth_error`: Webhook URLと認証情報を確認
  - `not_found`: Webhook URLが正しいか確認
  - `server_error`: 外部サービスの状態を確認
  - `network_error`: ネットワーク接続を確認

**問題**: 再送が動作しない
- **確認**: 再送キュー状態API (`/api/webhook/retry-queue`) で確認
- **対応**:
  - ワーカースレッドが起動しているか確認
  - ログファイルで再送処理を確認
  - 最大再送回数（3回）を超えていないか確認

**問題**: 配信統計が表示されない
- **確認**: ログファイル `.tech_cache/webhook_delivery_log.jsonl` の存在確認
- **対応**:
  - 最初の配信実行後にログファイルが作成される
  - APIエンドポイントが正常に動作しているか確認

---

---

## アクション管理システムの使い方

**基本操作**:
1. ダッシュボード右上の「⚙️ アクション管理」ボタンをクリック
2. 5つのタブから選択：
   - 📋 **ルール管理**：ルールの作成・編集・削除・有効化/無効化（Phase 11）
   - 📊 **実行履歴**：過去のアクション実行結果を確認
   - 🧪 **テスト実行**：ルールのテスト実行と動作確認
   - 📝 **テンプレート管理**：通知テンプレートの作成・編集（Phase 13）
   - 📡 **配信統計**：Webhook配信の統計と履歴（Phase 14）
3. 「➕ 新規ルール作成」で条件とアクションを設定
4. テストタブで動作確認後、本番で有効化

**推奨ワークフロー**:
```
1. テンプレート作成（Phase 13） → カスタム通知フォーマット設定
2. ルール作成（Phase 11 + Phase 12） → トリガー条件とカウンター設定
3. テスト実行 → 動作確認
4. 有効化 → 本番稼働開始
5. 配信統計で監視（Phase 14） → 成功率とエラーを確認
```

**デフォルトルール**:
- `rule_001`: Criticalアラート → Slack通知（無効、URL未設定）
- `rule_002`: 異常検知 → Discord通知（無効、URL未設定）
- `rule_003`: エラー発生 → スクリプト実行（無効、パス未設定）

**ベストプラクティス**:
- クールダウンは最低5分以上を推奨（スパム防止）
- 本番環境では必ずテストタブで動作確認
- Webhook URLは環境変数管理を推奨（セキュリティ）
- スクリプトは絶対パスで指定し、実行権限を確認
- 複数アクションは並列実行されるため、依存関係に注意

## 🔧 統合MCP管理

```bash
# 全サービスステータス
python3 scripts/mcp-unified-manager.py status

# ヘルスチェック
python3 scripts/mcp-unified-manager.py health

# サービス一覧
python3 scripts/mcp-unified-manager.py list

# 個別サービス起動
python3 scripts/mcp-unified-manager.py start <service_name>

# 個別サービス再起動
python3 scripts/mcp-unified-manager.py restart <service_name>

# プラグイン管理
python3 scripts/mcp-unified-manager.py plugins list
python3 scripts/mcp-unified-manager.py plugins discover

# システムクリーンアップ
python3 scripts/mcp-unified-manager.py cleanup
```

## 📝 セッション管理

```bash
# セッション復元
./.session/QUICK_RESUME.sh

# セッションログ確認
tail -100 .session/SESSION_LOG.md

# 現在のセッション状態
cat .session/CURRENT_SESSION.md
```

## 🔍 トラブルシューティング

### システムが起動しない
```bash
# PID同期
python3 scripts/mcp-unified-manager.py sync

# 強制クリーンアップ
python3 scripts/mcp-unified-manager.py cleanup

# システム再起動
./scripts/unified_claude_startup_v5.sh
```

### Cursorクラッシュ後
```bash
# Cursor Guardian事前チェック
python3 scripts/cursor-guardian.py check

# リソース最適化
python3 scripts/cursor-guardian.py optimize

# セッション復元
./.session/QUICK_RESUME.sh
```

### サービスが応答しない
```bash
# 個別サービス再起動
python3 scripts/mcp-unified-manager.py restart serena
python3 scripts/mcp-unified-manager.py restart codex

# ヘルスチェック
python3 scripts/mcp-unified-manager.py health

# ログ確認
tail -f logs/unified_startup_*.log
```

## 📊 ログファイル

| ログファイル | 内容 |
|-------------|------|
| `logs/unified_startup_*.log` | 統合起動ログ |
| `logs/serena.log` | Serena MCPログ |
| `logs/codex.log` | Codex MCPログ |
| `logs/aafe550ac4ee_*.log` | 各種サービスログ |
| `.session/SESSION_LOG.md` | セッション記録 |
| `src/tools/code-conductor/logs/` | Code Conductorログ |
| `src/tools/prm/logs/` | PRMログ |

## 🎯 閾値設定

プロジェクト固有の閾値設定: `.aiuelab/thresholds.yaml`

```bash
# 設定ファイル編集
vi .aiuelab/thresholds.yaml

# 設定反映（システム再起動）
./scripts/unified_claude_startup_v5.sh
```

## 📋 主要なファイルパス

```
/Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/
├── bin/                          # CLIツール
│   ├── kairos                    # KAIROS CLI
│   ├── prm                       # PRM CLI
│   └── code-conductor            # Code Conductor CLI
├── scripts/                      # スクリプト
│   ├── unified_claude_startup_v5.sh  # 統合起動スクリプト
│   ├── mcp-unified-manager.py    # MCP管理CLI
│   └── cursor-guardian.py        # Cursor Guardian CLI
├── .session/                     # セッション管理
│   ├── QUICK_RESUME.sh           # クイック復元
│   └── RESUME_INSTRUCTIONS.md    # 復元手順
├── .aiuelab/                     # プロジェクト設定
│   └── thresholds.yaml           # 閾値設定
└── docs/                         # ドキュメント
    └── CURSOR_GUARDIAN_*.md      # Cursor Guardianドキュメント
```

## 🚨 緊急時コマンド

### 全サービス強制停止
```bash
./scripts/stop_ai_collaboration.sh
python3 scripts/mcp-unified-manager.py cleanup
```

### リソース解放
```bash
# プロセス確認
python3 scripts/cursor-guardian.py top --limit 20

# 最適化推奨実行
python3 scripts/cursor-guardian.py optimize
```

### データベース接続エラー
```bash
# MySQL再起動（必要に応じて）
brew services restart mysql
```

## 💡 ベストプラクティス

1. **起動前チェック**: 必ず `cursor-guardian.py check` を実行
2. **定期的なスナップショット**: `prm snapshot` で状態を記録
3. **ログ確認**: 問題発生時は即座にログを確認
4. **閾値調整**: プロジェクトに合わせて `.aiuelab/thresholds.yaml` を調整
5. **セッション記録**: 重要な作業は `.session/` に記録される

## 📞 サポート

- **GitHub Issues**: https://github.com/anthropics/claude-code/issues
- **ドキュメント**: `CLAUDE.md`, `SYSTEM_STATUS.md`
- **セッション復元**: `.session/RESUME_INSTRUCTIONS.md`

---

**このファイルは常に最新の状態に保たれます。ブックマークして日常的に参照してください。**

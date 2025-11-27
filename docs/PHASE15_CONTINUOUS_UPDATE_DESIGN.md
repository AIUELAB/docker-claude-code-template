# Phase 15: 継続的更新システム設計書

**作成日**: 2025-11-07
**フェーズ**: Phase 15 - Continuous Update System
**ステータス**: 🎯 **設計中**

---

## 📋 概要

Phase 15では、110件の高品質リポジトリを継続的に更新し、変化を追跡するシステムを構築します。

### 目標

1. **リポジトリ情報の自動更新**: GitHub APIからスター数・フォーク数・更新日を定期取得
2. **変化トラッキング**: 重要な変化（スター数急増、更新停止等）を検出
3. **新規リポジトリ発見**: 既存クエリで新しいリポジトリを自動発見・評価
4. **定期実行**: 週次/月次での自動実行
5. **通知システム**: 重要な変化をSlack/メール等で通知

---

## 🏗️ システムアーキテクチャ

### コンポーネント構成

```
┌──────────────────────────────────────────────────────────┐
│                  Phase 15: Continuous Update              │
└──────────────────────────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌───────────────┐  ┌──────────────┐  ┌──────────────┐
│ GitHub API    │  │ Change       │  │ Discovery    │
│ Updater       │  │ Tracker      │  │ Engine       │
└───────────────┘  └──────────────┘  └──────────────┘
        │                  │                  │
        └──────────────────┼──────────────────┘
                           ▼
                  ┌──────────────────┐
                  │ Update History   │
                  │ Database         │
                  └──────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌───────────────┐  ┌──────────────┐  ┌──────────────┐
│ Notification  │  │ Dashboard    │  │ Scheduler    │
│ Service       │  │ Integration  │  │ (cron)       │
└───────────────┘  └──────────────┘  └──────────────┘
```

---

## 🔧 実装計画

### 1. GitHub API Updater（リポジトリ情報更新）

#### 機能

- 既存110件のリポジトリ情報を取得
- スター数、フォーク数、更新日、説明文を更新
- GitHub API Rate Limit管理（5000 req/hour）
- バッチ処理（並列実行）

#### ファイル

- `src/tech_auto_adopter/updater/github_updater.py`

#### 主要クラス・関数

```python
class GitHubUpdater:
    """GitHub APIからリポジトリ情報を更新"""

    def __init__(self, github_token: str):
        self.client = Github(github_token)
        self.rate_limit_remaining = 5000

    async def update_repository(self, repo_name: str) -> Dict:
        """単一リポジトリを更新"""
        pass

    async def update_batch(self, repo_names: List[str]) -> List[Dict]:
        """バッチで複数リポジトリを更新"""
        pass

    def check_rate_limit(self) -> bool:
        """Rate Limit確認"""
        pass
```

#### データ取得

```python
# 取得する情報
{
    "title": str,           # リポジトリ名
    "stars": int,           # スター数
    "forks": int,           # フォーク数
    "updated_at": str,      # 最終更新日
    "description": str,     # 説明文
    "language": str,        # 主要言語
    "open_issues": int,     # オープンIssue数
    "watchers": int,        # ウォッチャー数
    "archived": bool,       # アーカイブ状態
}
```

---

### 2. Change Tracker（変化トラッキング）

#### 機能

- 前回データとの差分検出
- 変化の重要度判定
- 変化履歴の保存

#### ファイル

- `src/tech_auto_adopter/updater/change_tracker.py`

#### 検出する変化

| 変化タイプ | 判定条件 | 重要度 |
|-----------|----------|--------|
| スター急増 | +100以上/週 | 🔴 高 |
| スター増加 | +10以上/週 | 🟡 中 |
| 更新停止 | 6ヶ月以上更新なし | 🟡 中 |
| アーカイブ | archived=true | 🔴 高 |
| 説明文変更 | description変更 | 🟢 低 |
| 言語変更 | language変更 | 🟢 低 |

#### データ構造

```python
# 変化履歴
{
    "repository": str,
    "timestamp": str,
    "changes": [
        {
            "field": str,           # "stars", "forks", "updated_at"
            "old_value": Any,
            "new_value": Any,
            "diff": Any,            # 差分（数値の場合）
            "severity": str,        # "high", "medium", "low"
        }
    ]
}
```

#### 保存先

- `.tech_cache/update_history.jsonl` - 変化履歴
- `.tech_cache/repositories_snapshot_{date}.json` - 定期スナップショット

---

### 3. Discovery Engine（新規リポジトリ発見）

#### 機能

- 既存クエリで新しいリポジトリを検索
- 自動評価（Phase 12アルゴリズム使用）
- 高スコアリポジトリの自動追加

#### ファイル

- `src/tech_auto_adopter/updater/discovery_engine.py`

#### 検索クエリ

```python
# Phase 11で使用したクエリを再利用
SEARCH_QUERIES = [
    "claude anthropic",
    "mcp server",
    "claude code",
    "anthropic api",
    # ... 他のクエリ
]
```

#### 発見フロー

1. GitHub Search APIで検索（各クエリ）
2. 既存110件と重複チェック
3. 新規リポジトリを評価（Phase 12アルゴリズム）
4. スコア42点以上を自動追加候補にする
5. 手動レビュー待ちリストに追加

#### データ構造

```python
# 発見候補
{
    "discovered_at": str,
    "repository": str,
    "score": float,
    "reason": str,              # 発見理由（どのクエリでヒット）
    "status": str,              # "pending", "approved", "rejected"
    "review_notes": str,        # レビューメモ
}
```

#### 保存先

- `.tech_cache/discovered_candidates.jsonl` - 発見候補
- `.tech_cache/auto_approved.json` - 自動承認済み

---

### 4. Notification Service（通知システム）

#### 機能

- 重要な変化をSlack/メールで通知
- 通知頻度制御（spam防止）
- カスタマイズ可能な通知ルール

#### ファイル

- `src/tech_auto_adopter/updater/notification_service.py`

#### 通知チャネル

- **Slack**: Webhook経由
- **メール**: SMTP経由（オプション）
- **ログファイル**: `logs/update_notifications.log`

#### 通知内容

```
🔔 Tech Auto-Adopter 更新通知

【重要な変化】

🔴 lobehub/lobe-chat
   - スター数: 67,412 → 68,500 (+1,088)
   - 理由: スター急増（週+100以上）

🟡 anthropics/anthropic-sdk-python
   - 更新停止: 最終更新から180日経過
   - 最終更新: 2025-05-10

【新規発見】

✨ 3件の高スコアリポジトリを発見
   - awesome-claude-tools (スコア: 45.0)
   - claude-mcp-server (スコア: 43.5)
   - mcp-integration-kit (スコア: 42.8)
```

---

### 5. Scheduler（スケジューラー）

#### 機能

- 週次/月次での自動実行
- cron統合
- 実行ログ記録

#### 実行頻度

| タスク | 頻度 | cron式 | 説明 |
|-------|------|--------|------|
| リポジトリ更新 | 週1回 | `0 2 * * 0` | 日曜2:00AM |
| 変化検出 | 週1回 | `30 2 * * 0` | 日曜2:30AM |
| 新規発見 | 月1回 | `0 3 1 * *` | 月初3:00AM |
| スナップショット | 週1回 | `0 4 * * 0` | 日曜4:00AM |

#### スクリプト

```bash
# scripts/update-repositories.sh
#!/bin/bash
# リポジトリ情報を更新

python3 scripts/update_repositories.py \
  --mode weekly \
  --notify slack \
  --log logs/update_$(date +%Y%m%d).log
```

#### crontab設定

```bash
# Tech Auto-Adopter 自動更新
0 2 * * 0 cd /path/to/project && ./scripts/update-repositories.sh
0 3 1 * * cd /path/to/project && ./scripts/discover-new-repositories.sh
```

---

## 📊 データフロー

### 週次更新フロー

```
1. GitHub API Updater
   ├─ 110件のリポジトリ情報取得
   ├─ Rate Limit管理
   └─ 並列処理（10並列）
        ↓
2. Change Tracker
   ├─ 前回データと比較
   ├─ 変化を検出
   └─ 重要度判定
        ↓
3. Notification Service
   ├─ 重要な変化をフィルタ
   ├─ Slack通知
   └─ ログ記録
        ↓
4. Database Update
   ├─ phase12_high_quality_analysis.json 更新
   ├─ update_history.jsonl 追記
   └─ スナップショット保存
```

### 月次発見フロー

```
1. Discovery Engine
   ├─ GitHub Search API実行
   ├─ 新規リポジトリ抽出
   └─ 既存リポジトリと重複チェック
        ↓
2. Auto Evaluation
   ├─ Phase 12評価アルゴリズム
   ├─ スコア算出
   └─ カテゴリ・ユースケース分類
        ↓
3. Candidate Management
   ├─ スコア42点以上: 自動承認候補
   ├─ スコア30-42点: レビュー待ち
   └─ スコア30点未満: 却下
        ↓
4. Notification
   ├─ 発見候補数通知
   └─ レビュー依頼
```

---

## 🔒 セキュリティ・制限事項

### GitHub API Rate Limit

- **認証済み**: 5,000 req/hour
- **未認証**: 60 req/hour
- **対策**: バッチ処理、キャッシュ、待機処理

### データ保存

- **スナップショット**: 毎週保存（容量管理）
- **変化履歴**: 追記型（定期アーカイブ）
- **候補リスト**: 手動承認後に削除

### 通知制限

- **Slack**: 1時間あたり最大10通知
- **メール**: 1日あたり最大5通知
- **重複防止**: 同一内容は24時間以内に1回のみ

---

## 📁 ファイル構造

```
src/tech_auto_adopter/updater/
├── __init__.py
├── github_updater.py           # GitHub API統合
├── change_tracker.py           # 変化検出
├── discovery_engine.py         # 新規発見
├── notification_service.py     # 通知
└── scheduler.py                # スケジューラー

scripts/
├── update-repositories.sh      # 週次更新スクリプト
├── discover-new-repositories.sh # 月次発見スクリプト
└── setup-cron.sh               # cron設定スクリプト

.tech_cache/
├── update_history.jsonl        # 変化履歴
├── repositories_snapshot_*.json # 週次スナップショット
├── discovered_candidates.jsonl # 発見候補
└── auto_approved.json          # 自動承認済み

logs/
├── update_*.log                # 更新ログ
└── discovery_*.log             # 発見ログ
```

---

## 🎯 Phase 15実装タスク

### タスク1: GitHub API Updater（2時間）

- [x] 設計完了
- [ ] `github_updater.py` 実装
- [ ] Rate Limit管理
- [ ] バッチ処理実装
- [ ] ユニットテスト

### タスク2: Change Tracker（1時間）

- [x] 設計完了
- [ ] `change_tracker.py` 実装
- [ ] 差分検出ロジック
- [ ] 重要度判定
- [ ] ユニットテスト

### タスク3: Discovery Engine（1.5時間）

- [x] 設計完了
- [ ] `discovery_engine.py` 実装
- [ ] 検索クエリ統合
- [ ] 自動評価
- [ ] ユニットテスト

### タスク4: Notification Service（1時間）

- [x] 設計完了
- [ ] `notification_service.py` 実装
- [ ] Slack統合
- [ ] 通知フィルタリング
- [ ] ユニットテスト

### タスク5: Scheduler Setup（30分）

- [x] 設計完了
- [ ] 週次更新スクリプト
- [ ] 月次発見スクリプト
- [ ] cron設定
- [ ] 動作確認

### タスク6: 統合テスト（1時間）

- [ ] エンドツーエンドテスト
- [ ] パフォーマンステスト
- [ ] エラーハンドリング確認
- [ ] ドキュメント作成

**合計所要時間**: 約7時間

---

## 🚀 次のステップ

1. **Phase 15実装開始**: GitHub API Updaterから実装
2. **段階的デプロイ**: まず週次更新から開始
3. **監視・改善**: 1ヶ月運用して改善点を洗い出し

---

**最終更新**: 2025-11-07
**作成者**: Claude Code
**ステータス**: 🎯 設計完了、実装準備中

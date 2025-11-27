# UnifiedFailureDatabase 統合ガイド

既存システム（KAIROS、RCA-Kaizen、PDCA Guardian）とUnifiedFailureDatabaseの統合方法を説明します。

## 📋 目次

1. [概要](#概要)
2. [KAIROS LearningEngine統合](#kairos-learningengine統合)
3. [RCA-Kaizen StartupIssueTracker統合](#rca-kaizen-startupissuetracker統合)
4. [PDCA Guardian統合](#pdca-guardian統合)
5. [クロスシステムクエリ](#クロスシステムクエリ)
6. [ベストプラクティス](#ベストプラクティス)

## 概要

### 統合アーキテクチャ

```
┌─────────────────────────────────────────────────────────────┐
│                    既存システム                              │
├─────────────────┬─────────────────┬─────────────────────────┤
│  KAIROS         │  RCA-Kaizen     │  PDCA Guardian          │
│  LearningEngine │  IssueTracker   │  FailedPatterns         │
└────────┬────────┴────────┬────────┴──────────┬──────────────┘
         │                 │                   │
         ▼                 ▼                   ▼
┌─────────────────┬─────────────────┬─────────────────────────┐
│ KairosAdapter   │  RCAAdapter     │  PDCAAdapter            │
└────────┬────────┴────────┬────────┴──────────┬──────────────┘
         │                 │                   │
         └─────────────────┴───────────────────┘
                           │
                           ▼
                 ┌──────────────────────┐
                 │ UnifiedFailureDatabase│
                 └──────────────────────┘
                           │
                           ▼
                 ┌──────────────────────┐
                 │  .unified_db/        │
                 │  - failures.json     │
                 └──────────────────────┘
```

### デュアルライト戦略

各システムは **両方** に書き込みます：

1. **レガシーストレージ** - 後方互換性のため
2. **UnifiedFailureDatabase** - 新機能のため

これにより、既存コードを壊さずに新機能を段階的に導入できます。

## KAIROS LearningEngine統合

### 基本的な使用方法

```python
from src.kairos.learning_engine import LearningEngine
from src.unified_systems import get_database, create_kairos_adapter

# KAIROS LearningEngine初期化（通常通り）
engine = LearningEngine()

# UnifiedDB統合は自動的に有効
# engine.record_failure() を呼ぶと自動的に両方に書き込まれます

# 失敗を記録
failure_data = {
    "task_id": "deploy_001",
    "task_description": "Deploy service to production",
    "failure_type": "port_conflict",
    "error_details": "Port 8000 already in use",
    "context": {
        "port": 8000,
        "service": "api-server"
    },
    "timestamp": datetime.now().isoformat(),
    "resolved": False
}

failure_id = engine.record_failure(failure_data)
print(f"Failure recorded: {failure_id}")
```

### アダプターを直接使用する

```python
from src.unified_systems import get_database, create_kairos_adapter

# データベース取得
database = get_database('.unified_db')

# KAIROS アダプター作成
adapter = create_kairos_adapter(database)

# 失敗を記録（デュアルライト）
failure_data = {
    "task_id": "build_002",
    "task_description": "Build Docker image",
    "failure_type": "build_error",
    "error_details": "Dockerfile syntax error",
    "context": {"line": 15, "dockerfile": "Dockerfile.prod"},
    "timestamp": datetime.now().isoformat(),
    "resolved": True
}

failure_id = adapter.record_failure(failure_data)

# 過去の失敗を検索
similar_failures = adapter.search_similar_failures(
    failure_type="build_error",
    limit=5
)

for failure in similar_failures:
    print(f"Similar: {failure.failure_type} - {failure.description}")
```

### KAIROSデータの移行

```bash
# 既存のlearning_data.jsonをUnifiedDBに移行
python scripts/migrate_to_unified_db.py --systems kairos

# ドライラン（実際には移行しない）
python scripts/migrate_to_unified_db.py --systems kairos --dry-run
```

## RCA-Kaizen StartupIssueTracker統合

### 基本的な使用方法

```python
from src.rca_kaizen.startup_issue_tracker import get_tracker
from src.unified_systems import SourceSystem

# StartupIssueTracker取得（UnifiedDB統合済み）
tracker = get_tracker()

# 起動問題を記録
issue_id = tracker.record_issue(
    issue_type="service_failure",
    service_name="serena-mcp",
    description="Serena MCP server failed to start",
    severity="ERROR",
    resolution="Restarted with --debug flag",
    metadata={
        "port": 8000,
        "pid": 12345,
        "exit_code": 1,
        "error_log": "/var/log/serena.log"
    }
)

print(f"Issue recorded: {issue_id}")

# 過去の問題を検索
serena_issues = tracker.get_issues_by_service("serena-mcp")
for issue in serena_issues:
    print(f"Previous issue: {issue.description}")
```

### アダプターを直接使用する

```python
from src.unified_systems import get_database, create_rca_adapter

database = get_database('.unified_db')
adapter = create_rca_adapter(database)

# 起動問題を記録
failure_id = adapter.record_startup_issue(
    issue_type="port_conflict",
    service_name="codex-mcp",
    description="Codex MCP port 8765 already in use",
    severity="WARNING",
    resolution="Changed to port 8766",
    metadata={
        "original_port": 8765,
        "new_port": 8766,
        "conflict_pid": 54321
    }
)

# サービス別の問題を取得
codex_failures = adapter.get_service_failures("codex-mcp")
print(f"Codex has {len(codex_failures)} recorded issues")
```

### RCA-Kaizenデータの移行

```bash
# startup_issues.jsonをUnifiedDBに移行
python scripts/migrate_to_unified_db.py --systems rca

# 移行確認
python -c "
from src.unified_systems import get_database, SourceSystem
db = get_database('.unified_db')
issues = db.query_failures(source=SourceSystem.RCA_KAIZEN)
print(f'Migrated {len(issues)} startup issues')
"
```

## PDCA Guardian統合

### 基本的な使用方法

```python
from src.pdca_guardian import PDCAGuardian
from src.unified_systems import get_database

# PDCA Guardian初期化（UnifiedDB統合済み）
guardian = PDCAGuardian()

# ルール違反を記録（自動的にUnifiedDBにも記録）
violation = guardian.check_rule_violation(
    rule_id="RULE_101",
    code_content="# Some code without proper error handling",
    file_path="src/example.py"
)

if violation:
    print(f"Rule violation detected: {violation['pattern']}")
```

### アダプターを直接使用する

```python
from src.unified_systems import get_database, create_pdca_adapter

database = get_database('.unified_db')
adapter = create_pdca_adapter(database)

# ルール違反を記録
failure_id = adapter.record_rule_violation(
    rule_violated="RULE_101",
    pattern="API未使用",
    description="API呼び出しを使用せず、直接実装しています",
    severity="high",
    context={
        "file": "src/example.py",
        "line": 42,
        "consequence": "品質問題発生",
        "prevention": "APIを必ず使用する"
    }
)

# ルール別の違反履歴を取得
violations = adapter.get_rule_violations("RULE_101")
print(f"Rule 101 has been violated {len(violations)} times")

# 頻繁な違反パターンを分析
frequent_patterns = adapter.get_frequent_patterns(limit=10)
for pattern, count in frequent_patterns:
    print(f"{pattern}: {count} violations")
```

### PDCA Guardianデータの移行

```bash
# project_memory.jsonのfailed_patternsをUnifiedDBに移行
python scripts/migrate_to_unified_db.py --systems pdca

# 移行結果確認
python -c "
from src.unified_systems import get_database, SourceSystem
db = get_database('.unified_db')
patterns = db.query_failures(source=SourceSystem.PDCA_GUARDIAN)
print(f'Migrated {len(patterns)} failed patterns')
"
```

## クロスシステムクエリ

UnifiedFailureDatabaseの最大の利点は、**全システムのデータを横断的に検索**できることです。

### 全システムから特定のエラータイプを検索

```python
from src.unified_systems import get_database

database = get_database('.unified_db')

# 全システムからport_conflict関連の失敗を検索
port_conflicts = database.query_failures(
    failure_type="port_conflict"  # どのシステムでも検索
)

print(f"Total port conflicts across all systems: {len(port_conflicts)}")

for failure in port_conflicts:
    print(f"[{failure.source_system.value}] {failure.description}")
    # 出力例:
    # [KAIROS] Port 8000 already in use
    # [RCA_KAIZEN] Codex MCP port 8765 already in use
    # [UNIFIED_MCP] Serena port conflict detected
```

### システム別の統計

```python
from src.unified_systems import get_database, SourceSystem

database = get_database('.unified_db')

# 各システムの失敗数を集計
for system in SourceSystem:
    failures = database.query_failures(source=system)
    print(f"{system.value}: {len(failures)} failures")

# 統計取得
stats = database.get_statistics()
print(f"Total failures: {stats['total_count']}")
print(f"By source: {stats['by_source']}")
print(f"By severity: {stats['by_severity']}")
```

### 時系列分析

```python
from src.unified_systems import get_database
from datetime import datetime, timedelta

database = get_database('.unified_db')

# 過去7日間の失敗を取得
week_ago = datetime.now() - timedelta(days=7)
recent_failures = database.query_failures(
    start_time=week_ago
)

# 日別の失敗数をカウント
from collections import defaultdict
daily_counts = defaultdict(int)

for failure in recent_failures:
    day = failure.timestamp.date()
    daily_counts[day] += 1

for day, count in sorted(daily_counts.items()):
    print(f"{day}: {count} failures")
```

### 関連失敗の追跡

```python
from src.unified_systems import get_database

database = get_database('.unified_db')

# 特定の失敗を取得
failure_id = "kairos_deploy_001_port_conflict"
failure = database.get_failure(failure_id)

if failure:
    # 関連する失敗を取得
    related_failures = database.query_failures(
        failure_type=failure.failure_type,
        tags=failure.tags
    )

    print(f"Found {len(related_failures)} related failures")

    # 関連性をリンク
    for related in related_failures:
        if related.id != failure_id:
            database.link_related_failures(failure_id, related.id)
```

## ベストプラクティス

### 1. アダプター経由で記録する

❌ **間違い: UnifiedDBに直接書き込む**
```python
# 既存システムのレガシーストレージに記録されない
database.record_failure(...)
```

✅ **正解: アダプター経由で記録**
```python
# デュアルライトで両方に記録される
adapter.record_failure(...)
```

### 2. 適切な severity を設定

```python
from src.unified_systems import FailureSeverity

# 重要度に応じて設定
database.record_failure(
    severity=FailureSeverity.CRITICAL,  # システムダウン
    severity=FailureSeverity.HIGH,      # 重要機能の停止
    severity=FailureSeverity.MEDIUM,    # 部分的な機能不全
    severity=FailureSeverity.LOW,       # 軽微な問題
    severity=FailureSeverity.INFO,      # 情報のみ
)
```

### 3. タグを効果的に使用

```python
# 検索しやすいタグを付与
adapter.record_failure(
    ...,
    tags=[
        "production",      # 環境
        "api-server",      # コンポーネント
        "port-conflict",   # 問題タイプ
        "auto-resolved"    # 解決方法
    ]
)

# タグでフィルタ
prod_failures = database.query_failures(tags=["production"])
```

### 4. 解決状態を更新

```python
# 失敗を記録
failure_id = adapter.record_failure(...)

# 調査開始
database.update_resolution_status(
    failure_id,
    ResolutionStatus.INVESTIGATING,
    resolution_notes="Investigating port conflict"
)

# 解決
database.update_resolution_status(
    failure_id,
    ResolutionStatus.RESOLVED,
    resolution_notes="Changed to port 8766"
)
```

### 5. 古いデータのクリーンアップ

```python
from src.unified_systems import get_database

database = get_database('.unified_db')

# 90日より古い解決済みの失敗を削除
deleted_count = database.cleanup_old_entries(days=90)
print(f"Cleaned up {deleted_count} old entries")
```

### 6. クロスシステムで学習

```python
# KAIROS LearningEngineで、他システムの失敗も学習
from src.kairos.learning_engine import LearningEngine
from src.unified_systems import get_database

engine = LearningEngine()
database = get_database('.unified_db')

# RCA-Kaizenで記録されたport_conflictも学習
all_port_conflicts = database.query_failures(
    failure_type="port_conflict"
)

for failure in all_port_conflicts:
    # KAIROSの学習データとして活用
    engine.learn_from_unified_failure(failure)
```

## 移行のタイミング

### いつ移行すべきか？

✅ **今すぐ移行を推奨する場合**
- 複数システム間でデータを共有したい
- クロスシステム分析が必要
- 統一されたダッシュボードを作りたい

⏳ **段階的移行でOKの場合**
- 既存システムが安定稼働中
- データ量が少ない（<1000レコード）
- 急いでいない

❌ **移行を延期すべき場合**
- 現在システムの大規模変更中
- 本番環境でのダウンタイムが許容できない
- バックアップが取れていない

### 移行手順

```bash
# 1. バックアップ作成
mkdir -p backups/$(date +%Y%m%d)
cp .kairos/learning_data.json backups/$(date +%Y%m%d)/
cp .rca_kaizen/startup_issues.json backups/$(date +%Y%m%d)/
cp project_memory.json backups/$(date +%Y%m%d)/

# 2. ドライラン
python scripts/migrate_to_unified_db.py --dry-run

# 3. 実際の移行
python scripts/migrate_to_unified_db.py

# 4. 検証
python -c "
from src.unified_systems import get_database
db = get_database('.unified_db')
print(f'Total failures: {len(db.query_failures())}')
"
```

## トラブルシューティング

### Q: 移行後、既存システムが動作しない

**A**: デュアルライト戦略により、既存システムは引き続き動作します。問題がある場合：

```bash
# UnifiedDB無効化してレガシーのみで動作
rm -rf .unified_db

# システムログ確認
tail -f logs/kairos.log
tail -f logs/rca_kaizen.log
```

### Q: UnifiedDBのデータが重複している

**A**: 移行スクリプトを複数回実行した可能性があります。

```bash
# UnifiedDBを削除して再移行
rm -rf .unified_db
python scripts/migrate_to_unified_db.py
```

### Q: パフォーマンスが低下した

**A**: データ量を確認してください。

```python
from src.unified_systems import get_database

database = get_database('.unified_db')
stats = database.get_statistics()

print(f"Total records: {stats['total_count']}")

# 10,000レコード以上の場合はクリーンアップ推奨
if stats['total_count'] > 10000:
    database.cleanup_old_entries(days=30)
```

## 参考資料

- [UnifiedFailureDatabase API リファレンス](./UNIFIED_FAILURE_DATABASE_API.md)
- [移行ガイド](./MIGRATION_GUIDE.md)
- [パフォーマンスベンチマークレポート](./BENCHMARK_REPORT.md)
- [Phase 1 Week 2 完了レポート](./PHASE1_WEEK2_COMPLETION_REPORT.md)

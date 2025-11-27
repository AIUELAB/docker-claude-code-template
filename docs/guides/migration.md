# UnifiedFailureDatabase 移行ガイド

既存システムの履歴データをUnifiedFailureDatabaseに移行するための完全なガイドです。

## 📋 目次

1. [概要](#概要)
2. [移行前の準備](#移行前の準備)
3. [移行手順](#移行手順)
4. [使用例](#使用例)
5. [トラブルシューティング](#トラブルシューティング)
6. [ロールバック](#ロールバック)

## 概要

### 対象システム

UnifiedFailureDatabaseへの移行対象となるシステム：

| システム | レガシーストレージ | データ形式 |
|---------|-----------------|----------|
| **KAIROS LearningEngine** | `.kairos/learning_data.json` | failure_patterns辞書 |
| **RCA-Kaizen StartupIssueTracker** | `.rca_kaizen/startup_issues.json` | issue配列 |
| **PDCA Guardian** | `project_memory.json` | failed_patterns配列 |

### 移行の利点

✅ **統一されたデータ管理**: 3つの別々のストレージから単一のデータベースへ
✅ **クロスシステム可視性**: 全システムが他システムの障害を参照可能
✅ **高度なクエリ**: タグ、日付範囲、重要度などでの検索
✅ **データ整合性**: 統一されたスキーマとバリデーション

### 移行の影響

⚠️ **後方互換性**: デュアルライト戦略により、既存システムは引き続き独自のストレージも使用
⚠️ **ストレージ増加**: データが2箇所（レガシー+UnifiedDB）に保存される
⚠️ **一度の移行**: 移行スクリプトは重複を防ぐため、繰り返し実行しないこと

## 移行前の準備

### 1. システム要件確認

```bash
# Python 3.11以上
python --version

# 必要なパッケージがインストールされているか確認
python -c "from src.unified_systems import get_database; print('OK')"
```

### 2. 既存データの確認

移行対象のファイルが存在するか確認：

```bash
# KAIROSデータ
ls -lh .kairos/learning_data.json

# RCA-Kaizenデータ
ls -lh .rca_kaizen/startup_issues.json

# PDCA Guardianデータ
ls -lh project_memory.json
```

### 3. データのバックアップ

**重要**: 移行前に必ず手動バックアップを作成してください。

```bash
# 推奨: 日付付きバックアップディレクトリ作成
mkdir -p backups/$(date +%Y%m%d_%H%M%S)

# 各ファイルをバックアップ
cp .kairos/learning_data.json backups/$(date +%Y%m%d_%H%M%S)/
cp .rca_kaizen/startup_issues.json backups/$(date +%Y%m%d_%H%M%S)/
cp project_memory.json backups/$(date +%Y%m%d_%H%M%S)/
```

### 4. ディスク容量確認

```bash
# 移行対象データのサイズ確認
du -sh .kairos/learning_data.json
du -sh .rca_kaizen/startup_issues.json
du -sh project_memory.json

# 空き容量確認（最低でも100MB以上推奨）
df -h .
```

## 移行手順

### ステップ1: ドライランで確認

実際のデータは変更せず、移行の動作を確認します。

```bash
python scripts/migrate_to_unified_db.py --dry-run
```

**期待される出力:**

```
======================================================================
🚀 UnifiedFailureDatabase Migration Tool
======================================================================
プロジェクトルート: /path/to/project
モード: ドライラン
バックアップ: 有効

🔄 KAIROS LearningEngine 移行開始...
📊 5件の失敗パターンを検出
✅ KAIROS移行完了: 5件

🔄 RCA-Kaizen StartupIssueTracker 移行開始...
📊 3件の起動問題を検出
✅ RCA-Kaizen移行完了: 3件

🔄 PDCA Guardian 移行開始...
📊 2件の失敗パターンを検出
✅ PDCA Guardian移行完了: 2件

======================================================================
📊 UnifiedFailureDatabase Migration Report
======================================================================
実行時刻: 2024-01-10 10:00:00

## 移行結果
- KAIROS: 5件移行, 0件スキップ
- RCA-Kaizen: 3件移行, 0件スキップ
- PDCA Guardian: 2件移行, 0件スキップ

合計: 10件移行, 0件スキップ
======================================================================

✅ 移行が正常に完了しました！
```

### ステップ2: 実際の移行実行

ドライランで問題がなければ、実際の移行を実行します。

```bash
python scripts/migrate_to_unified_db.py
```

**注意事項:**
- バックアップが自動的に`.backup_YYYYMMDD_HHMMSS/`に作成されます
- 移行中はシステムを停止してください
- 完了まで数秒〜数分かかる場合があります

### ステップ3: 移行結果の検証

```bash
# UnifiedDBにデータが正しく移行されたか確認
python -c "
from src.unified_systems import get_database, SourceSystem
db = get_database('.unified_db')

print('KAIROS failures:', len(db.query_failures(source=SourceSystem.KAIROS)))
print('RCA-Kaizen failures:', len(db.query_failures(source=SourceSystem.RCA_KAIZEN)))
print('PDCA Guardian failures:', len(db.query_failures(source=SourceSystem.PDCA_GUARDIAN)))
print('Total failures:', len(db.get_all_failures()))
"
```

## 使用例

### 例1: 特定システムのみ移行

KAIROSデータのみを移行する場合：

```bash
python scripts/migrate_to_unified_db.py --systems kairos
```

RCA-KaizenとPDCAのみを移行する場合：

```bash
python scripts/migrate_to_unified_db.py --systems rca pdca
```

### 例2: バックアップなしで移行

**警告**: 推奨されません。自己責任で実行してください。

```bash
python scripts/migrate_to_unified_db.py --no-backup
```

### 例3: カスタムプロジェクトルート

別のプロジェクトディレクトリのデータを移行する場合：

```bash
python scripts/migrate_to_unified_db.py --project-root /path/to/other/project
```

## トラブルシューティング

### 問題1: "File not found" エラー

**症状:**
```
⚠️ .kairos/learning_data.json が見つかりません。スキップします。
```

**原因:** 移行対象のファイルが存在しない

**解決策:**
- そのシステムを使用していない場合、警告は無視してOK
- 特定システムを除外して移行: `--systems rca pdca`

### 問題2: "Permission denied" エラー

**症状:**
```
❌ KAIROS移行エラー: [Errno 13] Permission denied
```

**原因:** ファイル権限の問題

**解決策:**
```bash
# ファイル権限を確認
ls -l .kairos/learning_data.json

# 読み取り権限を付与
chmod +r .kairos/learning_data.json
```

### 問題3: 重複データの移行

**症状:** 移行を複数回実行してしまった

**解決策:**
```bash
# UnifiedDBを削除して最初からやり直す
rm -rf .unified_db

# レガシーデータから再度移行
python scripts/migrate_to_unified_db.py
```

### 問題4: 移行が途中で失敗

**症状:** 一部のシステムは移行されたが、他は失敗

**解決策:**
```bash
# レポートでどのシステムが失敗したか確認
# 失敗したシステムのみ再実行
python scripts/migrate_to_unified_db.py --systems kairos
```

## ロールバック

移行後に問題が発生した場合のロールバック手順：

### 方法1: バックアップから復元

```bash
# バックアップディレクトリを確認
ls -la .backup_*

# 最新のバックアップから復元
cp .backup_YYYYMMDD_HHMMSS/learning_data.json .kairos/
cp .backup_YYYYMMDD_HHMMSS/startup_issues.json .rca_kaizen/
cp .backup_YYYYMMDD_HHMMSS/project_memory.json .
```

### 方法2: UnifiedDBの削除

UnifiedDBを削除してレガシーシステムのみで動作：

```bash
# UnifiedDBディレクトリを削除
rm -rf .unified_db

# 各システムは自動的にレガシーストレージのみを使用
```

**注意**: デュアルライト戦略により、レガシーストレージも引き続き更新されるため、UnifiedDBを削除してもデータ損失はありません。

## 移行後の確認

### 1. システム動作確認

各システムが正常に動作するか確認：

```bash
# KAIROS
python -c "from src.kairos.learning_engine import LearningEngine; print('KAIROS: OK')"

# RCA-Kaizen
python -c "from src.rca_kaizen.startup_issue_tracker import get_tracker; print('RCA-Kaizen: OK')"

# PDCA Guardian
python -c "from src.pdca_guardian import PDCAGuardian; print('PDCA Guardian: OK')"
```

### 2. UnifiedDB統計確認

```python
from src.unified_systems import get_database
from src.unified_systems.failure_database import SourceSystem

db = get_database('.unified_db')

# システム別の統計
for system in SourceSystem:
    failures = db.query_failures(source=system)
    print(f"{system.value}: {len(failures)}件")

# 重要度別の統計
from src.unified_systems.failure_database import FailureSeverity
for severity in FailureSeverity:
    failures = db.query_failures(severity=severity)
    print(f"{severity.value}: {len(failures)}件")
```

## よくある質問 (FAQ)

### Q1: 移行後もレガシーストレージは使用されますか？

**A:** はい。デュアルライト戦略により、新しいデータは両方（レガシー+UnifiedDB）に書き込まれます。これにより後方互換性が保たれます。

### Q2: 移行スクリプトは何度も実行できますか？

**A:** 推奨されません。重複データが作成される可能性があります。再移行が必要な場合は、まずUnifiedDBを削除してください。

### Q3: 移行にはどのくらい時間がかかりますか？

**A:** データ量によりますが、通常は数秒〜数分です。10,000件のデータで約1分程度です。

### Q4: 移行中にシステムを使用できますか？

**A:** 移行中はシステムを停止することを強く推奨します。データの整合性を保つためです。

### Q5: UnifiedDBのストレージ容量はどのくらい必要ですか？

**A:** レガシーストレージの合計サイズの約1.5〜2倍を推奨します。JSON形式なので圧縮は効きません。

## サポート

問題が解決しない場合は、以下の情報を含めて報告してください：

1. エラーメッセージの全文
2. `python --version`の出力
3. 実行したコマンド
4. 移行レポートの内容
5. システム情報（OS、ディスク容量など）

**報告先**: プロジェクトのIssueトラッカー

## 参考資料

- [UnifiedFailureDatabase API リファレンス](./UNIFIED_FAILURE_DATABASE_API.md)
- [統合テスト仕様](../tests/integration/test_migration.py)
- [Phase 1 Week 2 完了レポート](./PHASE1_WEEK2_COMPLETION_REPORT.md)

#!/usr/bin/env python3
"""
UnifiedFailureDatabase Migration Script

既存システムの履歴データをUnifiedFailureDatabaseに移行するスクリプト。

対象システム:
- KAIROS LearningEngine (.kairos/learning_data.json)
- RCA-Kaizen StartupIssueTracker (.rca_kaizen/startup_issues.json)
- PDCA Guardian (project_memory.json)

使用方法:
    # ドライラン（実際には移行しない）
    python scripts/migrate_to_unified_db.py --dry-run

    # 実際に移行
    python scripts/migrate_to_unified_db.py

    # 特定システムのみ移行
    python scripts/migrate_to_unified_db.py --systems kairos rca

    # バックアップを作成しない
    python scripts/migrate_to_unified_db.py --no-backup
"""

import argparse
import json
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.unified_systems import (
    create_kairos_adapter,
    create_pdca_adapter,
    create_rca_adapter,
    get_database,
)

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s'
)
logger = logging.getLogger(__name__)


class MigrationStats:
    """移行統計"""

    def __init__(self) -> None:
        self.kairos_migrated = 0
        self.kairos_skipped = 0
        self.rca_migrated = 0
        self.rca_skipped = 0
        self.pdca_migrated = 0
        self.pdca_skipped = 0
        self.errors: list[str] = []

    def total_migrated(self) -> int:
        return self.kairos_migrated + self.rca_migrated + self.pdca_migrated

    def total_skipped(self) -> int:
        return self.kairos_skipped + self.rca_skipped + self.pdca_skipped

    def report(self) -> str:
        """統計レポート生成"""
        lines = [
            "=" * 70,
            "📊 UnifiedFailureDatabase Migration Report",
            "=" * 70,
            f"実行時刻: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 移行結果",
            f"- KAIROS: {self.kairos_migrated}件移行, {self.kairos_skipped}件スキップ",
            f"- RCA-Kaizen: {self.rca_migrated}件移行, {self.rca_skipped}件スキップ",
            f"- PDCA Guardian: {self.pdca_migrated}件移行, {self.pdca_skipped}件スキップ",
            "",
            f"合計: {self.total_migrated()}件移行, {self.total_skipped()}件スキップ",
        ]

        if self.errors:
            lines.extend([
                "",
                f"## ⚠️ エラー ({len(self.errors)}件)",
            ])
            for error in self.errors[:10]:  # 最初の10件のみ表示
                lines.append(f"- {error}")
            if len(self.errors) > 10:
                lines.append(f"... 他{len(self.errors) - 10}件")

        lines.append("=" * 70)
        return "\n".join(lines)


class UnifiedDBMigrator:
    """UnifiedFailureDatabase移行ツール"""

    def __init__(
        self,
        project_root: str = ".",
        dry_run: bool = False,
        create_backup: bool = True,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            dry_run: ドライラン（実際には書き込まない）
            create_backup: バックアップを作成
        """
        self.project_root = Path(project_root)
        self.dry_run = dry_run
        self.create_backup = create_backup
        self.stats = MigrationStats()

        # UnifiedDB初期化
        unified_db_path = self.project_root / ".unified_db"
        self.database = get_database(str(unified_db_path))

        # アダプター初期化
        self.kairos_adapter = create_kairos_adapter(self.database)
        self.rca_adapter = create_rca_adapter(self.database)
        self.pdca_adapter = create_pdca_adapter(self.database)

        logger.info("="*70)
        logger.info("🚀 UnifiedFailureDatabase Migration Tool")
        logger.info("="*70)
        logger.info(f"プロジェクトルート: {self.project_root}")
        logger.info(f"モード: {'ドライラン' if dry_run else '実行'}")
        logger.info(f"バックアップ: {'有効' if create_backup else '無効'}")

    def create_backups(self) -> None:
        """レガシーファイルのバックアップ作成"""
        if not self.create_backup:
            return

        logger.info("\n📦 バックアップ作成中...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = self.project_root / f".backup_{timestamp}"
        backup_dir.mkdir(exist_ok=True)

        files_to_backup = [
            self.project_root / ".kairos" / "learning_data.json",
            self.project_root / ".rca_kaizen" / "startup_issues.json",
            self.project_root / "project_memory.json",
        ]

        for file_path in files_to_backup:
            if file_path.exists():
                dest = backup_dir / file_path.name
                shutil.copy2(file_path, dest)
                logger.info(f"  ✅ {file_path.name} -> {dest}")

        logger.info(f"✅ バックアップ完了: {backup_dir}")

    def migrate_kairos(self) -> None:
        """KAIROS learning_data.jsonの移行"""
        logger.info("\n🔄 KAIROS LearningEngine 移行開始...")

        kairos_dir = self.project_root / ".kairos"
        learning_data_path = kairos_dir / "learning_data.json"

        if not learning_data_path.exists():
            logger.warning(f"⚠️ {learning_data_path} が見つかりません。スキップします。")
            return

        try:
            with open(learning_data_path, encoding='utf-8') as f:
                data = json.load(f)

            failure_patterns = data.get("failure_patterns", {})
            logger.info(f"📊 {len(failure_patterns)}件の失敗パターンを検出")

            for pattern_key, pattern_data in failure_patterns.items():
                try:
                    if self.dry_run:
                        logger.debug(f"  [DRY-RUN] {pattern_key}")
                        self.stats.kairos_migrated += 1
                    else:
                        # アダプター経由でUnifiedDBに記録
                        failure_id = self.kairos_adapter.record_failure(pattern_data)
                        logger.debug(f"  ✅ {pattern_key} -> {failure_id}")
                        self.stats.kairos_migrated += 1

                except Exception as e:
                    error_msg = f"KAIROS {pattern_key}: {e!s}"
                    logger.error(f"  ❌ {error_msg}")
                    self.stats.errors.append(error_msg)
                    self.stats.kairos_skipped += 1

            logger.info(f"✅ KAIROS移行完了: {self.stats.kairos_migrated}件")

        except Exception as e:
            logger.error(f"❌ KAIROS移行エラー: {e}")
            self.stats.errors.append(f"KAIROS全体: {e!s}")

    def migrate_rca_kaizen(self) -> None:
        """RCA-Kaizen startup_issues.jsonの移行"""
        logger.info("\n🔄 RCA-Kaizen StartupIssueTracker 移行開始...")

        rca_dir = self.project_root / ".rca_kaizen"
        issues_path = rca_dir / "startup_issues.json"

        if not issues_path.exists():
            logger.warning(f"⚠️ {issues_path} が見つかりません。スキップします。")
            return

        try:
            with open(issues_path, encoding='utf-8') as f:
                issues = json.load(f)

            logger.info(f"📊 {len(issues)}件の起動問題を検出")

            for issue in issues:
                try:
                    if self.dry_run:
                        logger.debug(f"  [DRY-RUN] {issue.get('issue_type')}:{issue.get('service_name')}")
                        self.stats.rca_migrated += 1
                    else:
                        # アダプター経由でUnifiedDBに記録
                        failure_id = self.rca_adapter.record_startup_issue(
                            issue_type=issue.get('issue_type'),
                            service_name=issue.get('service_name'),
                            description=issue.get('description'),
                            severity=issue.get('severity', 'WARNING'),
                            resolution=issue.get('resolution'),
                            metadata=issue.get('metadata', {}),
                        )
                        logger.debug(f"  ✅ {issue.get('issue_type')} -> {failure_id}")
                        self.stats.rca_migrated += 1

                except Exception as e:
                    error_msg = f"RCA-Kaizen {issue.get('issue_type', 'unknown')}: {e!s}"
                    logger.error(f"  ❌ {error_msg}")
                    self.stats.errors.append(error_msg)
                    self.stats.rca_skipped += 1

            logger.info(f"✅ RCA-Kaizen移行完了: {self.stats.rca_migrated}件")

        except Exception as e:
            logger.error(f"❌ RCA-Kaizen移行エラー: {e}")
            self.stats.errors.append(f"RCA-Kaizen全体: {e!s}")

    def migrate_pdca_guardian(self) -> None:
        """PDCA Guardian project_memory.jsonの移行"""
        logger.info("\n🔄 PDCA Guardian 移行開始...")

        memory_path = self.project_root / "project_memory.json"

        if not memory_path.exists():
            logger.warning(f"⚠️ {memory_path} が見つかりません。スキップします。")
            return

        try:
            with open(memory_path, encoding='utf-8') as f:
                memory = json.load(f)

            failed_patterns = memory.get("failed_patterns", [])
            logger.info(f"📊 {len(failed_patterns)}件の失敗パターンを検出")

            for pattern in failed_patterns:
                try:
                    if self.dry_run:
                        logger.debug(f"  [DRY-RUN] {pattern.get('pattern')}")
                        self.stats.pdca_migrated += 1
                    else:
                        # パターンデータをアダプターのフォーマットに変換
                        # PDCA Guardianのfailed_patternsは簡易フォーマットなので、
                        # 推測で必要な情報を補完
                        failure_id = self.pdca_adapter.record_rule_violation(
                            rule_violated=pattern.get('id', 'UNKNOWN'),
                            pattern=pattern.get('pattern', ''),
                            description=pattern.get('description', ''),
                            severity='high',  # デフォルト
                            context={
                                'consequence': pattern.get('consequence', ''),
                                'prevention': pattern.get('prevention', ''),
                                'date': pattern.get('date'),
                            },
                        )
                        logger.debug(f"  ✅ {pattern.get('pattern')} -> {failure_id}")
                        self.stats.pdca_migrated += 1

                except Exception as e:
                    error_msg = f"PDCA {pattern.get('pattern', 'unknown')}: {e!s}"
                    logger.error(f"  ❌ {error_msg}")
                    self.stats.errors.append(error_msg)
                    self.stats.pdca_skipped += 1

            logger.info(f"✅ PDCA Guardian移行完了: {self.stats.pdca_migrated}件")

        except Exception as e:
            logger.error(f"❌ PDCA Guardian移行エラー: {e}")
            self.stats.errors.append(f"PDCA Guardian全体: {e!s}")

    def migrate_all(self, systems: list[str] | None = None) -> bool:
        """全システムの移行"""
        if systems is None:
            systems = ['kairos', 'rca', 'pdca']

        # バックアップ作成
        if not self.dry_run:
            self.create_backups()

        # 各システム移行
        if 'kairos' in systems:
            self.migrate_kairos()

        if 'rca' in systems:
            self.migrate_rca_kaizen()

        if 'pdca' in systems:
            self.migrate_pdca_guardian()

        # 統計レポート
        logger.info("\n" + self.stats.report())

        # 成功判定
        if self.stats.errors:
            logger.warning(f"\n⚠️ {len(self.stats.errors)}件のエラーがありました")
            return False
        else:
            logger.info("\n✅ 移行が正常に完了しました！")
            return True


def main() -> None:
    """メイン実行"""
    parser = argparse.ArgumentParser(
        description="UnifiedFailureDatabase Migration Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    parser.add_argument(
        '--project-root',
        default='.',
        help='プロジェクトルートディレクトリ (デフォルト: 現在のディレクトリ)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='ドライラン（実際には書き込まない）'
    )

    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='バックアップを作成しない'
    )

    parser.add_argument(
        '--systems',
        nargs='+',
        choices=['kairos', 'rca', 'pdca'],
        help='移行するシステムを指定（デフォルト: すべて）'
    )

    args = parser.parse_args()

    # 移行実行
    migrator = UnifiedDBMigrator(
        project_root=args.project_root,
        dry_run=args.dry_run,
        create_backup=not args.no_backup,
    )

    success = migrator.migrate_all(systems=args.systems)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

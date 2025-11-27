#!/usr/bin/env python3
"""
Phase 6: 既存レコードの要約バッチ処理

未要約の671件に対して、自動的に要約を生成する

使用方法:
    python3 scripts/batch_generate_summaries_phase6.py           # 全件処理
    python3 scripts/batch_generate_summaries_phase6.py --test    # テストモード（10件のみ）
    python3 scripts/batch_generate_summaries_phase6.py --limit 50  # 50件のみ処理
"""

import argparse
import asyncio
import sys
import time
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, and_
from src.tech_auto_adopter.web.database import AsyncSessionLocal
from src.tech_auto_adopter.web.models_db import Discovery
from src.tech_auto_adopter.web.translation_service import get_translator

try:
    from tqdm import tqdm
except ImportError:
    print("⚠️  tqdmがインストールされていません。プログレスバーなしで実行します。")
    print("   インストール: pip install tqdm")
    tqdm = None


class BatchSummaryGenerator:
    """バッチ要約生成クラス"""

    def __init__(self, batch_size: int = 10, delay: float = 1.0):
        """
        Args:
            batch_size: バッチサイズ
            delay: APIリクエスト間の遅延（秒）
        """
        self.batch_size = batch_size
        self.delay = delay
        self.translator = get_translator()

        # 統計
        self.total_processed = 0
        self.total_success = 0
        self.total_failed = 0
        self.total_skipped = 0
        self.start_time = None
        self.end_time = None

    async def get_missing_summaries_count(self) -> int:
        """未要約レコード数を取得"""
        async with AsyncSessionLocal() as session:
            stmt = select(Discovery).where(
                and_(
                    Discovery.description_ja.isnot(None),
                    Discovery.description_summary_ja.is_(None),
                )
            )
            result = await session.execute(stmt)
            records = result.scalars().all()
            return len(records)

    async def process_batch(self, batch: list[Discovery], session) -> dict:
        """
        バッチ処理

        Args:
            batch: Discoveryレコードのリスト
            session: データベースセッション

        Returns:
            処理統計
        """
        success = 0
        failed = 0
        skipped = 0

        for record in batch:
            try:
                # description_jaが存在しない場合はスキップ
                if not record.description_ja:
                    skipped += 1
                    continue

                # 要約生成
                summary = await self.translator.summarize_description(
                    record.description_ja, max_length=150
                )

                # データベースに保存
                record.description_summary_ja = summary
                record.translated_at = datetime.now()

                success += 1

                # レート制限対策
                await asyncio.sleep(self.delay)

            except Exception as e:
                print(f"\n❌ エラー (ID: {record.id}): {e}")
                failed += 1
                continue

        # バッチコミット
        try:
            await session.commit()
        except Exception as e:
            print(f"\n❌ コミットエラー: {e}")
            await session.rollback()
            # 失敗としてカウント
            failed += success
            success = 0

        return {"success": success, "failed": failed, "skipped": skipped}

    async def run(self, limit: int = None):
        """
        バッチ処理実行

        Args:
            limit: 処理する最大件数（Noneの場合は全件）
        """
        self.start_time = datetime.now()

        print("=" * 70)
        print("Phase 6: 既存レコードの要約バッチ処理")
        print("=" * 70)
        print()

        # 未要約レコード数確認
        missing_count = await self.get_missing_summaries_count()
        print(f"📊 未要約レコード数: {missing_count}件")
        print(f"📦 バッチサイズ: {self.batch_size}件")
        print(f"⏱️  APIリクエスト間隔: {self.delay}秒")

        if limit:
            print(f"⚠️  制限モード: 最大{limit}件のみ処理")

        print()

        if missing_count == 0:
            print("✅ すべてのレコードに要約が生成されています。")
            return

        # バッチ処理
        async with AsyncSessionLocal() as session:
            # 未要約レコードを取得
            stmt = (
                select(Discovery)
                .where(
                    and_(
                        Discovery.description_ja.isnot(None),
                        Discovery.description_summary_ja.is_(None),
                    )
                )
                .order_by(Discovery.discovered_at.desc())
            )

            # 制限がある場合
            if limit:
                stmt = stmt.limit(limit)

            result = await session.execute(stmt)
            all_records = result.scalars().all()

            print(f"🔄 処理開始: {len(all_records)}件のレコードを処理します...")
            print()

            # プログレスバー
            if tqdm:
                progress = tqdm(total=len(all_records), desc="要約生成", unit="件")
            else:
                progress = None

            # バッチごとに処理
            for i in range(0, len(all_records), self.batch_size):
                batch = all_records[i : i + self.batch_size]

                # バッチ処理
                stats = await self.process_batch(batch, session)

                # 統計更新
                self.total_processed += len(batch)
                self.total_success += stats["success"]
                self.total_failed += stats["failed"]
                self.total_skipped += stats["skipped"]

                # プログレスバー更新
                if progress:
                    progress.update(len(batch))
                    progress.set_postfix(
                        {
                            "成功": self.total_success,
                            "失敗": self.total_failed,
                            "スキップ": self.total_skipped,
                        }
                    )
                else:
                    # プログレスバーなしの場合
                    print(
                        f"進捗: {self.total_processed}/{len(all_records)} "
                        f"(成功: {self.total_success}, 失敗: {self.total_failed}, スキップ: {self.total_skipped})"
                    )

            if progress:
                progress.close()

        self.end_time = datetime.now()

        # 結果表示
        self.print_summary()

    def print_summary(self):
        """処理結果サマリー表示"""
        print()
        print("=" * 70)
        print("Phase 6 バッチ処理結果")
        print("=" * 70)
        print()

        # 処理統計
        print("📊 処理統計:")
        print(f"   - 処理件数: {self.total_processed}件")
        print(f"   - 成功: {self.total_success}件")
        print(f"   - 失敗: {self.total_failed}件")
        print(f"   - スキップ: {self.total_skipped}件")
        print()

        # 成功率
        if self.total_processed > 0:
            success_rate = (self.total_success / self.total_processed) * 100
            print(f"✅ 成功率: {success_rate:.1f}%")
        print()

        # 実行時間
        if self.start_time and self.end_time:
            duration = self.end_time - self.start_time
            print(f"⏱️  実行時間: {duration}")
            print(
                f"⏱️  平均処理時間: {duration.total_seconds() / max(self.total_processed, 1):.2f}秒/件"
            )
        print()

        # APIコスト推定
        estimated_cost = self.total_success * 0.00015
        print(f"💰 推定APIコスト: ${estimated_cost:.4f}")
        print()

        # 最終結果
        if self.total_failed == 0:
            print("🎉🎉🎉 Phase 6完全成功！すべてのレコードに要約を生成しました 🎉🎉🎉")
        elif self.total_success > 0:
            print(
                f"⚠️  一部失敗がありましたが、{self.total_success}件の要約を生成しました"
            )
        else:
            print("❌ バッチ処理に失敗しました")
        print()


async def main():
    """メイン処理"""
    # コマンドライン引数解析
    parser = argparse.ArgumentParser(
        description="Phase 6: 既存レコードの要約バッチ処理"
    )
    parser.add_argument(
        "--test", action="store_true", help="テストモード（10件のみ処理）"
    )
    parser.add_argument(
        "--limit", type=int, default=None, help="処理する最大件数"
    )
    parser.add_argument(
        "--batch-size", type=int, default=10, help="バッチサイズ（デフォルト: 10）"
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="APIリクエスト間隔（秒、デフォルト: 1.0）",
    )

    args = parser.parse_args()

    # テストモードの場合はlimit=10
    if args.test:
        args.limit = 10

    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "Phase 6 要約バッチ処理" + " " * 28 + "║")
    print("╚" + "═" * 68 + "╝")
    print()

    # バッチ処理実行
    generator = BatchSummaryGenerator(batch_size=args.batch_size, delay=args.delay)
    await generator.run(limit=args.limit)

    # 終了コード
    if generator.total_failed == 0 and generator.total_success > 0:
        sys.exit(0)  # 成功
    elif generator.total_success > 0:
        sys.exit(1)  # 一部失敗
    else:
        sys.exit(2)  # 完全失敗


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""
データベース統合テスト

Week 3-A データベース統合の動作確認
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


async def test_database_integration():
    """データベース統合の基本テスト"""
    from src.tech_auto_adopter.web.database import async_engine, init_db
    from src.tech_auto_adopter.web.models_db import Candidate, Discovery, PullRequest
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import AsyncSession

    print("=" * 70)
    print("Week 3-A データベース統合テスト")
    print("=" * 70)
    print()

    # テスト1: データベース初期化
    print("✓ Test 1: Database initialization")
    try:
        await init_db()
        print("  ✅ Database tables created successfully")
    except Exception as e:
        print(f"  ❌ Failed to initialize database: {e}")
        return False

    # テスト2: Discoveryモデルの作成・取得
    print("\n✓ Test 2: Discovery model CRUD operations")
    try:
        async with AsyncSession(async_engine) as session:
            # 作成
            discovery = Discovery(
                id="test-discovery-1",
                title="Test Technology",
                url="https://example.com/test-tech",
                source="zenn",
                category="python",
                package_name="test-package",
                description="Test description",
                total_score=85.5,
                popularity_score=90.0,
                quality_score=85.0,
                security_score=80.0,
                compatibility_score=87.0,
                github_stars=1000,
                status="evaluated",
                discovered_at=datetime.now(),
            )
            session.add(discovery)
            await session.commit()
            print("  ✅ Discovery created successfully")

            # 取得
            result = await session.execute(
                select(Discovery).where(Discovery.id == "test-discovery-1")
            )
            fetched = result.scalar_one()
            assert fetched.title == "Test Technology"
            print(f"  ✅ Discovery retrieved: {fetched.title} (score: {fetched.total_score})")

    except Exception as e:
        print(f"  ❌ Discovery CRUD failed: {e}")
        return False

    # テスト3: Candidateモデル（外部キー）
    print("\n✓ Test 3: Candidate model with foreign key")
    try:
        async with AsyncSession(async_engine) as session:
            candidate = Candidate(
                id="test-candidate-1",
                discovery_id="test-discovery-1",
                all_tests_passed=True,
                test_summary={"unit_tests": 10, "passed": 10},
                adoption_recommended=True,
                confidence_score=92.5,
                recommendation_reason="All tests passed, high quality",
                tested_at=datetime.now(),
            )
            session.add(candidate)
            await session.commit()
            print("  ✅ Candidate created successfully")

            # リレーションを含めて取得
            from sqlalchemy.orm import selectinload

            result = await session.execute(
                select(Candidate)
                .options(selectinload(Candidate.discovery))
                .where(Candidate.id == "test-candidate-1")
            )
            fetched_candidate = result.scalar_one()
            assert fetched_candidate.discovery.title == "Test Technology"
            print(
                f"  ✅ Candidate retrieved with discovery relation: {fetched_candidate.discovery.title}"
            )

    except Exception as e:
        print(f"  ❌ Candidate CRUD failed: {e}")
        return False

    # テスト4: PullRequestモデル（ネストした外部キー）
    print("\n✓ Test 4: PullRequest model with nested foreign key")
    try:
        async with AsyncSession(async_engine) as session:
            pr = PullRequest(
                id="test-pr-1",
                candidate_id="test-candidate-1",
                pr_number=123,
                pr_url="https://github.com/test/repo/pull/123",
                pr_title="Add test-package",
                pr_body="Automated PR for test-package adoption",
                branch_name="feat/adopt-test-package",
                pr_status="pending",
                merged=False,
                created_at=datetime.now(),
            )
            session.add(pr)
            await session.commit()
            print("  ✅ PullRequest created successfully")

            # ネストしたリレーションを含めて取得
            from sqlalchemy.orm import selectinload

            result = await session.execute(
                select(PullRequest)
                .options(selectinload(PullRequest.candidate).selectinload(Candidate.discovery))
                .where(PullRequest.id == "test-pr-1")
            )
            fetched_pr = result.scalar_one()
            assert fetched_pr.candidate.discovery.title == "Test Technology"
            print(
                f"  ✅ PullRequest retrieved with nested relations: "
                f"PR#{fetched_pr.pr_number} → Candidate → {fetched_pr.candidate.discovery.title}"
            )

    except Exception as e:
        print(f"  ❌ PullRequest CRUD failed: {e}")
        return False

    # テスト5: 統計クエリ
    print("\n✓ Test 5: Aggregation queries")
    try:
        from sqlalchemy import func

        async with AsyncSession(async_engine) as session:
            # カウント
            result = await session.execute(select(func.count(Discovery.id)))
            count = result.scalar()
            print(f"  ✅ Total discoveries: {count}")

            # 平均スコア
            result = await session.execute(select(func.avg(Discovery.total_score)))
            avg_score = result.scalar()
            print(f"  ✅ Average score: {avg_score:.2f}")

    except Exception as e:
        print(f"  ❌ Aggregation queries failed: {e}")
        return False

    print("\n" + "=" * 70)
    print("🎉 All database integration tests passed!")
    print("=" * 70)
    return True


async def cleanup_test_data():
    """テストデータのクリーンアップ"""
    from src.tech_auto_adopter.web.database import async_engine, drop_db

    print("\n🧹 Cleaning up test data...")
    try:
        await drop_db()
        print("✅ Test data cleaned up successfully")
    except Exception as e:
        print(f"⚠️  Failed to cleanup test data: {e}")


async def main():
    """メインテスト実行"""
    try:
        success = await test_database_integration()
        if success:
            print("\n✅ Database integration test completed successfully")
            sys.exit(0)
        else:
            print("\n❌ Database integration test failed")
            sys.exit(1)
    finally:
        # テストデータのクリーンアップ
        await cleanup_test_data()


if __name__ == "__main__":
    asyncio.run(main())

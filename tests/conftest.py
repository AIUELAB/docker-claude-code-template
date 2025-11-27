"""
Pytest設定とフィクスチャ
"""

import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.tech_auto_adopter.web.app import app
from src.tech_auto_adopter.web.database import get_db
from src.tech_auto_adopter.web.models_db import Base


# テスト用インメモリデータベース
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """イベントループフィクスチャ"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_engine():
    """テスト用データベースエンジン"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # テーブル作成
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # クリーンアップ
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def test_db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """テスト用データベースセッション"""
    async_session = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session


@pytest_asyncio.fixture
async def client(test_db: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """テスト用HTTPクライアント"""

    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def sample_discovery_data():
    """サンプル技術発見データ（DB用）"""
    from datetime import datetime
    return {
        "id": "test-discovery-001",
        "title": "Test Library",
        "url": "https://github.com/test/library",
        "source": "github",
        "category": "python",
        "package_name": "test-library",
        "description": "A test library for unit testing",
        "github_url": "https://github.com/test/library",
        "github_stars": 5000,
        "documentation_url": "https://test-library.readthedocs.io",
        "discovered_at": datetime.now(),  # datetime object for DB
        "evaluated_at": None,
        "popularity_score": 90.0,
        "quality_score": 85.0,
        "security_score": 82.0,
        "compatibility_score": 85.0,
        "total_score": 85.5,
        "status": "discovered",
    }


@pytest.fixture
def sample_discovery_data_api():
    """サンプル技術発見データ（API用）"""
    from datetime import datetime
    return {
        "id": "test-discovery-001",
        "title": "Test Library",
        "url": "https://github.com/test/library",
        "source": "github",
        "category": "python",
        "package_name": "test-library",
        "description": "A test library for unit testing",
        "github_url": "https://github.com/test/library",
        "github_stars": 5000,
        "documentation_url": "https://test-library.readthedocs.io",
        "discovered_at": datetime.now().isoformat(),  # ISO string for API
        "evaluated_at": None,
        "popularity_score": 90.0,
        "quality_score": 85.0,
        "security_score": 82.0,
        "compatibility_score": 85.0,
        "total_score": 85.5,
        "status": "discovered",
    }


@pytest.fixture
def sample_candidate_data(sample_discovery_data):
    """サンプル候補データ（DB用）"""
    from datetime import datetime
    return {
        "id": "test-candidate-001",
        "discovery_id": sample_discovery_data["id"],
        "all_tests_passed": True,
        "test_summary": {
            "unit_tests": {"passed": 10, "failed": 0},
            "integration_tests": {"passed": 5, "failed": 0},
        },
        "adoption_recommended": True,
        "confidence_score": 92.0,
        "recommendation_reason": "All tests passed with high confidence",
        "tested_at": datetime.now(),
    }


@pytest.fixture
def sample_candidate_data_api(sample_discovery_data_api):
    """サンプル候補データ（API用）"""
    from datetime import datetime
    return {
        "id": "test-candidate-001",
        "discovery": sample_discovery_data_api,
        "all_tests_passed": True,
        "test_summary": {
            "unit_tests": {"passed": 10, "failed": 0},
            "integration_tests": {"passed": 5, "failed": 0},
        },
        "adoption_recommended": True,
        "confidence_score": 92.0,
        "recommendation_reason": "All tests passed with high confidence",
        "tested_at": datetime.now().isoformat(),
    }


@pytest.fixture
def sample_pr_data(sample_candidate_data):
    """サンプルPRデータ（DB用）"""
    from datetime import datetime
    return {
        "id": "test-pr-001",
        "candidate_id": sample_candidate_data["id"],
        "pr_number": 123,
        "pr_url": "https://github.com/org/repo/pull/123",
        "pr_title": "Add test-library integration",
        "pr_body": "This PR adds integration for test-library",
        "branch_name": "feature/test-library",
        "pr_status": "pending",
        "merged": False,
        "error_message": None,
        "created_at": datetime.now(),
        "merged_at": None,
    }


@pytest.fixture
def sample_pr_data_api(sample_candidate_data_api):
    """サンプルPRデータ（API用）"""
    from datetime import datetime
    return {
        "id": "test-pr-001",
        "candidate": sample_candidate_data_api,
        "pr_number": 123,
        "pr_url": "https://github.com/org/repo/pull/123",
        "pr_title": "Add test-library integration",
        "pr_body": "This PR adds integration for test-library",
        "branch_name": "feature/test-library",
        "pr_status": "pending",
        "merged": False,
        "error_message": None,
        "created_at": datetime.now().isoformat(),
        "merged_at": None,
    }


# Phase 18: Repository Updates & Contributions Test Fixtures


@pytest.fixture
def sample_update_data():
    """サンプルリポジトリ更新データ"""
    from datetime import datetime, timedelta
    return {
        "repository": "anthropics/claude-code",
        "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
        "changes": [
            {
                "field": "stars",
                "old_value": 10000,
                "new_value": 10150,
                "diff": 150,
                "severity": "high",
                "reason": "Star count significantly increased",
            }
        ],
        "total_severity": "high",
        "stars_before": 10000,
        "stars_after": 10150,
        "stars_diff": 150,
    }


@pytest.fixture
def sample_contribution_data():
    """サンプル貢献データ"""
    from datetime import datetime
    return {
        "contribution_id": "contrib-001",
        "type": "pull_request",
        "status": "merged",
        "repository": "openai/gpt-4",
        "title": "Fix authentication bug",
        "url": "https://github.com/openai/gpt-4/pull/789",
        "created_at": datetime.now().isoformat(),
        "merged_at": datetime.now().isoformat(),
        "labels": ["bug", "authentication"],
        "milestone": "v1.2.0",
    }


@pytest.fixture
def sample_update_list():
    """複数の更新データリスト"""
    from datetime import datetime, timedelta
    return [
        {
            "repository": "anthropics/claude-code",
            "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
            "total_severity": "high",
            "stars_diff": 150,
        },
        {
            "repository": "openai/gpt-4",
            "timestamp": (datetime.now() - timedelta(days=2)).isoformat(),
            "total_severity": "medium",
            "stars_diff": 80,
        },
        {
            "repository": "cursor/cursor",
            "timestamp": (datetime.now() - timedelta(days=3)).isoformat(),
            "total_severity": "low",
            "stars_diff": 30,
        },
    ]


@pytest.fixture
def sample_contribution_list():
    """複数の貢献データリスト"""
    from datetime import datetime, timedelta
    return [
        {
            "contribution_id": "contrib-001",
            "type": "pull_request",
            "status": "merged",
            "repository": "anthropics/claude-code",
            "created_at": (datetime.now() - timedelta(days=1)).isoformat(),
            "merged_at": (datetime.now() - timedelta(hours=12)).isoformat(),
        },
        {
            "contribution_id": "contrib-002",
            "type": "issue",
            "status": "open",
            "repository": "openai/gpt-4",
            "created_at": (datetime.now() - timedelta(days=2)).isoformat(),
            "merged_at": None,
        },
        {
            "contribution_id": "contrib-003",
            "type": "pull_request",
            "status": "closed",
            "repository": "cursor/cursor",
            "created_at": (datetime.now() - timedelta(days=3)).isoformat(),
            "merged_at": None,
        },
    ]

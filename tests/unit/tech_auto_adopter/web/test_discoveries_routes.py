#!/usr/bin/env python3
"""
Tech Auto-Adopter Discoveries Routes Unit Tests

発見技術APIエンドポイントのユニットテスト
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models import DiscoveryResponse, StatsResponse
from src.tech_auto_adopter.web.models_db import Discovery
from src.tech_auto_adopter.web.routes import discoveries


@pytest.fixture
def mock_db_session():
    """モックデータベースセッション"""
    session = MagicMock(spec=AsyncSession)
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.delete = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def sample_discovery():
    """サンプルDiscoveryモデル"""
    return Discovery(
        id="test-id-1",
        title="Test Package",
        url="https://example.com/test",
        source="github",
        category="python",
        package_name="test-package",
        description="Test description",
        total_score=85.0,
        popularity_score=80.0,
        quality_score=90.0,
        security_score=85.0,
        compatibility_score=85.0,
        github_stars=1000,
        github_url="https://github.com/test/package",
        documentation_url="https://docs.test.com",
        status="evaluated",
        discovered_at=datetime(2025, 1, 15, 10, 0, 0),
        evaluated_at=datetime(2025, 1, 15, 11, 0, 0),
    )


@pytest.fixture
def sample_discovery_response():
    """サンプルDiscoveryResponse"""
    return DiscoveryResponse(
        id="test-id-1",
        title="Test Package",
        url="https://example.com/test",
        source="github",
        category="python",
        package_name="test-package",
        description="Test description",
        total_score=85.0,
        popularity_score=80.0,
        quality_score=90.0,
        security_score=85.0,
        compatibility_score=85.0,
        github_stars=1000,
        github_url="https://github.com/test/package",
        documentation_url="https://docs.test.com",
        status="evaluated",
        discovered_at=datetime(2025, 1, 15, 10, 0, 0),
        evaluated_at=datetime(2025, 1, 15, 11, 0, 0),
    )


class TestGetDiscoveries:
    """GET /discoveries エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_discoveries_default(self, mock_db_session, sample_discovery):
        """デフォルトパラメータでの発見技術一覧取得"""
        # モック結果設定
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_discovery]
        mock_db_session.execute.return_value = mock_result

        result = await discoveries.get_discoveries(skip=0, limit=100, db=mock_db_session)

        assert len(result) == 1
        assert result[0].id == "test-id-1"
        assert result[0].title == "Test Package"
        assert result[0].total_score == 85.0

    @pytest.mark.asyncio
    async def test_get_discoveries_with_filters(self, mock_db_session, sample_discovery):
        """フィルタリング付きでの発見技術一覧取得"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_discovery]
        mock_db_session.execute.return_value = mock_result

        result = await discoveries.get_discoveries(
            skip=10,
            limit=50,
            source="github",
            min_score=80.0,
            status="evaluated",
            db=mock_db_session,
        )

        assert len(result) == 1
        assert result[0].source == "github"

    @pytest.mark.asyncio
    async def test_get_discoveries_empty(self, mock_db_session):
        """空の結果"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value = mock_result

        result = await discoveries.get_discoveries(skip=0, limit=100, db=mock_db_session)

        assert len(result) == 0


class TestGetDiscovery:
    """GET /discoveries/{discovery_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_discovery_success(self, mock_db_session, sample_discovery):
        """特定の発見技術取得成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_discovery
        mock_db_session.execute.return_value = mock_result

        result = await discoveries.get_discovery("test-id-1", db=mock_db_session)

        assert result.id == "test-id-1"
        assert result.title == "Test Package"

    @pytest.mark.asyncio
    async def test_get_discovery_not_found(self, mock_db_session):
        """存在しない発見技術"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await discoveries.get_discovery("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestCreateDiscovery:
    """POST /discoveries エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_create_discovery_success(
        self, mock_db_session, sample_discovery_response, sample_discovery
    ):
        """新規発見技術登録成功"""
        # 既存チェック（存在しない）
        mock_existing_result = MagicMock()
        mock_existing_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_existing_result

        # WebSocketマネージャーのモック
        with patch("src.tech_auto_adopter.web.routes.discoveries.ws_manager") as mock_ws:
            mock_ws.broadcast_discovery = AsyncMock()

            result = await discoveries.create_discovery(
                sample_discovery_response, db=mock_db_session
            )

            assert result.id == "test-id-1"
            assert result.title == "Test Package"
            mock_db_session.add.assert_called_once()
            mock_db_session.commit.assert_called_once()
            mock_ws.broadcast_discovery.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_discovery_already_exists(
        self, mock_db_session, sample_discovery_response, sample_discovery
    ):
        """既存の発見技術（409エラー）"""
        # 既存チェック（存在する）
        mock_existing_result = MagicMock()
        mock_existing_result.scalar_one_or_none.return_value = sample_discovery
        mock_db_session.execute.return_value = mock_existing_result

        with pytest.raises(HTTPException) as exc_info:
            await discoveries.create_discovery(sample_discovery_response, db=mock_db_session)

        assert exc_info.value.status_code == 409
        assert "already exists" in exc_info.value.detail


class TestUpdateDiscovery:
    """PUT /discoveries/{discovery_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_update_discovery_success(
        self, mock_db_session, sample_discovery_response, sample_discovery
    ):
        """発見技術更新成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_discovery
        mock_db_session.execute.return_value = mock_result

        # 更新内容を変更
        updated_response = sample_discovery_response.model_copy()
        updated_response.title = "Updated Package"
        updated_response.total_score = 95.0

        result = await discoveries.update_discovery(
            "test-id-1", updated_response, db=mock_db_session
        )

        assert result.title == "Updated Package"
        assert result.total_score == 95.0
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_discovery_not_found(
        self, mock_db_session, sample_discovery_response
    ):
        """存在しない発見技術の更新"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await discoveries.update_discovery(
                "non-existent", sample_discovery_response, db=mock_db_session
            )

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestDeleteDiscovery:
    """DELETE /discoveries/{discovery_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_delete_discovery_success(self, mock_db_session, sample_discovery):
        """発見技術削除成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_discovery
        mock_db_session.execute.return_value = mock_result

        # 戻り値はNone
        result = await discoveries.delete_discovery("test-id-1", db=mock_db_session)

        assert result is None
        mock_db_session.delete.assert_called_once_with(sample_discovery)
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_discovery_not_found(self, mock_db_session):
        """存在しない発見技術の削除"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await discoveries.delete_discovery("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestGetStats:
    """GET /stats エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_stats_success(self, mock_db_session):
        """統計情報取得成功"""
        # モック結果を順番に設定
        mock_results = [
            MagicMock(scalar=lambda: 100),  # total_discoveries
            MagicMock(scalar=lambda: 25),  # high_score_count
            MagicMock(scalar=lambda: 75.5),  # average_score
            MagicMock(scalar=lambda: 5),  # discoveries_today
            MagicMock(scalar=lambda: 30),  # discoveries_this_week
            # スコア分布（5つの範囲）
            MagicMock(scalar=lambda: 10),  # 0-20
            MagicMock(scalar=lambda: 20),  # 20-40
            MagicMock(scalar=lambda: 30),  # 40-60
            MagicMock(scalar=lambda: 15),  # 60-80
            MagicMock(scalar=lambda: 25),  # 80-100
        ]

        # 最近の発見
        mock_recent = MagicMock()
        sample_discoveries = [
            Discovery(
                id=f"id-{i}",
                title=f"Discovery {i}",
                url="https://example.com",
                source="github",
                category="python",
                total_score=80.0 + i,
                discovered_at=datetime(2025, 1, 15, 10, i, 0),
            )
            for i in range(3)
        ]
        mock_recent.scalars.return_value.all.return_value = sample_discoveries
        mock_results.append(mock_recent)

        # execute呼び出しごとに異なる結果を返す
        mock_db_session.execute.side_effect = mock_results

        result = await discoveries.get_stats(db=mock_db_session)

        assert isinstance(result, StatsResponse)
        assert result.total_discoveries == 100
        assert result.high_score_count == 25
        assert result.average_score == 75.5
        assert result.discoveries_today == 5
        assert result.discoveries_this_week == 30
        assert result.score_distribution["0-20"] == 10
        assert result.score_distribution["80-100"] == 25
        assert len(result.recent_discoveries) == 3

    @pytest.mark.asyncio
    async def test_get_stats_empty_database(self, mock_db_session):
        """空のデータベース"""
        # すべて0を返す
        mock_results = [
            MagicMock(scalar=lambda: 0),  # total
            MagicMock(scalar=lambda: 0),  # high_score
            MagicMock(scalar=lambda: 0.0),  # average
            MagicMock(scalar=lambda: 0),  # today
            MagicMock(scalar=lambda: 0),  # this_week
            MagicMock(scalar=lambda: 0),  # 0-20
            MagicMock(scalar=lambda: 0),  # 20-40
            MagicMock(scalar=lambda: 0),  # 40-60
            MagicMock(scalar=lambda: 0),  # 60-80
            MagicMock(scalar=lambda: 0),  # 80-100
        ]

        mock_recent = MagicMock()
        mock_recent.scalars.return_value.all.return_value = []
        mock_results.append(mock_recent)

        mock_db_session.execute.side_effect = mock_results

        result = await discoveries.get_stats(db=mock_db_session)

        assert result.total_discoveries == 0
        assert result.average_score == 0.0
        assert result.discoveries_this_week == 0
        assert len(result.recent_discoveries) == 0

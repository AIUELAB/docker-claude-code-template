#!/usr/bin/env python3
"""
Tech Auto-Adopter Candidates Routes Unit Tests

導入候補APIエンドポイントのユニットテスト
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models import CandidateResponse, DiscoveryResponse
from src.tech_auto_adopter.web.models_db import Candidate, Discovery
from src.tech_auto_adopter.web.routes import candidates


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
        id="discovery-1",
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
def sample_candidate(sample_discovery):
    """サンプルCandidateモデル"""
    candidate = Candidate(
        id="candidate-1",
        discovery_id="discovery-1",
        all_tests_passed=True,
        test_summary={"status": "success", "message": "All tests passed"},
        adoption_recommended=True,
        confidence_score=95.0,
        recommendation_reason="High quality package",
        tested_at=datetime(2025, 1, 15, 12, 0, 0),
    )
    candidate.discovery = sample_discovery
    return candidate


@pytest.fixture
def sample_candidate_response():
    """サンプルCandidateResponse"""
    return CandidateResponse(
        id="candidate-1",
        discovery=DiscoveryResponse(
            id="discovery-1",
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
        ),
        all_tests_passed=True,
        test_summary={"status": "success", "message": "All tests passed"},
        adoption_recommended=True,
        confidence_score=95.0,
        recommendation_reason="High quality package",
        tested_at=datetime(2025, 1, 15, 12, 0, 0),
    )


class TestGetCandidates:
    """GET /candidates エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_candidates_default(self, mock_db_session, sample_candidate):
        """デフォルトパラメータでの候補一覧取得"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_candidate]
        mock_db_session.execute.return_value = mock_result

        result = await candidates.get_candidates(skip=0, limit=100, db=mock_db_session)

        assert len(result) == 1
        assert result[0].id == "candidate-1"
        assert result[0].confidence_score == 95.0

    @pytest.mark.asyncio
    async def test_get_candidates_recommended_only(
        self, mock_db_session, sample_candidate
    ):
        """推奨のみフィルタでの候補一覧取得"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_candidate]
        mock_db_session.execute.return_value = mock_result

        result = await candidates.get_candidates(
            skip=0, limit=100, recommended_only=True, db=mock_db_session
        )

        assert len(result) == 1
        assert result[0].adoption_recommended is True

    @pytest.mark.asyncio
    async def test_get_candidates_with_min_confidence(
        self, mock_db_session, sample_candidate
    ):
        """最小信頼度フィルタでの候補一覧取得"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_candidate]
        mock_db_session.execute.return_value = mock_result

        result = await candidates.get_candidates(
            skip=0, limit=100, min_confidence=90.0, db=mock_db_session
        )

        assert len(result) == 1
        assert result[0].confidence_score >= 90.0

    @pytest.mark.asyncio
    async def test_get_candidates_empty(self, mock_db_session):
        """空の結果"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value = mock_result

        result = await candidates.get_candidates(skip=0, limit=100, db=mock_db_session)

        assert len(result) == 0


class TestGetCandidate:
    """GET /candidates/{candidate_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_candidate_success(self, mock_db_session, sample_candidate):
        """特定の候補取得成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_candidate
        mock_db_session.execute.return_value = mock_result

        result = await candidates.get_candidate("candidate-1", db=mock_db_session)

        assert result.id == "candidate-1"
        assert result.adoption_recommended is True

    @pytest.mark.asyncio
    async def test_get_candidate_not_found(self, mock_db_session):
        """存在しない候補"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await candidates.get_candidate("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestCreateCandidate:
    """POST /candidates エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_create_candidate_success(
        self, mock_db_session, sample_candidate_response, sample_candidate
    ):
        """新規候補登録成功"""
        # 既存チェック（存在しない）
        mock_existing_result = MagicMock()
        mock_existing_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_existing_result

        # WebSocketマネージャーのモック
        with patch("src.tech_auto_adopter.web.routes.candidates.ws_manager") as mock_ws:
            mock_ws.broadcast_test_result = AsyncMock()

            result = await candidates.create_candidate(
                sample_candidate_response, db=mock_db_session
            )

            assert result.id == "candidate-1"
            assert result.adoption_recommended is True
            mock_db_session.add.assert_called_once()
            mock_db_session.commit.assert_called_once()
            mock_ws.broadcast_test_result.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_candidate_already_exists(
        self, mock_db_session, sample_candidate_response, sample_candidate
    ):
        """既存の候補（409エラー）"""
        # 既存チェック（存在する）
        mock_existing_result = MagicMock()
        mock_existing_result.scalar_one_or_none.return_value = sample_candidate
        mock_db_session.execute.return_value = mock_existing_result

        with pytest.raises(HTTPException) as exc_info:
            await candidates.create_candidate(
                sample_candidate_response, db=mock_db_session
            )

        assert exc_info.value.status_code == 409
        assert "already exists" in exc_info.value.detail


class TestUpdateCandidate:
    """PUT /candidates/{candidate_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_update_candidate_success(
        self, mock_db_session, sample_candidate_response, sample_candidate
    ):
        """候補更新成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_candidate
        mock_db_session.execute.return_value = mock_result

        # 更新内容を変更
        updated_response = sample_candidate_response.model_copy()
        updated_response.confidence_score = 98.0
        updated_response.recommendation_reason = "Excellent package"

        result = await candidates.update_candidate(
            "candidate-1", updated_response, db=mock_db_session
        )

        assert result.confidence_score == 98.0
        assert result.recommendation_reason == "Excellent package"
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_candidate_not_found(
        self, mock_db_session, sample_candidate_response
    ):
        """存在しない候補の更新"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await candidates.update_candidate(
                "non-existent", sample_candidate_response, db=mock_db_session
            )

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestDeleteCandidate:
    """DELETE /candidates/{candidate_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_delete_candidate_success(self, mock_db_session, sample_candidate):
        """候補削除成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_candidate
        mock_db_session.execute.return_value = mock_result

        result = await candidates.delete_candidate("candidate-1", db=mock_db_session)

        assert result is None
        mock_db_session.delete.assert_called_once_with(sample_candidate)
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_candidate_not_found(self, mock_db_session):
        """存在しない候補の削除"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await candidates.delete_candidate("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestGetCandidateStats:
    """GET /candidates/stats/summary エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_candidate_stats_success(self, mock_db_session):
        """統計情報取得成功"""
        # モック結果を順番に設定
        mock_results = [
            MagicMock(scalar=lambda: 100),  # total_candidates
            MagicMock(scalar=lambda: 75),  # recommended_count
            MagicMock(scalar=lambda: 80),  # all_tests_passed_count
            MagicMock(scalar=lambda: 92.5),  # average_confidence
        ]

        mock_db_session.execute.side_effect = mock_results

        result = await candidates.get_candidate_stats(db=mock_db_session)

        assert result["total_candidates"] == 100
        assert result["recommended_count"] == 75
        assert result["all_tests_passed_count"] == 80
        assert result["average_confidence"] == 92.5
        assert result["pass_rate"] == 80.0

    @pytest.mark.asyncio
    async def test_get_candidate_stats_empty_database(self, mock_db_session):
        """空のデータベース"""
        mock_results = [
            MagicMock(scalar=lambda: 0),  # total_candidates
            MagicMock(scalar=lambda: 0),  # recommended_count
            MagicMock(scalar=lambda: 0),  # all_tests_passed_count
            MagicMock(scalar=lambda: 0.0),  # average_confidence
        ]

        mock_db_session.execute.side_effect = mock_results

        result = await candidates.get_candidate_stats(db=mock_db_session)

        assert result["total_candidates"] == 0
        assert result["recommended_count"] == 0
        assert result["average_confidence"] == 0.0
        assert result["pass_rate"] == 0.0

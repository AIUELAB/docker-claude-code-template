#!/usr/bin/env python3
"""
Tech Auto-Adopter Pull Requests Routes Unit Tests

Pull RequestsのAPIエンドポイントのユニットテスト
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models import (
    CandidateResponse,
    DiscoveryResponse,
    PullRequestResponse,
)
from src.tech_auto_adopter.web.models_db import Candidate, Discovery, PullRequest
from src.tech_auto_adopter.web.routes import pull_requests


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
def sample_pull_request(sample_candidate):
    """サンプルPullRequestモデル"""
    pr = PullRequest(
        id="pr-1",
        candidate_id="candidate-1",
        pr_number=123,
        pr_url="https://github.com/test/repo/pull/123",
        pr_title="Add test-package",
        pr_body="PR description",
        branch_name="feat/test-package",
        pr_status="open",
        merged=False,
        error_message=None,
        created_at=datetime(2025, 1, 15, 13, 0, 0),
        merged_at=None,
    )
    pr.candidate = sample_candidate
    return pr


@pytest.fixture
def sample_pr_response(sample_candidate, sample_discovery):
    """サンプルPullRequestResponse"""
    return PullRequestResponse(
        id="pr-1",
        candidate=CandidateResponse(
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
        ),
        pr_number=123,
        pr_url="https://github.com/test/repo/pull/123",
        pr_title="Add test-package",
        pr_body="PR description",
        branch_name="feat/test-package",
        pr_status="open",
        merged=False,
        error_message=None,
        created_at=datetime(2025, 1, 15, 13, 0, 0),
        merged_at=None,
    )


class TestGetPullRequests:
    """GET /pull-requests エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_pull_requests_default(self, mock_db_session, sample_pull_request):
        """デフォルトパラメータでのPR一覧取得"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_pull_request]
        mock_db_session.execute.return_value = mock_result

        result = await pull_requests.get_pull_requests(
            skip=0, limit=100, db=mock_db_session
        )

        assert len(result) == 1
        assert result[0].id == "pr-1"
        assert result[0].pr_number == 123
        assert result[0].pr_status == "open"

    @pytest.mark.asyncio
    async def test_get_pull_requests_with_status_filter(
        self, mock_db_session, sample_pull_request
    ):
        """ステータスフィルタ付きでのPR一覧取得"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_pull_request]
        mock_db_session.execute.return_value = mock_result

        result = await pull_requests.get_pull_requests(
            skip=0, limit=100, status="open", db=mock_db_session
        )

        assert len(result) == 1
        assert result[0].pr_status == "open"

    @pytest.mark.asyncio
    async def test_get_pull_requests_merged_only(
        self, mock_db_session, sample_pull_request
    ):
        """マージ済みPRのみ取得"""
        sample_pull_request.merged = True
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [sample_pull_request]
        mock_db_session.execute.return_value = mock_result

        result = await pull_requests.get_pull_requests(
            skip=0, limit=100, merged_only=True, db=mock_db_session
        )

        assert len(result) == 1
        assert result[0].merged is True

    @pytest.mark.asyncio
    async def test_get_pull_requests_empty(self, mock_db_session):
        """空の結果"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value = mock_result

        result = await pull_requests.get_pull_requests(
            skip=0, limit=100, db=mock_db_session
        )

        assert len(result) == 0


class TestGetPullRequest:
    """GET /pull-requests/{pr_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_pull_request_success(self, mock_db_session, sample_pull_request):
        """特定のPR取得成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_pull_request
        mock_db_session.execute.return_value = mock_result

        result = await pull_requests.get_pull_request("pr-1", db=mock_db_session)

        assert result.id == "pr-1"
        assert result.pr_number == 123

    @pytest.mark.asyncio
    async def test_get_pull_request_not_found(self, mock_db_session):
        """存在しないPR"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await pull_requests.get_pull_request("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestCreatePullRequest:
    """POST /pull-requests エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_create_pull_request_success(
        self, mock_db_session, sample_pr_response, sample_pull_request
    ):
        """新規PR登録成功"""
        # 既存チェック（存在しない）
        mock_existing_result = MagicMock()
        mock_existing_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_existing_result

        # WebSocketマネージャーのモック
        with patch(
            "src.tech_auto_adopter.web.routes.pull_requests.ws_manager"
        ) as mock_ws:
            mock_ws.broadcast_pr_created = AsyncMock()

            result = await pull_requests.create_pull_request(
                sample_pr_response, db=mock_db_session
            )

            assert result.id == "pr-1"
            assert result.pr_number == 123
            mock_db_session.add.assert_called_once()
            mock_db_session.commit.assert_called_once()
            mock_ws.broadcast_pr_created.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_pull_request_already_exists(
        self, mock_db_session, sample_pr_response, sample_pull_request
    ):
        """既存のPR（409エラー）"""
        # 既存チェック（存在する）
        mock_existing_result = MagicMock()
        mock_existing_result.scalar_one_or_none.return_value = sample_pull_request
        mock_db_session.execute.return_value = mock_existing_result

        with pytest.raises(HTTPException) as exc_info:
            await pull_requests.create_pull_request(
                sample_pr_response, db=mock_db_session
            )

        assert exc_info.value.status_code == 409
        assert "already exists" in exc_info.value.detail


class TestUpdatePullRequest:
    """PUT /pull-requests/{pr_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_update_pull_request_success(
        self, mock_db_session, sample_pr_response, sample_pull_request
    ):
        """PR更新成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_pull_request
        mock_db_session.execute.return_value = mock_result

        # 更新内容を変更
        updated_response = sample_pr_response.model_copy()
        updated_response.pr_title = "Updated PR Title"
        updated_response.pr_status = "merged"

        result = await pull_requests.update_pull_request(
            "pr-1", updated_response, db=mock_db_session
        )

        assert result.pr_title == "Updated PR Title"
        assert result.pr_status == "merged"
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_pull_request_merged_broadcast(
        self, mock_db_session, sample_pr_response, sample_pull_request
    ):
        """PR更新時のマージブロードキャスト"""
        # 初期状態: merged=False
        sample_pull_request.merged = False
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_pull_request
        mock_db_session.execute.return_value = mock_result

        # 更新: merged=True
        updated_response = sample_pr_response.model_copy()
        updated_response.merged = True

        with patch(
            "src.tech_auto_adopter.web.routes.pull_requests.ws_manager"
        ) as mock_ws:
            mock_ws.broadcast_pr_merged = AsyncMock()

            await pull_requests.update_pull_request(
                "pr-1", updated_response, db=mock_db_session
            )

            mock_ws.broadcast_pr_merged.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_pull_request_not_found(
        self, mock_db_session, sample_pr_response
    ):
        """存在しないPRの更新"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await pull_requests.update_pull_request(
                "non-existent", sample_pr_response, db=mock_db_session
            )

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestDeletePullRequest:
    """DELETE /pull-requests/{pr_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_delete_pull_request_success(
        self, mock_db_session, sample_pull_request
    ):
        """PR削除成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_pull_request
        mock_db_session.execute.return_value = mock_result

        result = await pull_requests.delete_pull_request("pr-1", db=mock_db_session)

        assert result is None
        mock_db_session.delete.assert_called_once_with(sample_pull_request)
        mock_db_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_pull_request_not_found(self, mock_db_session):
        """存在しないPRの削除"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await pull_requests.delete_pull_request("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail


class TestGetPRStats:
    """GET /pull-requests/stats/summary エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_pr_stats_success(self, mock_db_session):
        """統計情報取得成功"""
        # モック結果を順番に設定
        mock_results = [
            MagicMock(scalar=lambda: 100),  # total_prs
            MagicMock(scalar=lambda: 75),  # merged_count
            MagicMock(scalar=lambda: 10),  # pending_count
            MagicMock(scalar=lambda: 5),  # failed_count
        ]

        mock_db_session.execute.side_effect = mock_results

        result = await pull_requests.get_pr_stats(db=mock_db_session)

        assert result["total_prs"] == 100
        assert result["merged_count"] == 75
        assert result["pending_count"] == 10
        assert result["failed_count"] == 5
        assert result["merge_rate"] == 75.0
        assert result["success_rate"] == 95.0

    @pytest.mark.asyncio
    async def test_get_pr_stats_empty_database(self, mock_db_session):
        """空のデータベース"""
        mock_results = [
            MagicMock(scalar=lambda: 0),  # total_prs
            MagicMock(scalar=lambda: 0),  # merged_count
            MagicMock(scalar=lambda: 0),  # pending_count
            MagicMock(scalar=lambda: 0),  # failed_count
        ]

        mock_db_session.execute.side_effect = mock_results

        result = await pull_requests.get_pr_stats(db=mock_db_session)

        assert result["total_prs"] == 0
        assert result["merged_count"] == 0
        assert result["merge_rate"] == 0.0
        assert result["success_rate"] == 0.0


class TestMergePullRequest:
    """POST /pull-requests/{pr_id}/merge エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_merge_pull_request_success(
        self, mock_db_session, sample_pull_request
    ):
        """PR マージ成功"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_pull_request
        mock_db_session.execute.return_value = mock_result

        with patch(
            "src.tech_auto_adopter.web.routes.pull_requests.ws_manager"
        ) as mock_ws:
            mock_ws.broadcast_pr_merged = AsyncMock()

            result = await pull_requests.merge_pull_request("pr-1", db=mock_db_session)

            assert result.merged is True
            assert result.pr_status == "merged"
            mock_db_session.commit.assert_called_once()
            mock_ws.broadcast_pr_merged.assert_called_once()

    @pytest.mark.asyncio
    async def test_merge_pull_request_not_found(self, mock_db_session):
        """存在しないPRのマージ"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value = mock_result

        with pytest.raises(HTTPException) as exc_info:
            await pull_requests.merge_pull_request("non-existent", db=mock_db_session)

        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail

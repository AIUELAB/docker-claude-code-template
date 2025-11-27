"""
Pull Requests APIの統合テスト
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models_db import Candidate, Discovery, PullRequest


@pytest.mark.integration
class TestPullRequestsAPI:
    """Pull Requests APIのテスト"""

    @pytest.mark.asyncio
    async def test_get_pull_requests_empty(self, client: AsyncClient):
        """空のPRリスト取得テスト"""
        response = await client.get("/api/pull-requests")

        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_create_pull_request(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data_api
    ):
        """PR作成テスト"""
        # Discovery作成（外部キー制約のため）
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # Candidate作成（外部キー制約のため）
        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # PR作成
        response = await client.post("/api/pull-requests", json=sample_pr_data_api)

        assert response.status_code == 201
        data = response.json()

        assert data["id"] == sample_pr_data_api["id"]
        assert data["pr_number"] == 123
        assert data["pr_title"] == "Add test-library integration"
        assert data["merged"] == False

    @pytest.mark.asyncio
    async def test_get_pull_requests_list(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data
    ):
        """PRリスト取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        pr = PullRequest(**sample_pr_data)
        test_db.add(pr)
        await test_db.commit()

        # リスト取得
        response = await client.get("/api/pull-requests")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == sample_pr_data["id"]

    @pytest.mark.asyncio
    async def test_get_pull_request_by_id(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data
    ):
        """ID指定でPR取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        pr = PullRequest(**sample_pr_data)
        test_db.add(pr)
        await test_db.commit()

        # ID指定取得
        pr_id = sample_pr_data["id"]
        response = await client.get(f"/api/pull-requests/{pr_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == pr_id
        assert data["pr_number"] == 123

    @pytest.mark.asyncio
    async def test_get_pull_request_not_found(self, client: AsyncClient):
        """存在しないID取得テスト"""
        response = await client.get("/api/pull-requests/nonexistent-id")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_pull_request(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data,
        sample_pr_data_api
    ):
        """PR更新テスト"""
        # データ準備（DB用）
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        pr = PullRequest(**sample_pr_data)
        test_db.add(pr)
        await test_db.commit()

        # 更新データ（API用）
        update_data = {**sample_pr_data_api, "pr_status": "merged"}
        pr_id = sample_pr_data["id"]

        response = await client.put(
            f"/api/pull-requests/{pr_id}", json=update_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["pr_status"] == "merged"

    @pytest.mark.asyncio
    async def test_delete_pull_request(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data
    ):
        """PR削除テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        pr = PullRequest(**sample_pr_data)
        test_db.add(pr)
        await test_db.commit()

        pr_id = sample_pr_data["id"]
        response = await client.delete(f"/api/pull-requests/{pr_id}")

        assert response.status_code == 204  # No Content

        # 削除確認
        get_response = await client.get(f"/api/pull-requests/{pr_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_filter_by_status(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data
    ):
        """ステータスフィルタリングテスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # Pending PR
        pr1 = PullRequest(
            id="pr-001",
            candidate_id=candidate.id,
            pr_number=101,
            pr_title="PR 1",
            branch_name="feature/pr-1",
            pr_status="pending",
            merged=False,
        )
        test_db.add(pr1)

        # Merged PR
        pr2 = PullRequest(
            id="pr-002",
            candidate_id=candidate.id,
            pr_number=102,
            pr_title="PR 2",
            branch_name="feature/pr-2",
            pr_status="merged",
            merged=True,
        )
        test_db.add(pr2)

        await test_db.commit()

        # Pendingのみ取得
        response = await client.get("/api/pull-requests?status=pending")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == "pr-001"

    @pytest.mark.asyncio
    async def test_filter_merged_only(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data
    ):
        """マージ済みフィルタリングテスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # Open PR
        pr1 = PullRequest(
            id="pr-001",
            candidate_id=candidate.id,
            pr_number=101,
            pr_title="PR 1",
            branch_name="feature/pr-1",
            merged=False,
        )
        test_db.add(pr1)

        # Merged PR
        pr2 = PullRequest(
            id="pr-002",
            candidate_id=candidate.id,
            pr_number=102,
            pr_title="PR 2",
            branch_name="feature/pr-2",
            merged=True,
        )
        test_db.add(pr2)

        await test_db.commit()

        # マージ済みのみ取得
        response = await client.get("/api/pull-requests?merged_only=true")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == "pr-002"

    @pytest.mark.asyncio
    async def test_merge_pull_request(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data
    ):
        """PRマージテスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        pr = PullRequest(**sample_pr_data)
        test_db.add(pr)
        await test_db.commit()

        pr_id = sample_pr_data["id"]
        response = await client.post(f"/api/pull-requests/{pr_id}/merge")

        assert response.status_code == 200
        data = response.json()
        assert data["merged"] == True
        assert data["pr_status"] == "merged"

    @pytest.mark.asyncio
    async def test_get_pr_stats(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data
    ):
        """PR統計取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # PR追加
        pr1 = PullRequest(
            id="pr-001",
            candidate_id=candidate.id,
            pr_number=101,
            pr_title="PR 1",
            branch_name="feature/pr-1",
            pr_status="pending",
            merged=False,
        )
        pr2 = PullRequest(
            id="pr-002",
            candidate_id=candidate.id,
            pr_number=102,
            pr_title="PR 2",
            branch_name="feature/pr-2",
            pr_status="merged",
            merged=True,
        )
        pr3 = PullRequest(
            id="pr-003",
            candidate_id=candidate.id,
            pr_number=103,
            pr_title="PR 3",
            branch_name="feature/pr-3",
            pr_status="failed",
            merged=False,
            error_message="Test failed",
        )
        test_db.add(pr1)
        test_db.add(pr2)
        test_db.add(pr3)
        await test_db.commit()

        # 統計取得
        response = await client.get("/api/pull-requests/stats/summary")

        assert response.status_code == 200
        data = response.json()
        assert data["total_prs"] == 3
        assert data["merged_count"] == 1
        assert data["pending_count"] == 1
        assert data["failed_count"] == 1
        assert data["merge_rate"] == pytest.approx(33.33, rel=0.1)
        assert data["success_rate"] == pytest.approx(66.67, rel=0.1)

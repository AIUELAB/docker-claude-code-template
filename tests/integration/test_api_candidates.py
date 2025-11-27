"""
Candidates APIの統合テスト
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models_db import Candidate, Discovery


@pytest.mark.integration
class TestCandidatesAPI:
    """Candidates APIのテスト"""

    @pytest.mark.asyncio
    async def test_get_candidates_empty(self, client: AsyncClient):
        """空の候補リスト取得テスト"""
        response = await client.get("/api/candidates")

        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_create_candidate(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data_api
    ):
        """候補作成テスト"""
        # Discovery作成（外部キー制約のため）
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # Candidate作成
        response = await client.post("/api/candidates", json=sample_candidate_data_api)

        assert response.status_code == 201
        data = response.json()

        assert data["id"] == sample_candidate_data_api["id"]
        assert data["all_tests_passed"] == True
        assert data["adoption_recommended"] == True
        assert data["confidence_score"] == 92.0

    @pytest.mark.asyncio
    async def test_get_candidates_list(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data
    ):
        """候補リスト取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # リスト取得
        response = await client.get("/api/candidates")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == sample_candidate_data["id"]

    @pytest.mark.asyncio
    async def test_get_candidate_by_id(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data
    ):
        """ID指定で候補取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # ID指定取得
        candidate_id = sample_candidate_data["id"]
        response = await client.get(f"/api/candidates/{candidate_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == candidate_id
        assert data["all_tests_passed"] == True

    @pytest.mark.asyncio
    async def test_get_candidate_not_found(self, client: AsyncClient):
        """存在しないID取得テスト"""
        response = await client.get("/api/candidates/nonexistent-id")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_candidate(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_candidate_data_api
    ):
        """候補更新テスト"""
        # データ準備（DB用）
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # 更新データ（API用）
        update_data = {**sample_candidate_data_api, "confidence_score": 95.0}
        candidate_id = sample_candidate_data["id"]

        response = await client.put(
            f"/api/candidates/{candidate_id}", json=update_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["confidence_score"] == 95.0

    @pytest.mark.asyncio
    async def test_delete_candidate(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data
    ):
        """候補削除テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        candidate_id = sample_candidate_data["id"]
        response = await client.delete(f"/api/candidates/{candidate_id}")

        assert response.status_code == 204  # No Content

        # 削除確認
        get_response = await client.get(f"/api/candidates/{candidate_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_filter_recommended_only(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data
    ):
        """推奨候補のみフィルタリングテスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # 推奨候補
        candidate1 = Candidate(
            id="candidate-001",
            discovery_id=discovery.id,
            all_tests_passed=True,
            adoption_recommended=True,
            confidence_score=90.0,
        )
        test_db.add(candidate1)

        # 非推奨候補
        candidate2 = Candidate(
            id="candidate-002",
            discovery_id=discovery.id,
            all_tests_passed=False,
            adoption_recommended=False,
            confidence_score=50.0,
        )
        test_db.add(candidate2)

        await test_db.commit()

        # 推奨のみ取得
        response = await client.get("/api/candidates?recommended_only=true")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == "candidate-001"

    @pytest.mark.asyncio
    async def test_filter_by_min_confidence(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data
    ):
        """最小信頼度フィルタリングテスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # 高信頼度候補
        candidate1 = Candidate(
            id="candidate-001",
            discovery_id=discovery.id,
            all_tests_passed=True,
            adoption_recommended=True,
            confidence_score=90.0,
        )
        test_db.add(candidate1)

        # 低信頼度候補
        candidate2 = Candidate(
            id="candidate-002",
            discovery_id=discovery.id,
            all_tests_passed=False,
            adoption_recommended=False,
            confidence_score=50.0,
        )
        test_db.add(candidate2)

        await test_db.commit()

        # 最小信頼度80以上を取得
        response = await client.get("/api/candidates?min_confidence=80")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == "candidate-001"

    @pytest.mark.asyncio
    async def test_get_candidate_stats(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data
    ):
        """候補統計取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # 候補追加
        candidate1 = Candidate(
            id="candidate-001",
            discovery_id=discovery.id,
            all_tests_passed=True,
            adoption_recommended=True,
            confidence_score=90.0,
        )
        candidate2 = Candidate(
            id="candidate-002",
            discovery_id=discovery.id,
            all_tests_passed=False,
            adoption_recommended=False,
            confidence_score=50.0,
        )
        test_db.add(candidate1)
        test_db.add(candidate2)
        await test_db.commit()

        # 統計取得
        response = await client.get("/api/candidates/stats/summary")

        assert response.status_code == 200
        data = response.json()
        assert data["total_candidates"] == 2
        assert data["recommended_count"] == 1
        assert data["all_tests_passed_count"] == 1
        assert data["average_confidence"] == 70.0
        assert data["pass_rate"] == 50.0

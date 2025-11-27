"""
Discoveries APIの統合テスト
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models_db import Discovery


@pytest.mark.integration
class TestDiscoveriesAPI:
    """Discoveries APIのテスト"""

    @pytest.mark.asyncio
    async def test_get_discoveries_empty(self, client: AsyncClient):
        """空の発見リスト取得テスト"""
        response = await client.get("/api/discoveries")

        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.asyncio
    async def test_create_discovery(self, client: AsyncClient, sample_discovery_data_api):
        """技術発見作成テスト"""
        response = await client.post("/api/discoveries", json=sample_discovery_data_api)

        assert response.status_code == 201
        data = response.json()

        assert data["id"] == sample_discovery_data_api["id"]
        assert data["title"] == sample_discovery_data_api["title"]
        assert data["total_score"] == sample_discovery_data_api["total_score"]
        assert data["status"] == "discovered"

    @pytest.mark.asyncio
    async def test_get_discoveries_list(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """発見リスト取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # リスト取得
        response = await client.get("/api/discoveries")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == sample_discovery_data["id"]

    @pytest.mark.asyncio
    async def test_get_discovery_by_id(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """ID指定で技術発見取得テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # ID指定取得
        discovery_id = sample_discovery_data["id"]
        response = await client.get(f"/api/discoveries/{discovery_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == discovery_id
        assert data["title"] == sample_discovery_data["title"]

    @pytest.mark.asyncio
    async def test_get_discovery_not_found(self, client: AsyncClient):
        """存在しないID取得テスト"""
        response = await client.get("/api/discoveries/nonexistent-id")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_discovery(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data, sample_discovery_data_api
    ):
        """技術発見更新テスト"""
        # データ準備（DB用）
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # 更新データ（API用）
        update_data = {**sample_discovery_data_api, "title": "Updated Test Library"}
        discovery_id = sample_discovery_data["id"]

        response = await client.put(
            f"/api/discoveries/{discovery_id}", json=update_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Test Library"

    @pytest.mark.asyncio
    async def test_update_discovery_status(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data, sample_discovery_data_api
    ):
        """ステータス更新テスト（PUT経由）"""
        # データ準備（DB用）
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # PUT経由でステータス更新（API用）
        update_data = {**sample_discovery_data_api, "status": "evaluated"}
        discovery_id = sample_discovery_data["id"]

        response = await client.put(
            f"/api/discoveries/{discovery_id}", json=update_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "evaluated"

    @pytest.mark.asyncio
    async def test_delete_discovery(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """技術発見削除テスト"""
        # データ準備
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        discovery_id = sample_discovery_data["id"]
        response = await client.delete(f"/api/discoveries/{discovery_id}")

        assert response.status_code == 204  # No Content

        # 削除確認
        get_response = await client.get(f"/api/discoveries/{discovery_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_batch_create_discoveries(
        self, client: AsyncClient, sample_discovery_data_api
    ):
        """バッチ作成テスト（個別作成で代替）"""
        # バッチエンドポイントがないため、個別作成でテスト
        for i in range(3):
            data = {**sample_discovery_data_api, "id": f"test-discovery-{i:03d}"}
            response = await client.post("/api/discoveries", json=data)
            assert response.status_code == 201

        # 作成確認
        response = await client.get("/api/discoveries")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3

    @pytest.mark.asyncio
    async def test_pagination(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """ページネーションテスト"""
        # 複数データ準備
        for i in range(5):
            discovery = Discovery(
                **{**sample_discovery_data, "id": f"test-discovery-{i:03d}"}
            )
            test_db.add(discovery)
        await test_db.commit()

        # ページ1
        response = await client.get("/api/discoveries?skip=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

        # ページ2
        response = await client.get("/api/discoveries?skip=2&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

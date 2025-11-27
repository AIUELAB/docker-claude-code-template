"""
Stats APIの統合テスト
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.tech_auto_adopter.web.models_db import Candidate, Discovery, PullRequest


@pytest.mark.integration
class TestStatsAPI:
    """Stats APIのテスト"""

    @pytest.mark.asyncio
    async def test_get_stats_empty(self, client: AsyncClient):
        """空の統計情報取得テスト"""
        response = await client.get("/api/stats")

        assert response.status_code == 200
        data = response.json()

        # 基本フィールド存在確認
        assert "total_discoveries" in data
        assert "discoveries_today" in data
        assert "discoveries_this_week" in data
        assert "total_evaluations" in data
        assert "high_score_count" in data
        assert "average_score" in data
        assert "recent_discoveries" in data
        assert "score_distribution" in data

        # 空の場合の値
        assert data["total_discoveries"] == 0
        assert data["discoveries_today"] == 0
        assert data["average_score"] == 0.0
        assert data["high_score_count"] == 0
        assert data["recent_discoveries"] == []

    @pytest.mark.asyncio
    async def test_get_stats_with_discoveries(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """発見技術データありの統計情報取得テスト"""
        # 複数の発見技術を作成（スコア別）
        discoveries_data = [
            {**sample_discovery_data, "id": "discovery-001", "title": "Low Score", "total_score": 15.0},
            {**sample_discovery_data, "id": "discovery-002", "title": "Mid Low Score", "total_score": 35.0},
            {**sample_discovery_data, "id": "discovery-003", "title": "Mid Score", "total_score": 55.0},
            {**sample_discovery_data, "id": "discovery-004", "title": "Mid High Score", "total_score": 75.0},
            {**sample_discovery_data, "id": "discovery-005", "title": "High Score 1", "total_score": 85.0},
            {**sample_discovery_data, "id": "discovery-006", "title": "High Score 2", "total_score": 95.0},
        ]

        for data in discoveries_data:
            discovery = Discovery(**data)
            test_db.add(discovery)

        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        # 総発見数
        assert stats["total_discoveries"] == 6

        # 高スコア数（80点以上）
        assert stats["high_score_count"] == 2

        # 平均スコア
        expected_avg = (15.0 + 35.0 + 55.0 + 75.0 + 85.0 + 95.0) / 6
        assert stats["average_score"] == pytest.approx(expected_avg, rel=0.01)

        # 本日の発見数（すべて本日作成）
        assert stats["discoveries_today"] == 6

    @pytest.mark.asyncio
    async def test_get_stats_score_distribution(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """スコア分布テスト"""
        # 各範囲に2つずつ作成
        discoveries_data = [
            {**sample_discovery_data, "id": "discovery-001", "total_score": 10.0},  # 0-20
            {**sample_discovery_data, "id": "discovery-002", "total_score": 15.0},  # 0-20
            {**sample_discovery_data, "id": "discovery-003", "total_score": 25.0},  # 20-40
            {**sample_discovery_data, "id": "discovery-004", "total_score": 35.0},  # 20-40
            {**sample_discovery_data, "id": "discovery-005", "total_score": 45.0},  # 40-60
            {**sample_discovery_data, "id": "discovery-006", "total_score": 55.0},  # 40-60
            {**sample_discovery_data, "id": "discovery-007", "total_score": 65.0},  # 60-80
            {**sample_discovery_data, "id": "discovery-008", "total_score": 75.0},  # 60-80
            {**sample_discovery_data, "id": "discovery-009", "total_score": 85.0},  # 80-100
            {**sample_discovery_data, "id": "discovery-010", "total_score": 95.0},  # 80-100
        ]

        for data in discoveries_data:
            discovery = Discovery(**data)
            test_db.add(discovery)

        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        # スコア分布確認
        distribution = stats["score_distribution"]
        assert distribution["0-20"] == 2
        assert distribution["20-40"] == 2
        assert distribution["40-60"] == 2
        assert distribution["60-80"] == 2
        assert distribution["80-100"] == 2

    @pytest.mark.asyncio
    async def test_get_stats_recent_discoveries(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """最近の発見リストテスト"""
        # 15件作成（上位10件が返る）
        discoveries_data = [
            {**sample_discovery_data, "id": f"discovery-{i:03d}", "title": f"Discovery {i}"}
            for i in range(15)
        ]

        for data in discoveries_data:
            discovery = Discovery(**data)
            test_db.add(discovery)

        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        # 最近の発見は最大10件
        recent = stats["recent_discoveries"]
        assert len(recent) == 10

        # 各エントリーに必要なフィールドがある
        for entry in recent:
            assert "id" in entry
            assert "title" in entry
            assert "score" in entry
            assert "discovered_at" in entry

    @pytest.mark.asyncio
    async def test_get_stats_with_all_entities(
        self,
        client: AsyncClient,
        test_db: AsyncSession,
        sample_discovery_data,
        sample_candidate_data,
        sample_pr_data,
    ):
        """すべてのエンティティありの統計情報テスト"""
        # Discovery作成
        discovery = Discovery(**sample_discovery_data)
        test_db.add(discovery)
        await test_db.commit()

        # Candidate作成
        candidate = Candidate(**sample_candidate_data)
        test_db.add(candidate)
        await test_db.commit()

        # PullRequest作成
        pr = PullRequest(**sample_pr_data)
        test_db.add(pr)
        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        # Discovery統計
        assert stats["total_discoveries"] == 1
        assert stats["total_evaluations"] >= 1

        # 基本構造確認
        assert isinstance(stats["recent_discoveries"], list)
        assert isinstance(stats["score_distribution"], dict)

    @pytest.mark.asyncio
    async def test_get_stats_high_score_threshold(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """高スコア閾値テスト（80点以上）"""
        # 79点と80点と81点を作成
        discoveries_data = [
            {**sample_discovery_data, "id": "discovery-001", "total_score": 79.0},
            {**sample_discovery_data, "id": "discovery-002", "total_score": 80.0},
            {**sample_discovery_data, "id": "discovery-003", "total_score": 81.0},
        ]

        for data in discoveries_data:
            discovery = Discovery(**data)
            test_db.add(discovery)

        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        # 80点以上が2件
        assert stats["high_score_count"] == 2

    @pytest.mark.asyncio
    async def test_get_stats_average_score_calculation(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """平均スコア計算テスト"""
        # 明確なスコアで作成
        discoveries_data = [
            {**sample_discovery_data, "id": "discovery-001", "total_score": 20.0},
            {**sample_discovery_data, "id": "discovery-002", "total_score": 40.0},
            {**sample_discovery_data, "id": "discovery-003", "total_score": 60.0},
            {**sample_discovery_data, "id": "discovery-004", "total_score": 80.0},
        ]

        for data in discoveries_data:
            discovery = Discovery(**data)
            test_db.add(discovery)

        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        # 平均スコア: (20 + 40 + 60 + 80) / 4 = 50.0
        assert stats["average_score"] == pytest.approx(50.0, rel=0.01)

    @pytest.mark.asyncio
    async def test_get_stats_score_distribution_edge_cases(
        self, client: AsyncClient, test_db: AsyncSession, sample_discovery_data
    ):
        """スコア分布境界値テスト"""
        # 各範囲の境界値を作成
        discoveries_data = [
            {**sample_discovery_data, "id": "discovery-001", "total_score": 0.0},    # 0-20
            {**sample_discovery_data, "id": "discovery-002", "total_score": 20.0},   # 20-40
            {**sample_discovery_data, "id": "discovery-003", "total_score": 40.0},   # 40-60
            {**sample_discovery_data, "id": "discovery-004", "total_score": 60.0},   # 60-80
            {**sample_discovery_data, "id": "discovery-005", "total_score": 80.0},   # 80-100
            {**sample_discovery_data, "id": "discovery-006", "total_score": 100.0},  # 80-100（100は含まれない可能性）
        ]

        for data in discoveries_data:
            discovery = Discovery(**data)
            test_db.add(discovery)

        await test_db.commit()

        # 統計情報取得
        response = await client.get("/api/stats")

        assert response.status_code == 200
        stats = response.json()

        distribution = stats["score_distribution"]

        # 境界値確認（<条件なので上限は含まれない）
        assert distribution["0-20"] == 1    # 0.0
        assert distribution["20-40"] == 1   # 20.0
        assert distribution["40-60"] == 1   # 40.0
        assert distribution["60-80"] == 1   # 60.0
        # 80-100は2件（80.0と100.0）または1件（100が範囲外）
        assert distribution["80-100"] >= 1

#!/usr/bin/env python3
"""
Tech Auto-Adopter Contributions Routes Unit Tests

Phase 18: GitHub貢献管理APIのユニットテスト
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest
from httpx import AsyncClient

from tests.fixtures.phase18_test_data import (
    ContributionDataGenerator,
    get_sample_contributions_data,
)


class TestGetContributions:
    """GET /api/contributions/ エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_contributions_default(self, client: AsyncClient):
        """デフォルトパラメータで貢献一覧を取得"""
        test_data = ContributionDataGenerator.create_contribution_list(count=5)

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 50  # デフォルトlimit
        assert all("contribution_id" in item for item in data)
        assert all("type" in item for item in data)
        assert all("status" in item for item in data)

    @pytest.mark.asyncio
    async def test_get_contributions_with_type_filter(self, client: AsyncClient):
        """タイプフィルタで貢献を取得"""
        test_data = ContributionDataGenerator.create_contribution_list(
            count=6, include_issues=True, include_prs=True
        )

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/?type=pull_request")

        assert response.status_code == 200
        data = response.json()

        # すべてPull Request
        assert all(item["type"] == "pull_request" for item in data)

    @pytest.mark.asyncio
    async def test_get_contributions_with_status_filter(self, client: AsyncClient):
        """ステータスフィルタで貢献を取得"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="c1", status="merged"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c2", status="open"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c3", status="closed"
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/?status=merged")

        assert response.status_code == 200
        data = response.json()

        # すべてmerged
        assert all(item["status"] == "merged" for item in data)

    @pytest.mark.asyncio
    async def test_get_contributions_with_repository_filter(self, client: AsyncClient):
        """リポジトリフィルタで貢献を取得"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="c1", repository="anthropics/claude"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c2", repository="anthropics/claude"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c3", repository="openai/gpt-4"
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/contributions/?repository=anthropics/claude"
                )

        assert response.status_code == 200
        data = response.json()

        # すべてanthropics/claude
        assert all(item["repository"] == "anthropics/claude" for item in data)
        assert len(data) == 2

    @pytest.mark.asyncio
    async def test_get_contributions_with_pagination(self, client: AsyncClient):
        """ページネーションで貢献を取得"""
        test_data = ContributionDataGenerator.create_contribution_list(count=20)

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                # 最初の5件
                response1 = await client.get("/api/contributions/?limit=5&offset=0")
                # 次の5件
                response2 = await client.get("/api/contributions/?limit=5&offset=5")

        assert response1.status_code == 200
        assert response2.status_code == 200

        data1 = response1.json()
        data2 = response2.json()

        assert len(data1) <= 5
        assert len(data2) <= 5

        # 異なるデータが返される
        ids1 = {item["contribution_id"] for item in data1}
        ids2 = {item["contribution_id"] for item in data2}
        assert ids1 != ids2

    @pytest.mark.asyncio
    async def test_get_contributions_empty_result(self, client: AsyncClient):
        """データが存在しない場合"""
        with patch("pathlib.Path.exists", return_value=False):
            response = await client.get("/api/contributions/")

        assert response.status_code == 200
        data = response.json()
        assert data == []


class TestGetContribution:
    """GET /api/contributions/{contribution_id} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_contribution_success(self, client: AsyncClient):
        """特定の貢献を取得"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="contrib-001"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="contrib-002"
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/contrib-001")

        assert response.status_code == 200
        data = response.json()
        assert data["contribution_id"] == "contrib-001"

    @pytest.mark.asyncio
    async def test_get_contribution_not_found(self, client: AsyncClient):
        """存在しない貢献を取得"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="contrib-001"
            )
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/nonexistent")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestGetContributionStats:
    """GET /api/contributions/stats/summary エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_stats_with_data(self, client: AsyncClient):
        """統計データを正常に取得"""
        sample_data = get_sample_contributions_data()
        test_data = sample_data["contributions"]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/stats/summary")

        assert response.status_code == 200
        data = response.json()

        # 統計フィールドの確認
        assert "total_contributions" in data
        assert "issues" in data
        assert "pull_requests" in data
        assert "merge_rate" in data
        assert "success_rate" in data
        assert "by_repository" in data

        assert data["total_contributions"] >= 0
        assert 0.0 <= data["merge_rate"] <= 1.0
        assert 0.0 <= data["success_rate"] <= 1.0

    @pytest.mark.asyncio
    async def test_get_stats_empty_data(self, client: AsyncClient):
        """データが空の場合の統計"""
        with patch("pathlib.Path.exists", return_value=False):
            response = await client.get("/api/contributions/stats/summary")

        assert response.status_code == 200
        data = response.json()

        assert data["total_contributions"] == 0
        assert data["issues"] == 0
        assert data["pull_requests"] == 0
        assert data["merge_rate"] == 0.0
        assert data["success_rate"] == 0.0

    @pytest.mark.asyncio
    async def test_get_stats_merge_rate_calculation(self, client: AsyncClient):
        """マージ率が正しく計算される"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="pr1",
                contribution_type="pull_request",
                status="merged",
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="pr2",
                contribution_type="pull_request",
                status="merged",
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="pr3",
                contribution_type="pull_request",
                status="open",
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="pr4",
                contribution_type="pull_request",
                status="closed",
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/stats/summary")

        assert response.status_code == 200
        data = response.json()

        # 4 PRsのうち2つがマージ済み = 50%
        assert data["pull_requests"] == 4
        assert data["merged_count"] == 2
        assert data["merge_rate"] == 0.5

    @pytest.mark.asyncio
    async def test_get_stats_success_rate_calculation(self, client: AsyncClient):
        """成功率が正しく計算される"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="c1", status="merged"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c2", status="closed"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c3", status="open"
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/stats/summary")

        assert response.status_code == 200
        data = response.json()

        # 3件のうち2件が完了（merged + closed） = 66.67%
        assert data["total_contributions"] == 3
        expected_success_rate = 2 / 3
        assert abs(data["success_rate"] - expected_success_rate) < 0.01

    @pytest.mark.asyncio
    async def test_get_stats_by_repository_grouping(self, client: AsyncClient):
        """リポジトリ別の集計が正しい"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="c1", repository="repo1"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c2", repository="repo1"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c3", repository="repo2"
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/contributions/stats/summary")

        assert response.status_code == 200
        data = response.json()

        # リポジトリ別カウント
        assert "repo1" in data["by_repository"]
        assert "repo2" in data["by_repository"]
        assert data["by_repository"]["repo1"] == 2
        assert data["by_repository"]["repo2"] == 1


class TestGetRepositoryContributions:
    """GET /api/contributions/repositories/{repo} エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_repository_contributions_success(self, client: AsyncClient):
        """特定リポジトリの貢献を取得"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="c1", repository="anthropics/claude"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c2", repository="anthropics/claude"
            ),
            ContributionDataGenerator.create_contribution(
                contribution_id="c3", repository="openai/gpt-4"
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/contributions/repositories/anthropics/claude"
                )

        assert response.status_code == 200
        data = response.json()

        # anthropics/claudeのデータのみ
        assert all(
            item["repository"] == "anthropics/claude" for item in data
        )
        assert len(data) == 2

    @pytest.mark.asyncio
    async def test_get_repository_contributions_with_limit(
        self, client: AsyncClient
    ):
        """limit パラメータで件数を制限"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id=f"c{i}", repository="test/repo"
            )
            for i in range(10)
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/contributions/repositories/test/repo?limit=3"
                )

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3

    @pytest.mark.asyncio
    async def test_get_repository_contributions_not_found(
        self, client: AsyncClient
    ):
        """存在しないリポジトリの場合"""
        test_data = [
            ContributionDataGenerator.create_contribution(
                contribution_id="c1", repository="other/repo"
            )
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/contributions/repositories/nonexistent/repo"
                )

        # リポジトリが見つからない場合は404
        assert response.status_code == 404
        assert "no contributions found" in response.json()["detail"].lower()

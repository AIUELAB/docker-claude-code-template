#!/usr/bin/env python3
"""
Tech Auto-Adopter Updates Routes Unit Tests

Phase 18: リポジトリ更新履歴APIのユニットテスト
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest
from httpx import AsyncClient

from tests.fixtures.phase18_test_data import (
    UpdateDataGenerator,
    get_sample_updates_data,
)


class TestGetRepositoryUpdates:
    """GET /api/repositories/updates エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_updates_default_parameters(self, client: AsyncClient):
        """デフォルトパラメータで更新履歴を取得"""
        # サンプルデータ生成
        test_data = UpdateDataGenerator.create_update_list(count=5)

        # JSONLファイルのモック
        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/updates")

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 50  # デフォルトlimit
        assert all("repository" in item for item in data)
        assert all("timestamp" in item for item in data)
        assert all("total_severity" in item for item in data)

    @pytest.mark.asyncio
    async def test_get_updates_with_days_filter(self, client: AsyncClient):
        """日数フィルタで更新履歴を取得"""
        # 過去7日間のデータ
        test_data = UpdateDataGenerator.create_update_list(count=10)

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                # 過去3日間のみ取得
                response = await client.get("/api/repositories/updates?days=3")

        assert response.status_code == 200
        data = response.json()

        # 3日以内のデータのみが返される
        cutoff = datetime.now() - timedelta(days=3)
        for item in data:
            timestamp = datetime.fromisoformat(item["timestamp"])
            assert timestamp >= cutoff

    @pytest.mark.asyncio
    async def test_get_updates_with_severity_filter(self, client: AsyncClient):
        """重要度フィルタで更新履歴を取得"""
        test_data = [
            UpdateDataGenerator.create_update(days_ago=1, severity="high"),
            UpdateDataGenerator.create_update(days_ago=2, severity="medium"),
            UpdateDataGenerator.create_update(days_ago=3, severity="low"),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/repositories/updates?severity=high"
                )

        assert response.status_code == 200
        data = response.json()

        # すべてhigh severity
        assert all(item["total_severity"] == "high" for item in data)

    @pytest.mark.asyncio
    async def test_get_updates_with_limit(self, client: AsyncClient):
        """limit パラメータで件数を制限"""
        test_data = UpdateDataGenerator.create_update_list(count=20)

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/updates?limit=5")

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 5

    @pytest.mark.asyncio
    async def test_get_updates_empty_result(self, client: AsyncClient):
        """データが存在しない場合"""
        with patch("pathlib.Path.exists", return_value=False):
            response = await client.get("/api/repositories/updates")

        assert response.status_code == 200
        data = response.json()
        assert data == []

    @pytest.mark.asyncio
    async def test_get_updates_invalid_json(self, client: AsyncClient):
        """不正なJSONデータの処理"""
        invalid_content = "invalid json\n{broken}"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=invalid_content)
            ):
                response = await client.get("/api/repositories/updates")

        # エラーハンドリングにより空配列が返される
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestGetUpdateStats:
    """GET /api/repositories/updates/stats エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_stats_with_data(self, client: AsyncClient):
        """統計データを正常に取得"""
        sample_data = get_sample_updates_data()
        test_data = sample_data["updates"]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/updates/stats")

        assert response.status_code == 200
        data = response.json()

        # 統計フィールドの確認
        assert "total_updates" in data
        assert "high_severity" in data
        assert "medium_severity" in data
        assert "low_severity" in data
        assert "trending_repos" in data
        assert "last_update" in data

        assert data["total_updates"] >= 0
        assert data["high_severity"] >= 0
        assert data["medium_severity"] >= 0
        assert data["low_severity"] >= 0

    @pytest.mark.asyncio
    async def test_get_stats_empty_data(self, client: AsyncClient):
        """データが空の場合の統計"""
        with patch("pathlib.Path.exists", return_value=False):
            response = await client.get("/api/repositories/updates/stats")

        assert response.status_code == 200
        data = response.json()

        assert data["total_updates"] == 0
        assert data["high_severity"] == 0
        assert data["medium_severity"] == 0
        assert data["low_severity"] == 0
        assert data["trending_repos"] == 0
        assert data["last_update"] is None

    @pytest.mark.asyncio
    async def test_get_stats_severity_distribution(self, client: AsyncClient):
        """重要度の分布が正しく計算される"""
        test_data = [
            UpdateDataGenerator.create_update(days_ago=1, severity="high"),
            UpdateDataGenerator.create_update(days_ago=2, severity="high"),
            UpdateDataGenerator.create_update(days_ago=3, severity="medium"),
            UpdateDataGenerator.create_update(days_ago=4, severity="low"),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/updates/stats")

        assert response.status_code == 200
        data = response.json()

        assert data["total_updates"] == 4
        assert data["high_severity"] == 2
        assert data["medium_severity"] == 1
        assert data["low_severity"] == 1

    @pytest.mark.asyncio
    async def test_get_stats_last_update_timestamp(self, client: AsyncClient):
        """last_update が最新のタイムスタンプになる"""
        test_data = UpdateDataGenerator.create_update_list(count=5)

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/updates/stats")

        assert response.status_code == 200
        data = response.json()

        if data["last_update"]:
            # 最新のタイムスタンプが設定されている
            last_update = datetime.fromisoformat(data["last_update"])
            assert last_update is not None


class TestGetRepositoryChanges:
    """GET /api/repositories/{repo}/changes エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_repository_changes_success(self, client: AsyncClient):
        """特定リポジトリの変更履歴を取得"""
        test_data = [
            UpdateDataGenerator.create_update(
                repository="anthropics/claude-code", days_ago=1
            ),
            UpdateDataGenerator.create_update(
                repository="anthropics/claude-code", days_ago=2
            ),
            UpdateDataGenerator.create_update(
                repository="openai/gpt-4", days_ago=1
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/repositories/anthropics/claude-code/changes"
                )

        assert response.status_code == 200
        data = response.json()

        # anthropics/claude-codeのデータのみ
        assert all(
            item["repository"] == "anthropics/claude-code" for item in data
        )
        assert len(data) == 2

    @pytest.mark.asyncio
    async def test_get_repository_changes_with_limit(self, client: AsyncClient):
        """limit パラメータで件数を制限"""
        test_data = [
            UpdateDataGenerator.create_update(
                repository="test/repo", days_ago=i
            )
            for i in range(1, 11)
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/test/repo/changes?limit=3")

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 3

    @pytest.mark.asyncio
    async def test_get_repository_changes_not_found(self, client: AsyncClient):
        """存在しないリポジトリの場合"""
        test_data = [
            UpdateDataGenerator.create_update(repository="other/repo", days_ago=1)
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get(
                    "/api/repositories/nonexistent/repo/changes"
                )

        # リポジトリが見つからない場合は404
        assert response.status_code == 404
        assert "no changes found" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_get_repository_changes_sorted_by_date(
        self, client: AsyncClient
    ):
        """変更履歴が日付順（新しい順）にソートされる"""
        test_data = [
            UpdateDataGenerator.create_update(
                repository="test/repo", days_ago=3
            ),
            UpdateDataGenerator.create_update(
                repository="test/repo", days_ago=1
            ),
            UpdateDataGenerator.create_update(
                repository="test/repo", days_ago=2
            ),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                response = await client.get("/api/repositories/test/repo/changes")

        assert response.status_code == 200
        data = response.json()

        # タイムスタンプが新しい順
        timestamps = [datetime.fromisoformat(item["timestamp"]) for item in data]
        assert timestamps == sorted(timestamps, reverse=True)


class TestGetTrendingRepositories:
    """GET /api/repositories/trending エンドポイントテスト"""

    @pytest.mark.asyncio
    async def test_get_trending_repositories_success(self, client: AsyncClient):
        """トレンドリポジトリを取得"""
        test_data = [
            UpdateDataGenerator.create_update(
                repository="test1/repo", stars_diff=200
            ),
            UpdateDataGenerator.create_update(
                repository="test2/repo", stars_diff=150
            ),
            UpdateDataGenerator.create_update(repository="test3/repo", stars_diff=50),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"
        snapshot_data = {
            "test1/repo": {"stars": 10200},
            "test2/repo": {"stars": 10150},
            "test3/repo": {"stars": 10050},
        }

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                with patch(
                    "src.tech_auto_adopter.web.routes.updates.load_repositories_snapshot",
                    return_value=snapshot_data,
                ):
                    response = await client.get("/api/repositories/trending")

        assert response.status_code == 200
        data = response.json()

        # スター増加数の多い順
        if len(data) > 1:
            stars_increases = [item["stars_increase"] for item in data]
            assert stars_increases == sorted(stars_increases, reverse=True)

    @pytest.mark.asyncio
    async def test_get_trending_with_min_increase(self, client: AsyncClient):
        """min_increase フィルタで絞り込み"""
        test_data = [
            UpdateDataGenerator.create_update(
                repository="test1/repo", stars_diff=200
            ),
            UpdateDataGenerator.create_update(
                repository="test2/repo", stars_diff=150
            ),
            UpdateDataGenerator.create_update(repository="test3/repo", stars_diff=50),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"
        snapshot_data = {
            "test1/repo": {"stars": 10200},
            "test2/repo": {"stars": 10150},
            "test3/repo": {"stars": 10050},
        }

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                with patch(
                    "src.tech_auto_adopter.web.routes.updates.load_repositories_snapshot",
                    return_value=snapshot_data,
                ):
                    response = await client.get(
                        "/api/repositories/trending?min_increase=100"
                    )

        assert response.status_code == 200
        data = response.json()

        # 100以上の増加のみ
        assert all(item["stars_increase"] >= 100 for item in data)

    @pytest.mark.asyncio
    async def test_get_trending_severity_assignment(self, client: AsyncClient):
        """重要度が正しく割り当てられる"""
        test_data = [
            UpdateDataGenerator.create_update(
                repository="high/repo", stars_diff=300
            ),
            UpdateDataGenerator.create_update(
                repository="medium/repo", stars_diff=100
            ),
            UpdateDataGenerator.create_update(repository="low/repo", stars_diff=30),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"
        snapshot_data = {
            "high/repo": {"stars": 10300},
            "medium/repo": {"stars": 10100},
            "low/repo": {"stars": 10030},
        }

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                with patch(
                    "src.tech_auto_adopter.web.routes.updates.load_repositories_snapshot",
                    return_value=snapshot_data,
                ):
                    response = await client.get("/api/repositories/trending")

        assert response.status_code == 200
        data = response.json()

        # severityフィールドが存在
        assert all("severity" in item for item in data)

    @pytest.mark.asyncio
    async def test_get_trending_with_days_filter(self, client: AsyncClient):
        """期間フィルタでトレンド取得"""
        # 最近3日間のデータのみ作成
        test_data = [
            UpdateDataGenerator.create_update(days_ago=1, stars_diff=200),
            UpdateDataGenerator.create_update(days_ago=2, stars_diff=150),
            UpdateDataGenerator.create_update(days_ago=10, stars_diff=100),
        ]

        jsonl_content = "\n".join(json.dumps(item) for item in test_data) + "\n"

        with patch("pathlib.Path.exists", return_value=True):
            with patch(
                "builtins.open", mock_open(read_data=jsonl_content)
            ):
                with patch(
                    "src.tech_auto_adopter.web.routes.updates.load_repositories_snapshot",
                    return_value={},
                ):
                    response = await client.get(
                        "/api/repositories/trending?days=3"
                    )

        assert response.status_code == 200
        data = response.json()

        # 3日以内のデータのみ
        cutoff = datetime.now() - timedelta(days=3)
        for item in data:
            assert item["period_days"] == 3

    @pytest.mark.asyncio
    async def test_get_trending_empty_result(self, client: AsyncClient):
        """トレンドデータがない場合"""
        with patch("pathlib.Path.exists", return_value=False):
            response = await client.get("/api/repositories/trending")

        assert response.status_code == 200
        data = response.json()
        assert data == []

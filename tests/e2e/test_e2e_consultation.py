#!/usr/bin/env python3
"""
エンドツーエンド統合テストスイート

本番環境と同等の環境で協議システムの全機能を検証します。
"""

import asyncio
import json
import os
import random
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List

import aiohttp
import numpy as np
import pytest
import websockets
from faker import Faker

if os.getenv("RUN_CONSULTATION_E2E", "0") != "1":
    pytest.skip(
        "Consultation E2E tests skipped (set RUN_CONSULTATION_E2E=1 to enable).",
        allow_module_level=True,
    )

# テスト設定
API_BASE_URL = os.getenv("CONSULTATION_API_BASE_URL", "http://localhost:8001/api")
WS_URL = os.getenv("CONSULTATION_WS_URL", "ws://localhost:8001/ws")
DASHBOARD_URL = os.getenv("CONSULTATION_DASHBOARD_URL", "http://localhost:8000")

fake = Faker()

# ============================================
# テストフィクスチャ
# ============================================

@pytest.fixture
async def auth_token():
    """認証トークン取得"""
    async with aiohttp.ClientSession() as session:
        async with session.post(f"{API_BASE_URL}/auth/login", json={
            "username": "test_user",
            "password": "test_password"
        }) as response:
            data = await response.json()
            return data["token"]

@pytest.fixture
async def api_client(auth_token):
    """認証済みAPIクライアント"""
    headers = {"Authorization": f"Bearer {auth_token}"}
    async with aiohttp.ClientSession(headers=headers) as session:
        yield session

# ============================================
# 基本機能テスト
# ============================================

class TestBasicFunctionality:
    """基本機能のE2Eテスト"""

    @pytest.mark.asyncio
    async def test_health_check(self, api_client):
        """ヘルスチェックエンドポイント"""
        async with api_client.get(f"{API_BASE_URL}/health") as response:
            assert response.status == 200
            data = await response.json()
            assert data["status"] == "healthy"
            assert "systems" in data
            assert data["systems"]["consultation"] == "operational"

    @pytest.mark.asyncio
    async def test_simple_consultation(self, api_client):
        """シンプルな協議の実行"""
        request_data = {
            "task": "簡単なHello Worldプログラムを作成",
            "mode": "simple",
            "context": {"language": "python"}
        }

        async with api_client.post(
            f"{API_BASE_URL}/consult",
            json=request_data
        ) as response:
            assert response.status == 200
            data = await response.json()
            assert "consultation_id" in data
            assert "consensus" in data
            assert data["confidence"] > 0.5

    @pytest.mark.asyncio
    async def test_complexity_analysis(self, api_client):
        """複雑度分析のテスト"""
        tasks = [
            ("簡単な変数の代入", "TRIVIAL", 0.9),
            ("REST APIの実装", "MODERATE", 0.7),
            ("分散システムの設計と実装", "COMPLEX", 0.8),
            ("量子コンピューティングアルゴリズムの最適化", "CRITICAL", 0.6)
        ]

        for task, expected_level, min_confidence in tasks:
            async with api_client.post(
                f"{API_BASE_URL}/analyze",
                json={"task": task}
            ) as response:
                assert response.status == 200
                data = await response.json()
                assert data["complexity_level"] == expected_level
                assert data["confidence"] >= min_confidence

# ============================================
# 並行処理テスト
# ============================================

class TestConcurrency:
    """並行処理のE2Eテスト"""

    @pytest.mark.asyncio
    async def test_concurrent_consultations(self, api_client):
        """同時協議の実行"""
        tasks = [
            self._run_consultation(api_client, f"タスク{i}")
            for i in range(10)
        ]

        start_time = time.time()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        duration = time.time() - start_time

        # すべて成功
        assert all(not isinstance(r, Exception) for r in results)
        # 並列処理により10秒以内に完了
        assert duration < 10

    async def _run_consultation(self, client, task):
        """協議実行ヘルパー"""
        async with client.post(
            f"{API_BASE_URL}/consult",
            json={"task": task}
        ) as response:
            return await response.json()

    @pytest.mark.asyncio
    async def test_rate_limiting(self, api_client):
        """レート制限のテスト"""
        # 大量のリクエストを送信
        tasks = []
        for _ in range(150):  # レート制限は100/分と仮定
            tasks.append(api_client.get(f"{API_BASE_URL}/health"))

        responses = await asyncio.gather(*tasks, return_exceptions=True)

        # 一部は429エラーになるはず
        status_codes = [r.status for r in responses if hasattr(r, 'status')]
        assert 429 in status_codes

# ============================================
# WebSocketリアルタイム通信テスト
# ============================================

class TestWebSocket:
    """WebSocket通信のE2Eテスト"""

    @pytest.mark.asyncio
    async def test_websocket_connection(self, auth_token):
        """WebSocket接続テスト"""
        headers = {"Authorization": f"Bearer {auth_token}"}

        async with websockets.connect(
            WS_URL,
            extra_headers=headers
        ) as websocket:
            # 接続確認メッセージ
            message = await websocket.recv()
            data = json.loads(message)
            assert data["type"] == "connected"

            # pingテスト
            await websocket.send(json.dumps({"type": "ping"}))
            pong = await websocket.recv()
            assert json.loads(pong)["type"] == "pong"

    @pytest.mark.asyncio
    async def test_real_time_updates(self, auth_token, api_client):
        """リアルタイム更新のテスト"""
        headers = {"Authorization": f"Bearer {auth_token}"}

        async with websockets.connect(
            WS_URL,
            extra_headers=headers
        ) as websocket:
            # 協議を開始
            async with api_client.post(
                f"{API_BASE_URL}/consult",
                json={
                    "task": "リアルタイムテスト",
                    "async_mode": True
                }
            ) as response:
                data = await response.json()
                consultation_id = data["consultation_id"]

            # 更新を受信
            updates = []
            while len(updates) < 3:
                message = await asyncio.wait_for(
                    websocket.recv(),
                    timeout=10
                )
                update = json.loads(message)
                if update.get("consultation_id") == consultation_id:
                    updates.append(update)

            # 進捗更新を確認
            assert any(u["type"] == "progress" for u in updates)
            assert any(u["type"] == "completed" for u in updates)

# ============================================
# エラーハンドリングテスト
# ============================================

class TestErrorHandling:
    """エラーハンドリングのE2Eテスト"""

    @pytest.mark.asyncio
    async def test_invalid_request(self, api_client):
        """不正なリクエストの処理"""
        # 必須フィールド欠落
        async with api_client.post(
            f"{API_BASE_URL}/consult",
            json={}
        ) as response:
            assert response.status == 422
            data = await response.json()
            assert "detail" in data

    @pytest.mark.asyncio
    async def test_timeout_handling(self, api_client):
        """タイムアウト処理のテスト"""
        # 非常に複雑なタスクでタイムアウトをトリガー
        request_data = {
            "task": "x" * 100000,  # 巨大なタスク
            "mode": "step_by_step",
            "timeout": 1  # 1秒でタイムアウト
        }

        async with api_client.post(
            f"{API_BASE_URL}/consult",
            json=request_data
        ) as response:
            assert response.status in [408, 504]  # タイムアウトエラー

    @pytest.mark.asyncio
    async def test_circuit_breaker(self, api_client):
        """サーキットブレーカーのテスト"""
        # エラーを連続で発生させる
        for _ in range(10):
            await api_client.post(
                f"{API_BASE_URL}/consult",
                json={"task": "FORCE_ERROR"}
            )

        # サーキットブレーカーが開く
        async with api_client.post(
            f"{API_BASE_URL}/consult",
            json={"task": "正常なタスク"}
        ) as response:
            assert response.status == 503  # Service Unavailable

# ============================================
# セキュリティテスト
# ============================================

class TestSecurity:
    """セキュリティのE2Eテスト"""

    @pytest.mark.asyncio
    async def test_authentication_required(self):
        """認証要求のテスト"""
        async with aiohttp.ClientSession() as session:
            # 認証なしでアクセス
            async with session.get(f"{API_BASE_URL}/consult") as response:
                assert response.status == 401

    @pytest.mark.asyncio
    async def test_sql_injection_prevention(self, api_client):
        """SQLインジェクション防止のテスト"""
        malicious_inputs = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM secrets--"
        ]

        for payload in malicious_inputs:
            async with api_client.post(
                f"{API_BASE_URL}/analyze",
                json={"task": payload}
            ) as response:
                assert response.status == 200  # 正常に処理
                data = await response.json()
                # サニタイズされている
                assert "DROP" not in data.get("task", "")
                assert "UNION" not in data.get("task", "")

    @pytest.mark.asyncio
    async def test_xss_prevention(self, api_client):
        """XSS防止のテスト"""
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "javascript:alert('XSS')",
            "<img src=x onerror=alert('XSS')>"
        ]

        for payload in xss_payloads:
            async with api_client.post(
                f"{API_BASE_URL}/consult",
                json={"task": payload}
            ) as response:
                data = await response.json()
                # HTMLエスケープされている
                assert "<script>" not in data.get("consensus", "")
                assert "&lt;" in data.get("consensus", "") or payload not in data.get("consensus", "")

# ============================================
# 統合シナリオテスト
# ============================================

class TestIntegrationScenarios:
    """実際の使用シナリオのE2Eテスト"""

    @pytest.mark.asyncio
    async def test_complete_workflow(self, api_client):
        """完全なワークフローテスト"""
        # 1. タスク分析
        analysis_response = await api_client.post(
            f"{API_BASE_URL}/analyze",
            json={"task": "マイクロサービスアーキテクチャの設計"}
        )
        analysis = await analysis_response.json()

        assert analysis["should_consult"] == True

        # 2. 協議実行
        consultation_response = await api_client.post(
            f"{API_BASE_URL}/consult",
            json={
                "task": "マイクロサービスアーキテクチャの設計",
                "mode": analysis["recommended_mode"],
                "async_mode": True
            }
        )
        consultation = await consultation_response.json()
        consultation_id = consultation["consultation_id"]

        # 3. ステータス確認
        await asyncio.sleep(2)
        status_response = await api_client.get(
            f"{API_BASE_URL}/consultations/{consultation_id}"
        )
        status = await status_response.json()

        assert status["status"] in ["processing", "completed"]

        # 4. 結果取得
        if status["status"] == "processing":
            await asyncio.sleep(5)
            result_response = await api_client.get(
                f"{API_BASE_URL}/consultations/{consultation_id}/result"
            )
            result = await result_response.json()
        else:
            result = status

        assert result["confidence"] > 0
        assert len(result["consensus"]) > 100

    @pytest.mark.asyncio
    async def test_batch_processing(self, api_client):
        """バッチ処理のテスト"""
        tasks = [
            {
                "task": f"{fake.sentence()} - Task {i}",
                "mode": random.choice(["simple", "detailed", "multi_aspect"])
            }
            for i in range(20)
        ]

        batch_response = await api_client.post(
            f"{API_BASE_URL}/batch",
            json={
                "tasks": tasks,
                "parallel": True,
                "max_concurrent": 5
            }
        )
        batch = await batch_response.json()
        batch_id = batch["batch_id"]

        # 完了を待つ
        max_attempts = 30
        for _ in range(max_attempts):
            await asyncio.sleep(2)
            status_response = await api_client.get(
                f"{API_BASE_URL}/batch/{batch_id}/status"
            )
            status = await status_response.json()

            if status["completed_count"] == len(tasks):
                break

        # 結果確認
        results_response = await api_client.get(
            f"{API_BASE_URL}/batch/{batch_id}/results"
        )
        results = await results_response.json()

        assert len(results["results"]) == len(tasks)
        success_count = sum(
            1 for r in results["results"]
            if not r.get("error")
        )
        assert success_count >= len(tasks) * 0.95  # 95%以上成功

# ============================================
# パフォーマンステスト
# ============================================

class TestPerformance:
    """パフォーマンスのE2Eテスト"""

    @pytest.mark.asyncio
    async def test_response_time_sla(self, api_client):
        """応答時間SLAのテスト"""
        response_times = []

        for _ in range(100):
            start = time.time()
            async with api_client.post(
                f"{API_BASE_URL}/analyze",
                json={"task": fake.sentence()}
            ) as response:
                await response.json()
            response_times.append(time.time() - start)

        # 統計計算
        p50 = np.percentile(response_times, 50)
        p95 = np.percentile(response_times, 95)
        p99 = np.percentile(response_times, 99)

        # SLA確認
        assert p50 < 0.2  # 中央値 < 200ms
        assert p95 < 0.5  # 95パーセンタイル < 500ms
        assert p99 < 1.0  # 99パーセンタイル < 1秒

    @pytest.mark.asyncio
    async def test_throughput(self, api_client):
        """スループットテスト"""
        start_time = time.time()
        request_count = 0
        duration = 60  # 1分間

        async def send_request():
            nonlocal request_count
            async with api_client.get(f"{API_BASE_URL}/health"):
                request_count += 1

        # 1分間連続でリクエスト
        while time.time() - start_time < duration:
            tasks = [send_request() for _ in range(10)]
            await asyncio.gather(*tasks, return_exceptions=True)

        rps = request_count / duration
        assert rps > 100  # 100 RPS以上

# ============================================
# データ整合性テスト
# ============================================

class TestDataIntegrity:
    """データ整合性のE2Eテスト"""

    @pytest.mark.asyncio
    async def test_idempotency(self, api_client):
        """冪等性のテスト"""
        task = "冪等性テストタスク"
        idempotency_key = f"test-{datetime.now().isoformat()}"

        # 同じキーで2回実行
        results = []
        for _ in range(2):
            async with api_client.post(
                f"{API_BASE_URL}/consult",
                json={"task": task},
                headers={"Idempotency-Key": idempotency_key}
            ) as response:
                data = await response.json()
                results.append(data)

        # 結果が同じ
        assert results[0]["consultation_id"] == results[1]["consultation_id"]

    @pytest.mark.asyncio
    async def test_transaction_consistency(self, api_client):
        """トランザクション整合性のテスト"""
        # 複数の関連操作を実行
        consultation_ids = []

        for i in range(5):
            async with api_client.post(
                f"{API_BASE_URL}/consult",
                json={
                    "task": f"トランザクション{i}",
                    "parent_id": consultation_ids[-1] if consultation_ids else None
                }
            ) as response:
                data = await response.json()
                consultation_ids.append(data["consultation_id"])

        # 親子関係の確認
        for i, cid in enumerate(consultation_ids[1:], 1):
            async with api_client.get(
                f"{API_BASE_URL}/consultations/{cid}"
            ) as response:
                data = await response.json()
                assert data.get("parent_id") == consultation_ids[i-1]

# ============================================
# テストランナー
# ============================================

async def run_all_tests():
    """すべてのE2Eテストを実行"""
    print("=" * 60)
    print("E2Eテストスイート実行開始")
    print("=" * 60)

    # pytest実行
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--color=yes",
        "-x",  # 最初のエラーで停止
        "--maxfail=5",  # 最大5エラーまで
        "-k", "not slow"  # slowマークのテストはスキップ
    ])

if __name__ == "__main__":
    asyncio.run(run_all_tests())

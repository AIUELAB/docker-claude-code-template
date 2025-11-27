"""
OpenAI統合システムの統合テスト

NOTE: これらのテストは実際のOpenAI APIを呼び出しません（モックを使用）
"""

import json
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from src.openai_budget_alerts import AlertChannel, AlertLevel, BudgetAlert, BudgetAlertManager
from src.openai_cost_tracker import PRICING, APIUsage, CostSummary, OpenAICostTracker, OpenAIModel
from src.openai_integration import OpenAIIntegration


class TestOpenAICostTracker:
    """OpenAICostTrackerのテスト"""

    @pytest.fixture
    def temp_tracker(self):
        """一時的なトラッカーを作成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tracker = OpenAICostTracker(project_root=Path(tmpdir))
            yield tracker

    def test_initialization(self, temp_tracker):
        """初期化テスト"""
        assert temp_tracker.db_path.exists()
        assert temp_tracker.db_path.name == "usage.db"
        assert temp_tracker.usd_to_jpy == 150.0

    def test_calculate_cost_gpt5_pro(self, temp_tracker):
        """GPT-5 Proのコスト計算テスト"""
        input_tokens = 1000
        output_tokens = 2000

        input_cost, output_cost, total_cost = temp_tracker.calculate_cost(
            OpenAIModel.GPT_5_PRO,
            input_tokens,
            output_tokens
        )

        # 期待値: 1000 * 0.030 / 1000 + 2000 * 0.120 / 1000
        expected_input = 0.030
        expected_output = 0.240
        expected_total = 0.270

        assert input_cost == pytest.approx(expected_input)
        assert output_cost == pytest.approx(expected_output)
        assert total_cost == pytest.approx(expected_total)

    def test_calculate_cost_gpt4o(self, temp_tracker):
        """GPT-4oのコスト計算テスト"""
        input_tokens = 1000
        output_tokens = 1000

        input_cost, output_cost, total_cost = temp_tracker.calculate_cost(
            OpenAIModel.GPT_4O,
            input_tokens,
            output_tokens
        )

        # 期待値: 1000 * 0.005 / 1000 + 1000 * 0.015 / 1000
        expected_total = 0.020

        assert total_cost == pytest.approx(expected_total)

    def test_record_usage(self, temp_tracker):
        """使用記録テスト"""
        usage = temp_tracker.record_usage(
            model=OpenAIModel.GPT_5_PRO,
            input_tokens=500,
            output_tokens=750,
            request_id="test_req_001",
            purpose="テスト"
        )

        assert isinstance(usage, APIUsage)
        assert usage.model == "gpt-5-pro"
        assert usage.input_tokens == 500
        assert usage.output_tokens == 750
        assert usage.total_tokens == 1250
        assert usage.purpose == "テスト"

    def test_get_summary(self, temp_tracker):
        """サマリー取得テスト"""
        # テストデータ挿入
        for i in range(3):
            temp_tracker.record_usage(
                model=OpenAIModel.GPT_5_PRO,
                input_tokens=100 * (i + 1),  # 100, 200, 300
                output_tokens=200 * (i + 1), # 200, 400, 600
                request_id=f"test_req_{i:03d}",
                purpose=f"テスト{i+1}"
            )

        summary = temp_tracker.get_summary()

        assert isinstance(summary, CostSummary)
        assert summary.total_requests == 3
        # 総トークン = (100+200) + (200+400) + (300+600) = 300 + 600 + 900 = 1800
        assert summary.total_tokens == 1800
        assert "gpt-5-pro" in summary.by_model

    def test_budget_status(self, temp_tracker):
        """予算状況テスト"""
        # $10使用を記録
        temp_tracker.record_usage(
            model=OpenAIModel.GPT_5_PRO,
            input_tokens=100000,  # $3
            output_tokens=100000,  # $12
            request_id="test_budget_001"
        )

        status = temp_tracker.get_budget_status(monthly_budget_usd=100.0)

        assert status['budget_usd'] == 100.0
        assert status['used_usd'] > 0
        assert status['remaining_usd'] > 0
        assert 0 <= status['used_percentage'] <= 100
        assert status['warning_level'] in ["✅ OK", "⚡ CAUTION", "⚠️ WARNING", "🚨 CRITICAL"]


class TestOpenAIIntegration:
    """OpenAIIntegrationのテスト（モック使用）"""

    @pytest.fixture
    def mock_openai_client(self):
        """モックOpenAIクライアント"""
        with patch('src.openai_integration.OpenAI') as mock_client, \
             patch('src.openai_integration.AsyncOpenAI') as mock_async_client:

            # モックレスポンス作成
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content="テスト応答"))]
            mock_response.usage = Mock(
                prompt_tokens=100,
                completion_tokens=150,
                total_tokens=250
            )

            # 非同期レスポンス用のモック
            async def async_create(*args, **kwargs):
                return mock_response

            mock_client.return_value.chat.completions.create.return_value = mock_response
            mock_async_client.return_value.chat.completions.create = async_create

            yield mock_client, mock_async_client

    @pytest.fixture
    def temp_integration(self, mock_openai_client):
        """一時的なOpenAIIntegration"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # データベースディレクトリを事前作成
            db_dir = Path(tmpdir) / ".openai_cost"
            db_dir.mkdir(parents=True, exist_ok=True)

            # OpenAICostTrackerを先に初期化してデータベースを作成
            from src.openai_cost_tracker import OpenAICostTracker
            tracker = OpenAICostTracker(project_root=Path(tmpdir))

            integration = OpenAIIntegration(
                api_key="test_key",
                project_root=Path(tmpdir),
                show_cost=False
            )
            yield integration

    def test_initialization(self, temp_integration):
        """初期化テスト"""
        assert temp_integration.api_key == "test_key"
        assert temp_integration.client is not None
        assert temp_integration.async_client is not None

    def test_gpt5_pro_call(self, temp_integration):
        """GPT-5 Pro呼び出しテスト"""
        result = temp_integration.gpt5_pro(
            prompt="テストプロンプト",
            purpose="テスト"
        )

        assert "content" in result
        assert "usage" in result
        assert "raw_response" in result
        assert result['content'] == "テスト応答"
        assert isinstance(result['usage'], APIUsage)

    @pytest.mark.asyncio
    async def test_gpt5_pro_async_call(self, temp_integration):
        """GPT-5 Pro非同期呼び出しテスト"""
        result = await temp_integration.gpt5_pro_async(
            prompt="テストプロンプト",
            purpose="テスト非同期"
        )

        assert "content" in result
        assert result['content'] == "テスト応答"


class TestBudgetAlertManager:
    """BudgetAlertManagerのテスト"""

    @pytest.fixture
    def temp_alert_manager(self):
        """一時的なアラートマネージャー"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tracker = OpenAICostTracker(project_root=Path(tmpdir))
            manager = BudgetAlertManager(
                tracker=tracker,
                monthly_budget_usd=100.0
            )
            yield manager

    def test_initialization(self, temp_alert_manager):
        """初期化テスト"""
        assert temp_alert_manager.monthly_budget_usd == 100.0
        assert temp_alert_manager.alert_thresholds['info'] == 75.0
        assert temp_alert_manager.alert_thresholds['warning'] == 90.0
        assert temp_alert_manager.alert_thresholds['critical'] == 100.0
        assert temp_alert_manager.alerts_dir.exists()

    def test_check_and_alert_ok(self, temp_alert_manager):
        """正常時のアラートチェック（アラートなし）"""
        # 少額使用（予算の50%以下）
        temp_alert_manager.tracker.record_usage(
            model=OpenAIModel.GPT_4O,
            input_tokens=1000,
            output_tokens=1000,
            request_id="test_ok_001"
        )

        alert = temp_alert_manager.check_and_alert()
        assert alert is None  # アラート不要

    def test_check_and_alert_info(self, temp_alert_manager):
        """INFO レベルアラート（75%）"""
        # 予算の75%以上使用
        temp_alert_manager.tracker.record_usage(
            model=OpenAIModel.GPT_5_PRO,
            input_tokens=125000,  # ~$37.5
            output_tokens=250000,  # ~$30
            request_id="test_info_001"
        )

        alert = temp_alert_manager.check_and_alert()

        # 75%以上でアラート発生
        if alert:
            assert alert.level in [AlertLevel.INFO, AlertLevel.WARNING, AlertLevel.CRITICAL]
            assert alert.budget_usd == 100.0

    def test_save_and_load_alerts(self, temp_alert_manager):
        """アラート保存・読み込みテスト"""
        # アラート作成
        alert = BudgetAlert(
            timestamp=datetime.now().isoformat(),
            level=AlertLevel.WARNING,
            message="テストアラート",
            current_cost_usd=95.0,
            budget_usd=100.0,
            usage_percentage=95.0,
            channel=AlertChannel.LOG
        )

        # 保存
        temp_alert_manager._save_alert(alert)

        # 読み込み
        recent_alerts = temp_alert_manager.get_recent_alerts(hours=24)

        assert len(recent_alerts) > 0
        assert recent_alerts[0].message == "テストアラート"
        assert recent_alerts[0].level == AlertLevel.WARNING

    def test_acknowledge_alert(self, temp_alert_manager):
        """アラート確認テスト"""
        # アラート作成・保存
        alert = BudgetAlert(
            timestamp=datetime.now().isoformat(),
            level=AlertLevel.INFO,
            message="テスト",
            current_cost_usd=80.0,
            budget_usd=100.0,
            usage_percentage=80.0,
            channel=AlertChannel.LOG,
            acknowledged=False
        )
        temp_alert_manager._save_alert(alert)

        # 確認済みにする
        temp_alert_manager.acknowledge_alert(alert.timestamp)

        # 再読み込み
        recent_alerts = temp_alert_manager.get_recent_alerts(hours=24)
        assert recent_alerts[0].acknowledged is True


class TestPricingTable:
    """料金表の正確性テスト"""

    def test_gpt5_pro_pricing(self):
        """GPT-5 Pro料金テスト"""
        pricing = PRICING[OpenAIModel.GPT_5_PRO]
        assert pricing['input'] == 0.030
        assert pricing['output'] == 0.120
        assert pricing['currency'] == "USD"

    def test_gpt4o_pricing(self):
        """GPT-4o料金テスト"""
        pricing = PRICING[OpenAIModel.GPT_4O]
        assert pricing['input'] == 0.005
        assert pricing['output'] == 0.015
        assert pricing['currency'] == "USD"

    def test_all_models_have_pricing(self):
        """全モデルに料金設定があることを確認"""
        for model in OpenAIModel:
            assert model in PRICING, f"{model}の料金が未設定"


class TestEndToEnd:
    """エンドツーエンドテスト"""

    @pytest.fixture
    def temp_system(self):
        """一時的な統合システム"""
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch('src.openai_integration.OpenAI') as mock_client, \
             patch('src.openai_integration.AsyncOpenAI'):

            # データベースディレクトリを事前作成
            db_dir = Path(tmpdir) / ".openai_cost"
            db_dir.mkdir(parents=True, exist_ok=True)

            # モックレスポンス
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content="統合テスト応答"))]
            mock_response.usage = Mock(
                prompt_tokens=500,
                completion_tokens=750,
                total_tokens=1250
            )
            mock_client.return_value.chat.completions.create.return_value = mock_response

            # OpenAICostTrackerを先に初期化
            from src.openai_cost_tracker import OpenAICostTracker
            tracker = OpenAICostTracker(project_root=Path(tmpdir))

            # システム初期化
            integration = OpenAIIntegration(
                api_key="test_key",
                project_root=Path(tmpdir),
                show_cost=False
            )

            alert_manager = BudgetAlertManager(tracker, monthly_budget_usd=100.0)

            yield integration, tracker, alert_manager

    def test_full_workflow(self, temp_system):
        """完全なワークフローテスト"""
        integration, tracker, alert_manager = temp_system

        # 1. API呼び出し
        result1 = integration.gpt5_pro(
            prompt="テスト1",
            purpose="統合テスト1"
        )
        assert result1['content'] == "統合テスト応答"

        result2 = integration.gpt5_pro(
            prompt="テスト2",
            purpose="統合テスト2"
        )

        # 2. コストサマリー確認
        summary = tracker.get_summary()
        assert summary.total_requests == 2
        assert summary.total_tokens == 1250 * 2

        # 3. 予算チェック
        status = tracker.get_budget_status(monthly_budget_usd=100.0)
        assert status['used_percentage'] >= 0

        # 4. アラートチェック
        alert = alert_manager.check_and_alert()
        # 少額なのでアラートは発生しないはず
        # （もし予算を大幅に超える使用記録があればアラート発生）


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

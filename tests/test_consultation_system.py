#!/usr/bin/env python3
"""
協議システムの単体テスト・統合テスト

このファイルは、Claude Code + Codex MCP協議システムの
包括的なテストスイートを提供します。
"""

import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest

# プロジェクトのsrcディレクトリをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from claude_code_auto_consultation import (
    AutoConsultationTrigger,
    ComplexityAnalyzer,
    ComplexityLevel,
    IntegratedConsultationSystem,
    LearningSystem,
    TaskComplexityMetrics,
)
from claude_codex_consultation import (
    AnalysisMode,
    ClaudeCodexConsultation,
    ConsultationRequest,
    ConsultationResponse,
)
from claude_codex_live_integration import (
    ClaudeCodeInterface,
    CodexMCPInterface,
    LiveConsultationSystem,
    LiveTask,
    TaskType,
)
from consultation_optimizer import (
    CacheStrategy,
    ErrorHandler,
    OptimizedCache,
    OptimizedConsultationExecutor,
    ResourcePool,
)

# ============================================
# 基本的な協議システムのテスト
# ============================================

class TestClaudeCodexConsultation:
    """ClaudeCodexConsultationクラスのテスト"""

    @pytest.fixture
    def consultation(self):
        """協議システムのフィクスチャ"""
        return ClaudeCodexConsultation(codex_profile="safe")

    @pytest.mark.asyncio
    async def test_simple_consultation(self, consultation):
        """シンプルな協議のテスト"""
        request = ConsultationRequest(
            query="Hello Worldプログラムを作成",
            mode=AnalysisMode.SIMPLE
        )

        # Codexをモック
        with patch.object(consultation, '_process_with_codex', new_callable=AsyncMock) as mock_codex:
            mock_codex.return_value = {
                "status": "success",
                "output": "print('Hello, World!')",
                "analysis": {"code_generated": True},
                "confidence": 0.9
            }

            result = await consultation.consult(request)

            assert isinstance(result, ConsultationResponse)
            assert result.confidence > 0
            assert result.consensus is not None

    @pytest.mark.asyncio
    async def test_step_by_step_analysis(self, consultation):
        """段階的分析モードのテスト"""
        request = ConsultationRequest(
            query="複雑な問題を段階的に分析",
            mode=AnalysisMode.STEP_BY_STEP,
            requirements=["詳細な分析", "根拠の明確化"]
        )

        with patch.object(consultation, '_process_with_codex', new_callable=AsyncMock) as mock_codex:
            mock_codex.return_value = {"status": "success", "confidence": 0.8}

            result = await consultation.consult(request)

            assert result.confidence > 0
            assert "段階的" in result.reasoning

    def test_prompt_generation(self, consultation):
        """プロンプト生成のテスト"""
        request = ConsultationRequest(
            query="テストクエリ",
            mode=AnalysisMode.MULTI_ASPECT,
            context="テストコンテキスト"
        )

        claude_prompt = consultation._create_claude_prompt(request)
        codex_prompt = consultation._create_codex_prompt(request)

        assert "複数の観点から" in claude_prompt
        assert "Consider multiple perspectives" in codex_prompt
        assert "テストコンテキスト" in claude_prompt


# ============================================
# 複雑度分析のテスト
# ============================================

class TestComplexityAnalyzer:
    """ComplexityAnalyzerクラスのテスト"""

    @pytest.fixture
    def analyzer(self):
        """分析器のフィクスチャ"""
        return ComplexityAnalyzer()

    def test_simple_task_analysis(self, analyzer):
        """シンプルなタスクの分析テスト"""
        task = "簡単なHello Worldプログラムを作成"
        metrics = analyzer.analyze_task(task)

        assert metrics.cyclomatic_complexity >= 0
        assert metrics.risk_level < 0.3

    def test_complex_task_analysis(self, analyzer):
        """複雑なタスクの分析テスト"""
        task = "複雑で難しいマイクロサービスアーキテクチャの設計と実装。エラー処理も含む"
        context = {
            'lines_of_code': 5000,
            'files_count': 20,
            'dependencies': 15
        }

        metrics = analyzer.analyze_task(task, context)

        assert metrics.cyclomatic_complexity > 5
        assert metrics.error_keywords > 0
        assert metrics.risk_level > 0.4

    def test_uncertainty_detection(self, analyzer):
        """不確実性の検出テスト"""
        task = "たぶん、もしかしたらこれで良いかもしれない実装"
        metrics = analyzer.analyze_task(task)

        assert metrics.uncertainty_indicators > 0


# ============================================
# 自動協議トリガーのテスト
# ============================================

class TestAutoConsultationTrigger:
    """AutoConsultationTriggerクラスのテスト"""

    @pytest.fixture
    def trigger(self):
        """トリガーのフィクスチャ"""
        analyzer = ComplexityAnalyzer()
        return AutoConsultationTrigger(analyzer)

    def test_should_not_consult_simple(self, trigger):
        """シンプルなタスクでは協議不要"""
        decision = trigger.should_consult("簡単な変数の名前変更")

        assert decision.should_consult == False
        assert decision.complexity_level in [ComplexityLevel.TRIVIAL, ComplexityLevel.SIMPLE]

    def test_should_consult_complex(self, trigger):
        """複雑なタスクでは協議必要"""
        task = "本番環境でクラッシュするバグの調査と修正。エラーメッセージが不明確"
        context = {'lines_of_code': 2000, 'files_count': 10}

        decision = trigger.should_consult(task, context)

        assert decision.should_consult == True
        assert decision.complexity_level.value >= ComplexityLevel.MODERATE.value
        assert len(decision.reasons) > 0

    def test_force_consultation(self, trigger):
        """強制協議のテスト"""
        decision = trigger.should_consult("任意のタスク", force=True)

        assert decision.should_consult == True
        assert decision.complexity_level == ComplexityLevel.CRITICAL
        assert decision.confidence == 1.0


# ============================================
# キャッシュシステムのテスト
# ============================================

class TestOptimizedCache:
    """OptimizedCacheクラスのテスト"""

    @pytest.fixture
    def cache(self):
        """キャッシュのフィクスチャ"""
        return OptimizedCache(
            strategy=CacheStrategy.ADAPTIVE,
            max_size=10,
            ttl=timedelta(hours=1)
        )

    def test_cache_hit(self, cache):
        """キャッシュヒットのテスト"""
        key = cache._generate_key("test", 1, 2, foo="bar")
        cache.set(key, "result")

        result = cache.get(key)
        assert result == "result"
        assert cache.metrics.cache_hits == 1

    def test_cache_miss(self, cache):
        """キャッシュミスのテスト"""
        key = "nonexistent_key"
        result = cache.get(key)

        assert result is None
        assert cache.metrics.cache_misses == 1

    def test_cache_eviction(self, cache):
        """キャッシュエビクションのテスト"""
        # 最大サイズまでアイテムを追加
        for i in range(15):
            cache.set(f"key_{i}", f"value_{i}")

        # 最大サイズを超えているはず
        assert len(cache._cache) <= cache.max_size

    def test_ttl_expiration(self, cache):
        """TTL期限切れのテスト"""
        cache.ttl = timedelta(seconds=0)  # 即座に期限切れ
        key = "ttl_test"
        cache.set(key, "value")

        # 即座に期限切れになるはず
        result = cache.get(key)
        assert result is None


# ============================================
# エラーハンドリングのテスト
# ============================================

class TestErrorHandler:
    """ErrorHandlerクラスのテスト"""

    @pytest.fixture
    def handler(self):
        """エラーハンドラーのフィクスチャ"""
        return ErrorHandler(max_retries=3, backoff_factor=2.0)

    @pytest.mark.asyncio
    async def test_successful_execution(self, handler):
        """成功実行のテスト"""
        async def success_func():
            return "success"

        result = await handler.execute_with_retry(success_func)
        assert result == "success"

    @pytest.mark.asyncio
    async def test_retry_on_failure(self, handler):
        """失敗時のリトライテスト"""
        call_count = 0

        async def fail_twice():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary error")
            return "success"

        result = await handler.execute_with_retry(fail_twice)
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self, handler):
        """最大リトライ数超過のテスト"""
        async def always_fail():
            raise Exception("Permanent error")

        with pytest.raises(Exception) as exc_info:
            await handler.execute_with_retry(always_fail)

        assert "Permanent error" in str(exc_info.value)


# ============================================
# 学習システムのテスト
# ============================================

class TestLearningSystem:
    """LearningSystemクラスのテスト"""

    @pytest.fixture
    def learning_system(self, tmp_path):
        """学習システムのフィクスチャ"""
        return LearningSystem(data_dir=tmp_path)

    def test_record_result(self, learning_system):
        """結果記録のテスト"""
        metrics = TaskComplexityMetrics(
            lines_of_code=100,
            cyclomatic_complexity=5
        )

        learning_system.record_result(
            task_id="test_001",
            task_description="テストタスク",
            metrics=metrics,
            consultation_used=True,
            user_feedback=0.8
        )

        assert len(learning_system.learning_data) == 1
        assert learning_system.learning_data[0].task_id == "test_001"

    def test_analyze_patterns(self, learning_system):
        """パターン分析のテスト"""
        # テストデータを追加
        for i in range(5):
            metrics = TaskComplexityMetrics()
            learning_system.record_result(
                task_id=f"test_{i}",
                task_description=f"タスク{i}",
                metrics=metrics,
                consultation_used=(i % 2 == 0)
            )

        analysis = learning_system.analyze_patterns()

        assert analysis['total_tasks'] == 5
        assert 0 <= analysis['consultation_rate'] <= 1


# ============================================
# 統合テスト
# ============================================

class TestIntegratedConsultationSystem:
    """統合システムの統合テスト"""

    @pytest.fixture
    def integrated_system(self):
        """統合システムのフィクスチャ"""
        return IntegratedConsultationSystem()

    @pytest.mark.asyncio
    async def test_process_simple_task(self, integrated_system):
        """シンプルなタスクの処理テスト"""
        result, consultation = await integrated_system.process_task(
            "簡単な変数の名前変更",
            auto_consult=True
        )

        assert result is not None
        assert consultation is None  # シンプルなタスクなので協議なし

    @pytest.mark.asyncio
    async def test_process_complex_task_mock(self, integrated_system):
        """複雑なタスクの処理テスト（モック使用）"""
        with patch.object(integrated_system.consultation_system, 'process_live_task', new_callable=AsyncMock) as mock_process:
            mock_result = Mock()
            mock_result.confidence = 0.85
            mock_result.execution_time = 1.5
            mock_process.return_value = mock_result

            result, consultation = await integrated_system.process_task(
                "複雑なマイクロサービスアーキテクチャの設計",
                context={'lines_of_code': 5000, 'files_count': 20},
                auto_consult=False  # 自動協議を無効化してシンプルにテスト
            )

            assert result is not None

    def test_get_stats(self, integrated_system):
        """統計情報取得のテスト"""
        stats = integrated_system.get_stats()

        assert 'consultation_stats' in stats
        assert 'learning_analysis' in stats
        assert isinstance(stats['consultation_stats'], dict)


# ============================================
# パフォーマンステスト
# ============================================

class TestPerformance:
    """パフォーマンステスト"""

    @pytest.mark.asyncio
    async def test_parallel_execution(self):
        """並列実行のパフォーマンステスト"""
        cache = OptimizedCache()
        error_handler = ErrorHandler()
        resource_pool = ResourcePool(max_size=5)
        executor = OptimizedConsultationExecutor(cache, error_handler, resource_pool)

        async def dummy_task(n):
            await asyncio.sleep(0.1)
            return n * 2

        tasks = [(dummy_task, (i,), {}) for i in range(5)]
        results = await executor.execute_parallel(tasks, max_concurrent=3)

        assert len(results) == 5
        assert all(not isinstance(r, Exception) for r in results)

    @pytest.mark.asyncio
    async def test_cache_performance(self):
        """キャッシュパフォーマンステスト"""
        cache = OptimizedCache(strategy=CacheStrategy.LRU, max_size=100)

        # 同じキーで複数回アクセス
        for _ in range(100):
            key = cache._generate_key("test", 1, 2)
            cache.set(key, "result")
            result = cache.get(key)

        hit_rate = cache.get_hit_rate()
        assert hit_rate > 0.9  # 90%以上のヒット率


# ============================================
# エンドツーエンドテスト
# ============================================

@pytest.mark.integration
class TestEndToEnd:
    """エンドツーエンドテスト（実際の環境が必要）"""

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not Path("/Users/admin/.local/bin/codex").exists(),
        reason="Codex MCPが必要"
    )
    async def test_real_consultation(self):
        """実際の協議システムのテスト"""
        system = LiveConsultationSystem()

        task = LiveTask(
            id="e2e_test",
            type=TaskType.CODE_GENERATION,
            description="簡単なフィボナッチ数列生成関数"
        )

        # タイムアウトを設定して実行
        try:
            result = await asyncio.wait_for(
                system.process_live_task(task),
                timeout=10
            )

            assert result is not None
            assert result.confidence >= 0
            assert result.execution_time > 0

        except asyncio.TimeoutError:
            pytest.skip("協議システムがタイムアウトしました")


# テスト実行用のメイン関数
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

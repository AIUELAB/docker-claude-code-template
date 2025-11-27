"""
リソースモニターのテスト
"""

import pytest

from src.resource_monitor import (
    CrashRiskEvaluator,
    LoadAnalyzer,
    ResourceMonitor,
    WarningSystem,
)
from src.resource_monitor.monitor import ProcessInfo, SystemStatus


class TestResourceMonitor:
    """ResourceMonitorのテスト"""

    def test_init(self):
        """初期化テスト"""
        monitor = ResourceMonitor()
        assert monitor.project_root.exists()

    def test_get_system_status(self):
        """システム状態取得テスト"""
        monitor = ResourceMonitor()
        status = monitor.get_system_status()

        assert isinstance(status, SystemStatus)
        assert 0 <= status.cpu_percent <= 100
        assert 0 <= status.memory_percent <= 100
        assert status.memory_available_mb > 0
        assert status.memory_total_mb > 0
        assert 0 <= status.disk_percent <= 100
        assert status.process_count > 0
        assert status.timestamp > 0

    def test_get_project_processes(self):
        """プロジェクトプロセス取得テスト"""
        monitor = ResourceMonitor()
        processes = monitor.get_project_processes()

        assert isinstance(processes, list)
        for proc in processes:
            assert isinstance(proc, ProcessInfo)
            assert proc.pid > 0
            assert proc.cpu_percent >= 0
            assert proc.memory_percent >= 0
            assert proc.memory_mb >= 0

    def test_get_top_processes(self):
        """TOPプロセス取得テスト"""
        monitor = ResourceMonitor()
        top = monitor.get_top_processes(limit=5)

        assert isinstance(top, list)
        assert len(top) <= 5

        # メモリ使用率で降順ソートされているか確認
        for i in range(len(top) - 1):
            assert top[i].memory_percent >= top[i + 1].memory_percent


class TestLoadAnalyzer:
    """LoadAnalyzerのテスト"""

    def test_analyze(self):
        """負荷分析テスト"""
        monitor = ResourceMonitor()
        analyzer = LoadAnalyzer()

        status = monitor.get_system_status()
        processes = monitor.get_project_processes()

        analysis = analyzer.analyze(status, processes)

        assert analysis.total_cpu >= 0
        assert analysis.total_memory >= 0
        assert analysis.process_count >= 0
        assert isinstance(analysis.high_cpu_processes, list)
        assert isinstance(analysis.high_memory_processes, list)
        assert analysis.zombie_count >= 0


class TestCrashRiskEvaluator:
    """CrashRiskEvaluatorのテスト"""

    def test_evaluate(self):
        """リスク評価テスト"""
        monitor = ResourceMonitor()
        analyzer = LoadAnalyzer()
        evaluator = CrashRiskEvaluator()

        status = monitor.get_system_status()
        processes = monitor.get_project_processes()
        analysis = analyzer.analyze(status, processes)

        risk = evaluator.evaluate(status, analysis)

        assert 0 <= risk.risk_score <= 1.0
        assert risk.risk_level in ["safe", "caution", "warning", "critical"]
        assert isinstance(risk.reasons, list)
        assert isinstance(risk.recommendations, list)

    def test_risk_levels(self):
        """リスクレベル判定テスト"""
        evaluator = CrashRiskEvaluator()

        # モックデータ
        class MockStatus:
            cpu_percent = 50.0
            memory_percent = 50.0
            process_count = 30

        class MockAnalysis:
            total_cpu = 50.0
            total_memory = 50.0
            process_count = 30
            high_cpu_processes = []
            high_memory_processes = []
            zombie_count = 0

        status = MockStatus()
        analysis = MockAnalysis()

        risk = evaluator.evaluate(status, analysis)

        # 通常状態ならsafeまたはcaution
        assert risk.risk_level in ["safe", "caution"]


class TestWarningSystem:
    """WarningSystemのテスト"""

    def test_check_safety(self):
        """安全性チェックテスト"""
        monitor = ResourceMonitor()
        warning_system = WarningSystem()

        status = monitor.get_system_status()
        processes = monitor.get_project_processes()

        safety = warning_system.check_safety(status, processes)

        assert isinstance(safety.is_safe, bool)
        assert isinstance(safety.warnings, list)
        assert isinstance(safety.critical_issues, list)

    def test_get_optimization_recommendations(self):
        """最適化推奨取得テスト"""
        monitor = ResourceMonitor()
        warning_system = WarningSystem()

        status = monitor.get_system_status()
        processes = monitor.get_project_processes()

        recommendations = warning_system.get_optimization_recommendations(
            status, processes
        )

        assert isinstance(recommendations, list)
        assert len(recommendations) > 0

    def test_get_stoppable_processes(self):
        """停止推奨プロセス取得テスト"""
        monitor = ResourceMonitor()
        warning_system = WarningSystem()

        processes = monitor.get_project_processes()
        stoppable = warning_system.get_stoppable_processes(processes)

        assert isinstance(stoppable, list)
        for proc, reason in stoppable:
            assert isinstance(proc, ProcessInfo)
            assert isinstance(reason, str)
            assert len(reason) > 0


class TestIntegration:
    """統合テスト"""

    def test_full_workflow(self):
        """完全なワークフローテスト"""
        # 初期化
        monitor = ResourceMonitor()
        analyzer = LoadAnalyzer()
        evaluator = CrashRiskEvaluator()
        warning_system = WarningSystem()

        # データ取得
        status = monitor.get_system_status()
        processes = monitor.get_project_processes()

        # 分析
        analysis = analyzer.analyze(status, processes)
        risk = evaluator.evaluate(status, analysis)
        safety = warning_system.check_safety(status, processes)

        # 結果検証
        assert isinstance(status, SystemStatus)
        assert isinstance(processes, list)
        assert 0 <= risk.risk_score <= 1.0
        assert isinstance(safety.is_safe, bool)

        # 推奨事項取得
        recommendations = warning_system.get_optimization_recommendations(
            status, processes
        )
        assert len(recommendations) > 0

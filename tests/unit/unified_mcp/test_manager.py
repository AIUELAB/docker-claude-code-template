#!/usr/bin/env python3
"""
UnifiedMCPManager Test Suite

統合MCP管理システムのテスト
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, PropertyMock, patch

import pytest

from src.unified_mcp.manager import SystemHealth, UnifiedMCPManager
from src.unified_mcp.process_manager import ServiceInfo, ServiceStatus


@pytest.fixture
def temp_project_root():
    """一時プロジェクトルート"""
    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)
        (project_root / "logs").mkdir()
        yield str(project_root)


@pytest.fixture
def mock_managers():
    """モックされたマネージャー群"""
    with (
        patch("src.unified_mcp.manager.PortManager") as MockPortManager,
        patch("src.unified_mcp.manager.ProcessManager") as MockProcessManager,
        patch("src.unified_mcp.manager.ConfigManager") as MockConfigManager,
        patch("src.unified_mcp.manager.ProjectIsolator") as MockProjectIsolator,
        patch("src.unified_mcp.manager.PortConflictDetector") as MockConflictDetector,
        patch("src.unified_mcp.manager.ProcessProjectValidator") as MockValidator,
    ):
        # ConfigManagerのモック設定
        mock_config_instance = MockConfigManager.return_value
        mock_config_instance.load_config.return_value = MagicMock(
            project_name="test_project",
            mcp_servers={},
            global_env={},
        )

        yield {
            "port_manager": MockPortManager,
            "process_manager": MockProcessManager,
            "config_manager": MockConfigManager,
            "project_isolator": MockProjectIsolator,
            "conflict_detector": MockConflictDetector,
            "validator": MockValidator,
        }


@pytest.fixture
def manager(temp_project_root, mock_managers):
    """初期化済みUnifiedMCPManager"""
    return UnifiedMCPManager(temp_project_root)


class TestSystemHealth:
    """SystemHealth データクラステスト"""

    def test_health_creation(self):
        """ヘルス情報作成テスト"""
        health = SystemHealth(
            total_services=5,
            running_services=4,
            failed_services=1,
            port_conflicts=0,
            is_healthy=False,
            issues=["Service foo has failed"],
        )

        assert health.total_services == 5
        assert health.running_services == 4
        assert health.failed_services == 1
        assert health.port_conflicts == 0
        assert not health.is_healthy
        assert len(health.issues) == 1


class TestUnifiedMCPManager:
    """UnifiedMCPManager テスト"""

    def test_initialization(self, temp_project_root, mock_managers):
        """初期化テスト"""
        manager = UnifiedMCPManager(temp_project_root)

        # 各マネージャーが初期化されたことを確認
        assert mock_managers["port_manager"].called
        assert mock_managers["process_manager"].called
        assert mock_managers["config_manager"].called
        assert mock_managers["project_isolator"].called

        # プロジェクトルートが正しく設定されているか
        assert manager.project_root == Path(temp_project_root).resolve()

    def test_start_service_basic(self, manager):
        """基本的なサービス起動テスト"""
        # ConfigManagerのモック設定
        mock_server_config = MagicMock(
            name="test_service",
            enabled=True,
            port=8080,
            type="api_server",
            command=["python", "server.py"],
            env={},
            depends_on=[],
        )

        manager.config_manager.get_server_config.return_value = mock_server_config

        # ProcessValidatorのモック設定（検証成功）
        manager.process_validator.validate_port_ownership.return_value = (True, "", None)

        # ConflictDetectorのモック設定（競合なし）
        manager.conflict_detector.auto_resolve_conflict.return_value = (8080, "No conflict")

        # ProcessManagerのモック設定
        manager.process_manager.start_service.return_value = 12345
        manager.process_manager.get_service_info.return_value = ServiceInfo(
            name="test_service",
            service_type="api_server",
            pid=12345,
            port=8080,
            command="python server.py",
            working_dir=str(manager.project_root),
            log_file="logs/test_service.log",
            status=ServiceStatus.RUNNING.value,
            started_at="2025-01-01T00:00:00",
            project_root=str(manager.project_root),
        )

        # サービスを起動
        service_info = manager.start_service("test_service")

        # 検証
        assert service_info.name == "test_service"
        assert service_info.pid == 12345
        assert service_info.port == 8080
        assert manager.process_manager.start_service.called

    def test_start_service_disabled(self, manager):
        """無効なサービス起動テスト"""
        mock_server_config = MagicMock(
            name="test_service",
            enabled=False,  # 無効
        )

        manager.config_manager.get_server_config.return_value = mock_server_config

        with pytest.raises(ValueError, match="is disabled"):
            manager.start_service("test_service")

    def test_start_service_not_found(self, manager):
        """存在しないサービス起動テスト"""
        manager.config_manager.get_server_config.return_value = None

        with pytest.raises(ValueError, match="not found in config"):
            manager.start_service("nonexistent_service")

    def test_start_service_with_port_conflict_validation_failure(self, manager):
        """ポート競合検証失敗テスト"""
        mock_server_config = MagicMock(
            name="test_service",
            enabled=True,
            port=8080,
            type="api_server",
        )

        manager.config_manager.get_server_config.return_value = mock_server_config

        # 別プロジェクトがポートを占有
        mock_ownership = MagicMock(pid=99999, project_root="/other/project", cmdline="other_cmd", cwd="/other")
        manager.process_validator.validate_port_ownership.return_value = (
            False,
            "Port occupied by another project",
            mock_ownership,
        )

        # 代替ポート提案
        manager.port_manager.allocate_port_safe.return_value = 8081

        with pytest.raises(RuntimeError, match="別プロジェクトのプロセス"):
            manager.start_service("test_service")

    def test_stop_service(self, manager):
        """サービス停止テスト"""
        # ServiceInfoのモック
        mock_service_info = ServiceInfo(
            name="test_service",
            service_type="api_server",
            pid=12345,
            port=8080,
            command="python server.py",
            working_dir=str(manager.project_root),
            log_file="logs/test_service.log",
            status=ServiceStatus.RUNNING.value,
            started_at="2025-01-01T00:00:00",
            project_root=str(manager.project_root),
        )

        manager.process_manager.get_service_info.return_value = mock_service_info
        manager.process_manager.stop_service.return_value = True

        # サービス停止
        manager.stop_service("test_service")

        # 検証
        assert manager.process_manager.stop_service.called
        manager.port_manager.release_port.assert_called_with(8080)

    def test_stop_all_services(self, manager):
        """全サービス停止テスト"""
        mock_services = [
            ServiceInfo(
                name="service1",
                service_type="api_server",
                pid=111,
                port=8001,
                command="cmd1",
                working_dir=str(manager.project_root),
                log_file="logs/s1.log",
                status=ServiceStatus.RUNNING.value,
                started_at="2025-01-01",
                project_root=str(manager.project_root),
            ),
            ServiceInfo(
                name="service2",
                service_type="dashboard",
                pid=222,
                port=8002,
                command="cmd2",
                working_dir=str(manager.project_root),
                log_file="logs/s2.log",
                status=ServiceStatus.RUNNING.value,
                started_at="2025-01-01",
                project_root=str(manager.project_root),
            ),
        ]

        manager.process_manager.list_services.return_value = mock_services
        manager.process_manager.get_service_info.side_effect = mock_services
        manager.process_manager.stop_service.return_value = True

        # 全サービス停止
        manager.stop_all_services()

        # 2回呼ばれたことを確認
        assert manager.process_manager.stop_service.call_count == 2

    def test_restart_service(self, manager):
        """サービス再起動テスト"""
        manager.stop_service = MagicMock()
        manager.start_service = MagicMock()

        manager.restart_service("test_service")

        # stop → start の順で呼ばれる
        manager.stop_service.assert_called_with("test_service")
        manager.start_service.assert_called_with("test_service")

    def test_get_service_status(self, manager):
        """サービス状態取得テスト"""
        # Config設定
        mock_config = MagicMock(
            health_check={
                "method": "http",
                "url": "http://localhost:8080/health",
                "timeout": 5,
            }
        )
        type(manager.config).mcp_servers = PropertyMock(return_value={"test_service": mock_config})

        manager.process_manager.get_service_status.return_value = ServiceStatus.RUNNING

        status = manager.get_service_status("test_service")

        assert status == ServiceStatus.RUNNING
        assert manager.process_manager.get_service_status.called

    def test_list_services(self, manager):
        """サービス一覧取得テスト"""
        # PIDディレクトリにモックファイル
        mock_pid_dir = MagicMock()
        mock_pid_dir.glob.return_value = [
            MagicMock(stem="service1"),
            MagicMock(stem="service2"),
        ]
        manager.process_manager.pid_dir = mock_pid_dir

        # ServiceInfo返却
        mock_info1 = ServiceInfo(
            name="service1",
            service_type="api_server",
            pid=111,
            port=8001,
            command="cmd1",
            working_dir=str(manager.project_root),
            log_file="logs/s1.log",
            status=ServiceStatus.RUNNING.value,
            started_at="2025-01-01",
            project_root=str(manager.project_root),
        )
        mock_info2 = ServiceInfo(
            name="service2",
            service_type="dashboard",
            pid=222,
            port=8002,
            command="cmd2",
            working_dir=str(manager.project_root),
            log_file="logs/s2.log",
            status=ServiceStatus.RUNNING.value,
            started_at="2025-01-01",
            project_root=str(manager.project_root),
        )

        manager.process_manager.get_service_info.side_effect = [mock_info1, mock_info2]
        manager.process_manager.get_service_status.return_value = ServiceStatus.RUNNING
        type(manager.config).mcp_servers = PropertyMock(return_value={})

        services = manager.list_services()

        assert len(services) == 2
        assert services[0].name == "service1"
        assert services[1].name == "service2"

    def test_get_system_health_healthy(self, manager):
        """システムヘルス取得テスト（正常）"""
        mock_services = [
            ServiceInfo(
                name="service1",
                service_type="api_server",
                pid=111,
                port=8001,
                command="cmd1",
                working_dir=str(manager.project_root),
                log_file="logs/s1.log",
                status=ServiceStatus.RUNNING.value,
                started_at="2025-01-01",
                project_root=str(manager.project_root),
            ),
        ]

        manager.list_services = MagicMock(return_value=mock_services)
        manager.port_manager.detect_conflicts.return_value = []

        health = manager.get_system_health()

        assert health.total_services == 1
        assert health.running_services == 1
        assert health.failed_services == 0
        assert health.port_conflicts == 0
        assert health.is_healthy

    def test_get_system_health_with_failures(self, manager):
        """システムヘルス取得テスト（失敗あり）"""
        mock_services = [
            ServiceInfo(
                name="service1",
                service_type="api_server",
                pid=111,
                port=8001,
                command="cmd1",
                working_dir=str(manager.project_root),
                log_file="logs/s1.log",
                status=ServiceStatus.RUNNING.value,
                started_at="2025-01-01",
                project_root=str(manager.project_root),
            ),
            ServiceInfo(
                name="service2",
                service_type="dashboard",
                pid=None,
                port=8002,
                command="cmd2",
                working_dir=str(manager.project_root),
                log_file="logs/s2.log",
                status=ServiceStatus.FAILED.value,
                started_at="2025-01-01",
                project_root=str(manager.project_root),
            ),
        ]

        manager.list_services = MagicMock(return_value=mock_services)
        manager.port_manager.detect_conflicts.return_value = [
            {"message": "Port 8080 conflict"}
        ]

        health = manager.get_system_health()

        assert health.total_services == 2
        assert health.running_services == 1
        assert health.failed_services == 1
        assert health.port_conflicts == 1
        assert not health.is_healthy
        assert len(health.issues) == 2  # 1 conflict + 1 failed service

    def test_cleanup(self, manager):
        """クリーンアップテスト"""
        manager.process_manager.cleanup_dead_services = MagicMock()
        manager.port_manager.cleanup_stale_allocations = MagicMock()
        manager._sync_pid_files_with_registry = MagicMock()

        manager.cleanup()

        assert manager.process_manager.cleanup_dead_services.called
        assert manager.port_manager.cleanup_stale_allocations.called
        assert manager._sync_pid_files_with_registry.called

    def test_force_cleanup(self, manager):
        """強制クリーンアップテスト"""
        manager.port_manager.force_cleanup_dead_processes.return_value = 5
        manager.process_manager.cleanup_dead_services = MagicMock()

        manager.force_cleanup()

        assert manager.port_manager.force_cleanup_dead_processes.called
        assert manager.process_manager.cleanup_dead_services.called

    def test_start_all_services_with_dependencies(self, manager):
        """依存関係を持つサービス群の起動テスト"""
        # 依存関係: service2 → service1
        server1 = MagicMock()
        server1.name = "service1"
        server1.depends_on = []

        server2 = MagicMock()
        server2.name = "service2"
        server2.depends_on = ["service1"]

        mock_servers = [server1, server2]

        manager.config_manager.get_auto_start_servers.return_value = mock_servers
        manager.start_service = MagicMock()

        manager.start_all_services()

        # service1が先に起動されることを確認
        calls = manager.start_service.call_args_list
        assert len(calls) == 2
        assert calls[0][0][0] == "service1"
        assert calls[1][0][0] == "service2"

    def test_start_all_services_circular_dependency(self, manager):
        """循環依存検出テスト"""
        # 循環依存: service1 → service2 → service1
        server1 = MagicMock()
        server1.name = "service1"
        server1.depends_on = ["service2"]

        server2 = MagicMock()
        server2.name = "service2"
        server2.depends_on = ["service1"]

        mock_servers = [server1, server2]

        manager.config_manager.get_auto_start_servers.return_value = mock_servers
        manager.start_service = MagicMock()

        # 循環依存があっても例外は発生しない（ログ警告のみ）
        manager.start_all_services()

        # どちらも起動されない
        assert manager.start_service.call_count == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

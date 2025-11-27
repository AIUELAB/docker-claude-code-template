#!/usr/bin/env python3
"""
ProcessManager Test Suite

統合MCPプロセス管理システムのテスト
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

import pytest

from src.unified_mcp.process_manager import (
    ProcessManager,
    ServiceInfo,
    ServiceStatus,
)


@pytest.fixture
def temp_project_root():
    """一時プロジェクトルート"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def process_manager(temp_project_root):
    """初期化済みProcessManager"""
    return ProcessManager(temp_project_root)


class TestServiceStatus:
    """ServiceStatus Enumテスト"""

    def test_status_values(self):
        """ステータス値テスト"""
        assert ServiceStatus.STOPPED.value == "stopped"
        assert ServiceStatus.STARTING.value == "starting"
        assert ServiceStatus.RUNNING.value == "running"
        assert ServiceStatus.STOPPING.value == "stopping"
        assert ServiceStatus.FAILED.value == "failed"
        assert ServiceStatus.UNKNOWN.value == "unknown"


class TestServiceInfo:
    """ServiceInfo データクラステスト"""

    def test_service_info_creation(self):
        """サービス情報作成テスト"""
        info = ServiceInfo(
            name="test_service",
            service_type="api_server",
            pid=12345,
            port=8080,
            command="python server.py",
            working_dir="/path/to/project",
            log_file="/path/to/logs/service.log",
            status=ServiceStatus.RUNNING.value,
            started_at="2025-01-01T00:00:00",
            project_root="/path/to/project",
        )

        assert info.name == "test_service"
        assert info.service_type == "api_server"
        assert info.pid == 12345
        assert info.port == 8080
        assert info.status == ServiceStatus.RUNNING.value


class TestProcessManager:
    """ProcessManager テスト"""

    def test_initialization(self, temp_project_root):
        """初期化テスト"""
        manager = ProcessManager(temp_project_root)

        assert manager.project_root == Path(temp_project_root).resolve()
        assert manager.pid_dir.exists()
        assert manager.pid_dir.name == ".mcp_pids"

    def test_get_pid_file(self, process_manager):
        """PIDファイルパス取得テスト"""
        pid_file = process_manager._get_pid_file("test_service")

        assert pid_file.name == "test_service.pid"
        assert pid_file.parent == process_manager.pid_dir

    def test_get_info_file(self, process_manager):
        """サービス情報ファイルパス取得テスト"""
        info_file = process_manager._get_info_file("test_service")

        assert info_file.name == "test_service.json"
        assert info_file.parent == process_manager.pid_dir

    @patch("src.unified_mcp.process_manager.psutil.Process")
    def test_is_process_running_true(self, mock_process_class, process_manager):
        """プロセス実行中判定テスト（実行中）"""
        mock_process = MagicMock()
        mock_process.is_running.return_value = True
        mock_process.status.return_value = "running"
        mock_process_class.return_value = mock_process

        assert process_manager.is_process_running(12345)

    @patch("src.unified_mcp.process_manager.psutil.Process")
    def test_is_process_running_zombie(self, mock_process_class, process_manager):
        """プロセス実行中判定テスト（ゾンビ）"""
        mock_process = MagicMock()
        mock_process.is_running.return_value = True
        mock_process.status.return_value = "zombie"
        mock_process_class.return_value = mock_process

        assert not process_manager.is_process_running(12345)

    @patch("src.unified_mcp.process_manager.psutil.Process")
    def test_is_process_running_not_found(self, mock_process_class, process_manager):
        """プロセス実行中判定テスト（存在しない）"""
        import psutil

        mock_process_class.side_effect = psutil.NoSuchProcess(12345)

        assert not process_manager.is_process_running(12345)

    @patch("src.unified_mcp.process_manager.socket.create_connection")
    def test_check_port_listening_true(self, mock_socket, process_manager):
        """ポートリスニング確認テスト（成功）"""
        mock_socket.return_value.__enter__ = MagicMock()
        mock_socket.return_value.__exit__ = MagicMock()

        assert process_manager.check_port_listening(8080)

    @patch("src.unified_mcp.process_manager.socket.create_connection")
    def test_check_port_listening_false(self, mock_socket, process_manager):
        """ポートリスニング確認テスト（失敗）"""
        mock_socket.side_effect = ConnectionRefusedError()

        assert not process_manager.check_port_listening(8080)

    @patch("src.unified_mcp.process_manager.urllib.request.urlopen")
    def test_check_http_health_success(self, mock_urlopen, process_manager):
        """HTTPヘルスチェックテスト（成功）"""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_urlopen.return_value.__enter__.return_value = mock_response

        assert process_manager.check_http_health("http://localhost:8080/health")

    @patch("src.unified_mcp.process_manager.urllib.request.urlopen")
    def test_check_http_health_failure(self, mock_urlopen, process_manager):
        """HTTPヘルスチェックテスト（失敗）"""
        mock_urlopen.side_effect = Exception("Connection error")

        assert not process_manager.check_http_health("http://localhost:8080/health")

    def test_get_service_status_stopped(self, process_manager):
        """サービス状態取得テスト（停止中）"""
        # PIDファイルが存在しない
        status = process_manager.get_service_status("test_service")

        assert status == ServiceStatus.STOPPED

    def test_get_service_status_with_http_health_check(self, process_manager):
        """サービス状態取得テスト（HTTPヘルスチェック）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        # HTTPヘルスチェック設定
        health_check = {
            "method": "http",
            "url": "http://localhost:8080/health",
            "timeout": 2.0,
        }

        with patch.object(process_manager, "check_http_health", return_value=True):
            status = process_manager.get_service_status("test_service", health_check)

        assert status == ServiceStatus.RUNNING

    def test_get_service_status_with_port_health_check(self, process_manager):
        """サービス状態取得テスト（ポートヘルスチェック）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        # ポートヘルスチェック設定
        health_check = {
            "method": "port",
            "port": 8080,
            "timeout": 2.0,
        }

        with patch.object(process_manager, "check_port_listening", return_value=True):
            status = process_manager.get_service_status("test_service", health_check)

        assert status == ServiceStatus.RUNNING

    @patch("src.unified_mcp.process_manager.psutil.Process")
    def test_get_service_status_pid_based(self, mock_process_class, process_manager):
        """サービス状態取得テスト（PIDベース）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        # プロセス実行中
        mock_process = MagicMock()
        mock_process.is_running.return_value = True
        mock_process.status.return_value = "running"
        mock_process_class.return_value = mock_process

        status = process_manager.get_service_status("test_service")

        assert status == ServiceStatus.RUNNING

    @patch("src.unified_mcp.process_manager.subprocess.Popen")
    def test_start_service_success(self, mock_popen, process_manager):
        """サービス起動テスト（成功）"""
        # モックプロセス
        mock_process = MagicMock()
        mock_process.pid = 12345
        mock_popen.return_value = mock_process

        pid = process_manager.start_service(
            service_name="test_service",
            command=["python", "server.py"],
            service_type="api_server",
            port=8080,
            log_file=None,
            env=None,
        )

        assert pid == 12345
        assert mock_popen.called

        # PIDファイルが作成されたことを確認
        pid_file = process_manager._get_pid_file("test_service")
        assert pid_file.exists()
        assert pid_file.read_text() == "12345"

        # サービス情報ファイルが作成されたことを確認
        info_file = process_manager._get_info_file("test_service")
        assert info_file.exists()

    @patch("src.unified_mcp.process_manager.subprocess.Popen")
    def test_start_service_already_running(self, mock_popen, process_manager):
        """サービス起動テスト（既に起動中）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        with patch.object(
            process_manager, "get_service_status", return_value=ServiceStatus.RUNNING
        ):
            with patch.object(process_manager, "get_service_pid", return_value=12345):
                pid = process_manager.start_service(
                    service_name="test_service",
                    command=["python", "server.py"],
                    service_type="api_server",
                )

        assert pid == 12345
        # Popenは呼ばれない
        assert not mock_popen.called

    @patch("src.unified_mcp.process_manager.psutil.Process")
    def test_stop_service_success(self, mock_process_class, process_manager):
        """サービス停止テスト（成功）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        info_file = process_manager._get_info_file("test_service")
        info_file.write_text('{"name": "test_service"}')

        # モックプロセス
        mock_process = MagicMock()
        mock_process_class.return_value = mock_process

        with patch.object(process_manager, "get_service_pid", return_value=12345):
            success = process_manager.stop_service("test_service")

        assert success
        assert mock_process.terminate.called
        # PIDファイルが削除されたことを確認
        assert not pid_file.exists()
        assert not info_file.exists()

    def test_stop_service_not_running(self, process_manager):
        """サービス停止テスト（実行中でない）"""
        with patch.object(process_manager, "get_service_pid", return_value=None):
            success = process_manager.stop_service("test_service")

        assert success

    @patch("src.unified_mcp.process_manager.psutil.Process")
    def test_stop_service_timeout_kill(self, mock_process_class, process_manager):
        """サービス停止テスト（タイムアウト→KILL）"""
        import psutil

        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        # モックプロセス
        mock_process = MagicMock()
        mock_process.wait.side_effect = [psutil.TimeoutExpired(10), None]
        mock_process_class.return_value = mock_process

        with patch.object(process_manager, "get_service_pid", return_value=12345):
            success = process_manager.stop_service("test_service", timeout=1)

        assert success
        assert mock_process.terminate.called
        assert mock_process.kill.called

    def test_get_service_pid_exists(self, process_manager):
        """サービスPID取得テスト（存在）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        with patch.object(process_manager, "is_process_running", return_value=True):
            pid = process_manager.get_service_pid("test_service")

        assert pid == 12345

    def test_get_service_pid_not_exists(self, process_manager):
        """サービスPID取得テスト（存在しない）"""
        pid = process_manager.get_service_pid("test_service")

        assert pid is None

    def test_get_service_pid_dead_process(self, process_manager):
        """サービスPID取得テスト（プロセス死亡）"""
        # PIDファイル作成
        pid_file = process_manager._get_pid_file("test_service")
        pid_file.write_text("12345")

        with patch.object(process_manager, "is_process_running", return_value=False):
            pid = process_manager.get_service_pid("test_service")

        assert pid is None

    def test_get_service_info_exists(self, process_manager):
        """サービス情報取得テスト（存在）"""
        import json

        # サービス情報ファイル作成
        info_file = process_manager._get_info_file("test_service")
        info_data = {
            "name": "test_service",
            "service_type": "api_server",
            "pid": 12345,
            "port": 8080,
            "command": "python server.py",
            "working_dir": str(process_manager.project_root),
            "log_file": "logs/test.log",
            "status": ServiceStatus.RUNNING.value,
            "started_at": "2025-01-01T00:00:00",
            "project_root": str(process_manager.project_root),
        }
        info_file.write_text(json.dumps(info_data))

        info = process_manager.get_service_info("test_service")

        assert info is not None
        assert info.name == "test_service"
        assert info.pid == 12345
        assert info.port == 8080

    def test_get_service_info_not_exists(self, process_manager):
        """サービス情報取得テスト（存在しない）"""
        info = process_manager.get_service_info("test_service")

        assert info is None

    def test_list_services(self, process_manager):
        """サービス一覧取得テスト"""
        import json

        # 2つのサービス情報ファイル作成
        for i in range(1, 3):
            info_file = process_manager._get_info_file(f"service{i}")
            info_data = {
                "name": f"service{i}",
                "service_type": "api_server",
                "pid": 12340 + i,
                "port": 8000 + i,
                "command": "python server.py",
                "working_dir": str(process_manager.project_root),
                "log_file": f"logs/service{i}.log",
                "status": ServiceStatus.RUNNING.value,
                "started_at": "2025-01-01T00:00:00",
                "project_root": str(process_manager.project_root),
            }
            info_file.write_text(json.dumps(info_data))

        with patch.object(
            process_manager, "get_service_status", return_value=ServiceStatus.RUNNING
        ):
            services = process_manager.list_services()

        assert len(services) == 2
        assert services[0].name in ["service1", "service2"]

    def test_cleanup_dead_services(self, process_manager):
        """死んだサービスのクリーンアップテスト"""
        import json

        # 死んだサービスのファイル作成
        info_file = process_manager._get_info_file("dead_service")
        info_file.write_text(json.dumps({"name": "dead_service"}))

        with patch.object(
            process_manager, "get_service_status", return_value=ServiceStatus.FAILED
        ):
            process_manager.cleanup_dead_services()

        # ファイルが削除されたことを確認
        assert not info_file.exists()

    def test_pre_start_validation_already_running(self, process_manager):
        """起動前検証テスト（既に起動中）"""
        with patch.object(
            process_manager, "get_service_status", return_value=ServiceStatus.RUNNING
        ):
            with patch.object(process_manager, "get_service_pid", return_value=12345):
                success, message = process_manager.pre_start_validation("test_service")

        assert not success
        assert "already running" in message

    def test_pre_start_validation_success(self, process_manager):
        """起動前検証テスト（成功）"""
        with patch.object(
            process_manager, "get_service_status", return_value=ServiceStatus.STOPPED
        ):
            success, message = process_manager.pre_start_validation("test_service")

        assert success
        assert "passed" in message.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

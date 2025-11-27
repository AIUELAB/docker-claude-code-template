#!/usr/bin/env python3
"""
PortManager Test Suite

統合MCPポート管理システムのテスト
"""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.unified_mcp.port_manager import PortAllocation, PortManager


@pytest.fixture
def temp_project_root():
    """一時プロジェクトルート"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def temp_global_registry(tmp_path):
    """一時グローバルレジストリ"""
    registry_file = tmp_path / "port_registry.json"
    with patch.object(PortManager, "GLOBAL_PORT_REGISTRY", registry_file):
        yield registry_file


@pytest.fixture
def port_manager(temp_project_root, temp_global_registry):
    """初期化済みPortManager"""
    return PortManager(temp_project_root)


class TestPortAllocation:
    """PortAllocation データクラステスト"""

    def test_allocation_creation(self):
        """ポート割り当て情報作成テスト"""
        allocation = PortAllocation(
            port=8080,
            service_name="test_service",
            project_root="/path/to/project",
            process_id=12345,
            allocated_at="2025-01-01T00:00:00",
            is_active=True,
        )

        assert allocation.port == 8080
        assert allocation.service_name == "test_service"
        assert allocation.project_root == "/path/to/project"
        assert allocation.process_id == 12345
        assert allocation.is_active


class TestPortManager:
    """PortManager テスト"""

    def test_initialization(self, temp_project_root, temp_global_registry):
        """初期化テスト"""
        manager = PortManager(temp_project_root)

        assert manager.project_root == str(Path(temp_project_root).resolve())
        assert manager.GLOBAL_PORT_REGISTRY.exists()

    @patch("src.unified_mcp.port_manager.socket.socket")
    def test_is_port_available_true(self, mock_socket, port_manager):
        """ポート利用可能確認テスト（利用可能）"""
        mock_sock = MagicMock()
        mock_socket.return_value.__enter__.return_value = mock_sock

        assert port_manager.is_port_available(8080)
        mock_sock.bind.assert_called_with(("localhost", 8080))

    @patch("src.unified_mcp.port_manager.socket.socket")
    def test_is_port_available_false(self, mock_socket, port_manager):
        """ポート利用可能確認テスト（使用中）"""
        mock_sock = MagicMock()
        mock_sock.bind.side_effect = OSError("Address already in use")
        mock_socket.return_value.__enter__.return_value = mock_sock

        assert not port_manager.is_port_available(8080)

    @patch.object(PortManager, "is_port_available", return_value=True)
    def test_find_available_port_preferred(self, mock_available, port_manager):
        """利用可能ポート検索テスト（優先ポート）"""
        port = port_manager.find_available_port(
            service_type="api_server", preferred_port=8080
        )

        assert port == 8080

    @patch.object(PortManager, "is_port_available")
    def test_find_available_port_range(self, mock_available, port_manager):
        """利用可能ポート検索テスト（範囲から検索）"""
        # 8000は使用中、8001は利用可能
        mock_available.side_effect = [False, True]

        port = port_manager.find_available_port(service_type="api_server")

        # api_serverの範囲は8000-8099なので、8000→8001の順で試行される
        assert port == 8001

    @patch.object(PortManager, "is_port_available", return_value=False)
    def test_find_available_port_no_ports(self, mock_available, port_manager):
        """利用可能ポート検索テスト（ポート枯渇）"""
        with pytest.raises(RuntimeError, match="No available ports"):
            port_manager.find_available_port(service_type="api_server")

    def test_allocate_port_new(self, port_manager):
        """ポート割り当てテスト（新規）"""
        with patch.object(port_manager, "find_available_port", return_value=8080):
            port = port_manager.allocate_port(
                service_name="test_service",
                service_type="api_server",
                process_id=12345,
            )

        assert port == 8080

        # レジストリに保存されたことを確認
        registry = port_manager._load_registry()
        assert 8080 in registry
        assert registry[8080].service_name == "test_service"
        assert registry[8080].process_id == 12345

    def test_allocate_port_already_allocated(self, port_manager):
        """ポート割り当てテスト（既に割り当て済み）"""
        # 初回割り当て
        with patch.object(port_manager, "find_available_port", return_value=8080):
            port1 = port_manager.allocate_port(
                service_name="test_service", service_type="api_server"
            )

        # 2回目（同じサービス）
        port2 = port_manager.allocate_port(
            service_name="test_service", service_type="api_server"
        )

        assert port1 == port2 == 8080

    def test_release_port(self, port_manager):
        """ポート解放テスト"""
        # 割り当て
        with patch.object(port_manager, "find_available_port", return_value=8080):
            port_manager.allocate_port(service_name="test_service", service_type="api_server")

        # 解放
        port_manager.release_port(8080)

        # レジストリ確認
        registry = port_manager._load_registry()
        assert registry[8080].is_active is False

    def test_release_port_not_found(self, port_manager):
        """ポート解放テスト（存在しない）"""
        # 警告ログが出るが例外は発生しない
        port_manager.release_port(9999)

    def test_release_port_different_project(self, port_manager):
        """ポート解放テスト（別プロジェクト）"""
        # 別プロジェクトのポートを手動で登録
        registry = port_manager._load_registry()
        registry[8080] = PortAllocation(
            port=8080,
            service_name="other_service",
            project_root="/other/project",
            process_id=99999,
            allocated_at="2025-01-01",
            is_active=True,
        )
        port_manager._save_registry(registry)

        # 解放試行（失敗する）
        port_manager.release_port(8080)

        # レジストリ確認（is_activeが変わらない）
        registry = port_manager._load_registry()
        assert registry[8080].is_active is True

    def test_get_project_ports(self, port_manager):
        """プロジェクトポート一覧取得テスト"""
        # 2つのポートを割り当て
        with patch.object(port_manager, "find_available_port") as mock_find:
            mock_find.side_effect = [8080, 8081]
            port_manager.allocate_port("service1", "api_server")
            port_manager.allocate_port("service2", "api_server")

        ports = port_manager.get_project_ports()

        assert len(ports) == 2
        assert all(p.project_root == port_manager.project_root for p in ports)
        assert all(p.is_active for p in ports)

    @patch("src.unified_mcp.port_manager.os.kill")
    def test_cleanup_stale_allocations(self, mock_kill, port_manager):
        """無効な割り当てクリーンアップテスト"""
        # 生きているプロセス
        registry = {
            8080: PortAllocation(
                port=8080,
                service_name="alive_service",
                project_root=port_manager.project_root,
                process_id=12345,
                allocated_at="2025-01-01",
                is_active=True,
            ),
            8081: PortAllocation(
                port=8081,
                service_name="dead_service",
                project_root=port_manager.project_root,
                process_id=99999,
                allocated_at="2025-01-01",
                is_active=True,
            ),
        }
        port_manager._save_registry(registry)

        # 12345は生存、99999は死亡
        def kill_side_effect(pid, sig):
            if pid == 99999:
                raise OSError("No such process")

        mock_kill.side_effect = kill_side_effect

        # クリーンアップ実行
        port_manager.cleanup_stale_allocations()

        # レジストリ確認
        cleaned_registry = port_manager._load_registry()
        assert 8080 in cleaned_registry  # 生存プロセス
        assert 8081 not in cleaned_registry  # 死亡プロセスは削除

    @patch("src.unified_mcp.port_manager.os.kill")
    @patch.object(PortManager, "is_port_available")
    def test_force_cleanup_dead_processes(self, mock_available, mock_kill, port_manager):
        """強制クリーンアップテスト"""
        # 死んだプロセスのポートを登録
        registry = {
            8080: PortAllocation(
                port=8080,
                service_name="dead_service",
                project_root=port_manager.project_root,
                process_id=99999,
                allocated_at="2025-01-01",
                is_active=True,
            ),
        }
        port_manager._save_registry(registry)

        # プロセス死亡
        mock_kill.side_effect = OSError("No such process")
        mock_available.return_value = True  # ポートは解放済み

        # 強制クリーンアップ
        removed_count = port_manager.force_cleanup_dead_processes()

        assert removed_count == 1
        # レジストリから削除されたことを確認
        cleaned_registry = port_manager._load_registry()
        assert 8080 not in cleaned_registry

    @patch.object(PortManager, "is_port_available")
    def test_detect_conflicts_unregistered_usage(self, mock_available, port_manager):
        """ポート競合検出テスト（未登録使用）"""
        # ポート8080が使用中だがis_active=False
        registry = {
            8080: PortAllocation(
                port=8080,
                service_name="service",
                project_root=port_manager.project_root,
                process_id=None,
                allocated_at="2025-01-01",
                is_active=False,
            ),
        }
        port_manager._save_registry(registry)

        # ポート8080は実際には使用中
        mock_available.return_value = False

        conflicts = port_manager.detect_conflicts()

        assert len(conflicts) == 1
        assert conflicts[0]["type"] == "unregistered_usage"
        assert conflicts[0]["port"] == 8080

    @patch.object(PortManager, "is_port_available", return_value=True)
    @patch("src.unified_mcp.port_manager.os.kill")
    def test_verify_port_exclusive_available(self, mock_kill, mock_available, port_manager):
        """ポート排他性検証テスト（利用可能）"""
        assert port_manager.verify_port_exclusive(8080)

    @patch.object(PortManager, "is_port_available", return_value=False)
    def test_verify_port_exclusive_not_available(self, mock_available, port_manager):
        """ポート排他性検証テスト（使用中）"""
        assert not port_manager.verify_port_exclusive(8080)

    @patch.object(PortManager, "is_port_available", return_value=True)
    @patch("src.unified_mcp.port_manager.os.kill")
    def test_verify_port_exclusive_same_service(self, mock_kill, mock_available, port_manager):
        """ポート排他性検証テスト（同一サービス）"""
        # 同一プロジェクト・同一サービスのポートを登録
        registry = {
            8080: PortAllocation(
                port=8080,
                service_name="test_service",
                project_root=port_manager.project_root,
                process_id=12345,
                allocated_at="2025-01-01",
                is_active=True,
            ),
        }
        port_manager._save_registry(registry)

        # プロセスは生存
        mock_kill.return_value = None

        # 同一サービスなら排他的に利用可能
        assert port_manager.verify_port_exclusive(8080)

    @patch.object(PortManager, "verify_port_exclusive")
    @patch.object(PortManager, "release_port")
    def test_allocate_port_safe_success(self, mock_release, mock_verify, port_manager):
        """安全なポート割り当てテスト（成功）"""
        mock_verify.return_value = True

        port = port_manager.allocate_port_safe(
            service_name="test_service",
            service_type="api_server",
            preferred_port=8080,
        )

        assert port == 8080

    @patch.object(PortManager, "verify_port_exclusive")
    def test_allocate_port_safe_retry(self, mock_verify, port_manager):
        """安全なポート割り当てテスト（リトライ）"""
        # preferred_port=8080は失敗、8000は成功
        def verify_side_effect(port):
            if port == 8080:
                return False
            elif port == 8000:
                return True
            return False

        mock_verify.side_effect = verify_side_effect

        port = port_manager.allocate_port_safe(
            service_name="test_service",
            service_type="api_server",
            preferred_port=8080,
            max_retries=2,
        )

        # preferred_port 8080が失敗したので、api_server範囲の最初の8000が割り当てられる
        assert port == 8000

    @patch.object(PortManager, "verify_port_exclusive", return_value=False)
    def test_allocate_port_safe_failure(self, mock_verify, port_manager):
        """安全なポート割り当てテスト（失敗）"""
        with pytest.raises(RuntimeError, match="Failed to allocate port"):
            port_manager.allocate_port_safe(
                service_name="test_service",
                service_type="api_server",
                max_retries=1,
            )

    @patch.object(PortManager, "verify_port_exclusive")
    def test_allocate_port_safe_reuse_existing(self, mock_verify, port_manager):
        """安全なポート割り当てテスト（既存ポート再利用）"""
        # 既存割り当てを作成
        registry = {
            8080: PortAllocation(
                port=8080,
                service_name="test_service",
                project_root=port_manager.project_root,
                process_id=12345,
                allocated_at="2025-01-01",
                is_active=True,
            ),
        }
        port_manager._save_registry(registry)

        # ポート検証は成功
        mock_verify.return_value = True

        port = port_manager.allocate_port_safe(
            service_name="test_service", service_type="api_server"
        )

        assert port == 8080
        # 既存ポートを再利用するので新規割り当ては不要

    @patch.object(PortManager, "verify_port_exclusive")
    def test_allocate_port_safe_fallback_to_custom_range(self, mock_verify, port_manager):
        """安全なポート割り当てテスト（カスタム範囲フォールバック）"""
        # api_server範囲（8000-8099）は全て使用不可
        # custom範囲（9000-9999）の9000は利用可能
        call_count = [0]

        def verify_side_effect(port):
            call_count[0] += 1
            # api_server範囲（8000-8099）は全て失敗、custom範囲（9000）は成功
            if port >= 9000:
                return True
            return False

        mock_verify.side_effect = verify_side_effect

        port = port_manager.allocate_port_safe(
            service_name="test_service",
            service_type="api_server",
            max_retries=3,
        )

        # custom範囲の最初のポート9000が割り当てられる
        assert port == 9000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

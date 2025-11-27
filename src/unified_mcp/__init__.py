"""
統合MCP管理システム (Unified MCP Management System)

プロジェクト内の全てのMCPサーバー、プロセス、ポート、設定を統一的に管理するシステム。

主要クラス:
- UnifiedMCPManager: メイン管理クラス
- PortManager: ポート割り当てと競合検出
- ProcessManager: プロセスライフサイクル管理
- ConfigManager: 設定の統一管理
- ProjectIsolator: プロジェクト間分離

使用例:
    >>> from unified_mcp import UnifiedMCPManager
    >>> manager = UnifiedMCPManager("/path/to/project")
    >>> manager.start_all_services()
    >>> manager.print_status()
    >>> manager.stop_all_services()
"""

from .config_manager import ConfigManager, MCPServerConfig, ProjectConfig
from .manager import SystemHealth, UnifiedMCPManager
from .port_manager import PortAllocation, PortManager
from .process_manager import ProcessManager, ServiceInfo, ServiceStatus
from .project_isolator import ProjectIdentity, ProjectIsolator

__all__ = [
    "ConfigManager",
    "MCPServerConfig",
    # データクラス
    "PortAllocation",
    # サブマネージャー
    "PortManager",
    "ProcessManager",
    "ProjectConfig",
    "ProjectIdentity",
    "ProjectIsolator",
    "ServiceInfo",
    "ServiceStatus",
    "SystemHealth",
    # メインクラス
    "UnifiedMCPManager",
]

__version__ = "1.0.0"

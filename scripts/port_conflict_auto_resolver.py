#!/usr/bin/env python3
"""
ポート競合自動解決システム
Port Conflict Auto-Resolver

起動時フック用の高速ポート競合検出・解決スクリプト
所要時間: <2秒（フック許容範囲内）
"""

import json
import logging
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.unified_mcp.config_manager import ConfigManager
from src.unified_mcp.port_conflict_detector import PortConflictDetector
from src.unified_mcp.port_manager import PortManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class PortConflictAutoResolver:
    """起動時ポート競合自動解決システム"""

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root).resolve()
        self.port_manager = PortManager(str(self.project_root))
        self.config_manager = ConfigManager(str(self.project_root))
        self.detector = PortConflictDetector(port_manager=self.port_manager)

    def quick_scan_and_resolve(self) -> dict:
        """
        高速スキャンと自動解決

        Returns:
            {
                "status": "success" | "warning" | "error",
                "conflicts_detected": int,
                "conflicts_resolved": int,
                "actions": [action_description],
                "updated_ports": {service_name: new_port}
            }
        """
        result = {
            "status": "success",
            "conflicts_detected": 0,
            "conflicts_resolved": 0,
            "actions": [],
            "updated_ports": {},
        }

        try:
            # 設定を読み込み
            self.config_manager.load_config()

            # auto_startサービスのポートをスキャン
            auto_start_servers = self.config_manager.get_auto_start_servers()

            # ポートが設定されているサービスのみチェック
            ports_to_check = {}
            for server in auto_start_servers:
                if server.port:
                    ports_to_check[server.name] = {
                        "port": server.port,
                        "type": server.type,
                    }

            if not ports_to_check:
                result["actions"].append("No ports to check (no auto-start services with ports)")
                logger.info("No ports to check")
                return result

            logger.info(f"Checking {len(ports_to_check)} ports for auto-start services")

            # ポート競合を検出
            conflicts_found = []
            for service_name, info in ports_to_check.items():
                port = info["port"]
                service_type = info["type"]

                # 現在のポート使用状況を取得
                port_usage = self.detector.scan_system_ports(port_range=(port, port))

                if port in port_usage:
                    # 競合を検出
                    conflict_process = port_usage[port]
                    logger.warning(
                        f"⚠️  Port {port} conflict: {service_name} → "
                        f"used by {conflict_process.name} (PID {conflict_process.pid})"
                    )

                    conflicts_found.append({
                        "service_name": service_name,
                        "port": port,
                        "type": service_type,
                        "conflict_process": conflict_process,
                    })

            result["conflicts_detected"] = len(conflicts_found)

            # 競合を自動解決
            for conflict in conflicts_found:
                service_name = conflict["service_name"]
                original_port = conflict["port"]
                service_type = conflict["type"]
                conflict_process = conflict["conflict_process"]

                try:
                    # 代替ポートを探索
                    alternative_port = self.detector.find_alternative_port(
                        service_type=service_type,
                        exclude_ports={original_port},
                    )

                    if alternative_port:
                        # 設定を更新
                        self.config_manager.update_server_port(service_name, alternative_port)

                        result["conflicts_resolved"] += 1
                        result["updated_ports"][service_name] = alternative_port

                        action_msg = (
                            f"✅ Auto-resolved: {service_name} "
                            f"{original_port} → {alternative_port} "
                            f"(conflicted with {conflict_process.name}, PID {conflict_process.pid})"
                        )
                        result["actions"].append(action_msg)
                        logger.info(action_msg)
                    else:
                        # 解決失敗
                        error_msg = (
                            f"❌ Failed to resolve: {service_name} "
                            f"(no available ports for type {service_type})"
                        )
                        result["actions"].append(error_msg)
                        result["status"] = "error"
                        logger.error(error_msg)

                except Exception as e:
                    error_msg = f"❌ Error resolving {service_name}: {e}"
                    result["actions"].append(error_msg)
                    result["status"] = "error"
                    logger.error(error_msg)

            # ステータス判定
            if result["conflicts_detected"] > 0 and result["conflicts_resolved"] < result["conflicts_detected"]:
                result["status"] = "warning"

        except Exception as e:
            result["status"] = "error"
            result["actions"].append(f"Fatal error: {e}")
            logger.exception("Fatal error in quick_scan_and_resolve")

        return result

    def cleanup_stale_registry(self) -> None:
        """停止したプロセスのレジストリをクリーンアップ"""
        logger.info("Cleaning up stale registry entries...")
        self.port_manager.cleanup_stale_allocations()
        logger.info("✨ Registry cleanup completed")


def main() -> int:
    """メイン処理"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Port Conflict Auto-Resolver for startup hooks"
    )
    parser.add_argument(
        "--project-root",
        default=str(Path(__file__).parent.parent),
        help="Project root directory",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output result as JSON",
    )
    parser.add_argument(
        "--cleanup-only",
        action="store_true",
        help="Only cleanup stale registry entries",
    )

    args = parser.parse_args()

    resolver = PortConflictAutoResolver(args.project_root)

    if args.cleanup_only:
        resolver.cleanup_stale_registry()
        return 0

    # 競合解決を実行
    result = resolver.quick_scan_and_resolve()

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        # 人間が読める形式で出力
        print("\n" + "=" * 70)
        print("🔍 Port Conflict Auto-Resolver")
        print("=" * 70)
        print(f"\nStatus: {result['status'].upper()}")
        print(f"Conflicts Detected: {result['conflicts_detected']}")
        print(f"Conflicts Resolved: {result['conflicts_resolved']}")

        if result["actions"]:
            print("\nActions:")
            for action in result["actions"]:
                print(f"  {action}")

        if result["updated_ports"]:
            print("\nUpdated Ports:")
            for service, port in result["updated_ports"].items():
                print(f"  {service}: {port}")

        print("=" * 70)

    # 終了コード
    if result["status"] == "success":
        return 0
    elif result["status"] == "warning":
        return 1
    else:
        return 2


if __name__ == "__main__":
    sys.exit(main())

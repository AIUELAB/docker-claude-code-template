#!/usr/bin/env python3
"""
ポート競合解決システム
Port Conflict Resolver

検出されたポート競合を自動的に解決
"""

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Resolution:
    """解決結果"""

    conflict_port: int
    action_taken: str  # "cleaned", "stopped", "reallocated", "manual_required"
    success: bool
    message: str
    details: dict | None = None


class ConflictResolver:
    """ポート競合解決システム"""

    def __init__(self, port_manager, port_conflict_detector, process_manager=None) -> None:
        """
        初期化

        Args:
            port_manager: PortManagerインスタンス
            port_conflict_detector: PortConflictDetectorインスタンス
            process_manager: ProcessManagerインスタンス（オプション）
        """
        self.port_manager = port_manager
        self.detector = port_conflict_detector
        self.process_manager = process_manager

    def auto_resolve_conflicts(self, dry_run: bool = False) -> list[Resolution]:
        """
        すべての競合を自動解決

        Args:
            dry_run: Trueの場合は実際の変更を行わず、提案のみ表示

        Returns:
            解決結果のリスト
        """
        conflicts = self.detector.detect_all_conflicts()

        if not conflicts:
            logger.info("No conflicts to resolve")
            return []

        logger.info(f"Resolving {len(conflicts)} conflicts (dry_run={dry_run})...")

        resolutions = []

        for conflict in conflicts:
            resolution = self._resolve_single_conflict(conflict, dry_run)
            resolutions.append(resolution)

        # 統計
        success_count = sum(1 for r in resolutions if r.success)
        logger.info(
            f"Resolution complete: {success_count}/{len(resolutions)} successful "
            f"(dry_run={dry_run})"
        )

        return resolutions

    def _resolve_single_conflict(self, conflict, dry_run: bool) -> Resolution:
        """
        単一の競合を解決

        Args:
            conflict: PortConflict
            dry_run: 実際の変更を行わないか

        Returns:
            解決結果
        """
        port = conflict.port
        conflict_type = conflict.conflict_type

        try:
            if conflict_type == "zombie":
                return self._resolve_zombie(conflict, dry_run)

            elif conflict_type == "inactive_but_in_use":
                return self._resolve_inactive_but_in_use(conflict, dry_run)

            elif conflict_type == "pid_mismatch":
                return self._resolve_pid_mismatch(conflict, dry_run)

            elif conflict_type == "duplicate_service":
                return self._resolve_duplicate_service(conflict, dry_run)

            elif conflict_type == "unregistered":
                return self._resolve_unregistered(conflict, dry_run)

            else:
                return Resolution(
                    conflict_port=port,
                    action_taken="manual_required",
                    success=False,
                    message=f"Unknown conflict type: {conflict_type}",
                )

        except Exception as e:
            logger.error(f"Failed to resolve conflict on port {port}: {e}")
            return Resolution(
                conflict_port=port,
                action_taken="error",
                success=False,
                message=f"Error during resolution: {e}",
            )

    def _resolve_zombie(self, conflict, dry_run: bool) -> Resolution:
        """Zombie割り当てを解決（レジストリから削除）"""
        port = conflict.port

        if dry_run:
            return Resolution(
                conflict_port=port,
                action_taken="cleaned",
                success=True,
                message=f"[DRY RUN] Would clean up zombie allocation on port {port}",
            )

        try:
            registry = self.port_manager._load_registry()

            if port in registry:
                del registry[port]
                self.port_manager._save_registry(registry)

                logger.info(f"Cleaned up zombie allocation on port {port}")
                return Resolution(
                    conflict_port=port,
                    action_taken="cleaned",
                    success=True,
                    message=f"Successfully cleaned up zombie allocation on port {port}",
                )
            else:
                return Resolution(
                    conflict_port=port,
                    action_taken="none",
                    success=True,
                    message=f"Port {port} not found in registry (already cleaned?)",
                )

        except Exception as e:
            return Resolution(
                conflict_port=port,
                action_taken="error",
                success=False,
                message=f"Failed to clean zombie: {e}",
            )

    def _resolve_inactive_but_in_use(self, conflict, dry_run: bool) -> Resolution:
        """非アクティブだが使用中の割り当てを解決（レジストリ更新）"""
        port = conflict.port
        process_info = conflict.process_info

        if dry_run:
            return Resolution(
                conflict_port=port,
                action_taken="updated",
                success=True,
                message=f"[DRY RUN] Would update registry for port {port} (PID: {process_info.pid})",
            )

        try:
            registry = self.port_manager._load_registry()

            if port in registry:
                alloc = registry[port]
                alloc.is_active = True
                alloc.process_id = process_info.pid
                registry[port] = alloc
                self.port_manager._save_registry(registry)

                logger.info(
                    f"Updated registry for port {port} (marked active, PID: {process_info.pid})"
                )
                return Resolution(
                    conflict_port=port,
                    action_taken="updated",
                    success=True,
                    message=f"Updated registry: port {port} marked active with PID {process_info.pid}",
                )
            else:
                # レジストリにない → 新規追加
                from datetime import datetime

                from .port_manager import PortAllocation

                alloc = PortAllocation(
                    port=port,
                    service_name=process_info.name,
                    project_root=self.port_manager.project_root,
                    process_id=process_info.pid,
                    allocated_at=datetime.now().isoformat(),
                    is_active=True,
                )
                registry[port] = alloc
                self.port_manager._save_registry(registry)

                logger.info(f"Added new registry entry for port {port}")
                return Resolution(
                    conflict_port=port,
                    action_taken="created",
                    success=True,
                    message=f"Created new registry entry for port {port}",
                )

        except Exception as e:
            return Resolution(
                conflict_port=port,
                action_taken="error",
                success=False,
                message=f"Failed to update registry: {e}",
            )

    def _resolve_pid_mismatch(self, conflict, dry_run: bool) -> Resolution:
        """PID不一致を解決（レジストリのPIDを更新）"""
        port = conflict.port
        process_info = conflict.process_info

        if dry_run:
            return Resolution(
                conflict_port=port,
                action_taken="updated",
                success=True,
                message=f"[DRY RUN] Would update PID for port {port} to {process_info.pid}",
            )

        try:
            registry = self.port_manager._load_registry()

            if port in registry:
                alloc = registry[port]
                old_pid = alloc.process_id
                alloc.process_id = process_info.pid
                registry[port] = alloc
                self.port_manager._save_registry(registry)

                logger.info(f"Updated PID for port {port}: {old_pid} -> {process_info.pid}")
                return Resolution(
                    conflict_port=port,
                    action_taken="updated",
                    success=True,
                    message=f"Updated PID for port {port}: {old_pid} -> {process_info.pid}",
                )
            else:
                return Resolution(
                    conflict_port=port,
                    action_taken="none",
                    success=False,
                    message=f"Port {port} not found in registry",
                )

        except Exception as e:
            return Resolution(
                conflict_port=port,
                action_taken="error",
                success=False,
                message=f"Failed to update PID: {e}",
            )

    def _resolve_duplicate_service(self, conflict, dry_run: bool) -> Resolution:
        """重複サービスを解決（古いインスタンスを停止）"""
        port = conflict.port

        if dry_run:
            return Resolution(
                conflict_port=port,
                action_taken="manual_required",
                success=False,
                message=f"[DRY RUN] Duplicate service detected on port {port} - manual intervention recommended",
            )

        # 重複サービスは手動介入を推奨
        return Resolution(
            conflict_port=port,
            action_taken="manual_required",
            success=False,
            message=f"Duplicate service on port {port} - please manually stop one instance",
            details={
                "suggestion": "Use `./scripts/mcp-admin.sh stop <service>` to stop duplicates"
            },
        )

    def _resolve_unregistered(self, conflict, dry_run: bool) -> Resolution:
        """未登録プロセスを解決（警告のみ、または必要に応じて停止）"""
        port = conflict.port
        process_info = conflict.process_info

        # MCP関連でない場合は無視
        if not process_info.is_mcp_related:
            return Resolution(
                conflict_port=port,
                action_taken="ignored",
                success=True,
                message=f"Port {port} used by non-MCP process ({process_info.name}), ignoring",
            )

        # MCP関連の場合は警告
        return Resolution(
            conflict_port=port,
            action_taken="manual_required",
            success=False,
            message=f"MCP-related process ({process_info.name}, PID: {process_info.pid}) using port {port} "
            f"without registry entry. Consider stopping it or adding to registry.",
            details={
                "process_name": process_info.name,
                "process_pid": process_info.pid,
                "cmdline": process_info.cmdline,
            },
        )

    def suggest_manual_fixes(self) -> list[str]:
        """
        自動解決不可能な競合に対する手動修復提案を生成

        Returns:
            提案リスト
        """
        conflicts = self.detector.detect_all_conflicts()

        suggestions = []

        for conflict in conflicts:
            if conflict.conflict_type in ["duplicate_service", "unregistered"]:
                suggestions.append(conflict.resolution_suggestion)

        return suggestions

    def generate_resolution_report(self, resolutions: list[Resolution]) -> str:
        """
        解決結果レポートを生成

        Args:
            resolutions: 解決結果リスト

        Returns:
            人間が読めるレポート
        """
        if not resolutions:
            return "No conflicts were resolved."

        report_lines = [
            "=" * 70,
            "🔧 Conflict Resolution Report",
            "=" * 70,
            f"\nTotal Resolutions: {len(resolutions)}\n",
        ]

        # 成功/失敗別に集計
        success_count = sum(1 for r in resolutions if r.success)
        failed_count = len(resolutions) - success_count

        report_lines.append(f"✅ Successful: {success_count}")
        report_lines.append(f"❌ Failed: {failed_count}\n")

        # アクション別に集計
        by_action = {}
        for resolution in resolutions:
            action = resolution.action_taken
            if action not in by_action:
                by_action[action] = []
            by_action[action].append(resolution)

        for action, action_resolutions in by_action.items():
            report_lines.append(f"\n{action.upper()} ({len(action_resolutions)} ports):")
            report_lines.append("-" * 70)

            for resolution in action_resolutions:
                status_icon = "✅" if resolution.success else "❌"
                report_lines.append(
                    f"  {status_icon} Port {resolution.conflict_port}: {resolution.message}"
                )

                if resolution.details:
                    for key, value in resolution.details.items():
                        report_lines.append(f"      {key}: {value}")

        report_lines.append("\n" + "=" * 70)
        return "\n".join(report_lines)

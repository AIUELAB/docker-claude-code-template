"""
警告システム

リソース使用状況に基づいて警告を発します。
"""

from dataclasses import dataclass
from typing import List, Tuple

from .monitor import ProcessInfo, SystemStatus


@dataclass
class SafetyCheck:
    """安全性チェック結果"""

    is_safe: bool
    warnings: List[str]
    critical_issues: List[str]


class WarningSystem:
    """警告システム"""

    # 閾値設定
    THRESHOLDS = {
        'cpu_percent': 80.0,
        'memory_percent': 85.0,
        'process_count': 50,
        'available_memory_mb': 500.0,  # 最小必要メモリ
    }

    # クリティカル閾値
    CRITICAL_THRESHOLDS = {
        'cpu_percent': 90.0,
        'memory_percent': 90.0,
        'process_count': 100,
        'available_memory_mb': 200.0,
    }

    def check_safety(
        self,
        system_status: SystemStatus,
        project_processes: List[ProcessInfo],
    ) -> SafetyCheck:
        """
        起動安全性チェック

        Args:
            system_status: システム状態
            project_processes: プロジェクト関連プロセス

        Returns:
            安全性チェック結果
        """
        warnings = []
        critical_issues = []
        is_safe = True

        # CPU使用率チェック
        if system_status.cpu_percent >= self.CRITICAL_THRESHOLDS['cpu_percent']:
            critical_issues.append(
                f"⛔ CPU使用率が危険域: {system_status.cpu_percent:.1f}% "
                f"(閾値: {self.CRITICAL_THRESHOLDS['cpu_percent']}%)"
            )
            is_safe = False
        elif system_status.cpu_percent >= self.THRESHOLDS['cpu_percent']:
            warnings.append(
                f"⚠️  CPU使用率が高い: {system_status.cpu_percent:.1f}% "
                f"(推奨: {self.THRESHOLDS['cpu_percent']}%未満)"
            )

        # メモリ使用率チェック
        if system_status.memory_percent >= self.CRITICAL_THRESHOLDS['memory_percent']:
            critical_issues.append(
                f"⛔ メモリ使用率が危険域: {system_status.memory_percent:.1f}% "
                f"(閾値: {self.CRITICAL_THRESHOLDS['memory_percent']}%)"
            )
            is_safe = False
        elif system_status.memory_percent >= self.THRESHOLDS['memory_percent']:
            warnings.append(
                f"⚠️  メモリ使用率が高い: {system_status.memory_percent:.1f}% "
                f"(推奨: {self.THRESHOLDS['memory_percent']}%未満)"
            )

        # 利用可能メモリチェック
        if system_status.memory_available_mb < self.CRITICAL_THRESHOLDS['available_memory_mb']:
            critical_issues.append(
                f"⛔ 利用可能メモリが不足: {system_status.memory_available_mb:.1f}MB "
                f"(最小必要: {self.CRITICAL_THRESHOLDS['available_memory_mb']}MB)"
            )
            is_safe = False
        elif system_status.memory_available_mb < self.THRESHOLDS['available_memory_mb']:
            warnings.append(
                f"⚠️  利用可能メモリが少ない: {system_status.memory_available_mb:.1f}MB "
                f"(推奨: {self.THRESHOLDS['available_memory_mb']}MB以上)"
            )

        # プロセス数チェック
        project_process_count = len(project_processes)
        if project_process_count >= self.CRITICAL_THRESHOLDS['process_count']:
            critical_issues.append(
                f"⛔ プロジェクトプロセス数が過剰: {project_process_count}個 "
                f"(閾値: {self.CRITICAL_THRESHOLDS['process_count']}個)"
            )
            is_safe = False
        elif project_process_count >= self.THRESHOLDS['process_count']:
            warnings.append(
                f"⚠️  プロジェクトプロセス数が多い: {project_process_count}個 "
                f"(推奨: {self.THRESHOLDS['process_count']}個未満)"
            )

        # ディスク使用率チェック（警告のみ）
        if system_status.disk_percent >= 95.0:
            warnings.append(
                f"⚠️  ディスク使用率が高い: {system_status.disk_percent:.1f}%"
            )

        return SafetyCheck(
            is_safe=is_safe,
            warnings=warnings,
            critical_issues=critical_issues,
        )

    def get_optimization_recommendations(
        self,
        system_status: SystemStatus,
        project_processes: List[ProcessInfo],
    ) -> List[str]:
        """
        最適化推奨アクションを取得

        Args:
            system_status: システム状態
            project_processes: プロジェクト関連プロセス

        Returns:
            推奨アクションのリスト
        """
        recommendations = []

        # 高負荷プロセスの特定
        high_cpu = [p for p in project_processes if p.cpu_percent > 50.0]
        high_memory = sorted(
            project_processes,
            key=lambda p: p.memory_percent,
            reverse=True,
        )[:5]

        if high_cpu:
            recommendations.append("🔧 高CPU使用プロセスの最適化:")
            for proc in high_cpu[:3]:
                recommendations.append(
                    f"  • {proc.name} (PID: {proc.pid}): CPU {proc.cpu_percent:.1f}%"
                )

        if system_status.memory_percent > self.THRESHOLDS['memory_percent']:
            recommendations.append("🧹 メモリ解放の推奨:")
            for proc in high_memory[:3]:
                if proc.memory_mb > 100:  # 100MB以上
                    recommendations.append(
                        f"  • {proc.name} (PID: {proc.pid}): {proc.memory_mb:.1f}MB"
                    )

        # ゾンビプロセスのクリーンアップ
        zombies = [p for p in project_processes if p.status == "zombie"]
        if zombies:
            recommendations.append("🧟 ゾンビプロセスのクリーンアップ:")
            for proc in zombies:
                recommendations.append(f"  • PID: {proc.pid}")

        # MCPサーバーの再起動推奨
        mcp_processes = [
            p for p in project_processes
            if "serena" in p.cmdline.lower() or "codex" in p.cmdline.lower()
        ]
        if any(p.memory_percent > 20.0 for p in mcp_processes):
            recommendations.append(
                "🔄 MCPサーバーの再起動を検討してください "
                "(長時間稼働によるメモリリーク可能性)"
            )

        # システム全体の推奨
        if system_status.cpu_percent > self.THRESHOLDS['cpu_percent']:
            recommendations.append(
                "💤 バックグラウンドアプリケーションを一時停止してください"
            )

        if system_status.memory_percent > self.THRESHOLDS['memory_percent']:
            recommendations.append(
                "🔄 システム再起動を検討してください（メモリ断片化解消）"
            )

        if not recommendations:
            recommendations.append("✅ システムは最適な状態です")

        return recommendations

    def get_stoppable_processes(
        self,
        project_processes: List[ProcessInfo],
    ) -> List[Tuple[ProcessInfo, str]]:
        """
        停止推奨プロセスのリストを取得

        Args:
            project_processes: プロジェクト関連プロセス

        Returns:
            (プロセス情報, 停止理由) のタプルリスト
        """
        stoppable = []

        for proc in project_processes:
            # ゾンビプロセス
            if proc.status == "zombie":
                stoppable.append((proc, "ゾンビプロセス"))
                continue

            # 高CPU使用（50%以上）
            if proc.cpu_percent > 50.0:
                stoppable.append((proc, f"高CPU使用 ({proc.cpu_percent:.1f}%)"))
                continue

            # 高メモリ使用（30%以上または500MB以上）
            if proc.memory_percent > 30.0 or proc.memory_mb > 500:
                stoppable.append(
                    (proc, f"高メモリ使用 ({proc.memory_mb:.1f}MB)")
                )
                continue

        # メモリ使用量でソート
        return sorted(stoppable, key=lambda x: x[0].memory_mb, reverse=True)

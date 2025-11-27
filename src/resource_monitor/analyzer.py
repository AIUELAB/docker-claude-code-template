"""
負荷分析システム

リソース使用状況を分析し、クラッシュリスクを評価します。
"""

from dataclasses import dataclass
from typing import List, Tuple

from .monitor import ProcessInfo, SystemStatus


@dataclass
class LoadAnalysis:
    """負荷分析結果"""

    total_cpu: float
    total_memory: float
    process_count: int
    high_cpu_processes: List[ProcessInfo]
    high_memory_processes: List[ProcessInfo]
    zombie_count: int


class LoadAnalyzer:
    """負荷分析システム"""

    # 高負荷の閾値
    HIGH_CPU_THRESHOLD = 50.0  # %
    HIGH_MEMORY_THRESHOLD = 30.0  # %

    def analyze(
        self,
        system_status: SystemStatus,
        project_processes: List[ProcessInfo],
    ) -> LoadAnalysis:
        """
        負荷分析を実行

        Args:
            system_status: システム状態
            project_processes: プロジェクト関連プロセス

        Returns:
            分析結果
        """
        # CPU使用率の合計
        total_cpu = sum(p.cpu_percent for p in project_processes)

        # メモリ使用率の合計
        total_memory = sum(p.memory_percent for p in project_processes)

        # 高CPU使用プロセス
        high_cpu = [
            p for p in project_processes
            if p.cpu_percent > self.HIGH_CPU_THRESHOLD
        ]

        # 高メモリ使用プロセス
        high_memory = [
            p for p in project_processes
            if p.memory_percent > self.HIGH_MEMORY_THRESHOLD
        ]

        # ゾンビプロセス数
        zombie_count = sum(
            1 for p in project_processes
            if p.status == psutil.STATUS_ZOMBIE
        )

        return LoadAnalysis(
            total_cpu=total_cpu,
            total_memory=total_memory,
            process_count=len(project_processes),
            high_cpu_processes=high_cpu,
            high_memory_processes=high_memory,
            zombie_count=zombie_count,
        )


@dataclass
class RiskEvaluation:
    """リスク評価結果"""

    risk_score: float  # 0.0-1.0
    risk_level: str  # "safe", "caution", "warning", "critical"
    reasons: List[str]
    recommendations: List[str]


class CrashRiskEvaluator:
    """クラッシュリスク評価システム"""

    # リスク評価の重み
    WEIGHT_CPU = 0.3
    WEIGHT_MEMORY = 0.4
    WEIGHT_PROCESS_COUNT = 0.2
    WEIGHT_HIGH_LOAD_PROCESSES = 0.1

    # 閾値
    CRITICAL_CPU = 90.0
    CRITICAL_MEMORY = 90.0
    CRITICAL_PROCESS_COUNT = 100

    WARNING_CPU = 80.0
    WARNING_MEMORY = 85.0
    WARNING_PROCESS_COUNT = 80

    CAUTION_CPU = 70.0
    CAUTION_MEMORY = 75.0
    CAUTION_PROCESS_COUNT = 60

    def evaluate(
        self,
        system_status: SystemStatus,
        load_analysis: LoadAnalysis,
    ) -> RiskEvaluation:
        """
        クラッシュリスクを評価

        Args:
            system_status: システム状態
            load_analysis: 負荷分析結果

        Returns:
            リスク評価結果
        """
        reasons = []
        recommendations = []

        # 1. CPU使用率スコア
        cpu_score = self._calculate_cpu_score(system_status.cpu_percent, reasons)

        # 2. メモリ使用率スコア
        memory_score = self._calculate_memory_score(system_status.memory_percent, reasons)

        # 3. プロセス数スコア
        process_score = self._calculate_process_score(system_status.process_count, reasons)

        # 4. 高負荷プロセススコア
        high_load_score = self._calculate_high_load_score(load_analysis, reasons)

        # 総合スコア計算
        risk_score = (
            cpu_score * self.WEIGHT_CPU +
            memory_score * self.WEIGHT_MEMORY +
            process_score * self.WEIGHT_PROCESS_COUNT +
            high_load_score * self.WEIGHT_HIGH_LOAD_PROCESSES
        )

        # リスクレベル判定
        if risk_score >= 0.9:
            risk_level = "critical"
        elif risk_score >= 0.7:
            risk_level = "warning"
        elif risk_score >= 0.5:
            risk_level = "caution"
        else:
            risk_level = "safe"

        # 推奨事項の生成
        self._generate_recommendations(
            system_status,
            load_analysis,
            risk_level,
            recommendations,
        )

        return RiskEvaluation(
            risk_score=risk_score,
            risk_level=risk_level,
            reasons=reasons,
            recommendations=recommendations,
        )

    def _calculate_cpu_score(self, cpu_percent: float, reasons: List[str]) -> float:
        """CPU使用率スコアを計算"""
        if cpu_percent >= self.CRITICAL_CPU:
            reasons.append(f"CPU使用率が危険域: {cpu_percent:.1f}%")
            return 1.0
        elif cpu_percent >= self.WARNING_CPU:
            reasons.append(f"CPU使用率が高い: {cpu_percent:.1f}%")
            return 0.8
        elif cpu_percent >= self.CAUTION_CPU:
            reasons.append(f"CPU使用率がやや高い: {cpu_percent:.1f}%")
            return 0.5
        return cpu_percent / 100.0

    def _calculate_memory_score(self, memory_percent: float, reasons: List[str]) -> float:
        """メモリ使用率スコアを計算"""
        if memory_percent >= self.CRITICAL_MEMORY:
            reasons.append(f"メモリ使用率が危険域: {memory_percent:.1f}%")
            return 1.0
        elif memory_percent >= self.WARNING_MEMORY:
            reasons.append(f"メモリ使用率が高い: {memory_percent:.1f}%")
            return 0.8
        elif memory_percent >= self.CAUTION_MEMORY:
            reasons.append(f"メモリ使用率がやや高い: {memory_percent:.1f}%")
            return 0.5
        return memory_percent / 100.0

    def _calculate_process_score(self, process_count: int, reasons: List[str]) -> float:
        """プロセス数スコアを計算"""
        if process_count >= self.CRITICAL_PROCESS_COUNT:
            reasons.append(f"プロセス数が危険域: {process_count}個")
            return 1.0
        elif process_count >= self.WARNING_PROCESS_COUNT:
            reasons.append(f"プロセス数が多い: {process_count}個")
            return 0.8
        elif process_count >= self.CAUTION_PROCESS_COUNT:
            reasons.append(f"プロセス数がやや多い: {process_count}個")
            return 0.5
        return process_count / 200.0  # 正規化

    def _calculate_high_load_score(
        self,
        load_analysis: LoadAnalysis,
        reasons: List[str],
    ) -> float:
        """高負荷プロセススコアを計算"""
        score = 0.0

        if load_analysis.high_cpu_processes:
            reasons.append(
                f"高CPU使用プロセス: {len(load_analysis.high_cpu_processes)}個"
            )
            score += 0.5

        if load_analysis.high_memory_processes:
            reasons.append(
                f"高メモリ使用プロセス: {len(load_analysis.high_memory_processes)}個"
            )
            score += 0.5

        if load_analysis.zombie_count > 0:
            reasons.append(f"ゾンビプロセス: {load_analysis.zombie_count}個")
            score += 0.3

        return min(score, 1.0)

    def _generate_recommendations(
        self,
        system_status: SystemStatus,
        load_analysis: LoadAnalysis,
        risk_level: str,
        recommendations: List[str],
    ):
        """推奨事項を生成"""
        if risk_level == "critical":
            recommendations.append("⛔ Cursorの起動を中止することを推奨します")
            recommendations.append("💾 作業中のデータを保存してください")

        if system_status.cpu_percent > self.WARNING_CPU:
            recommendations.append("🔄 高CPU使用プロセスを停止してください")

        if system_status.memory_percent > self.WARNING_MEMORY:
            recommendations.append("🧹 不要なアプリケーションを終了してメモリを解放してください")

        if load_analysis.high_cpu_processes:
            top_cpu = load_analysis.high_cpu_processes[0]
            recommendations.append(
                f"⚠️  高CPU使用プロセス: {top_cpu.name} (PID: {top_cpu.pid}, {top_cpu.cpu_percent:.1f}%)"
            )

        if load_analysis.high_memory_processes:
            top_mem = load_analysis.high_memory_processes[0]
            recommendations.append(
                f"⚠️  高メモリ使用プロセス: {top_mem.name} (PID: {top_mem.pid}, {top_mem.memory_mb:.1f}MB)"
            )

        if load_analysis.zombie_count > 0:
            recommendations.append("🧟 ゾンビプロセスをクリーンアップしてください")

        if risk_level == "safe":
            recommendations.append("✅ システムは正常です。Cursorを安全に起動できます")


# psutil のインポート（型チェック用）
import psutil

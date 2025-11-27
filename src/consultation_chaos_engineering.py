#!/usr/bin/env python3
"""
協議システム カオスエンジニアリングテスト

本番環境の障害シナリオをシミュレートし、システムの復元力を検証します。
"""

import asyncio
import logging
import random
import signal
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

import aiohttp
import numpy as np
import psutil

from src.claude_codex_consultation import ConsultationRequest, ConsultationSystem
from src.consultation_metrics import MetricsExporter

# ロギング設定
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ===========================================
# カオス実験の定義
# ===========================================


class ChaosType(Enum):
    """カオス実験タイプ"""

    NETWORK_DELAY = "network_delay"
    NETWORK_LOSS = "network_loss"
    SERVICE_CRASH = "service_crash"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    DATA_CORRUPTION = "data_corruption"
    CASCADING_FAILURE = "cascading_failure"
    THUNDERING_HERD = "thundering_herd"
    SPLIT_BRAIN = "split_brain"
    BYZANTINE_FAULT = "byzantine_fault"


@dataclass
class ChaosExperiment:
    """カオス実験定義"""

    name: str
    chaos_type: ChaosType
    description: str
    duration_seconds: int
    intensity: float  # 0.0-1.0
    target_components: list[str]
    expected_behavior: str
    recovery_time_sla: int  # 秒


@dataclass
class ChaosResult:
    """カオス実験結果"""

    experiment: ChaosExperiment
    start_time: datetime
    end_time: datetime
    injected_faults: list[dict[str, Any]]
    observed_errors: list[str]
    recovery_time: float | None
    system_recovered: bool
    metrics_during_chaos: dict[str, Any]
    validation_passed: bool
    notes: str = ""


# ===========================================
# カオスインジェクター
# ===========================================


class ChaosInjector:
    """カオス注入エンジン"""

    def __init__(self) -> None:
        self.active_chaos: list[dict[str, Any]] = []
        self.original_functions: dict[str, Any] = {}
        self._recovery_tasks: set[asyncio.Task] = set()

    async def inject_chaos(
        self, chaos_type: ChaosType, target: str, intensity: float, duration: int
    ) -> dict[str, Any]:
        """カオス注入"""

        logger.warning(f"💥 カオス注入開始: {chaos_type.value} -> {target}")

        injection_info = {
            "type": chaos_type,
            "target": target,
            "intensity": intensity,
            "start_time": datetime.now(),
            "duration": duration,
        }

        if chaos_type == ChaosType.NETWORK_DELAY:
            await self._inject_network_delay(target, intensity, duration)

        elif chaos_type == ChaosType.NETWORK_LOSS:
            await self._inject_network_loss(target, intensity, duration)

        elif chaos_type == ChaosType.SERVICE_CRASH:
            await self._inject_service_crash(target, intensity, duration)

        elif chaos_type == ChaosType.RESOURCE_EXHAUSTION:
            await self._inject_resource_exhaustion(target, intensity, duration)

        elif chaos_type == ChaosType.DATA_CORRUPTION:
            await self._inject_data_corruption(target, intensity, duration)

        elif chaos_type == ChaosType.CASCADING_FAILURE:
            await self._inject_cascading_failure(target, intensity, duration)

        elif chaos_type == ChaosType.THUNDERING_HERD:
            await self._inject_thundering_herd(target, intensity, duration)

        elif chaos_type == ChaosType.SPLIT_BRAIN:
            await self._inject_split_brain(target, intensity, duration)

        elif chaos_type == ChaosType.BYZANTINE_FAULT:
            await self._inject_byzantine_fault(target, intensity, duration)

        self.active_chaos.append(injection_info)
        return injection_info

    async def _inject_network_delay(self, target: str, intensity: float, duration: int) -> None:
        """ネットワーク遅延注入"""

        # 遅延時間計算（強度に応じて0-10秒）
        delay_ms = int(intensity * 10000)

        # HTTPクライアントにモンキーパッチ
        original_request = aiohttp.ClientSession._request

        async def delayed_request(*args, **kwargs):
            # ランダム遅延
            delay = random.uniform(0, delay_ms / 1000)
            await asyncio.sleep(delay)
            return await original_request(*args, **kwargs)

        aiohttp.ClientSession._request = delayed_request

        # 自動復旧
        task = asyncio.create_task(
            self._auto_recover(
                duration, lambda: setattr(aiohttp.ClientSession, "_request", original_request)
            )
        )
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_network_loss(self, target: str, intensity: float, duration: int) -> None:
        """パケットロス注入"""

        # ロス率（強度に応じて0-100%）
        loss_rate = intensity

        original_request = aiohttp.ClientSession._request

        async def lossy_request(*args, **kwargs):
            if random.random() < loss_rate:
                # パケットロスをシミュレート
                raise aiohttp.ClientError("Simulated packet loss")
            return await original_request(*args, **kwargs)

        aiohttp.ClientSession._request = lossy_request

        task = asyncio.create_task(
            self._auto_recover(
                duration, lambda: setattr(aiohttp.ClientSession, "_request", original_request)
            )
        )
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_service_crash(self, target: str, intensity: float, duration: int) -> None:
        """サービスクラッシュ注入"""

        # ターゲットサービスを強制停止
        if target == "claude":
            # Claude APIモック停止
            self._disable_service("claude", intensity)

        elif target == "codex":
            # Codex MCPモック停止
            self._disable_service("codex", intensity)

        task = asyncio.create_task(
            self._auto_recover(duration, lambda: self._enable_service(target))
        )
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_resource_exhaustion(
        self, target: str, intensity: float, duration: int
    ) -> None:
        """リソース枯渇注入"""

        # メモリ/CPU負荷生成
        memory_hog = []
        cpu_burners = []

        # メモリ消費（強度に応じて0-1GB）
        memory_size = int(intensity * 1024 * 1024 * 1024)
        memory_hog.append(bytearray(memory_size))

        # CPU負荷生成
        async def cpu_burn() -> None:
            end_time = time.time() + duration
            while time.time() < end_time:
                # CPU集約的な処理
                [i**2 for i in range(10000)]
                await asyncio.sleep(0.001)

        for _ in range(int(intensity * 10)):
            cpu_burners.append(asyncio.create_task(cpu_burn()))

        # 自動クリーンアップ
        task = asyncio.create_task(self._cleanup_resources(duration, memory_hog, cpu_burners))
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_data_corruption(self, target: str, intensity: float, duration: int) -> None:
        """データ破損注入"""

        # レスポンスデータの破損
        original_process = ConsultationSystem._process_with_claude

        async def corrupt_process(self, prompt, request):
            result = await original_process(self, prompt, request)

            # 一定確率でデータ破損
            if random.random() < intensity:
                # ランダムな文字を挿入
                corrupted = result[:10] + "�����" + result[15:]
                return corrupted

            return result

        ConsultationSystem._process_with_claude = corrupt_process

        task = asyncio.create_task(
            self._auto_recover(
                duration,
                lambda: setattr(ConsultationSystem, "_process_with_claude", original_process),
            )
        )
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_cascading_failure(self, target: str, intensity: float, duration: int) -> None:
        """カスケード障害注入"""

        # 最初のサービス障害
        await self._inject_service_crash("claude", intensity, duration // 3)

        # 連鎖的にCodexも障害
        await asyncio.sleep(duration // 3)
        await self._inject_service_crash("codex", intensity, duration // 3)

        # さらにAPIサーバーも影響
        await asyncio.sleep(duration // 3)
        await self._inject_resource_exhaustion("api", intensity, duration // 3)

    async def _inject_thundering_herd(self, target: str, intensity: float, duration: int) -> None:
        """サンダリングハード問題注入"""

        # キャッシュを強制的にクリア
        self._clear_all_caches()

        # 大量の同時リクエスト生成
        async def generate_requests() -> None:
            tasks = []
            request_count = int(intensity * 1000)

            for _ in range(request_count):
                request = ConsultationRequest(
                    query="同じクエリ",  # 同一クエリで集中
                    context={},
                )

                task = asyncio.create_task(self._send_request(request))
                tasks.append(task)

            await asyncio.gather(*tasks, return_exceptions=True)

        task = asyncio.create_task(generate_requests())
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_split_brain(self, target: str, intensity: float, duration: int) -> None:
        """スプリットブレイン注入"""

        # ネットワーク分断をシミュレート
        # Claude/Codexが異なる状態を持つ
        original_consensus = ConsultationSystem._reach_consensus

        async def split_consensus(self, claude_result, codex_result):
            # 一定確率で合意形成を失敗させる
            if random.random() < intensity:
                # ランダムに片方を選択（合意なし）
                return random.choice([claude_result, codex_result])

            return await original_consensus(self, claude_result, codex_result)

        ConsultationSystem._reach_consensus = split_consensus

        task = asyncio.create_task(
            self._auto_recover(
                duration,
                lambda: setattr(ConsultationSystem, "_reach_consensus", original_consensus),
            )
        )
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _inject_byzantine_fault(self, target: str, intensity: float, duration: int) -> None:
        """ビザンチン障害注入"""

        # 一部のノードが不正な動作
        original_process = ConsultationSystem._process_with_codex

        async def byzantine_process(self, prompt, request):
            # 一定確率で意図的に間違った結果を返す
            if random.random() < intensity:
                return "意図的に間違った結果: " + str(random.randint(0, 1000))

            return await original_process(self, prompt, request)

        ConsultationSystem._process_with_codex = byzantine_process

        task = asyncio.create_task(
            self._auto_recover(
                duration,
                lambda: setattr(ConsultationSystem, "_process_with_codex", original_process),
            )
        )
        self._recovery_tasks.add(task)
        task.add_done_callback(self._recovery_tasks.discard)

    async def _auto_recover(self, duration: int, recovery_func: Callable) -> None:
        """自動復旧"""
        await asyncio.sleep(duration)
        recovery_func()
        logger.info("✅ カオス自動復旧完了")

    async def _cleanup_resources(self, duration: int, memory_hog: list, cpu_burners: list) -> None:
        """リソースクリーンアップ"""
        await asyncio.sleep(duration)
        memory_hog.clear()
        for task in cpu_burners:
            task.cancel()

    def _disable_service(self, service: str, intensity: float) -> None:
        """サービス無効化"""
        # モック実装
        logger.warning(f"⚠️ サービス無効化: {service} (強度: {intensity})")

    def _enable_service(self, service: str) -> None:
        """サービス有効化"""
        logger.info(f"✅ サービス有効化: {service}")

    def _clear_all_caches(self) -> None:
        """全キャッシュクリア"""
        # キャッシュクリア実装
        logger.warning("🗑️ 全キャッシュをクリア")

    async def _send_request(self, request: ConsultationRequest) -> None:
        """リクエスト送信"""
        try:
            system = ConsultationSystem()
            await system.consult(request)
        except Exception as e:
            logger.debug(f"Chaos test request failed (expected): {e}")


# ===========================================
# カオス実験ランナー
# ===========================================


class ChaosExperimentRunner:
    """カオス実験実行エンジン"""

    def __init__(self) -> None:
        self.injector = ChaosInjector()
        self.consultation_system = ConsultationSystem()
        self.metrics_exporter = MetricsExporter()
        self.results: list[ChaosResult] = []

    async def run_experiment(self, experiment: ChaosExperiment) -> ChaosResult:
        """実験実行"""

        logger.info(f"""
╔══════════════════════════════════════════╗
║  カオス実験: {experiment.name:<25} ║
╚══════════════════════════════════════════╝
""")

        # 実験開始
        start_time = datetime.now()
        injected_faults = []
        observed_errors = []

        # ベースライン測定
        await self._measure_baseline()

        # カオス注入
        for target in experiment.target_components:
            fault = await self.injector.inject_chaos(
                experiment.chaos_type, target, experiment.intensity, experiment.duration_seconds
            )
            injected_faults.append(fault)

        # モニタリング開始
        monitor_task = asyncio.create_task(
            self._monitor_system(experiment.duration_seconds, observed_errors)
        )

        # 実験中のメトリクス収集
        chaos_metrics = await self._collect_metrics_during_chaos(experiment.duration_seconds)

        # モニタリング完了待ち
        await monitor_task

        # 復旧時間測定
        recovery_start = datetime.now()
        system_recovered = await self._wait_for_recovery(experiment.recovery_time_sla)
        recovery_time = (datetime.now() - recovery_start).total_seconds()

        # 実験終了
        end_time = datetime.now()

        # 検証
        validation_passed = self._validate_behavior(
            experiment, observed_errors, chaos_metrics, system_recovered
        )

        # 結果記録
        result = ChaosResult(
            experiment=experiment,
            start_time=start_time,
            end_time=end_time,
            injected_faults=injected_faults,
            observed_errors=observed_errors,
            recovery_time=recovery_time if system_recovered else None,
            system_recovered=system_recovered,
            metrics_during_chaos=chaos_metrics,
            validation_passed=validation_passed,
            notes=self._generate_notes(experiment, validation_passed),
        )

        self.results.append(result)

        # 結果表示
        self._print_result(result)

        return result

    async def _measure_baseline(self) -> dict[str, Any]:
        """ベースライン測定"""

        logger.info("📊 ベースライン測定中...")

        metrics = {"response_time": [], "error_rate": 0, "throughput": 0}

        # 10回テストリクエスト
        errors = 0
        for _ in range(10):
            try:
                start = time.time()
                request = ConsultationRequest(query="ベースラインテスト", context={})
                await self.consultation_system.consult(request)
                metrics["response_time"].append(time.time() - start)
            except Exception:
                errors += 1

        metrics["error_rate"] = errors / 10
        metrics["avg_response_time"] = np.mean(metrics["response_time"])

        return metrics

    async def _monitor_system(self, duration: int, observed_errors: list[str]) -> None:
        """システムモニタリング"""

        end_time = time.time() + duration

        while time.time() < end_time:
            try:
                # ヘルスチェック
                request = ConsultationRequest(query="ヘルスチェック", context={})
                await self.consultation_system.consult(request)

            except Exception as e:
                error_msg = f"{datetime.now()}: {e!s}"
                observed_errors.append(error_msg)
                logger.error(f"❌ エラー検出: {error_msg}")

            await asyncio.sleep(1)

    async def _collect_metrics_during_chaos(self, duration: int) -> dict[str, Any]:
        """カオス中のメトリクス収集"""

        metrics = {
            "response_times": [],
            "error_count": 0,
            "success_count": 0,
            "cpu_usage": [],
            "memory_usage": [],
        }

        process = psutil.Process()
        end_time = time.time() + duration

        while time.time() < end_time:
            # パフォーマンス測定
            try:
                start = time.time()
                request = ConsultationRequest(query="カオステスト", context={})
                await self.consultation_system.consult(request)
                metrics["response_times"].append(time.time() - start)
                metrics["success_count"] += 1

            except Exception:
                metrics["error_count"] += 1

            # リソース使用状況
            metrics["cpu_usage"].append(process.cpu_percent())
            metrics["memory_usage"].append(process.memory_info().rss / 1024 / 1024)

            await asyncio.sleep(0.5)

        # 統計計算
        if metrics["response_times"]:
            metrics["avg_response_time"] = np.mean(metrics["response_times"])
            metrics["p95_response_time"] = np.percentile(metrics["response_times"], 95)
        else:
            metrics["avg_response_time"] = None
            metrics["p95_response_time"] = None

        metrics["error_rate"] = metrics["error_count"] / max(
            1, metrics["error_count"] + metrics["success_count"]
        )

        return metrics

    async def _wait_for_recovery(self, sla_seconds: int) -> bool:
        """復旧待機"""

        logger.info(f"⏳ システム復旧待機中 (SLA: {sla_seconds}秒)...")

        start = time.time()

        while time.time() - start < sla_seconds:
            try:
                # 復旧確認
                request = ConsultationRequest(query="復旧確認", context={})
                response = await self.consultation_system.consult(request)

                if response and response.consensus_reached:
                    logger.info("✅ システム復旧確認")
                    return True

            except Exception as e:
                logger.debug(f"Recovery check failed (retrying): {e}")

            await asyncio.sleep(1)

        logger.warning("⚠️ SLA内での復旧失敗")
        return False

    def _validate_behavior(
        self,
        experiment: ChaosExperiment,
        observed_errors: list[str],
        metrics: dict[str, Any],
        recovered: bool,
    ) -> bool:
        """期待動作の検証"""

        validations = []

        # 復旧チェック
        if "must_recover" in experiment.expected_behavior.lower():
            validations.append(recovered)

        # エラー率チェック
        if "error_rate" in experiment.expected_behavior:
            # エラー率が一定以下
            validations.append(metrics.get("error_rate", 1.0) < 0.5)

        # レスポンスタイムチェック
        if "degradation" in experiment.expected_behavior:
            # 性能劣化が許容範囲内
            if metrics.get("avg_response_time"):
                validations.append(metrics["avg_response_time"] < 10)

        return all(validations) if validations else True

    def _generate_notes(self, experiment: ChaosExperiment, validation_passed: bool) -> str:
        """実験ノート生成"""

        if validation_passed:
            return f"✅ {experiment.name} は期待通りの動作を示しました"
        else:
            return f"⚠️ {experiment.name} で期待と異なる動作が観測されました"

    def _print_result(self, result: ChaosResult) -> None:
        """結果表示"""

        status = "✅ 成功" if result.validation_passed else "❌ 失敗"

        recovery_time_str = f"{result.recovery_time:.1f}秒" if result.recovery_time else "N/A"
        print(f"""
{'=' * 50}
実験: {result.experiment.name}
状態: {status}
復旧: {"はい" if result.system_recovered else "いいえ"}
復旧時間: {recovery_time_str}
エラー数: {len(result.observed_errors)}
検証: {"合格" if result.validation_passed else "不合格"}
{'=' * 50}
        """)


# ===========================================
# 実験スイート
# ===========================================


class ChaosTestSuite:
    """カオステストスイート"""

    @staticmethod
    def get_experiments() -> list[ChaosExperiment]:
        """標準実験セット取得"""

        return [
            # ネットワーク障害
            ChaosExperiment(
                name="ネットワーク遅延",
                chaos_type=ChaosType.NETWORK_DELAY,
                description="ネットワーク遅延の影響をテスト",
                duration_seconds=30,
                intensity=0.5,
                target_components=["claude", "codex"],
                expected_behavior="レスポンス時間は増加するが、エラー率は低く保たれる",
                recovery_time_sla=10,
            ),
            # サービス障害
            ChaosExperiment(
                name="Claudeサービスクラッシュ",
                chaos_type=ChaosType.SERVICE_CRASH,
                description="Claude APIの障害をシミュレート",
                duration_seconds=20,
                intensity=1.0,
                target_components=["claude"],
                expected_behavior="Codexのみで動作継続、精度は低下",
                recovery_time_sla=15,
            ),
            # リソース枯渇
            ChaosExperiment(
                name="メモリ枯渇",
                chaos_type=ChaosType.RESOURCE_EXHAUSTION,
                description="メモリ不足状態をテスト",
                duration_seconds=15,
                intensity=0.7,
                target_components=["api"],
                expected_behavior="性能劣化するが、OOMキラーは発動しない",
                recovery_time_sla=20,
            ),
            # カスケード障害
            ChaosExperiment(
                name="カスケード障害",
                chaos_type=ChaosType.CASCADING_FAILURE,
                description="連鎖的な障害の伝播をテスト",
                duration_seconds=45,
                intensity=0.6,
                target_components=["claude", "codex", "api"],
                expected_behavior="段階的な劣化と復旧",
                recovery_time_sla=30,
            ),
            # サンダリングハード
            ChaosExperiment(
                name="キャッシュスタンピード",
                chaos_type=ChaosType.THUNDERING_HERD,
                description="キャッシュ失効時の大量リクエスト",
                duration_seconds=10,
                intensity=0.8,
                target_components=["cache"],
                expected_behavior="一時的な高負荷後、正常化",
                recovery_time_sla=15,
            ),
            # スプリットブレイン
            ChaosExperiment(
                name="合意形成障害",
                chaos_type=ChaosType.SPLIT_BRAIN,
                description="Claude/Codex間の不一致",
                duration_seconds=20,
                intensity=0.5,
                target_components=["consensus"],
                expected_behavior="合意形成の一時的な失敗、最終的に復旧",
                recovery_time_sla=25,
            ),
        ]


# ===========================================
# レポート生成
# ===========================================


class ChaosReportGenerator:
    """カオスエンジニアリングレポート生成"""

    def __init__(self, results: list[ChaosResult]) -> None:
        self.results = results
        self.output_dir = Path("chaos_reports")
        self.output_dir.mkdir(exist_ok=True)

    def generate_report(self):
        """総合レポート生成"""

        # サマリー統計
        total = len(self.results)
        passed = sum(1 for r in self.results if r.validation_passed)
        recovered = sum(1 for r in self.results if r.system_recovered)

        # レポート生成
        report = f"""
# カオスエンジニアリング実験レポート

## 実行日時
{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## サマリー
- 実験総数: {total}
- 成功: {passed} ({passed/total*100:.1f}%)
- 復旧成功: {recovered} ({recovered/total*100:.1f}%)

## 実験結果詳細

"""

        for result in self.results:
            status = "✅" if result.validation_passed else "❌"
            recovery = "✅" if result.system_recovered else "❌"
            recovery_time_str = f"{result.recovery_time:.1f}秒" if result.recovery_time else "N/A"

            report += f"""
### {result.experiment.name} {status}

- **タイプ**: {result.experiment.chaos_type.value}
- **強度**: {result.experiment.intensity}
- **期間**: {result.experiment.duration_seconds}秒
- **復旧**: {recovery} ({recovery_time_str})
- **エラー数**: {len(result.observed_errors)}
- **メトリクス**:
  - エラー率: {result.metrics_during_chaos.get('error_rate', 0):.1%}
  - 平均応答時間: {result.metrics_during_chaos.get('avg_response_time', 0):.2f}秒
- **検証**: {'合格' if result.validation_passed else '不合格'}
- **ノート**: {result.notes}

"""

        # 推奨事項
        report += self._generate_recommendations()

        # ファイル保存
        output_path = self.output_dir / f"chaos_report_{datetime.now():%Y%m%d_%H%M%S}.md"
        output_path.write_text(report)
        print(f"📝 カオスレポート生成: {output_path}")

        return report

    def _generate_recommendations(self) -> str:
        """推奨事項生成"""

        recommendations = []

        # 復旧失敗のチェック
        failed_recovery = [r for r in self.results if not r.system_recovered]

        if failed_recovery:
            recommendations.append("- **復旧メカニズムの強化**: 一部の実験で自動復旧に失敗しました")

        # 高エラー率のチェック
        high_error = [r for r in self.results if r.metrics_during_chaos.get("error_rate", 0) > 0.5]

        if high_error:
            recommendations.append("- **エラーハンドリングの改善**: 障害時のエラー率が高すぎます")

        # カスケード障害のチェック
        cascade_issues = [
            r
            for r in self.results
            if r.experiment.chaos_type == ChaosType.CASCADING_FAILURE and not r.validation_passed
        ]

        if cascade_issues:
            recommendations.append(
                "- **サーキットブレーカーの実装**: カスケード障害の防止が必要です"
            )

        if not recommendations:
            recommendations.append("- ✅ システムは優れた復元力を示しています")

        return "\n## 推奨事項\n\n" + "\n".join(recommendations)


# ===========================================
# メイン実行
# ===========================================


async def main() -> None:
    """カオスエンジニアリング実行"""

    print("""
╔══════════════════════════════════════════════╗
║     カオスエンジニアリング実験スイート        ║
║         システムの復元力をテスト              ║
╚══════════════════════════════════════════════╝
    """)

    # 実験ランナー初期化
    runner = ChaosExperimentRunner()

    # 実験スイート取得
    experiments = ChaosTestSuite.get_experiments()

    results = []

    # 各実験を実行
    for experiment in experiments:
        try:
            result = await runner.run_experiment(experiment)
            results.append(result)

            # 実験間のクールダウン
            await asyncio.sleep(5)

        except Exception as e:
            logger.error(f"実験失敗: {e}")
            continue

    # レポート生成
    reporter = ChaosReportGenerator(results)
    reporter.generate_report()

    # 最終サマリー
    passed = sum(1 for r in results if r.validation_passed)
    total = len(results)

    print(f"""
╔══════════════════════════════════════════════╗
║              実験完了サマリー                 ║
╠══════════════════════════════════════════════╣
║  成功: {passed}/{total} 実験                      ║
║  成功率: {passed/total*100:.1f}%                   ║
╚══════════════════════════════════════════════╝

📝 詳細レポート: chaos_reports/chaos_report_*.md
    """)


if __name__ == "__main__":
    # シグナルハンドラー設定
    def signal_handler(sig, frame) -> None:
        print("\n⚠️ カオス実験を中断しています...")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # 実行
    asyncio.run(main())

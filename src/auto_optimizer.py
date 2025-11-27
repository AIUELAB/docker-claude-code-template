#!/usr/bin/env python3
"""
自動最適化システム - Auto Optimizer

Cursor GuardianとPRMの推奨アクションを自動実行し、
リソース不足時の自動クリーンアップを行う。
"""

import json
import logging
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import psutil

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class AutoOptimizer:
    """自動最適化システム"""

    def __init__(self, project_root: str | Path = "."):
        """
        初期化

        Args:
            project_root: プロジェクトルートパス
        """
        self.project_root = Path(project_root)
        self.log_dir = self.project_root / "logs"
        self.log_dir.mkdir(exist_ok=True)

        # 閾値設定の読み込み
        self.thresholds = self._load_thresholds()

    def _load_thresholds(self) -> dict[str, Any]:
        """
        閾値設定を読み込む

        Returns:
            閾値設定辞書
        """
        import yaml

        threshold_file = self.project_root / ".aiuelab" / "thresholds.yaml"

        if not threshold_file.exists():
            logger.warning(f"閾値設定ファイルが見つかりません: {threshold_file}")
            return self._get_default_thresholds()

        try:
            with open(threshold_file, encoding="utf-8") as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"閾値設定の読み込みエラー: {e}")
            return self._get_default_thresholds()

    def _get_default_thresholds(self) -> dict[str, Any]:
        """デフォルト閾値を返す"""
        return {
            "cursor_guardian": {
                "cpu": {"warning": 90, "critical": 95},
                "memory": {"warning": 90, "critical": 95},
                "disk": {"warning": 90, "critical": 95},
            },
            "prm": {
                "memory_percent": {"max_allowed": 85},
            }
        }

    def check_and_optimize(self) -> dict[str, Any]:
        """
        システム状態をチェックして必要なら自動最適化を実行

        Returns:
            最適化結果
        """
        logger.info("🔍 システム状態チェック開始")

        result = {
            "timestamp": datetime.now().isoformat(),
            "checks": {},
            "actions": [],
            "status": "healthy"
        }

        # CPU使用率チェック
        cpu_check = self._check_cpu()
        result["checks"]["cpu"] = cpu_check

        if cpu_check["needs_action"]:
            result["status"] = "optimizing"
            actions = self._optimize_cpu()
            result["actions"].extend(actions)

        # メモリ使用率チェック
        memory_check = self._check_memory()
        result["checks"]["memory"] = memory_check

        if memory_check["needs_action"]:
            result["status"] = "optimizing"
            actions = self._optimize_memory()
            result["actions"].extend(actions)

        # ディスク使用率チェック
        disk_check = self._check_disk()
        result["checks"]["disk"] = disk_check

        if disk_check["needs_action"]:
            result["status"] = "optimizing"
            actions = self._optimize_disk()
            result["actions"].extend(actions)

        # ログファイルローテーション
        if self._should_rotate_logs():
            result["actions"].append(self._rotate_logs())

        logger.info(f"✅ チェック完了: {result['status']}")
        return result

    def _check_cpu(self) -> dict[str, Any]:
        """CPU使用率をチェック"""
        cpu_percent = psutil.cpu_percent(interval=1)
        thresholds = self.thresholds["cursor_guardian"]["cpu"]

        return {
            "current": cpu_percent,
            "warning_threshold": thresholds["warning"],
            "critical_threshold": thresholds["critical"],
            "needs_action": cpu_percent >= thresholds["warning"],
            "level": self._get_level(cpu_percent, thresholds)
        }

    def _check_memory(self) -> dict[str, Any]:
        """メモリ使用率をチェック"""
        memory = psutil.virtual_memory()
        thresholds = self.thresholds["cursor_guardian"]["memory"]

        return {
            "current": memory.percent,
            "warning_threshold": thresholds["warning"],
            "critical_threshold": thresholds["critical"],
            "needs_action": memory.percent >= thresholds["warning"],
            "level": self._get_level(memory.percent, thresholds)
        }

    def _check_disk(self) -> dict[str, Any]:
        """ディスク使用率をチェック"""
        disk = psutil.disk_usage("/")
        thresholds = self.thresholds["cursor_guardian"]["disk"]

        return {
            "current": disk.percent,
            "warning_threshold": thresholds["warning"],
            "critical_threshold": thresholds["critical"],
            "needs_action": disk.percent >= thresholds["warning"],
            "level": self._get_level(disk.percent, thresholds)
        }

    def _get_level(self, value: float, thresholds: dict[str, float]) -> str:
        """リソース使用率のレベルを判定"""
        if value >= thresholds["critical"]:
            return "CRITICAL"
        elif value >= thresholds["warning"]:
            return "WARNING"
        else:
            return "SAFE"

    def _optimize_cpu(self) -> list[dict[str, Any]]:
        """CPU最適化アクション"""
        actions = []

        logger.info("⚡ CPU最適化を実行中...")

        # 高CPU使用プロセスの特定と警告
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent']):
            try:
                if proc.info['cpu_percent'] > 50:
                    processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        if processes:
            actions.append({
                "type": "cpu_optimization",
                "action": "identified_high_cpu_processes",
                "details": processes[:5],  # TOP 5
                "recommendation": "高CPU使用プロセスを確認してください"
            })

        return actions

    def _optimize_memory(self) -> list[dict[str, Any]]:
        """メモリ最適化アクション"""
        actions = []

        logger.info("💾 メモリ最適化を実行中...")

        # Pythonガベージコレクション実行
        import gc
        collected = gc.collect()

        actions.append({
            "type": "memory_optimization",
            "action": "garbage_collection",
            "collected_objects": collected,
            "status": "completed"
        })

        # 高メモリ使用プロセスの特定
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
            try:
                if proc.info['memory_percent'] > 5:
                    processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

        if processes:
            actions.append({
                "type": "memory_optimization",
                "action": "identified_high_memory_processes",
                "details": sorted(processes, key=lambda x: x['memory_percent'], reverse=True)[:5],
                "recommendation": "高メモリ使用プロセスを確認してください"
            })

        return actions

    def _optimize_disk(self) -> list[dict[str, Any]]:
        """ディスク最適化アクション"""
        actions = []

        logger.info("💿 ディスク最適化を実行中...")

        # 古いログファイルの削除
        cleaned = self._clean_old_logs(days=7)

        if cleaned > 0:
            actions.append({
                "type": "disk_optimization",
                "action": "cleaned_old_logs",
                "files_removed": cleaned,
                "status": "completed"
            })

        # キャッシュクリーンアップ
        cache_cleaned = self._clean_cache()

        if cache_cleaned:
            actions.append({
                "type": "disk_optimization",
                "action": "cache_cleanup",
                "details": cache_cleaned,
                "status": "completed"
            })

        return actions

    def _clean_old_logs(self, days: int = 7) -> int:
        """古いログファイルを削除"""
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(days=days)
        removed = 0

        for log_file in self.log_dir.glob("*.log"):
            try:
                if datetime.fromtimestamp(log_file.stat().st_mtime) < cutoff:
                    log_file.unlink()
                    removed += 1
                    logger.debug(f"削除: {log_file}")
            except Exception as e:
                logger.error(f"ログファイル削除エラー {log_file}: {e}")

        return removed

    def _clean_cache(self) -> dict[str, int]:
        """キャッシュディレクトリのクリーンアップ"""
        cache_dir = self.project_root / ".tech_cache"
        cleaned = {"files": 0, "bytes": 0}

        if not cache_dir.exists():
            return cleaned

        # .jsonl ファイルの古いエントリを削除（1000行以上の場合）
        for jsonl_file in cache_dir.glob("*.jsonl"):
            try:
                lines = jsonl_file.read_text(encoding="utf-8").splitlines()
                if len(lines) > 1000:
                    # 最新の500行のみ保持
                    new_content = "\n".join(lines[-500:]) + "\n"
                    original_size = jsonl_file.stat().st_size
                    jsonl_file.write_text(new_content, encoding="utf-8")
                    new_size = jsonl_file.stat().st_size

                    cleaned["files"] += 1
                    cleaned["bytes"] += (original_size - new_size)

                    logger.debug(f"圧縮: {jsonl_file} ({original_size} → {new_size} bytes)")
            except Exception as e:
                logger.error(f"キャッシュクリーンアップエラー {jsonl_file}: {e}")

        return cleaned

    def _should_rotate_logs(self) -> bool:
        """ログローテーションが必要か判定"""
        log_size_limit = self.thresholds.get("system", {}).get("log_rotation_size", 100) * 1024 * 1024  # MB

        total_size = sum(f.stat().st_size for f in self.log_dir.glob("*.log"))
        return total_size > log_size_limit

    def _rotate_logs(self) -> dict[str, Any]:
        """ログファイルをローテーション"""
        logger.info("📋 ログローテーション実行中...")

        rotated = []

        for log_file in self.log_dir.glob("*.log"):
            try:
                # .1, .2, .3... とバックアップ
                backup_file = log_file.with_suffix(".log.1")
                if backup_file.exists():
                    backup_file.unlink()

                log_file.rename(backup_file)
                rotated.append(str(log_file))

                logger.debug(f"ローテーション: {log_file} → {backup_file}")
            except Exception as e:
                logger.error(f"ログローテーションエラー {log_file}: {e}")

        return {
            "type": "log_rotation",
            "action": "rotated_logs",
            "files": rotated,
            "count": len(rotated),
            "status": "completed"
        }

    def run_continuous_monitoring(self, interval: int = 300):
        """
        継続的な監視と自動最適化を実行

        Args:
            interval: チェック間隔（秒）
        """
        import time

        logger.info(f"🔄 継続監視モード開始（{interval}秒間隔）")
        logger.info("Ctrl+C で停止")

        try:
            while True:
                result = self.check_and_optimize()

                if result["status"] != "healthy":
                    logger.warning(f"⚠️  最適化実行: {len(result['actions'])}件のアクション")

                    # 結果をログに保存
                    log_file = self.log_dir / f"auto_optimizer_{datetime.now().strftime('%Y%m%d')}.log"
                    with open(log_file, "a", encoding="utf-8") as f:
                        f.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")

                time.sleep(interval)
        except KeyboardInterrupt:
            logger.info("\n✅ 継続監視モード終了")


def main():
    """メインエントリーポイント"""
    import argparse

    parser = argparse.ArgumentParser(description="自動最適化システム")
    parser.add_argument(
        "command",
        choices=["check", "optimize", "monitor"],
        help="実行コマンド"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=300,
        help="監視間隔（秒、monitorコマンド用）"
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="プロジェクトルートパス"
    )

    args = parser.parse_args()

    optimizer = AutoOptimizer(args.project_root)

    if args.command == "check":
        result = optimizer.check_and_optimize()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(0 if result["status"] == "healthy" else 1)

    elif args.command == "optimize":
        result = optimizer.check_and_optimize()
        print(json.dumps(result, ensure_ascii=False, indent=2))

        if result["actions"]:
            print(f"\n✅ {len(result['actions'])}件の最適化アクションを実行しました")
        else:
            print("\n✅ 最適化は不要です")

        sys.exit(0)

    elif args.command == "monitor":
        optimizer.run_continuous_monitoring(interval=args.interval)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
PDCAリアルタイム監視システム
ファイル変更を監視し、即座にルール違反を検出・通知
"""

import asyncio
import json
import logging
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import websocket
from watchdog.events import FileModifiedEvent, FileSystemEventHandler
from watchdog.observers import Observer

# ログ設定
logging.basicConfig(level=logging.INFO, format="%(asctime)s - [%(levelname)s] - %(message)s")
logger = logging.getLogger(__name__)

# プロジェクトパスを追加
sys.path.append(str(Path(__file__).parent))
from pdca_guardian import PDCAGuardian, Priority, RuleViolation, ViolationType


@dataclass
class MonitoringMetrics:
    """監視メトリクス"""

    files_monitored: int = 0
    violations_detected: int = 0
    auto_fixes_applied: int = 0
    false_positives: int = 0
    monitoring_uptime: timedelta = field(default_factory=lambda: timedelta())
    last_violation: datetime | None = None
    violation_rate: float = 0.0  # 違反/時間

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            "files_monitored": self.files_monitored,
            "violations_detected": self.violations_detected,
            "auto_fixes_applied": self.auto_fixes_applied,
            "false_positives": self.false_positives,
            "monitoring_uptime": str(self.monitoring_uptime),
            "last_violation": self.last_violation.isoformat() if self.last_violation else None,
            "violation_rate": self.violation_rate,
        }


@dataclass
class ViolationEvent:
    """違反イベント"""

    timestamp: datetime
    file_path: str
    violation: RuleViolation
    auto_fixed: bool = False
    notification_sent: bool = False


class PDCAFileMonitor(FileSystemEventHandler):
    """ファイル変更監視ハンドラー"""

    def __init__(self, guardian: PDCAGuardian, monitor_system: "PDCARealtimeMonitor") -> None:
        self.guardian = guardian
        self.monitor_system = monitor_system
        self.ignore_patterns = {
            ".git",
            "__pycache__",
            ".pytest_cache",
            "node_modules",
            ".venv",
            "venv",
            "*.pyc",
            "*.log",
            "*.tmp",
        }

    def should_ignore(self, path: str) -> bool:
        """無視すべきパスか判定"""
        path_obj = Path(path)

        # 無視パターンチェック
        for pattern in self.ignore_patterns:
            if pattern in str(path_obj):
                return True

        # Pythonファイルのみ監視
        return not path.endswith(".py")

    def on_modified(self, event: FileModifiedEvent) -> None:
        """ファイル変更時の処理"""
        if event.is_directory:
            return

        if self.should_ignore(event.src_path):
            return

        logger.info(f"📝 ファイル変更検出: {event.src_path}")

        # 違反チェック
        violations = self.guardian.check_file(event.src_path)

        if violations:
            logger.warning(f"⚠️ {len(violations)}件の違反を検出")
            for violation in violations:
                # イベント作成
                event = ViolationEvent(
                    timestamp=datetime.now(), file_path=event.src_path, violation=violation
                )

                # モニターシステムに通知
                self.monitor_system.handle_violation(event)


class PDCARealtimeMonitor:
    """
    PDCAリアルタイム監視システム

    ファイル変更を監視し、ルール違反を即座に検出・対応
    """

    def __init__(self, project_root: str = ".", auto_fix: bool = False) -> None:
        """
        初期化

        Args:
            project_root: 監視対象プロジェクトルート
            auto_fix: 自動修正を有効にするか
        """
        self.project_root = Path(project_root).resolve()
        self.auto_fix = auto_fix
        self.guardian = PDCAGuardian()
        self.metrics = MonitoringMetrics()
        self.violation_history: list[ViolationEvent] = []
        self.observer: Observer | None = None
        self.websocket_clients: set[websocket.WebSocket] = set()
        self.start_time = datetime.now()

        # 違反パターンキャッシュ（高速化用）
        self.violation_cache: dict[str, list[RuleViolation]] = {}

        logger.info("=" * 60)
        logger.info("🚨 PDCA Realtime Monitor 起動")
        logger.info("=" * 60)
        logger.info(f"📁 監視対象: {self.project_root}")
        logger.info(f"🔧 自動修正: {'有効' if auto_fix else '無効'}")

    def start_monitoring(self, path: str | None = None) -> None:
        """監視開始"""
        logger.info("\n🔍 ファイル監視を開始します...")

        # ファイルシステム監視設定
        self.observer = Observer()
        event_handler = PDCAFileMonitor(self.guardian, self)

        # 監視対象ディレクトリを再帰的に追加
        target = Path(path).resolve() if path else self.project_root
        self.observer.schedule(event_handler, str(target), recursive=True)

        # 監視開始
        self.observer.start()
        logger.info("✅ 監視開始完了")

        # 初期スキャン
        self.initial_scan()

    def initial_scan(self) -> None:
        """初期スキャン - 既存ファイルをチェック"""
        logger.info("\n📋 初期スキャン実行中...")

        python_files = list(self.project_root.rglob("*.py"))
        total_violations = 0

        for file_path in python_files:
            # 無視パスをスキップ
            if any(ignore in str(file_path) for ignore in [".git", "__pycache__", "venv"]):
                continue

            self.metrics.files_monitored += 1

            # 違反チェック
            violations = self.guardian.check_file(str(file_path))
            if violations:
                total_violations += len(violations)
                self.metrics.violations_detected += len(violations)

                for violation in violations:
                    event = ViolationEvent(
                        timestamp=datetime.now(), file_path=str(file_path), violation=violation
                    )
                    self.violation_history.append(event)

        logger.info("✅ 初期スキャン完了")
        logger.info(f"   - スキャンファイル数: {self.metrics.files_monitored}")
        logger.info(f"   - 検出違反数: {total_violations}")

    def handle_violation(self, event: ViolationEvent) -> None:
        """
        違反処理

        Args:
            event: 違反イベント
        """
        self.metrics.violations_detected += 1
        self.metrics.last_violation = event.timestamp
        self.violation_history.append(event)

        # 違反率更新
        uptime_hours = (datetime.now() - self.start_time).total_seconds() / 3600
        if uptime_hours > 0:
            self.metrics.violation_rate = self.metrics.violations_detected / uptime_hours

        # ログ出力
        self._log_violation(event)

        # WebSocket通知
        self._notify_websocket_clients(event)

        # 自動修正
        if self.auto_fix and event.violation.severity != Priority.CRITICAL:
            self.apply_auto_fix(event)

        # 重要度による処理
        if event.violation.severity == Priority.CRITICAL:
            self._handle_critical_violation(event)

    def _log_violation(self, event: ViolationEvent) -> None:
        """違反ログ出力"""
        emoji = {
            Priority.CRITICAL: "🔴",
            Priority.HIGH: "🟡",
            Priority.MEDIUM: "🟠",
            Priority.LOW: "🔵",
        }.get(event.violation.severity, "⚪")

        logger.warning(f"""
{emoji} 違反検出
  ファイル: {event.file_path}
  行: {event.violation.line_number}
  タイプ: {event.violation.violation_type.value}
  説明: {event.violation.description}
  修正案: {event.violation.suggested_fix}
""")

    def _handle_critical_violation(self, event: ViolationEvent) -> None:
        """CRITICAL違反の処理"""
        logger.error("=" * 60)
        logger.error("🚨 CRITICAL違反検出 - 即座の対応が必要")
        logger.error("=" * 60)

        # Git操作を停止（pre-commitフック用）
        hook_file = self.project_root / ".git/hooks/pre-commit"
        if hook_file.exists():
            logger.error("⛔ Gitコミットをブロックします")
            # pre-commitフックに違反情報を記録
            with open(self.project_root / ".pdca_violations", "w") as f:
                json.dump(
                    {
                        "critical": True,
                        "violation": event.violation.description,
                        "file": event.file_path,
                    },
                    f,
                )

    def apply_auto_fix(self, event: ViolationEvent) -> bool:
        """
        自動修正適用

        Args:
            event: 違反イベント

        Returns:
            修正成功/失敗
        """
        logger.info(f"🔧 自動修正を試みます: {event.file_path}")

        try:
            with open(event.file_path, encoding="utf-8") as f:
                content = f.read()
                lines = content.split("\n")

            # 違反タイプ別の修正
            fixed = False

            if event.violation.violation_type == ViolationType.CALIBRATED_SCORE_USAGE:
                # calibrated_scoreを除去
                for i, line in enumerate(lines):
                    if "calibrated_score" in line:
                        lines[i] = line.replace("calibrated_score", "score")
                        fixed = True

            elif event.violation.violation_type == ViolationType.ERROR_SUPPRESSION:
                # passをloggingに変更
                for i, line in enumerate(lines):
                    if "except:" in line:
                        for j in range(i + 1, min(i + 5, len(lines))):
                            if "pass" in lines[j]:
                                indent = len(lines[j]) - len(lines[j].lstrip())
                                lines[j] = " " * indent + 'logger.error(f"Error: {e}")'
                                fixed = True
                                break

            elif event.violation.violation_type == ViolationType.DUMMY_DATA_RETURN:
                # ダミーデータをエラーに変更
                line_num = event.violation.line_number - 1
                if line_num < len(lines):
                    if "return []" in lines[line_num]:
                        indent = len(lines[line_num]) - len(lines[line_num].lstrip())
                        lines[line_num] = " " * indent + 'raise ValueError("No data available")'
                        fixed = True

            if fixed:
                # ファイル書き戻し
                with open(event.file_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines))

                logger.info(f"✅ 自動修正完了: {event.file_path}")
                self.metrics.auto_fixes_applied += 1
                event.auto_fixed = True
                return True

        except Exception as e:
            logger.error(f"❌ 自動修正失敗: {e}")

        return False

    def _notify_websocket_clients(self, event: ViolationEvent) -> None:
        """WebSocketクライアントに通知"""
        if not self.websocket_clients:
            return

        message = json.dumps(
            {
                "type": "violation",
                "timestamp": event.timestamp.isoformat(),
                "file": event.file_path,
                "violation": {
                    "type": event.violation.violation_type.value,
                    "description": event.violation.description,
                    "severity": event.violation.severity.value,
                    "line": event.violation.line_number,
                },
                "auto_fixed": event.auto_fixed,
            }
        )

        # 切断されたクライアントを削除
        disconnected = set()
        for client in self.websocket_clients:
            try:
                client.send(message)
            except Exception:
                disconnected.add(client)

        self.websocket_clients -= disconnected

    def get_metrics(self) -> dict:
        """現在のメトリクス取得"""
        self.metrics.monitoring_uptime = datetime.now() - self.start_time
        return self.metrics.to_dict()

    def get_violation_summary(self) -> dict:
        """違反サマリー取得"""
        summary = {
            "total_violations": len(self.violation_history),
            "by_type": {},
            "by_severity": {},
            "by_file": {},
            "recent_violations": [],
        }

        for event in self.violation_history:
            # タイプ別集計
            vtype = event.violation.violation_type.value
            summary["by_type"][vtype] = summary["by_type"].get(vtype, 0) + 1

            # 重要度別集計
            severity = event.violation.severity.value
            summary["by_severity"][severity] = summary["by_severity"].get(severity, 0) + 1

            # ファイル別集計
            file_name = Path(event.file_path).name
            summary["by_file"][file_name] = summary["by_file"].get(file_name, 0) + 1

        # 最近の違反（最新10件）
        for event in self.violation_history[-10:]:
            summary["recent_violations"].append(
                {
                    "timestamp": event.timestamp.isoformat(),
                    "file": Path(event.file_path).name,
                    "type": event.violation.violation_type.value,
                    "severity": event.violation.severity.value,
                    "auto_fixed": event.auto_fixed,
                }
            )

        return summary

    def record_violation(self, event: ViolationEvent) -> None:
        """外部から違反イベントを登録するためのヘルパ"""
        self.handle_violation(event)

    def get_statistics(self) -> dict[str, Any]:
        """現在の統計情報を返す"""
        summary = self.get_violation_summary()
        metrics = self.get_metrics()

        return {
            "total_violations": summary["total_violations"],
            "violations_by_type": summary["by_type"],
            "violations_by_severity": summary["by_severity"],
            "auto_fixes": self.metrics.auto_fixes_applied,
            "files_monitored": self.metrics.files_monitored,
            "violation_rate": self.metrics.violation_rate,
            "metrics": metrics,
        }

    async def start_websocket_server(
        self, host: str = "127.0.0.1", port: int = 8765
    ) -> None:
        """違反通知用WebSocketサーバーを起動"""
        try:
            import websockets  # type: ignore
        except ImportError:
            logger.warning("websocketsパッケージが見つかりません。WebSocket通知は無効です。")
            return

        async def handler(websocket, path):  # pragma: no cover - simple handler
            self.websocket_clients.add(websocket)
            try:
                await websocket.wait_closed()
            finally:
                self.websocket_clients.discard(websocket)

        server = await websockets.serve(handler, host, port)
        try:
            await server.wait_closed()
        finally:
            server.close()

    def generate_report(self) -> str:
        """監視レポート生成"""
        report = []
        report.append("=" * 60)
        report.append("📊 PDCA Realtime Monitor Report")
        report.append("=" * 60)
        report.append(f"生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"監視時間: {self.metrics.monitoring_uptime}")
        report.append("")

        # メトリクスサマリー
        report.append("## 📈 監視メトリクス")
        report.append(f"- 監視ファイル数: {self.metrics.files_monitored}")
        report.append(f"- 検出違反数: {self.metrics.violations_detected}")
        report.append(f"- 自動修正数: {self.metrics.auto_fixes_applied}")
        report.append(f"- 違反率: {self.metrics.violation_rate:.2f}件/時")
        report.append("")

        # 違反サマリー
        summary = self.get_violation_summary()

        report.append("## 🚨 違反サマリー")
        report.append("\n### タイプ別")
        for vtype, count in summary["by_type"].items():
            report.append(f"- {vtype}: {count}件")

        report.append("\n### 重要度別")
        for severity, count in summary["by_severity"].items():
            report.append(f"- {severity}: {count}件")

        report.append("\n### ファイル別TOP5")
        sorted_files = sorted(summary["by_file"].items(), key=lambda x: x[1], reverse=True)
        for file_name, count in sorted_files[:5]:
            report.append(f"- {file_name}: {count}件")

        # 最近の違反
        report.append("\n## 🕐 最近の違反")
        for violation in summary["recent_violations"][-5:]:
            report.append(f"- [{violation['timestamp']}] {violation['file']}")
            report.append(f"  {violation['type']} ({violation['severity']})")
            if violation["auto_fixed"]:
                report.append("  ✅ 自動修正済み")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)

    def stop_monitoring(self):
        """監視停止"""
        logger.info("\n⏹️ 監視を停止します...")

        if self.observer and self.observer.is_alive():
            self.observer.stop()
            self.observer.join()

        # 最終レポート生成
        report = self.generate_report()

        # レポートファイル保存
        report_file = (
            self.project_root / f"pdca_monitor_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        )
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report)

        logger.info("✅ 監視停止完了")
        logger.info(f"📄 レポート保存: {report_file}")

        return report


def main() -> None:
    """メイン実行"""
    import argparse

    parser = argparse.ArgumentParser(description="PDCA Realtime Monitor")
    parser.add_argument("--path", default=".", help="監視対象パス")
    parser.add_argument("--auto-fix", action="store_true", help="自動修正を有効化")
    parser.add_argument("--report-interval", type=int, default=300, help="レポート生成間隔（秒）")

    args = parser.parse_args()

    # モニター起動
    monitor = PDCARealtimeMonitor(project_root=args.path, auto_fix=args.auto_fix)

    monitor.start_monitoring()

    try:
        # 定期レポート生成
        while True:
            import time

            time.sleep(args.report_interval)

            # メトリクス表示
            metrics = monitor.get_metrics()
            logger.info("\n📊 現在のメトリクス:")
            logger.info(f"  違反検出: {metrics['violations_detected']}件")
            logger.info(f"  自動修正: {metrics['auto_fixes_applied']}件")
            logger.info(f"  違反率: {metrics['violation_rate']:.2f}件/時")

    except KeyboardInterrupt:
        logger.info("\n\n👋 終了シグナル受信")
    finally:
        # 監視停止とレポート生成
        report = monitor.stop_monitoring()
        print("\n" + report)


if __name__ == "__main__":
    main()

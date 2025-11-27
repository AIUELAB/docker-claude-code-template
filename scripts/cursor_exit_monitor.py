#!/usr/bin/env python3
"""
Cursor Exit Monitor - RCA-Kaizen統合版

Cursorプロセスを監視し、終了時に自動的にセッション状態を保存する。
RCA-Kaizen Loopと統合し、問題の再発を防止。
"""

import json
import logging
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# ロギング設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(".rca_kaizen/cursor_monitor.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class CursorExitMonitor:
    """Cursor終了監視システム"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.session_dir = project_root / ".session"
        self.rca_dir = project_root / ".rca_kaizen"
        self.monitoring = True
        self.check_interval = 5  # 秒

        # RCA-Kaizen統合
        self.rca_dir.mkdir(parents=True, exist_ok=True)
        self.session_dir.mkdir(parents=True, exist_ok=True)

        # PIDファイル
        self.pid_file = self.rca_dir / "cursor_monitor.pid"
        self._write_pid()

    def _write_pid(self):
        """PIDファイルを書き込み"""
        with open(self.pid_file, "w") as f:
            f.write(str(os.getpid()))

    def _get_cursor_processes(self) -> list[dict]:
        """Cursorプロセスを取得"""
        try:
            # macOSでCursorプロセスを検索
            result = subprocess.run(
                ["pgrep", "-fl", "Cursor"],
                capture_output=True,
                text=True,
                check=False,
            )

            processes = []
            if result.returncode == 0:
                for line in result.stdout.strip().split("\n"):
                    if line:
                        parts = line.split(None, 1)
                        if len(parts) >= 2:
                            pid = parts[0]
                            cmd = parts[1]
                            processes.append({"pid": pid, "cmd": cmd})

            return processes

        except Exception as e:
            logger.error(f"Failed to get Cursor processes: {e}")
            return []

    def _save_session_state(self):
        """セッション状態を保存"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Git状態を取得
            try:
                git_branch = subprocess.run(
                    ["git", "branch", "--show-current"],
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    check=False,
                ).stdout.strip()

                git_status = subprocess.run(
                    ["git", "status", "--short"],
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    check=False,
                ).stdout.strip()

                last_commit = subprocess.run(
                    ["git", "log", "-1", "--oneline"],
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    check=False,
                ).stdout.strip()

            except Exception as e:
                logger.warning(f"Git command failed: {e}")
                git_branch = "unknown"
                git_status = ""
                last_commit = ""

            # セッション状態ファイルを更新
            session_state = f"""# Current Session State - {timestamp}

## Auto-Save Triggered
**Reason**: Cursor process termination detected
**Saved By**: RCA-Kaizen Cursor Exit Monitor
**Prevention Strategy**: Automatic session state persistence

## Git Status
**Branch**: {git_branch}
**Last Commit**: {last_commit}

**Working Directory Status**:
```
{git_status if git_status else "No changes"}
```

## RCA-Kaizen Integration
- **Pattern ID**: session_context_loss_001
- **Failure Category**: data_inconsistency
- **Prevention**: Automatic save on Cursor exit
- **Status**: Active monitoring

## Next Steps After Recovery

When Cursor restarts, execute:
```
間違えてcursor終了しちゃった

ありとあらゆるログを検索し
実行中だった業務を再開して
```

---
Auto-saved by RCA-Kaizen Cursor Exit Monitor
Last updated: {timestamp}
"""

            # セッション状態を保存
            current_session_file = self.session_dir / "CURRENT_SESSION.md"
            with open(current_session_file, "w") as f:
                f.write(session_state)

            # スナップショットを作成
            snapshot_dir = self.session_dir / "snapshots"
            snapshot_dir.mkdir(exist_ok=True)
            snapshot_file = snapshot_dir / f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            with open(snapshot_file, "w") as f:
                f.write(session_state)

            logger.info(f"✅ Session state saved: {current_session_file}")

            # RCA-Kaizen検出ログに記録
            detection_log = self.rca_dir / "detection_log.jsonl"
            event = {
                "timestamp": datetime.now().isoformat(),
                "category": "data_inconsistency",
                "severity": "P2_MEDIUM",
                "title": "Cursor exit detected - session auto-saved",
                "description": f"Automatic session save triggered on Cursor termination (Branch: {git_branch})",
                "stack_trace": None,
                "reproduction_steps": None,
                "expected_output": "Session state preserved",
                "actual_output": "Session state saved successfully",
                "affected_modules": [".session/"],
                "session_id": f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "metadata": {
                    "pattern_id": "session_context_loss_001",
                    "prevention_active": True,
                    "git_branch": git_branch,
                },
            }

            with open(detection_log, "a") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")

            logger.info("✅ RCA-Kaizen event logged")

        except Exception as e:
            logger.error(f"Failed to save session state: {e}")

    def monitor(self):
        """Cursorプロセスを監視"""
        logger.info("🔍 Cursor Exit Monitor started (RCA-Kaizen integrated)")
        logger.info(f"📂 Project: {self.project_root}")
        logger.info(f"⏰ Check interval: {self.check_interval}s")

        previous_pids = set()

        try:
            while self.monitoring:
                # 現在のプロセスを取得
                current_processes = self._get_cursor_processes()
                current_pids = {p["pid"] for p in current_processes}

                # プロセスが減少した場合（終了検出）
                if previous_pids and not current_pids:
                    logger.warning("🚨 Cursor termination detected!")
                    logger.info("💾 Saving session state automatically...")
                    self._save_session_state()
                    logger.info("✅ Session save complete - ready for recovery")

                # プロセスIDが変わった場合
                elif previous_pids and previous_pids != current_pids:
                    terminated_pids = previous_pids - current_pids
                    if terminated_pids:
                        logger.info(f"📉 Cursor process(es) terminated: {terminated_pids}")
                        logger.info("💾 Saving session state...")
                        self._save_session_state()

                previous_pids = current_pids
                time.sleep(self.check_interval)

        except KeyboardInterrupt:
            logger.info("⏹️  Monitoring stopped by user")
        except Exception as e:
            logger.error(f"❌ Monitoring error: {e}")
        finally:
            self.cleanup()

    def cleanup(self):
        """クリーンアップ処理"""
        logger.info("🧹 Cleaning up monitor...")
        if self.pid_file.exists():
            self.pid_file.unlink()

    def stop(self):
        """監視を停止"""
        self.monitoring = False


def signal_handler(signum, frame):
    """シグナルハンドラ"""
    logger.info(f"Signal {signum} received, stopping monitor...")
    sys.exit(0)


def main():
    """メイン関数"""
    # プロジェクトルートを取得
    project_root = Path(__file__).parent.parent

    # シグナルハンドラを設定
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # モニターを開始
    monitor = CursorExitMonitor(project_root)

    try:
        monitor.monitor()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

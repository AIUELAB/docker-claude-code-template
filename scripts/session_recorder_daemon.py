#!/usr/bin/env python3
"""
リアルタイムセッション記録デーモン
Claude Codeの作業内容をリアルタイムで記録し、クラッシュ時の復元を可能にする
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from loguru import logger
from session_manager import SessionManager
from error_recovery import setup_global_exception_handler


class SessionRecorderDaemon:
    """セッション記録デーモン"""

    def __init__(self):
        self.project_root = project_root
        self.session_dir = self.project_root / ".session"
        self.session_dir.mkdir(exist_ok=True)

        # セッションマネージャー初期化
        self.session_manager = SessionManager(session_dir=str(self.session_dir))

        # ログファイル
        self.session_log = self.session_dir / "SESSION_LOG.md"
        self.current_session = self.session_dir / "CURRENT_SESSION.md"
        self.status_file = self.session_dir / "STATUS.md"

        # セッションID
        self.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.start_time = datetime.now()

        # 更新カウンター
        self.update_count = 0

        # Git追跡用
        self.last_git_commit = self._get_git_commit()
        self.last_branch = self._get_git_branch()

        # アクティビティ記録用カウンター（5分ごとに記録）
        self.activity_counter = 0

        # グローバル例外ハンドラーを設定
        setup_global_exception_handler()

        logger.info(f"セッション記録デーモンを初期化: {self.session_id}")

    def initialize_session_files(self):
        """セッションファイルを初期化"""
        # SESSION_LOG.md の初期化
        if not self.session_log.exists():
            self.session_log.write_text(
                f"""# Claude Code セッション記録

**プロジェクト**: {self.project_root.name}
**開始日時**: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}

---

""",
                encoding="utf-8",
            )

        # CURRENT_SESSION.md の初期化
        self.current_session.write_text(
            f"""# 現在のセッション

**セッションID**: {self.session_id}
**開始時刻**: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}
**プロジェクト**: {self.project_root.name}

## 作業内容

（リアルタイムで更新されます）

## 進捗

- 自動記録開始: {self.start_time.strftime('%H:%M:%S')}

""",
            encoding="utf-8",
        )

        # STATUS.md の初期化
        self._update_status()

        logger.success("セッションファイルを初期化しました")

    def _update_status(self):
        """ステータスファイルを更新"""
        self.update_count += 1
        status_content = f"""# セッションステータス

**最終更新**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**セッションID**: {self.session_id}

## 現在のタスク

_進行中の作業があればここに表示されます_

## 進行中の会話

## コンテキスト

- **project**: {self.project_root.name}
- **last_update**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **update_count**: {self.update_count}

## メモ

_クラッシュ時にはこのファイルから復元できます_

"""
        self.status_file.write_text(status_content, encoding="utf-8")

    def record_activity(self, activity: str):
        """アクティビティを記録"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # SESSION_LOG.md に追記
        with self.session_log.open("a", encoding="utf-8") as f:
            f.write(f"**{timestamp}**: {activity}\n\n")

        # SessionManager に保存
        self.session_manager.set("last_activity", activity)
        self.session_manager.set("last_activity_time", timestamp)

        # 即座に保存
        self.session_manager.save_session()

        logger.debug(f"アクティビティを記録: {activity}")

    def update_current_session(self):
        """現在のセッション情報を更新"""
        elapsed = datetime.now() - self.start_time
        hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)

        # CURRENT_SESSION.md を更新
        current_content = f"""# 現在のセッション

**セッションID**: {self.session_id}
**開始時刻**: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}
**経過時間**: {hours:02d}:{minutes:02d}:{seconds:02d}
**プロジェクト**: {self.project_root.name}

## 作業内容

セッション記録システムが正常に動作しています。

## 最新の更新

**更新回数**: {self.update_count}
**最終更新**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 復元ポイント

このセッションは60秒ごとに自動保存されています。
クラッシュ時には最新のバックアップから自動復元されます。

---

_このファイルはリアルタイムで自動更新されています_

"""
        self.current_session.write_text(current_content, encoding="utf-8")

        # ステータスも更新
        self._update_status()

    def create_recovery_checkpoint(self):
        """復元ポイントを作成"""
        recovery_dir = self.session_dir / "recovery"
        recovery_dir.mkdir(exist_ok=True)

        # 現在の状態を保存
        checkpoint_data = {
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_id,
            "status_file": str(self.status_file),
            "log_file": str(self.session_log),
            "git_commit": self._get_git_commit(),
            "working_directory": str(self.project_root),
        }

        checkpoint_file = recovery_dir / "last_stable.json"
        checkpoint_file.write_text(json.dumps(checkpoint_data, indent=2), encoding="utf-8")

        logger.debug("復元ポイントを作成しました")

    def _get_git_commit(self) -> str:
        """現在のGitコミットハッシュを取得"""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return "unknown"

    def _get_git_branch(self) -> str:
        """現在のGitブランチを取得"""
        try:
            result = subprocess.run(
                ["git", "branch", "--show-current"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return "unknown"

    def _get_git_status(self) -> dict:
        """Git状態を取得"""
        try:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                modified = [line[3:] for line in lines if line.startswith(" M")]
                added = [line[3:] for line in lines if line.startswith("??")]
                return {"modified": modified, "added": added, "total": len(lines) if lines[0] else 0}
        except Exception:
            pass
        return {"modified": [], "added": [], "total": 0}

    def detect_git_changes(self):
        """Git変更を検出してSESSION_LOG.mdに記録"""
        current_commit = self._get_git_commit()
        current_branch = self._get_git_branch()

        # コミットの変更を検出
        if current_commit != self.last_git_commit and current_commit != "unknown":
            # コミットメッセージを取得
            try:
                result = subprocess.run(
                    ["git", "log", "-1", "--pretty=format:%s"],
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                commit_msg = result.stdout.strip() if result.returncode == 0 else "Unknown"
            except Exception:
                commit_msg = "Unknown"

            activity = f"📝 Gitコミット検出: {current_commit[:8]} - {commit_msg}"
            self.record_activity(activity)
            self.last_git_commit = current_commit

        # ブランチの変更を検出
        if current_branch != self.last_branch and current_branch != "unknown":
            activity = f"🔀 ブランチ切り替え: {self.last_branch} → {current_branch}"
            self.record_activity(activity)
            self.last_branch = current_branch

    def record_periodic_activity(self):
        """定期的なアクティビティを記録（5分ごと）"""
        self.activity_counter += 1

        # 5分ごとに進捗を記録（5 * 60秒 / 60秒 = 5回ごと）
        if self.activity_counter % 5 == 0:
            git_status = self._get_git_status()
            elapsed = datetime.now() - self.start_time
            hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
            minutes, _ = divmod(remainder, 60)

            activity_parts = [
                f"⏱️ セッション継続中（経過時間: {hours}時間{minutes}分）",
            ]

            if git_status["total"] > 0:
                activity_parts.append(
                    f"変更ファイル数: {git_status['total']}件"
                )

            activity = " - ".join(activity_parts)
            self.record_activity(activity)

    def run(self):
        """デーモンのメインループ"""
        logger.info("セッション記録デーモンを開始します...")

        # 初期化
        self.initialize_session_files()

        # セッション開始を記録
        self.record_activity(
            f"🚀 セッション開始 (ID: {self.session_id}) - ブランチ: {self.last_branch}"
        )

        # セッションマネージャーの自動保存を開始
        self.session_manager.start_auto_save()

        logger.success("セッション記録システムが起動しました")
        logger.info("60秒ごとに自動保存されます")
        logger.info("Ctrl+Cで停止します")

        try:
            while True:
                # Git変更を検出
                self.detect_git_changes()

                # 定期的なアクティビティ記録
                self.record_periodic_activity()

                # 現在のセッション情報を更新
                self.update_current_session()

                # 復元ポイントを作成
                self.create_recovery_checkpoint()

                # 60秒待機
                time.sleep(60)

        except KeyboardInterrupt:
            logger.info("\n終了シグナルを受信しました")
            self.shutdown()

    def shutdown(self):
        """デーモンのシャットダウン"""
        logger.info("セッション記録デーモンを停止しています...")

        # 最終状態を保存
        self.update_current_session()
        self.create_recovery_checkpoint()

        # SessionManagerの自動保存を停止
        self.session_manager.stop_auto_save_thread()

        # 最終保存
        self.session_manager.save_session()

        # シャットダウンログ
        with self.session_log.open("a", encoding="utf-8") as f:
            f.write(f"\n---\n**セッション終了**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        logger.success("セッション記録デーモンを停止しました")


def main():
    """メイン関数"""
    # ログ設定
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
        level="INFO",
    )

    # ログファイルにも出力
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)
    logger.add(
        log_dir / "session_recorder.log",
        rotation="1 day",
        retention="7 days",
        level="DEBUG",
    )

    # デーモン起動
    daemon = SessionRecorderDaemon()
    daemon.run()


if __name__ == "__main__":
    main()

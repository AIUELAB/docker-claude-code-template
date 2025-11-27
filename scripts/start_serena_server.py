#!/usr/bin/env python3
"""
🚀 Serena MCP Server 自動起動スクリプト
Claude Code起動時に自動的にSerenaサーバーを起動する永続設定
"""

import atexit
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import psutil

# port_utilsをインポート
sys.path.insert(0, str(Path(__file__).parent))
from port_utils import check_http_endpoint, check_port_status, wait_for_port

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent

# ログファイル
LOG_FILE = PROJECT_ROOT / "logs" / "serena.log"
LOG_FILE.parent.mkdir(exist_ok=True)

# Serena設定
SERENA_CONFIG = {
    "command": "/Users/admin/.local/bin/uvx",
    "args": [
        "--from",
        "git+https://github.com/oraios/serena",
        "serena-mcp-server",
        "--transport", "sse",
        "--port", "8000",
        "--project", str(PROJECT_ROOT),
        "--enable-web-dashboard", "true",
        "--log-level", "INFO"
    ],
    "dashboard_url": "http://127.0.0.1:24282/dashboard/index.html",
    "api_url": "http://localhost:8000"
}

def log_message(message, level="INFO") -> None:
    """ログメッセージを記録"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}\n"

    print(f"🔹 {message}")

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_entry)

def is_serena_running():
    """Serenaサーバーが既に起動しているかチェック（RCA-Kaizen改善版）"""
    for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
        try:
            cmdline = proc.info.get('cmdline')
            if cmdline and 'serena-mcp-server' in ' '.join(cmdline):
                # プロセスがゾンビでないことを確認
                if proc.info.get('status') != psutil.STATUS_ZOMBIE:
                    # PIDが実際に応答するか確認
                    try:
                        os.kill(proc.info['pid'], 0)
                        return True, proc.info['pid']
                    except (ProcessLookupError, OSError):
                        log_message(f"PID {proc.info['pid']} は存在しません（スタレ）", "WARNING")
                        continue
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False, None

def kill_process_gracefully(pid: int, timeout: int = 5) -> bool:
    """プロセスをグレースフルに終了"""
    try:
        log_message(f"プロセス(PID: {pid})にSIGTERM送信...", "INFO")
        os.kill(pid, signal.SIGTERM)

        # タイムアウトまで待機
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                os.kill(pid, 0)
                time.sleep(0.5)
            except ProcessLookupError:
                log_message("プロセスが正常に終了しました", "SUCCESS")
                return True

        # タイムアウト後はSIGKILL
        log_message("タイムアウト、SIGKILL送信...", "WARNING")
        os.kill(pid, signal.SIGKILL)
        time.sleep(1)
        log_message("プロセスを強制終了しました", "INFO")
        return True

    except ProcessLookupError:
        log_message("プロセスは既に終了していました", "INFO")
        return True
    except Exception as e:
        log_message(f"プロセス終了エラー: {e}", "ERROR")
        return False

def start_serena_server() -> bool | None:
    """Serenaサーバーを起動"""
    try:
        port = 8000
        pid_file = PROJECT_ROOT / ".pids" / "serena.pid"
        pid_file.parent.mkdir(exist_ok=True)

        log_message("Serena MCPサーバー起動処理...", "INFO")
        log_message(f"ポート: {port}", "INFO")

        # ポート状態の詳細チェック
        status, existing_pid = check_port_status(port, "serena", pid_file)

        if status == 'reusable':
            log_message(f"✅ 既存のSerenaサーバー(PID: {existing_pid})を再利用します", "SUCCESS")
            log_message(f"ℹ️ ポート{port}で正常稼働中のため起動をスキップ", "INFO")

            # ヘルスチェック
            health_url = f"http://localhost:{port}/health"
            if check_http_endpoint(health_url):
                log_message("✅ ヘルスチェック成功", "SUCCESS")
                return True
            else:
                log_message("⚠️ ヘルスチェック失敗、再起動します", "WARNING")
                status = 'unhealthy'

        if status in {'unhealthy', 'occupied'}:
            log_message(f"⚠️ ポート{port}が不正な状態です (PID: {existing_pid})", "WARNING")
            if kill_process_gracefully(existing_pid):
                log_message("✅ 既存プロセスを終了しました", "INFO")
            else:
                log_message("❌ プロセス終了に失敗", "ERROR")
                return False
            time.sleep(1)

        elif status == 'available':
            log_message(f"✅ ポート{port}は利用可能です", "INFO")

        log_message("Serena MCPサーバーを起動しています...", "INFO")

        # コマンドを構築
        cmd = [SERENA_CONFIG["command"]] + SERENA_CONFIG["args"]

        # Serenaサーバーを起動（バックグラウンド）
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=PROJECT_ROOT
        )

        log_message(f"親プロセス起動 (PID: {process.pid})", "INFO")

        # 子プロセス（実際のserena-mcp-server）のPIDを取得
        # uvxは親プロセスとして起動し、実際のサーバーは子プロセスとして実行される
        actual_pid = process.pid  # デフォルトは親PID
        time.sleep(2)  # 子プロセスの起動を待機

        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                cmdline = proc.info.get('cmdline')
                if cmdline and 'serena-mcp-server' in ' '.join(cmdline):
                    # uvxの子プロセスを発見
                    if proc.ppid() == process.pid or proc.pid != process.pid:
                        actual_pid = proc.pid
                        log_message(f"実サーバープロセス検出 (PID: {actual_pid})", "INFO")
                        break
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            log_message(f"子プロセス検出警告: {e}, 親PIDを使用", "WARNING")

        # プロセスIDを記録（実際のサーバーPID）
        with open(pid_file, "w") as f:
            f.write(str(actual_pid))

        log_message(f"Serenaサーバーを起動しました (記録PID: {actual_pid})", "SUCCESS")

        # ポートが開くまで待機（タイムアウト30秒に延長 - RCA-Kaizen改善）
        log_message(f"⏳ ポート{port}の起動を待機中...", "INFO")
        if not wait_for_port(port, timeout=30):
            log_message("❌ サーバーが起動しませんでした（30秒タイムアウト）", "ERROR")
            log_message("ℹ️ uvx初回起動時は依存関係のダウンロードに時間がかかります", "INFO")
            return False

        log_message("✅ Serenaサーバーが正常に起動しています", "SUCCESS")
        log_message(f"📊 ダッシュボード: {SERENA_CONFIG['dashboard_url']}", "INFO")
        log_message(f"🔌 API: {SERENA_CONFIG['api_url']}", "INFO")

        # ヘルスチェック（リトライ機能追加 - RCA-Kaizen改善）
        health_url = f"http://localhost:{port}/health"
        health_ok = False
        for attempt in range(3):
            if check_http_endpoint(health_url):
                log_message("✅ ヘルスチェック成功", "SUCCESS")
                health_ok = True
                break
            else:
                log_message(f"⏳ ヘルスチェック試行 {attempt + 1}/3...", "INFO")
                time.sleep(2)

        if not health_ok:
            log_message("⚠️ ヘルスチェックは失敗しましたが起動は成功", "WARNING")
            log_message("ℹ️ /healthエンドポイントが未実装の可能性があります", "INFO")

        return True

    except Exception as e:
        log_message(f"Serenaサーバー起動エラー: {e!s}", "ERROR")
        return False

def update_startup_config() -> None:
    """起動設定にSerena自動起動を追加"""
    config_file = PROJECT_ROOT / "startup_config.json"

    try:
        # 既存の設定を読み込み
        if config_file.exists():
            with open(config_file, encoding="utf-8") as f:
                config = json.load(f)
        else:
            config = {}

        # Serena自動起動設定を追加
        if "serena_settings" not in config:
            config["serena_settings"] = {}

        config["serena_settings"].update({
            "auto_start_serena": True,
            "serena_port": 8000,
            "enable_dashboard": True,
            "dashboard_url": SERENA_CONFIG["dashboard_url"],
            "api_url": SERENA_CONFIG["api_url"],
            "project_path": str(PROJECT_ROOT)
        })

        # 設定を保存
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        log_message("起動設定を更新しました", "SUCCESS")

    except Exception as e:
        log_message(f"設定更新エラー: {e!s}", "ERROR")

def cleanup() -> None:
    """終了時のクリーンアップ"""
    pid_file = PROJECT_ROOT / ".serena_pid"
    if pid_file.exists():
        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())

            # プロセスが存在するか確認
            if psutil.pid_exists(pid):
                log_message(f"Serenaサーバー (PID: {pid}) を停止します", "INFO")
                os.kill(pid, signal.SIGTERM)
                time.sleep(2)

            # PIDファイルを削除
            pid_file.unlink()

        except Exception as e:
            log_message(f"クリーンアップエラー: {e}", "WARNING")

def main() -> int:
    """メイン処理"""
    log_message("=" * 50, "INFO")
    log_message("🚀 Serena自動起動スクリプト開始", "INFO")

    # クリーンアップハンドラを登録
    atexit.register(cleanup)

    # Serenaサーバーを起動
    if start_serena_server():
        # 起動設定を更新
        update_startup_config()

        log_message("=" * 50, "INFO")
        log_message("✨ Serena MCPサーバーが起動完了しました！", "SUCCESS")
        log_message("=" * 50, "INFO")

        # バックグラウンドで実行を継続
        print("\n📌 Serenaサーバーはバックグラウンドで実行中です")
        print("停止するには: pkill -f serena-mcp-server")

        return 0
    else:
        log_message("❌ Serenaサーバーの起動に失敗しました", "ERROR")
        return 1

if __name__ == "__main__":
    sys.exit(main())

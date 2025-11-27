#!/usr/bin/env python3
"""
統合MCPプロセス管理システム
Unified MCP Process Manager

MCPサーバーとサービスのライフサイクルを統一管理
"""

import json
import logging
import os
import socket
import subprocess
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

import psutil

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """サービス状態"""

    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass
class ServiceInfo:
    """サービス情報"""

    name: str
    service_type: str  # api_server, consultation, dashboard, serena, codex
    pid: int | None
    port: int | None
    command: str
    working_dir: str
    log_file: str | None
    status: str
    started_at: str | None
    project_root: str


class ProcessManager:
    """プロセス管理システム"""

    # PID管理ディレクトリ（プロジェクトごと）
    PID_DIR_NAME = ".mcp_pids"

    def __init__(self, project_root: str) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルートディレクトリ
        """
        self.project_root = Path(project_root).resolve()
        self.pid_dir = self.project_root / self.PID_DIR_NAME
        self.pid_dir.mkdir(exist_ok=True)

    def _get_pid_file(self, service_name: str) -> Path:
        """PIDファイルのパスを取得"""
        return self.pid_dir / f"{service_name}.pid"

    def _get_info_file(self, service_name: str) -> Path:
        """サービス情報ファイルのパスを取得"""
        return self.pid_dir / f"{service_name}.json"

    def is_process_running(self, pid: int) -> bool:
        """プロセスが実行中か確認"""
        try:
            process = psutil.Process(pid)
            return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return False

    def check_port_listening(self, port: int, timeout: float = 1.0) -> bool:
        """ポートがLISTEN状態か確認"""
        try:
            with socket.create_connection(("localhost", port), timeout=timeout):
                return True
        except (TimeoutError, OSError, ConnectionRefusedError):
            return False

    def check_http_health(self, url: str, timeout: float = 2.0) -> bool:
        """HTTPヘルスチェックを実行"""
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                return response.status == 200
        except Exception:
            return False

    def comprehensive_health_check(
        self, service_name: str, service_type: str, port: int | None = None
    ) -> tuple[bool, str]:
        """
        多段階ヘルスチェック

        Args:
            service_name: サービス名
            service_type: サービスタイプ
            port: ポート番号（該当サービスの場合）

        Returns:
            (健全性, 詳細メッセージ)
        """
        # Stage 1: プロセス存在確認
        pid_file = self._get_pid_file(service_name)
        if not pid_file.exists():
            return False, f"PIDファイルが存在しません: {pid_file}"

        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())
        except Exception as e:
            return False, f"PIDファイル読み込みエラー: {e}"

        if not self.is_process_running(pid):
            return False, f"プロセス(PID {pid})が死亡しています"

        # Stage 2: ポート開放確認（該当サービスのみ）
        if port:
            if not self.check_port_listening(port):
                return False, f"ポート{port}がリスニングしていません"

        # Stage 3: HTTPヘルスチェック（該当サービスのみ）
        health_endpoints = {
            "serena": lambda p: f"http://localhost:{p}/health",
            "consultation_api": lambda p: f"http://localhost:{p}/health",
            "codex": lambda p: f"http://localhost:{p}/health",
        }

        if service_type in health_endpoints and port:
            endpoint = health_endpoints[service_type](port)
            if not self.check_http_health(endpoint):
                return False, f"HTTPヘルスチェック失敗: {endpoint}"

        return True, "正常"

    def get_service_status(
        self, service_name: str, health_check: dict | None = None
    ) -> ServiceStatus:
        """
        サービスの状態を取得

        Args:
            service_name: サービス名
            health_check: ヘルスチェック設定
                - method: "port" | "http" | "pid" (default: "pid")
                - port: ポート番号 (method="port"の場合)
                - url: HTTPエンドポイントURL (method="http"の場合)
                - timeout: タイムアウト秒数

        Returns:
            サービス状態
        """
        pid_file = self._get_pid_file(service_name)

        if not pid_file.exists():
            return ServiceStatus.STOPPED

        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())

            # ヘルスチェック設定がある場合はそれを使用
            if health_check:
                method = health_check.get("method", "pid")
                timeout = health_check.get("timeout", 2.0)

                if method == "port":
                    # ポートベースのヘルスチェック
                    port = health_check.get("port")
                    if port and self.check_port_listening(port, timeout):
                        return ServiceStatus.RUNNING
                    else:
                        return ServiceStatus.FAILED

                elif method == "http":
                    # HTTPベースのヘルスチェック
                    url = health_check.get("url")
                    if url and self.check_http_health(url, timeout):
                        return ServiceStatus.RUNNING
                    else:
                        return ServiceStatus.FAILED

            # デフォルト: PIDベースのチェック
            if self.is_process_running(pid):
                return ServiceStatus.RUNNING
            else:
                # PIDファイルが存在するがプロセスが死んでいる
                return ServiceStatus.FAILED

        except (ValueError, FileNotFoundError):
            return ServiceStatus.UNKNOWN

    def start_service(
        self,
        service_name: str,
        command: list[str],
        service_type: str,
        port: int | None = None,
        log_file: str | None = None,
        env: dict[str, str] | None = None,
    ) -> int:
        """
        サービスを起動

        Args:
            service_name: サービス名
            command: 実行コマンド
            service_type: サービスタイプ
            port: ポート番号
            log_file: ログファイルパス
            env: 環境変数

        Returns:
            プロセスID
        """
        # 既に起動中か確認
        status = self.get_service_status(service_name)
        if status == ServiceStatus.RUNNING:
            pid = self.get_service_pid(service_name)
            logger.info(f"Service {service_name} is already running (PID: {pid})")
            return pid

        # ログファイルの準備
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            stdout = open(log_path, "a")
            stderr = subprocess.STDOUT
        else:
            stdout = subprocess.DEVNULL
            stderr = subprocess.DEVNULL

        # 環境変数の準備
        process_env = os.environ.copy()
        if env:
            process_env.update(env)

        # プロセスを起動
        try:
            process = subprocess.Popen(
                command,
                stdout=stdout,
                stderr=stderr,
                cwd=str(self.project_root),
                env=process_env,
                start_new_session=True,  # デーモン化
            )

            pid = process.pid

            # PIDファイルに保存
            pid_file = self._get_pid_file(service_name)
            with open(pid_file, "w") as f:
                f.write(str(pid))

            # サービス情報を保存
            service_info = ServiceInfo(
                name=service_name,
                service_type=service_type,
                pid=pid,
                port=port,
                command=" ".join(command),
                working_dir=str(self.project_root),
                log_file=log_file,
                status=ServiceStatus.RUNNING.value,
                started_at=datetime.now().isoformat(),
                project_root=str(self.project_root),
            )

            info_file = self._get_info_file(service_name)
            with open(info_file, "w") as f:
                json.dump(asdict(service_info), f, indent=2)

            logger.info(f"Started service {service_name} (PID: {pid}, Port: {port})")

            return pid

        except Exception as e:
            logger.error(f"Failed to start service {service_name}: {e}")
            raise

    def stop_service(self, service_name: str, timeout: int = 10) -> bool:
        """
        サービスを停止

        Args:
            service_name: サービス名
            timeout: タイムアウト秒数

        Returns:
            停止成功かどうか
        """
        pid = self.get_service_pid(service_name)
        if not pid:
            logger.warning(f"Service {service_name} is not running")
            return True

        try:
            process = psutil.Process(pid)

            # SIGTERMを送信
            process.terminate()

            # プロセスの終了を待つ
            try:
                process.wait(timeout=timeout)
                logger.info(f"Service {service_name} (PID: {pid}) stopped gracefully")
            except psutil.TimeoutExpired:
                # タイムアウトした場合はSIGKILLを送信
                logger.warning(
                    f"Service {service_name} (PID: {pid}) did not stop, " "sending SIGKILL"
                )
                process.kill()
                process.wait(timeout=5)

            # PIDファイルとinfo削除
            self._cleanup_service_files(service_name)

            return True

        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logger.error(f"Failed to stop service {service_name}: {e}")
            self._cleanup_service_files(service_name)
            return False

    def restart_service(self, service_name: str, command: list[str] | None = None, **kwargs) -> int:
        """サービスを再起動"""
        # 既存のサービス情報を取得
        service_info = self.get_service_info(service_name)

        # 停止
        self.stop_service(service_name)

        # 起動（コマンドが指定されていない場合は既存のコマンドを使用）
        if command is None and service_info:
            command = service_info.command.split()

        if command:
            return self.start_service(service_name, command, **kwargs)
        else:
            raise ValueError(f"No command available for service {service_name}")

    def get_service_pid(self, service_name: str) -> int | None:
        """サービスのPIDを取得"""
        pid_file = self._get_pid_file(service_name)

        if not pid_file.exists():
            return None

        try:
            with open(pid_file) as f:
                pid = int(f.read().strip())

            if self.is_process_running(pid):
                return pid
            else:
                return None
        except (ValueError, FileNotFoundError):
            return None

    def get_service_info(self, service_name: str) -> ServiceInfo | None:
        """サービス情報を取得"""
        info_file = self._get_info_file(service_name)

        if not info_file.exists():
            return None

        try:
            with open(info_file) as f:
                data = json.load(f)
                return ServiceInfo(**data)
        except (json.JSONDecodeError, FileNotFoundError):
            return None

    def list_services(self) -> list[ServiceInfo]:
        """全サービス一覧を取得"""
        services = []

        for info_file in self.pid_dir.glob("*.json"):
            service_name = info_file.stem
            service_info = self.get_service_info(service_name)

            if service_info:
                # 現在の状態を更新
                status = self.get_service_status(service_name)
                service_info.status = status.value
                services.append(service_info)

        return services

    def cleanup_dead_services(self) -> None:
        """死んだサービスのファイルをクリーンアップ"""
        for info_file in self.pid_dir.glob("*.json"):
            service_name = info_file.stem
            status = self.get_service_status(service_name)

            if status in [ServiceStatus.STOPPED, ServiceStatus.FAILED, ServiceStatus.UNKNOWN]:
                self._cleanup_service_files(service_name)
                logger.info(f"Cleaned up dead service: {service_name}")

    def _cleanup_service_files(self, service_name: str) -> None:
        """サービス関連ファイルを削除"""
        pid_file = self._get_pid_file(service_name)
        info_file = self._get_info_file(service_name)

        if pid_file.exists():
            pid_file.unlink()

        if info_file.exists():
            info_file.unlink()

    def pre_start_validation(
        self, service_name: str, port: int | None = None, port_manager=None
    ) -> tuple[bool, str]:
        """
        起動前の多段階検証

        Args:
            service_name: サービス名
            port: ポート番号
            port_manager: PortManagerインスタンス

        Returns:
            (成功, メッセージ) のタプル
        """
        # 1. サービスが既に起動中でないか確認
        status = self.get_service_status(service_name)
        if status == ServiceStatus.RUNNING:
            pid = self.get_service_pid(service_name)
            return False, f"Service {service_name} is already running (PID: {pid})"

        # 2. ポートが指定されている場合、利用可能か確認
        if port and port_manager:
            if not port_manager.verify_port_exclusive(port):
                return False, f"Port {port} is not available for {service_name}"

        # 3. 古いPIDファイルのクリーンアップ
        pid_file = self._get_pid_file(service_name)
        if pid_file.exists():
            logger.warning(f"Cleaning up stale PID file for {service_name}")
            self._cleanup_service_files(service_name)

        return True, "Validation passed"

    def start_service_safe(
        self,
        service_name: str,
        command: list[str],
        service_type: str,
        port: int | None = None,
        log_file: str | None = None,
        env: dict[str, str] | None = None,
        port_manager=None,
        health_check: dict | None = None,
        startup_timeout: float = 5.0,
        max_retries: int = 2,
    ) -> int:
        """
        安全なサービス起動（多段階検証付き）

        Args:
            service_name: サービス名
            command: 実行コマンド
            service_type: サービスタイプ
            port: ポート番号
            log_file: ログファイルパス
            env: 環境変数
            port_manager: PortManagerインスタンス
            health_check: ヘルスチェック設定
            startup_timeout: 起動タイムアウト秒数
            max_retries: 最大リトライ回数

        Returns:
            プロセスID

        Raises:
            RuntimeError: 起動失敗
        """
        import time

        for attempt in range(max_retries):
            try:
                # 起動前検証
                validation_ok, validation_msg = self.pre_start_validation(
                    service_name, port, port_manager
                )
                if not validation_ok:
                    if attempt < max_retries - 1:
                        logger.warning(
                            f"Pre-start validation failed (attempt {attempt + 1}): {validation_msg}, retrying..."
                        )
                        time.sleep(1.0)
                        continue
                    else:
                        raise RuntimeError(f"Pre-start validation failed: {validation_msg}")

                # ポート再検証（Race Condition対策）
                if port and port_manager:
                    if not port_manager.verify_port_exclusive(port):
                        if attempt < max_retries - 1:
                            logger.warning(
                                f"Port {port} became unavailable before start (attempt {attempt + 1}), retrying..."
                            )
                            time.sleep(1.0)
                            continue
                        else:
                            raise RuntimeError(f"Port {port} is not available")

                # サービス起動（既存メソッド使用）
                pid = self.start_service(
                    service_name=service_name,
                    command=command,
                    service_type=service_type,
                    port=port,
                    log_file=log_file,
                    env=env,
                )

                # 起動後ヘルスチェック
                logger.info(
                    f"Performing post-start health check for {service_name} (timeout: {startup_timeout}s)"
                )
                start_time = time.time()
                health_ok = False

                while time.time() - start_time < startup_timeout:
                    # プロセスが生きているか確認
                    if not self.is_process_running(pid):
                        raise RuntimeError(f"Process {pid} died immediately after start")

                    # ヘルスチェック実行
                    if health_check:
                        status = self.get_service_status(service_name, health_check)
                        if status == ServiceStatus.RUNNING:
                            health_ok = True
                            break
                    elif port:
                        # ポートベースの簡易チェック
                        if self.check_port_listening(port, timeout=0.5):
                            health_ok = True
                            break
                    else:
                        # プロセスが生きていればOK
                        health_ok = True
                        break

                    time.sleep(0.2)

                if not health_ok:
                    logger.error(f"Health check failed for {service_name} after {startup_timeout}s")
                    # ロールバック: プロセスを停止
                    self.stop_service(service_name, timeout=5)

                    if attempt < max_retries - 1:
                        logger.warning(
                            f"Retrying start for {service_name} (attempt {attempt + 2}/{max_retries})"
                        )
                        time.sleep(1.0)
                        continue
                    else:
                        raise RuntimeError(
                            f"Service {service_name} failed health check after {startup_timeout}s"
                        )

                logger.info(
                    f"✅ Service {service_name} started successfully "
                    f"(PID: {pid}, Port: {port}, attempt {attempt + 1})"
                )
                return pid

            except Exception as e:
                logger.error(
                    f"Start attempt {attempt + 1}/{max_retries} failed for {service_name}: {e}"
                )

                # クリーンアップ
                try:
                    self.stop_service(service_name, timeout=3)
                except Exception as cleanup_error:
                    logger.warning(f"Cleanup failed for {service_name}: {cleanup_error}")

                if attempt >= max_retries - 1:
                    raise RuntimeError(
                        f"Failed to start {service_name} after {max_retries} attempts"
                    ) from e

                time.sleep(1.0 * (attempt + 1))

        raise RuntimeError(f"Unexpected error in start_service_safe for {service_name}")

    def find_pid_by_port(self, port: int) -> int | None:
        """
        ポート番号から実プロセスのPIDを検出

        Args:
            port: ポート番号

        Returns:
            PID（見つからない場合はNone）
        """
        try:
            for conn in psutil.net_connections(kind="inet"):
                if conn.status == psutil.CONN_LISTEN and conn.laddr.port == port:
                    return conn.pid
        except (psutil.AccessDenied, AttributeError):
            # Fallback: lsof使用
            try:
                result = subprocess.run(
                    ["lsof", "-i", f":{port}", "-t"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if result.returncode == 0 and result.stdout.strip():
                    return int(result.stdout.strip().split("\n")[0])
            except Exception as e:
                logger.warning(f"lsof fallback failed for port {port}: {e}")

        return None

    def sync_pid_files_with_reality(self) -> dict[str, dict[str, int | None]]:
        """
        PIDファイルと実プロセス状態を同期

        既知のポートマッピングを使用して、PIDファイルを実プロセスで更新します。

        Returns:
            同期結果 {service_name: {"old_pid": int, "new_pid": int}}
        """
        # 既知のサービス→ポートマッピング
        known_ports = {
            "serena": 8000,
            "codex": 8400,
            "consultation_api": 8002,
        }

        results = {}

        for service_name, port in known_ports.items():
            info_file = self._get_info_file(service_name)
            if not info_file.exists():
                continue

            try:
                with open(info_file) as f:
                    info = json.load(f)

                old_pid = info.get("pid")
                if old_pid and self.is_process_running(old_pid):
                    # PIDは有効
                    continue

                # ポートから実PIDを探す
                actual_pid = self.find_pid_by_port(port)
                if actual_pid:
                    logger.info(
                        f"Syncing {service_name}: PID {old_pid} → {actual_pid} (port {port})"
                    )

                    # JSONファイルを更新
                    info["pid"] = actual_pid
                    info["port"] = port
                    info["started_at"] = datetime.now().isoformat()
                    info["status"] = ServiceStatus.RUNNING.value

                    with open(info_file, "w") as f:
                        json.dump(info, f, indent=2)

                    # .pidファイルも更新
                    pid_file = self._get_pid_file(service_name)
                    with open(pid_file, "w") as f:
                        f.write(str(actual_pid))

                    results[service_name] = {"old_pid": old_pid, "new_pid": actual_pid}

            except Exception as e:
                logger.error(f"Failed to sync {service_name}: {e}")

        return results

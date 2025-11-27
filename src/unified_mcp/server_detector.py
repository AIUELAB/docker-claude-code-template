#!/usr/bin/env python3
"""
MCPサーバー自動検出システム
MCP Server Auto-Detection System

プロジェクト内の潜在的なMCPサーバーを自動検出
"""

import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from .config_manager import MCPServerConfig
from .server_registry import ServerRegistry

logger = logging.getLogger(__name__)


@dataclass
class DetectedServer:
    """検出されたサーバー情報"""

    name: str
    file_path: Path
    server_type: str
    confidence: float  # 0.0-1.0
    suggested_port: int | None
    suggested_command: list[str]
    detection_reason: str


class ServerDetector:
    """
    MCPサーバー自動検出システム

    プロジェクトをスキャンして潜在的なMCPサーバーを検出:
    - Pythonファイル（*_server.py, *_mcp.py）
    - package.jsonのMCP依存関係
    - Dockerfileのポート公開
    """

    # 検出パターン
    PYTHON_SERVER_PATTERNS = [r".*_server\.py$", r".*_mcp\.py$", r".*mcp_server\.py$"]

    # サーバータイプの推論キーワード
    TYPE_KEYWORDS = {
        "api": ["fastapi", "flask", "rest", "api", "endpoint"],
        "dashboard": ["dashboard", "streamlit", "gradio", "web"],
        "consultation": ["consultation", "consult", "協議"],
        "custom": [],  # フォールバック
    }

    def __init__(self, project_root: str | None = None) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
        """
        if project_root:
            self.project_root = Path(project_root).resolve()
        else:
            self.project_root = Path.cwd()

        self.registry = ServerRegistry(str(self.project_root))
        logger.info(f"Initialized ServerDetector at {self.project_root}")

    def scan_project(self) -> list[DetectedServer]:
        """
        プロジェクトをスキャンして潜在的なサーバーを検出

        Returns:
            検出されたサーバーのリスト
        """
        detected_servers = []

        # Pythonファイルをスキャン
        detected_servers.extend(self._scan_python_files())

        # package.jsonをスキャン
        detected_servers.extend(self._scan_package_json())

        # Dockerfileをスキャン
        detected_servers.extend(self._scan_dockerfile())

        logger.info(f"Detected {len(detected_servers)} potential servers")
        return detected_servers

    def _scan_python_files(self) -> list[DetectedServer]:
        """Pythonファイルをスキャン"""
        detected = []

        # src/配下を優先的に探す
        search_dirs = [self.project_root / "src", self.project_root]

        for search_dir in search_dirs:
            if not search_dir.exists():
                continue

            for py_file in search_dir.rglob("*.py"):
                # パターンマッチング
                for pattern in self.PYTHON_SERVER_PATTERNS:
                    if re.match(pattern, py_file.name):
                        server = self._analyze_python_file(py_file)
                        if server:
                            detected.append(server)
                        break

        return detected

    def _analyze_python_file(self, file_path: Path) -> DetectedServer | None:
        """Pythonファイルを分析してサーバー情報を抽出"""
        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()

            # サーバー名を推測
            name = file_path.stem

            # サーバータイプを推測
            server_type = self._infer_server_type(content, name)

            # ポート番号を検出
            port = self._detect_port(content)

            # 信頼度を計算
            confidence = self._calculate_confidence(content, server_type)

            # 検出理由
            reason = f"Pattern match: {file_path.name}"

            return DetectedServer(
                name=name,
                file_path=file_path,
                server_type=server_type,
                confidence=confidence,
                suggested_port=port,
                suggested_command=["python3", str(file_path.relative_to(self.project_root))],
                detection_reason=reason,
            )

        except Exception as e:
            logger.debug(f"Failed to analyze {file_path}: {e}")
            return None

    def _infer_server_type(self, content: str, filename: str) -> str:
        """ファイル内容とファイル名からサーバータイプを推測"""
        content_lower = content.lower()
        filename_lower = filename.lower()

        # キーワードベースの推論
        for server_type, keywords in self.TYPE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in content_lower or keyword in filename_lower:
                    return server_type

        return "custom"

    def _detect_port(self, content: str) -> int | None:
        """ファイル内容からポート番号を検出"""
        # よくあるパターン
        patterns = [
            r"port\s*=\s*(\d+)",
            r"PORT\s*=\s*(\d+)",
            r"listen\s*\(\s*(\d+)",
            r"--port[=\s]+(\d+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                port = int(match.group(1))
                if 1024 <= port <= 65535:
                    return port

        return None

    def _calculate_confidence(self, content: str, server_type: str) -> float:
        """検出の信頼度を計算"""
        confidence = 0.5  # ベース信頼度

        # MCPキーワードが含まれているか
        if "mcp" in content.lower():
            confidence += 0.2

        # サーバー関連のインポートがあるか
        if any(imp in content for imp in ["fastapi", "flask", "uvicorn", "gunicorn"]):
            confidence += 0.2

        # ポート番号が検出されたか
        if self._detect_port(content):
            confidence += 0.1

        return min(confidence, 1.0)

    def _scan_package_json(self) -> list[DetectedServer]:
        """package.jsonからMCP依存関係を検出"""
        detected = []
        package_json = self.project_root / "package.json"

        if not package_json.exists():
            return detected

        try:
            with open(package_json, encoding="utf-8") as f:
                data = json.load(f)

            # dependencies と devDependencies をチェック
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

            for package_name, _version in deps.items():
                # MCPパッケージを検出
                if "mcp" in package_name.lower() or "@modelcontextprotocol" in package_name:
                    server_name = package_name.replace("@modelcontextprotocol/", "").replace(
                        "-", "_"
                    )

                    detected.append(
                        DetectedServer(
                            name=server_name,
                            file_path=package_json,
                            server_type="custom",
                            confidence=0.7,
                            suggested_port=None,
                            suggested_command=["npx", package_name],
                            detection_reason="Found in package.json dependencies",
                        )
                    )

        except Exception as e:
            logger.debug(f"Failed to scan package.json: {e}")

        return detected

    def _scan_dockerfile(self) -> list[DetectedServer]:
        """DockerfileからEXPOSEポートを検出"""
        detected = []
        dockerfile = self.project_root / "Dockerfile"

        if not dockerfile.exists():
            return detected

        try:
            with open(dockerfile, encoding="utf-8") as f:
                content = f.read()

            # EXPOSE命令を検出
            expose_pattern = r"EXPOSE\s+(\d+)"
            for match in re.finditer(expose_pattern, content):
                port = int(match.group(1))

                detected.append(
                    DetectedServer(
                        name=f"docker_service_{port}",
                        file_path=dockerfile,
                        server_type="custom",
                        confidence=0.6,
                        suggested_port=port,
                        suggested_command=["docker", "run", "-p", f"{port}:{port}"],
                        detection_reason=f"Found EXPOSE {port} in Dockerfile",
                    )
                )

        except Exception as e:
            logger.debug(f"Failed to scan Dockerfile: {e}")

        return detected

    def suggest_config(self, detected: DetectedServer) -> MCPServerConfig:
        """
        検出されたサーバーから推奨設定を生成

        Args:
            detected: 検出されたサーバー

        Returns:
            推奨MCPサーバー設定
        """
        # サーバータイプに基づいてポート範囲を取得
        server_type_spec = self.registry.get_server_type(detected.server_type)

        # ポートを決定
        port = None
        if server_type_spec and server_type_spec.requires_port:
            if detected.suggested_port:
                port = detected.suggested_port
            else:
                # 推奨範囲の最初のポートを提案
                port = server_type_spec.port_range[0]

        # MCPServerConfigを生成
        config = MCPServerConfig(
            name=detected.name,
            type=detected.server_type,
            enabled=False,  # デフォルトでは無効
            port=port,
            command=detected.suggested_command,
            env=None,
            auto_start=False,
            depends_on=None,
        )

        return config

    def print_detection_report(self, detected_servers: list[DetectedServer]) -> None:
        """検出レポートを表示"""
        print("\n" + "=" * 70)
        print("MCPサーバー検出レポート")
        print("=" * 70)

        if not detected_servers:
            print("\n検出されたサーバーはありません")
        else:
            print(f"\n🔍 検出されたサーバー ({len(detected_servers)}件):")

            # 信頼度順にソート
            sorted_servers = sorted(detected_servers, key=lambda s: s.confidence, reverse=True)

            for server in sorted_servers:
                confidence_percent = int(server.confidence * 100)
                confidence_icon = (
                    "🟢" if server.confidence >= 0.7 else "🟡" if server.confidence >= 0.5 else "🔴"
                )

                print(f"\n  {confidence_icon} {server.name} ({confidence_percent}% 信頼度)")
                print(f"     タイプ: {server.server_type}")
                print(f"     ファイル: {server.file_path.relative_to(self.project_root)}")
                if server.suggested_port:
                    print(f"     推奨ポート: {server.suggested_port}")
                print(f"     コマンド: {' '.join(server.suggested_command)}")
                print(f"     理由: {server.detection_reason}")

        print("\n" + "=" * 70)

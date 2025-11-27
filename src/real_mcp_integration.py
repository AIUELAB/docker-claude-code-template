#!/usr/bin/env python3
"""
実際のMCPサーバー統合実装

Claude CodeとCodex MCPサーバーの実際の接続と協議を行います。
"""

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import aiohttp

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===========================================
# MCPサーバー設定
# ===========================================


@dataclass
class MCPServerConfig:
    """MCPサーバー設定"""

    name: str
    command: str
    args: list[str]
    env: dict[str, str]
    transport: str  # stdio, http, sse
    timeout: int = 30


class RealMCPConnector:
    """実際のMCPサーバーコネクター"""

    def __init__(self) -> None:
        self.servers: dict[str, MCPServerConfig] = self._load_mcp_config()
        self.active_connections: dict[str, Any] = {}

    def _load_mcp_config(self) -> dict[str, MCPServerConfig]:
        """MCP設定をロード"""

        # claude_desktop_config.jsonから設定読み込み
        config_path = "mcp-config/claude_desktop_config.json"

        if not os.path.exists(config_path):
            logger.warning(f"MCP config not found: {config_path}")
            return {}

        with open(config_path) as f:
            config = json.load(f)

        servers = {}

        # MCPサーバー設定を解析
        for name, server_config in config.get("mcpServers", {}).items():
            if name == "codex":
                # Codex MCPサーバー設定
                servers["codex"] = MCPServerConfig(
                    name="codex",
                    command=server_config.get("command", "codex"),
                    args=server_config.get("args", []),
                    env=server_config.get("env", {}),
                    transport="stdio",
                )

            elif name == "filesystem":
                # Filesystemサーバー（Claude Code相当）
                servers["filesystem"] = MCPServerConfig(
                    name="filesystem",
                    command=server_config.get("command", "npx"),
                    args=server_config.get("args", []),
                    env=server_config.get("env", {}),
                    transport="stdio",
                )

        return servers

    async def connect_server(self, server_name: str) -> bool:
        """MCPサーバーに接続"""

        if server_name not in self.servers:
            logger.error(f"Server {server_name} not found in config")
            return False

        server = self.servers[server_name]

        try:
            if server.transport == "stdio":
                # stdioトランスポート
                process = await asyncio.create_subprocess_exec(
                    server.command,
                    *server.args,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env={**os.environ, **server.env},
                )

                self.active_connections[server_name] = {"type": "stdio", "process": process}

                logger.info(f"Connected to {server_name} via stdio")
                return True

            elif server.transport == "http":
                # HTTPトランスポート
                session = aiohttp.ClientSession()
                self.active_connections[server_name] = {
                    "type": "http",
                    "session": session,
                    "base_url": server.env.get("BASE_URL", "http://localhost:8080"),
                }

                logger.info(f"Connected to {server_name} via HTTP")
                return True

        except Exception as e:
            logger.error(f"Failed to connect to {server_name}: {e}")
            return False

    async def send_request(
        self, server_name: str, method: str, params: dict[str, Any]
    ) -> dict[str, Any] | None:
        """MCPサーバーにリクエスト送信"""

        if server_name not in self.active_connections:
            if not await self.connect_server(server_name):
                return None

        connection = self.active_connections[server_name]

        try:
            if connection["type"] == "stdio":
                # JSON-RPCリクエスト作成
                request = {
                    "jsonrpc": "2.0",
                    "id": str(time.time()),
                    "method": method,
                    "params": params,
                }

                process = connection["process"]

                # リクエスト送信
                request_json = json.dumps(request) + "\n"
                process.stdin.write(request_json.encode())
                await process.stdin.drain()

                # レスポンス受信
                response_line = await asyncio.wait_for(process.stdout.readline(), timeout=30)

                response = json.loads(response_line.decode())

                if "error" in response:
                    logger.error(f"MCP error: {response['error']}")
                    return None

                return response.get("result")

            elif connection["type"] == "http":
                # HTTPリクエスト
                session = connection["session"]
                base_url = connection["base_url"]

                async with session.post(
                    f"{base_url}/{method}", json=params, timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        logger.error(f"HTTP error: {response.status}")
                        return None

        except TimeoutError:
            logger.error(f"Request timeout for {server_name}")
            return None
        except Exception as e:
            logger.error(f"Request failed for {server_name}: {e}")
            return None

    async def disconnect_all(self) -> None:
        """全サーバー切断"""

        for name, connection in self.active_connections.items():
            try:
                if connection["type"] == "stdio":
                    process = connection["process"]
                    process.terminate()
                    await process.wait()
                elif connection["type"] == "http":
                    await connection["session"].close()

                logger.info(f"Disconnected from {name}")
            except Exception as e:
                logger.warning(f"Failed to disconnect from {name}: {e}")

        self.active_connections.clear()


# ===========================================
# 実際の協議実装
# ===========================================


class RealConsultationSystem:
    """実際のClaude/Codex協議システム"""

    def __init__(self) -> None:
        self.mcp_connector = RealMCPConnector()
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")

    async def consult_with_claude(self, query: str, context: dict[str, Any]) -> str:
        """Claude Codeで処理"""

        # 方法1: Anthropic API直接使用
        if self.anthropic_api_key:
            return await self._call_anthropic_api(query, context)

        # 方法2: MCP filesystem経由
        result = await self.mcp_connector.send_request(
            "filesystem", "analyze", {"query": query, "context": context}
        )

        if result:
            return result.get("response", "Claude処理失敗")

        # フォールバック
        return f"[Claude Mock] {query}に対する分析結果"

    async def consult_with_codex(self, query: str, context: dict[str, Any]) -> str:
        """Codex MCPで処理"""

        # 方法1: Codex MCPサーバー使用
        result = await self.mcp_connector.send_request(
            "codex", "process", {"prompt": query, "context": context, "model": "gpt-4o"}
        )

        if result:
            return result.get("response", "Codex処理失敗")

        # 方法2: OpenAI API直接使用
        if self.openai_api_key:
            return await self._call_openai_api(query, context)

        # フォールバック
        return f"[Codex Mock] {query}に対する分析結果"

    async def _call_anthropic_api(self, query: str, context: dict[str, Any]) -> str:
        """Anthropic API直接呼び出し"""

        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "x-api-key": self.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }

                data = {
                    "model": "claude-3-opus-20240229",
                    "max_tokens": 1000,
                    "messages": [
                        {
                            "role": "user",
                            "content": f"Context: {json.dumps(context)}\n\nQuery: {query}",
                        }
                    ],
                }

                async with session.post(
                    "https://api.anthropic.com/v1/messages", headers=headers, json=data
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result["content"][0]["text"]
                    else:
                        logger.error(f"Anthropic API error: {response.status}")
                        return "Claude API呼び出し失敗"

        except Exception as e:
            logger.error(f"Anthropic API error: {e}")
            return "Claude API呼び出しエラー"

    async def _call_openai_api(self, query: str, context: dict[str, Any]) -> str:
        """OpenAI API直接呼び出し"""

        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"Bearer {self.openai_api_key}",
                    "Content-Type": "application/json",
                }

                data = {
                    "model": "gpt-4",
                    "messages": [
                        {"role": "system", "content": "You are a helpful coding assistant."},
                        {
                            "role": "user",
                            "content": f"Context: {json.dumps(context)}\n\nQuery: {query}",
                        },
                    ],
                    "max_tokens": 1000,
                }

                async with session.post(
                    "https://api.openai.com/v1/chat/completions", headers=headers, json=data
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result["choices"][0]["message"]["content"]
                    else:
                        logger.error(f"OpenAI API error: {response.status}")
                        return "Codex API呼び出し失敗"

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return "Codex API呼び出しエラー"

    async def perform_consultation(
        self, query: str, context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """実際の協議を実行"""

        if context is None:
            context = {}

        logger.info("=== 実際の協議開始 ===")
        logger.info(f"Query: {query}")

        # 並列で両方のシステムに問い合わせ
        claude_task = asyncio.create_task(self.consult_with_claude(query, context))
        codex_task = asyncio.create_task(self.consult_with_codex(query, context))

        # 両方の結果を待つ
        start_time = time.time()
        claude_result, codex_result = await asyncio.gather(claude_task, codex_task)
        elapsed_time = time.time() - start_time

        # 結果の分析と合意形成
        consensus = self._reach_consensus(claude_result, codex_result)

        result = {
            "query": query,
            "claude_response": claude_result,
            "codex_response": codex_result,
            "consensus": consensus,
            "confidence": self._calculate_confidence(claude_result, codex_result),
            "elapsed_time": elapsed_time,
            "timestamp": datetime.now().isoformat(),
        }

        logger.info(f"=== 協議完了 (時間: {elapsed_time:.2f}秒) ===")

        return result

    def _reach_consensus(self, claude_result: str, codex_result: str) -> str:
        """合意形成"""

        # 簡易的な合意形成ロジック
        if claude_result == codex_result:
            return f"完全合意: {claude_result}"

        # 両方の結果を統合
        return f"""
協議結果の統合:

【Claude Codeの見解】
{claude_result[:500]}

【Codex MCPの見解】
{codex_result[:500]}

【統合された推奨事項】
両システムの分析を総合すると、以下のアプローチが推奨されます:
1. 両者の共通点を基盤として採用
2. 相違点については、より保守的なアプローチを選択
3. 必要に応じて段階的な実装を検討
"""

    def _calculate_confidence(self, claude_result: str, codex_result: str) -> float:
        """信頼度計算"""

        # 簡易的な信頼度計算
        if not claude_result or not codex_result:
            return 0.3

        # 結果の類似度で信頼度を計算
        common_words = set(claude_result.split()) & set(codex_result.split())
        all_words = set(claude_result.split()) | set(codex_result.split())

        if len(all_words) == 0:
            return 0.5

        similarity = len(common_words) / len(all_words)

        # 0.5〜1.0の範囲に正規化
        return 0.5 + (similarity * 0.5)

    async def cleanup(self) -> None:
        """クリーンアップ"""
        await self.mcp_connector.disconnect_all()


# ===========================================
# テストケース
# ===========================================


class RealConsultationTester:
    """実動作テスター"""

    def __init__(self) -> None:
        self.consultation_system = RealConsultationSystem()

    async def test_simple_query(self) -> None:
        """シンプルなクエリテスト"""

        print("\n" + "=" * 60)
        print("テスト1: シンプルなクエリ")
        print("=" * 60)

        result = await self.consultation_system.perform_consultation(
            query="Pythonでリストを効率的にソートする方法を教えてください",
            context={"language": "Python", "performance": "important"},
        )

        self._print_result(result)

    async def test_complex_architecture(self) -> None:
        """複雑なアーキテクチャ相談"""

        print("\n" + "=" * 60)
        print("テスト2: 複雑なアーキテクチャ設計")
        print("=" * 60)

        result = await self.consultation_system.perform_consultation(
            query="""
            マイクロサービスアーキテクチャで、
            認証・認可を実装する最適な方法を教えてください。
            JWTとOAuth2.0の使い分けも含めて。
            """,
            context={"architecture": "microservices", "scale": "large", "security": "critical"},
        )

        self._print_result(result)

    async def test_debugging_help(self) -> None:
        """デバッグ支援テスト"""

        print("\n" + "=" * 60)
        print("テスト3: デバッグ支援")
        print("=" * 60)

        result = await self.consultation_system.perform_consultation(
            query="""
            メモリリークが発生している可能性があります。
            Pythonアプリケーションでメモリリークを
            特定して修正する方法を教えてください。
            """,
            context={"issue": "memory_leak", "language": "Python", "urgency": "high"},
        )

        self._print_result(result)

    def _print_result(self, result: dict[str, Any]) -> None:
        """結果表示"""

        print(f"\n処理時間: {result['elapsed_time']:.2f}秒")
        print(f"信頼度: {result['confidence']:.2%}")

        print("\n【Claude Code】")
        print(result["claude_response"][:300] + "...")

        print("\n【Codex MCP】")
        print(result["codex_response"][:300] + "...")

        print("\n【合意結果】")
        print(result["consensus"][:500])
        print("-" * 60)

    async def run_all_tests(self) -> None:
        """全テスト実行"""

        print("""
╔══════════════════════════════════════════════════════╗
║     実際のClaude Code & Codex MCP協議テスト         ║
╚══════════════════════════════════════════════════════╝
        """)

        try:
            await self.test_simple_query()
            await asyncio.sleep(1)  # API制限対策

            await self.test_complex_architecture()
            await asyncio.sleep(1)

            await self.test_debugging_help()

            print("\n✅ 全テスト完了！")

        finally:
            await self.consultation_system.cleanup()


# ===========================================
# メイン実行
# ===========================================


async def main() -> None:
    """メイン実行"""

    # 環境変数チェック
    if not os.getenv("ANTHROPIC_API_KEY") and not os.getenv("OPENAI_API_KEY"):
        logger.warning("""
⚠️  APIキーが設定されていません。
以下の環境変数を設定してください:
- ANTHROPIC_API_KEY: Claude API用
- OPENAI_API_KEY: Codex/GPT API用

モックモードで実行します。
        """)

    tester = RealConsultationTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())

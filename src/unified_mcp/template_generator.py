#!/usr/bin/env python3
"""
MCPサーバーテンプレート生成システム
MCP Server Template Generator

新規MCPサーバーのコードとマニフェストを生成
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from .plugin_manager import PluginManifest
from .server_registry import ServerRegistry

logger = logging.getLogger(__name__)


class TemplateGenerator:
    """
    MCPサーバーテンプレート生成システム

    新規サーバーの雛形を自動生成:
    - Pythonサーバーテンプレート
    - プラグインマニフェスト
    - ドキュメント
    """

    TEMPLATES_DIR = "templates"

    # テンプレートマッピング
    PYTHON_TEMPLATES = {
        "api_server": "api_server_template.py",
        "custom": "custom_server_template.py",
        "dashboard": "dashboard_template.py",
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

        self.templates_dir = self.project_root / self.TEMPLATES_DIR
        self.registry = ServerRegistry(str(self.project_root))

        logger.info(f"Initialized TemplateGenerator at {self.project_root}")

    def generate_server(
        self,
        name: str,
        server_type: str = "custom",
        port: int | None = None,
        description: str = "Custom MCP server",
        author: str = "Auto-generated",
        **options,
    ) -> dict[str, str]:
        """
        新規サーバーのコードとマニフェストを生成

        Args:
            name: サーバー名
            server_type: サーバータイプ
            port: ポート番号
            description: 説明
            author: 作成者
            **options: 追加オプション

        Returns:
            生成されたファイル（ファイル名: 内容）
        """
        files = {}

        # Pythonサーバーコードを生成
        server_code = self._generate_python_server(
            name=name,
            server_type=server_type,
            port=port,
            description=description,
            author=author,
            **options,
        )
        files[f"{name}.py"] = server_code

        # READMEを生成
        readme = self._generate_readme(
            name=name, server_type=server_type, port=port, description=description
        )
        files["README.md"] = readme

        logger.info(f"Generated server template for: {name}")
        return files

    def _generate_python_server(
        self,
        name: str,
        server_type: str,
        port: int | None,
        description: str,
        author: str,
        **options,
    ) -> str:
        """Pythonサーバーコードを生成"""
        # サーバータイプに応じたテンプレートを選択
        template_name = self.PYTHON_TEMPLATES.get(server_type, self.PYTHON_TEMPLATES["custom"])

        template_path = self.templates_dir / template_name

        # テンプレートが存在する場合は読み込み
        if template_path.exists():
            with open(template_path, encoding="utf-8") as f:
                template = f.read()

            # プレースホルダーを置換
            code = template.replace("{{SERVER_NAME}}", name)
            code = code.replace("{{SERVER_TYPE}}", server_type)
            code = code.replace("{{DESCRIPTION}}", description)
            code = code.replace("{{AUTHOR}}", author)
            code = code.replace("{{DATE}}", datetime.now().strftime("%Y-%m-%d"))

            if port:
                code = code.replace("{{PORT}}", str(port))
            else:
                code = code.replace("{{PORT}}", "8000")

            return code

        # テンプレートがない場合はデフォルトを生成
        return self._generate_default_server(name, server_type, port, description, author)

    def _generate_default_server(
        self, name: str, server_type: str, port: int | None, description: str, author: str
    ) -> str:
        """デフォルトサーバーコードを生成"""
        port_str = str(port) if port else "8000"

        return f'''#!/usr/bin/env python3
"""
{name} - {description}

Type: {server_type}
Author: {author}
Created: {datetime.now().strftime("%Y-%m-%d")}
"""

import os
import logging
from typing import Dict, Any

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class {name.replace('_', ' ').title().replace(' ', '')}:
    """
    {description}
    """

    def __init__(self, port: int = {port_str}):
        """
        初期化

        Args:
            port: ポート番号
        """
        self.port = port
        logger.info(f"Initializing {{self.__class__.__name__}} on port {{self.port}}")

    def start(self):
        """サーバーを起動"""
        logger.info(f"Starting {{self.__class__.__name__}}...")
        # TODO: サーバー起動ロジックを実装
        logger.info(f"{{self.__class__.__name__}} started on port {{self.port}}")

    def stop(self):
        """サーバーを停止"""
        logger.info(f"Stopping {{self.__class__.__name__}}...")
        # TODO: サーバー停止ロジックを実装
        logger.info(f"{{self.__class__.__name__}} stopped")


def main():
    """メインエントリーポイント"""
    # 環境変数からポート番号を取得
    port = int(os.getenv("PORT", {port_str}))

    # サーバーを起動
    server = {name.replace('_', ' ').title().replace(' ', '')}(port=port)

    try:
        server.start()

        # サーバーを実行し続ける
        import time
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
        server.stop()


if __name__ == "__main__":
    main()
'''

    def _generate_readme(
        self, name: str, server_type: str, port: int | None, description: str
    ) -> str:
        """README.mdを生成"""
        port_info = f"**ポート**: {port}" if port else "**ポート**: 設定なし"

        return f"""# {name}

{description}

## 概要

**タイプ**: {server_type}
{port_info}
**作成日**: {datetime.now().strftime("%Y-%m-%d")}

## セットアップ

### 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 起動

```bash
python3 {name}.py
```

## 設定

環境変数で設定をカスタマイズできます:

```bash
# ポート番号
export PORT={port or 8000}

# ログレベル
export LOG_LEVEL=INFO
```

## 統合MCP管理システムでの使用

このサーバーは統合MCP管理システムで管理されています。

### サーバーを起動

```bash
python3 scripts/mcp-unified-manager.py start {name}
```

### サーバーを停止

```bash
python3 scripts/mcp-unified-manager.py stop {name}
```

### ステータス確認

```bash
python3 scripts/mcp-unified-manager.py status
```

## ライセンス

MIT
"""

    def generate_manifest(
        self,
        name: str,
        version: str = "1.0.0",
        server_type: str = "custom",
        description: str = "Custom MCP server",
        port_range: tuple | None = None,
        requires_port: bool = True,
        command: list | None = None,
        env_required: list | None = None,
        auto_start: bool = False,
    ) -> PluginManifest:
        """
        プラグインマニフェストを生成

        Args:
            name: サーバー名
            version: バージョン
            server_type: サーバータイプ
            description: 説明
            port_range: ポート範囲
            requires_port: ポートが必要か
            command: 起動コマンド
            env_required: 必須環境変数
            auto_start: 自動起動

        Returns:
            プラグインマニフェスト
        """
        # デフォルトのコマンド
        if command is None:
            command = ["python3", f"plugins/{name}/{name}.py"]

        # デフォルトのポート範囲
        if port_range is None and requires_port:
            # サーバータイプから取得
            server_type_spec = self.registry.get_server_type(server_type)
            if server_type_spec:
                port_range = list(server_type_spec.port_range)
            else:
                port_range = [9000, 9099]  # デフォルト

        manifest = PluginManifest(
            name=name,
            version=version,
            type=server_type,
            description=description,
            port_range=port_range if port_range else None,
            requires_port=requires_port,
            command=command,
            env_required=env_required,
            dependencies=None,
            auto_start=auto_start,
            health_check=None,
        )

        logger.info(f"Generated manifest for: {name}")
        return manifest

    def save_manifest(self, manifest: PluginManifest, output_path: Path) -> None:
        """
        マニフェストをファイルに保存

        Args:
            manifest: プラグインマニフェスト
            output_path: 出力先パス
        """
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(manifest.to_dict(), f, indent=2, ensure_ascii=False)

        logger.info(f"Saved manifest to: {output_path}")

    def create_plugin_scaffold(
        self,
        name: str,
        server_type: str = "custom",
        port: int | None = None,
        description: str = "Custom MCP server",
        **options,
    ) -> Path:
        """
        プラグインの足場を作成

        Args:
            name: プラグイン名
            server_type: サーバータイプ
            port: ポート番号
            description: 説明
            **options: 追加オプション

        Returns:
            作成されたプラグインディレクトリのパス
        """
        # プラグインディレクトリを作成
        plugin_dir = self.project_root / "plugins" / name
        plugin_dir.mkdir(parents=True, exist_ok=True)

        # サーバーコードとREADMEを生成
        files = self.generate_server(
            name=name, server_type=server_type, port=port, description=description, **options
        )

        # ファイルを保存
        for filename, content in files.items():
            file_path = plugin_dir / filename
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            logger.info(f"Created: {file_path.relative_to(self.project_root)}")

        # マニフェストを生成
        manifest = self.generate_manifest(
            name=name,
            server_type=server_type,
            description=description,
            command=["python3", f"plugins/{name}/{name}.py"],
        )

        # マニフェストを保存
        manifest_path = plugin_dir / "manifest.json"
        self.save_manifest(manifest, manifest_path)

        logger.info(f"Created plugin scaffold at: {plugin_dir}")
        return plugin_dir

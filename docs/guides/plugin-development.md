# プラグイン開発ガイド

**Plugin Development Guide for Unified MCP Management System**

---

## 📋 目次

1. [概要](#概要)
2. [プラグインアーキテクチャ](#プラグインアーキテクチャ)
3. [クイックスタート](#クイックスタート)
4. [manifest.json仕様](#manifestjson仕様)
5. [サーバー実装ガイド](#サーバー実装ガイド)
6. [テストとデプロイ](#テストとデプロイ)
7. [ベストプラクティス](#ベストプラクティス)
8. [トラブルシューティング](#トラブルシューティング)

---

## 概要

統合MCP管理システムは、プラグインベースのアーキテクチャを採用しています。これにより、**新規MCPサーバーをドロップイン方式で追加**でき、システムコアを変更せずに拡張できます。

### プラグインシステムの利点

- ✅ **ドロップイン追加** - ファイルを配置するだけで自動認識
- ✅ **メタデータ駆動** - manifest.jsonで動作を定義
- ✅ **ポート自動管理** - サーバータイプに応じた範囲から自動割り当て
- ✅ **設定検証** - ConfigValidatorによる自動チェック
- ✅ **依存関係解決** - 起動順序の自動最適化

### プラグインの構造

```
plugins/
└── {plugin_name}/
    ├── manifest.json       # プラグインメタデータ（必須）
    ├── {plugin_name}.py    # サーバー本体（必須）
    ├── README.md           # ドキュメント（推奨）
    └── requirements.txt    # Python依存関係（オプション）
```

---

## プラグインアーキテクチャ

### システム構成図

```
統合MCP管理システム
│
├── ServerRegistry          # サーバータイプ定義
│   ├── api_server (8000-8099)
│   ├── dashboard (8100-8199)
│   ├── consultation (8200-8299)
│   └── custom (9000-9999)
│
├── PluginManager           # プラグイン管理
│   ├── discover_plugins()  # 自動検出
│   ├── register_plugin()   # 登録
│   └── validate()          # 検証
│
├── TemplateGenerator       # テンプレート生成
│   ├── create_scaffold()   # 雛形作成
│   └── generate_manifest() # マニフェスト生成
│
└── ConfigValidator         # 設定検証
    ├── validate_config()   # 全体検証
    └── validate_server()   # サーバー単位検証
```

### データフロー

```
1. プラグイン作成
   ├── 対話型ウィザード (setup-new-mcp-server.sh)
   ├── CLIコマンド (mcp-unified-manager.py add)
   └── 手動作成 (manifest.json + server.py)
        ↓
2. 自動検出・登録
   PluginManager.discover_plugins()
   → manifest.json読み込み
   → ServerRegistryに登録
        ↓
3. 設定検証
   ConfigValidator.validate_server()
   → ポート範囲チェック
   → コマンド存在確認
   → 依存関係検証
        ↓
4. 統合MCP設定に追加
   mcp_unified_config.yaml更新
        ↓
5. サービス起動
   UnifiedMCPManager.start_service()
```

---

## クイックスタート

### 方法1: 対話型ウィザード（推奨）

最も簡単な方法です。ステップバイステップでガイドします。

```bash
./scripts/setup-new-mcp-server.sh
```

**対話内容**:
1. サーバー名入力
2. サーバータイプ選択（1-4）
3. ポート番号設定（自動提案あり）
4. 説明入力
5. 環境変数設定（オプション）

### 方法2: CLIコマンド

ワンライナーで作成します。

```bash
# 基本的な使い方
python3 scripts/mcp-unified-manager.py add my_server --type api_server --port 8050

# 全オプション指定
python3 scripts/mcp-unified-manager.py add \
  custom_dashboard \
  --type dashboard \
  --port 8150 \
  --template custom
```

### 方法3: 手動作成

細かく制御したい場合に使用します。

```bash
# 1. ディレクトリ作成
mkdir -p plugins/my_server

# 2. manifest.json作成
cat > plugins/my_server/manifest.json << 'EOF'
{
  "name": "my_server",
  "version": "1.0.0",
  "type": "custom",
  "description": "My custom MCP server",
  "port_range": [9000, 9099],
  "requires_port": true,
  "command": ["python3", "plugins/my_server/my_server.py"],
  "auto_start": false
}
EOF

# 3. サーバーコード作成
# templates/custom_server_template.py をコピーして編集
cp templates/custom_server_template.py plugins/my_server/my_server.py

# 4. プラグイン登録
python3 scripts/mcp-unified-manager.py plugins discover
```

---

## manifest.json仕様

### 完全仕様

```json
{
  "name": "server_name",              // 必須: サーバー名（ユニーク）
  "version": "1.0.0",                 // 必須: バージョン（semantic versioning）
  "type": "api_server",               // 必須: サーバータイプ
  "description": "Server description", // 必須: 説明
  "port_range": [8000, 8099],         // オプション: カスタムポート範囲
  "requires_port": true,              // オプション: ポート要否（デフォルト: true）
  "command": [                        // オプション: 起動コマンド
    "python3",
    "plugins/server_name/server_name.py"
  ],
  "env_required": [                   // オプション: 必須環境変数
    "API_KEY",
    "DATABASE_URL"
  ],
  "dependencies": [                   // オプション: 依存サービス
    "database_server",
    "cache_server"
  ],
  "auto_start": false,                // オプション: 自動起動（デフォルト: false）
  "health_check": {                   // オプション: ヘルスチェック設定
    "url": "http://localhost:8000/health",
    "interval": 30,
    "timeout": 5
  }
}
```

### フィールド詳細

#### 必須フィールド

| フィールド | 型 | 説明 | 例 |
|-----------|-----|------|-----|
| `name` | string | サーバー名（ユニーク、スネークケース推奨） | `"my_api_server"` |
| `version` | string | バージョン（semantic versioning） | `"1.0.0"` |
| `type` | string | サーバータイプ（api_server/dashboard/consultation/custom） | `"api_server"` |
| `description` | string | サーバーの説明 | `"REST API server"` |

#### オプションフィールド

| フィールド | 型 | デフォルト | 説明 |
|-----------|-----|-----------|------|
| `port_range` | [int, int] | タイプ依存 | カスタムポート範囲 |
| `requires_port` | boolean | true | ポート割り当ての要否 |
| `command` | string[] | null | 起動コマンド |
| `env_required` | string[] | null | 必須環境変数リスト |
| `dependencies` | string[] | null | 依存サービス名リスト |
| `auto_start` | boolean | false | システム起動時の自動起動 |
| `health_check` | object | null | ヘルスチェック設定 |

### サーバータイプ別デフォルト

```python
# ServerRegistryのデフォルト定義
SERVER_TYPES = {
    "api_server": {
        "port_range": (8000, 8099),
        "icon": "🌐",
        "description": "REST APIサーバー"
    },
    "dashboard": {
        "port_range": (8100, 8199),
        "icon": "📊",
        "description": "Webダッシュボード"
    },
    "consultation": {
        "port_range": (8200, 8299),
        "icon": "🤝",
        "description": "協議システム"
    },
    "custom": {
        "port_range": (9000, 9999),
        "icon": "🔧",
        "description": "カスタムサーバー"
    }
}
```

### manifest.jsonサンプル集

#### 1. シンプルなAPIサーバー

```json
{
  "name": "simple_api",
  "version": "1.0.0",
  "type": "api_server",
  "description": "Simple REST API server",
  "command": ["python3", "plugins/simple_api/simple_api.py"]
}
```

#### 2. 環境変数が必要なサーバー

```json
{
  "name": "database_api",
  "version": "1.0.0",
  "type": "api_server",
  "description": "Database-backed API server",
  "command": ["python3", "plugins/database_api/database_api.py"],
  "env_required": [
    "DATABASE_URL",
    "API_SECRET_KEY"
  ]
}
```

#### 3. 依存関係があるサーバー

```json
{
  "name": "frontend_dashboard",
  "version": "1.0.0",
  "type": "dashboard",
  "description": "Frontend dashboard that depends on API",
  "command": ["python3", "plugins/frontend_dashboard/dashboard.py"],
  "dependencies": ["database_api"],
  "auto_start": true
}
```

#### 4. カスタムポート範囲

```json
{
  "name": "special_service",
  "version": "1.0.0",
  "type": "custom",
  "description": "Service with custom port range",
  "port_range": [7000, 7099],
  "command": ["python3", "plugins/special_service/service.py"]
}
```

---

## サーバー実装ガイド

### Pythonサーバーテンプレート

`templates/custom_server_template.py` がベーステンプレートです。

```python
#!/usr/bin/env python3
"""
{{SERVER_NAME}} - {{DESCRIPTION}}

Type: {{SERVER_TYPE}}
Author: {{AUTHOR}}
Created: {{DATE}}
"""

import os
import logging
from typing import Dict, Any, Optional

# ロガー設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MCPServer:
    """カスタムMCPサーバー"""

    def __init__(self, port: int = {{PORT}}):
        """初期化"""
        self.port = port
        self.running = False
        logger.info(f"Initializing {self.__class__.__name__} on port {self.port}")

    def start(self):
        """サーバーを起動"""
        if self.running:
            logger.warning("Server is already running")
            return

        logger.info(f"Starting {self.__class__.__name__}...")

        try:
            # TODO: サーバー起動ロジックを実装
            # 例: Webサーバー、バックグラウンドワーカー、etc.

            self.running = True
            logger.info(f"{self.__class__.__name__} started on port {self.port}")

        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            raise

    def stop(self):
        """サーバーを停止"""
        if not self.running:
            logger.warning("Server is not running")
            return

        logger.info(f"Stopping {self.__class__.__name__}...")

        try:
            # TODO: サーバー停止ロジックを実装

            self.running = False
            logger.info(f"{self.__class__.__name__} stopped")

        except Exception as e:
            logger.error(f"Failed to stop server: {e}")
            raise

    def health_check(self) -> bool:
        """ヘルスチェック"""
        # TODO: ヘルスチェックロジックを実装
        return self.running


def main():
    """メインエントリーポイント"""
    # 環境変数からポート番号を取得
    port = int(os.getenv("PORT", {{PORT}}))

    # サーバーを初期化
    server = MCPServer(port=port)

    try:
        # サーバーを起動
        server.start()

        # サーバーを実行し続ける
        import time
        while True:
            time.sleep(1)

            # 定期的にヘルスチェック
            if not server.health_check():
                logger.error("Health check failed, shutting down")
                break

    except KeyboardInterrupt:
        logger.info("Received interrupt signal")

    finally:
        server.stop()


if __name__ == "__main__":
    main()
```

### 実装パターン

#### 1. FastAPI RESTサーバー

```python
from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/api/data")
def get_data():
    return {"data": "example"}

def main():
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    main()
```

#### 2. Streamlitダッシュボード

```python
import streamlit as st
import subprocess

def main():
    port = int(os.getenv("PORT", 8100))

    # Streamlitアプリ起動
    subprocess.run([
        "streamlit", "run",
        "dashboard.py",
        "--server.port", str(port),
        "--server.headless", "true"
    ])

if __name__ == "__main__":
    main()
```

#### 3. バックグラウンドワーカー

```python
import time
from threading import Thread

class BackgroundWorker:
    def __init__(self):
        self.running = False
        self.thread = None

    def start(self):
        self.running = True
        self.thread = Thread(target=self._worker)
        self.thread.start()

    def _worker(self):
        while self.running:
            # 定期的なタスク実行
            time.sleep(10)

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
```

### ポート管理ベストプラクティス

```python
import os
import socket

def find_available_port(preferred_port: int) -> int:
    """利用可能なポートを探す"""
    # 環境変数を最優先
    if "PORT" in os.environ:
        return int(os.environ["PORT"])

    # 指定ポートが利用可能かチェック
    if is_port_available(preferred_port):
        return preferred_port

    # 利用可能なポートを探す
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]

def is_port_available(port: int) -> bool:
    """ポートが利用可能かチェック"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('', port))
            return True
        except OSError:
            return False
```

### 環境変数の扱い

```python
import os
from typing import Optional

class Config:
    """環境変数ベースの設定"""

    @staticmethod
    def get_required(key: str) -> str:
        """必須環境変数を取得"""
        value = os.getenv(key)
        if value is None:
            raise ValueError(f"Required environment variable '{key}' not set")
        return value

    @staticmethod
    def get_optional(key: str, default: str = "") -> str:
        """オプション環境変数を取得"""
        return os.getenv(key, default)

# 使用例
API_KEY = Config.get_required("API_KEY")
DEBUG = Config.get_optional("DEBUG", "false").lower() == "true"
```

### ヘルスチェック実装

```python
from typing import Dict, Any
import requests

class HealthChecker:
    """ヘルスチェック実装"""

    def __init__(self, server_url: str):
        self.server_url = server_url

    def check(self) -> Dict[str, Any]:
        """ヘルスチェック実行"""
        try:
            response = requests.get(
                f"{self.server_url}/health",
                timeout=5
            )
            return {
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "code": response.status_code,
                "response_time": response.elapsed.total_seconds()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
```

---

## テストとデプロイ

### ローカルテスト

```bash
# 1. サーバー単体テスト
cd plugins/my_server
python3 my_server.py

# 2. 設定検証
python3 scripts/mcp-unified-manager.py validate

# 3. プラグイン検出確認
python3 scripts/mcp-unified-manager.py plugins list

# 4. 統合起動テスト
python3 scripts/mcp-unified-manager.py start my_server

# 5. ステータス確認
python3 scripts/mcp-unified-manager.py status

# 6. ログ確認
tail -f .mcp_pids/my_server.log
```

### 設定検証（validate コマンド）

ConfigValidatorが自動的にチェックする項目:

- ✅ 必須フィールドの存在
- ✅ コマンドパスの存在
- ✅ ポート範囲の妥当性
- ✅ 環境変数の設定確認
- ✅ 循環依存の検出
- ✅ ポート競合の検出

```bash
# 検証実行
python3 scripts/mcp-unified-manager.py validate

# 出力例
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
設定検証レポート
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

❌ エラー (1件):

  [my_server] Environment variable 'API_KEY' not set (referenced by AUTH_KEY)
  💡 Set API_KEY in .env or .env.mcp file

⚠️  警告 (1件):

  [my_server] Port 8050 outside recommended range for api_server: (8000, 8099)
  💡 Consider using port in range 8000-8099

✅ すべての設定が妥当です
```

### デプロイチェックリスト

- [ ] manifest.json作成・検証
- [ ] サーバーコード実装
- [ ] 環境変数設定（.env.mcp）
- [ ] 依存関係インストール（requirements.txt）
- [ ] ローカルテスト実行
- [ ] 設定検証（validate）実行
- [ ] mcp_unified_config.yamlに追加
- [ ] 統合起動テスト
- [ ] ログ確認
- [ ] ヘルスチェック確認

---

## ベストプラクティス

### 1. 命名規則

```python
# ✅ 良い例
plugin_name: "user_auth_api"
class_name: "UserAuthAPI"
file_name: "user_auth_api.py"

# ❌ 悪い例
plugin_name: "UserAuthAPI"  # キャメルケース
class_name: "user_auth_api"  # スネークケース
file_name: "server.py"  # 汎用的すぎる
```

### 2. ポート管理

```python
# ✅ 推奨：サーバータイプに応じた範囲を使用
{
  "type": "api_server",
  "port_range": [8000, 8099]  # デフォルトを使う
}

# ⚠️ 注意：カスタム範囲は必要な場合のみ
{
  "type": "custom",
  "port_range": [7000, 7099]  # 明確な理由がある場合
}
```

### 3. 依存関係管理

```python
# ✅ 推奨：明示的な依存関係定義
{
  "dependencies": ["database_server", "cache_server"],
  "auto_start": false  # 依存サービスが先に起動
}

# ❌ 避ける：暗黙的な依存関係
{
  # 依存関係があるのに記載なし
}
```

### 4. エラーハンドリング

```python
# ✅ 推奨：適切なエラー処理
try:
    server.start()
except Exception as e:
    logger.error(f"Failed to start: {e}")
    # クリーンアップ処理
    sys.exit(1)

# ❌ 避ける：エラーを無視
try:
    server.start()
except:
    pass  # エラーを隠蔽
```

### 5. ログ出力

```python
# ✅ 推奨：構造化ログ
logger.info("Server started", extra={
    "port": port,
    "pid": os.getpid(),
    "version": "1.0.0"
})

# ❌ 避ける：print文
print("Server started")  # ログファイルに記録されない
```

---

## トラブルシューティング

### よくある問題と解決策

#### 1. ポート競合

**症状**: `Address already in use`

**原因**: 指定ポートが既に使用中

**解決策**:
```bash
# ポート使用状況確認
lsof -i :8000

# プロセス終了
kill <PID>

# または別のポートを使用
python3 scripts/mcp-unified-manager.py add my_server --port 8001
```

#### 2. 環境変数エラー

**症状**: `Environment variable 'XXX' not set`

**原因**: 必須環境変数が未設定

**解決策**:
```bash
# .env.mcpに追加
echo "API_KEY=your_api_key" >> .env.mcp

# または一時的に設定
export API_KEY=your_api_key
python3 scripts/mcp-unified-manager.py start my_server
```

#### 3. コマンドが見つからない

**症状**: `Command not found: python3`

**原因**: コマンドパスが間違っている

**解決策**:
```json
// manifest.jsonを修正
{
  "command": [
    "/usr/bin/python3",  // 絶対パスを使用
    "plugins/my_server/my_server.py"
  ]
}
```

#### 4. 循環依存エラー

**症状**: `Circular dependency detected`

**原因**: サービス間で循環依存が発生

**解決策**:
```json
// 依存関係を見直す
{
  "name": "service_a",
  "dependencies": ["service_b"]  // service_bがservice_aに依存してはいけない
}
```

#### 5. プラグインが検出されない

**症状**: `plugins list`で表示されない

**原因**: manifest.jsonの構文エラーまたは配置ミス

**解決策**:
```bash
# manifest.jsonの文法チェック
python3 -m json.tool plugins/my_server/manifest.json

# ファイル配置確認
ls -la plugins/my_server/
# 必須: manifest.json, {plugin_name}.py
```

### デバッグ方法

```bash
# 1. ログレベルを上げる
export LOG_LEVEL=DEBUG
python3 scripts/mcp-unified-manager.py start my_server

# 2. ログファイル確認
tail -f .mcp_pids/my_server.log

# 3. プロセス確認
ps aux | grep my_server

# 4. ポート確認
lsof -i -P | grep my_server

# 5. 設定ダンプ
python3 scripts/mcp-unified-manager.py registry
```

---

## 参考資料

### 関連ドキュメント

- [統合MCP管理ガイド](./UNIFIED_MCP_GUIDE.md) - システム全体の使い方
- [CLAUDE.md](../CLAUDE.md) - プロジェクト設定
- [ServerRegistry](../src/unified_mcp/server_registry.py) - サーバータイプ定義
- [PluginManager](../src/unified_mcp/plugin_manager.py) - プラグイン管理

### サンプルコード

- [custom_server_template.py](../templates/custom_server_template.py) - ベーステンプレート
- [example_api](../plugins/example_api/) - サンプルプラグイン（作成予定）

### コマンドリファレンス

```bash
# プラグイン作成
./scripts/setup-new-mcp-server.sh           # 対話型
python3 scripts/mcp-unified-manager.py add  # CLI

# プラグイン管理
python3 scripts/mcp-unified-manager.py plugins list
python3 scripts/mcp-unified-manager.py plugins discover
python3 scripts/mcp-unified-manager.py validate

# サービス管理
python3 scripts/mcp-unified-manager.py start <name>
python3 scripts/mcp-unified-manager.py stop <name>
python3 scripts/mcp-unified-manager.py status
```

---

## まとめ

プラグインシステムにより、**統合MCP管理システムは無限に拡張可能**になりました。

### プラグイン作成の3ステップ

1. **作成**: 対話型ウィザードまたはCLIで雛形生成
2. **実装**: テンプレートを編集してロジック追加
3. **デプロイ**: 設定検証して起動

### サポート

問題が発生した場合:
1. このドキュメントのトラブルシューティングを確認
2. `validate`コマンドで設定検証
3. ログファイルを確認（`.mcp_pids/*.log`）
4. GitHubでIssueを作成

---

**Happy Plugin Development! 🚀**

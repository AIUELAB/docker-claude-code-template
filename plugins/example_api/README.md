# Example API Server

サンプルREST APIサーバー - 統合MCP管理システムのプラグインアーキテクチャ実演用

## 概要

このプラグインは統合MCP管理システムの使い方を実演するための**完全に動作するFastAPIサーバー**です。

**主な機能**:
- ✅ CRUD操作（Create, Read, Update, Delete）
- ✅ ヘルスチェックエンドポイント
- ✅ リクエスト統計
- ✅ 自動ロギング

## セットアップ

### 依存関係のインストール

```bash
pip install -r plugins/example_api/requirements.txt
```

または

```bash
pip install fastapi uvicorn[standard]
```

### 起動方法

#### 方法1: 統合MCP管理システム経由（推奨）

```bash
# サーバー起動
python3 scripts/mcp-unified-manager.py start example_api

# ステータス確認
python3 scripts/mcp-unified-manager.py status

# ログ確認
tail -f .mcp_pids/example_api.log

# サーバー停止
python3 scripts/mcp-unified-manager.py stop example_api
```

#### 方法2: 直接起動

```bash
# デフォルトポート（8050）
python3 plugins/example_api/example_api.py

# カスタムポート
PORT=8100 python3 plugins/example_api/example_api.py
```

## APIエンドポイント

### ルート
```bash
GET http://localhost:8050/
```

**レスポンス**:
```json
{
  "message": "Welcome to Example MCP API Server",
  "version": "1.0.0",
  "endpoints": {
    "health": "/health",
    "items": "/items",
    "stats": "/stats"
  }
}
```

### ヘルスチェック
```bash
GET http://localhost:8050/health
```

**レスポンス**:
```json
{
  "status": "healthy",
  "timestamp": "2025-01-01T12:00:00.000000",
  "service": "example_api",
  "version": "1.0.0"
}
```

### アイテム一覧取得
```bash
GET http://localhost:8050/items
```

**レスポンス**:
```json
{
  "items": [
    {
      "id": 1,
      "name": "Example Item",
      "description": "This is an example",
      "created_at": "2025-01-01T12:00:00.000000"
    }
  ],
  "count": 1
}
```

### アイテム作成
```bash
POST http://localhost:8050/items
Content-Type: application/json

{
  "name": "New Item",
  "description": "Optional description"
}
```

**レスポンス**:
```json
{
  "id": 2,
  "name": "New Item",
  "description": "Optional description",
  "created_at": "2025-01-01T12:00:00.000000"
}
```

### アイテム取得
```bash
GET http://localhost:8050/items/1
```

### アイテム削除
```bash
DELETE http://localhost:8050/items/1
```

### 統計情報
```bash
GET http://localhost:8050/stats
```

**レスポンス**:
```json
{
  "stats": {
    "total_requests": 42,
    "started_at": "2025-01-01T12:00:00.000000"
  },
  "items_count": 5
}
```

## 使用例

### curlでのテスト

```bash
# ヘルスチェック
curl http://localhost:8050/health

# アイテム作成
curl -X POST http://localhost:8050/items \
  -H "Content-Type: application/json" \
  -d '{"name": "Test Item", "description": "This is a test"}'

# アイテム一覧
curl http://localhost:8050/items

# 特定アイテム取得
curl http://localhost:8050/items/1

# アイテム削除
curl -X DELETE http://localhost:8050/items/1

# 統計情報
curl http://localhost:8050/stats
```

### Pythonでのテスト

```python
import requests

BASE_URL = "http://localhost:8050"

# ヘルスチェック
health = requests.get(f"{BASE_URL}/health")
print(health.json())

# アイテム作成
new_item = requests.post(
    f"{BASE_URL}/items",
    json={"name": "Python Item", "description": "Created from Python"}
)
print(new_item.json())

# アイテム一覧
items = requests.get(f"{BASE_URL}/items")
print(items.json())
```

## 設定

### 環境変数

| 変数 | デフォルト | 説明 |
|------|-----------|------|
| `PORT` | 8050 | サーバーポート番号 |

### manifest.json

プラグインのメタデータは`manifest.json`で定義されています:

```json
{
  "name": "example_api",
  "version": "1.0.0",
  "type": "api_server",
  "description": "Example REST API server using FastAPI",
  "port_range": [8000, 8099],
  "requires_port": true,
  "command": ["python3", "plugins/example_api/example_api.py"],
  "env_required": [],
  "dependencies": null,
  "auto_start": false,
  "health_check": {
    "url": "http://localhost:{port}/health",
    "interval": 30,
    "timeout": 5
  }
}
```

## トラブルシューティング

### ポート競合

**症状**: `Address already in use`

**解決策**:
```bash
# ポート使用状況確認
lsof -i :8050

# または別のポートを使用
PORT=8051 python3 plugins/example_api/example_api.py
```

### FastAPIが見つからない

**症状**: `ModuleNotFoundError: No module named 'fastapi'`

**解決策**:
```bash
pip install -r plugins/example_api/requirements.txt
```

## ライセンス

MIT License

## 参考資料

- [統合MCP管理ガイド](../../docs/UNIFIED_MCP_GUIDE.md)
- [プラグイン開発ガイド](../../docs/PLUGIN_DEVELOPMENT_GUIDE.md)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

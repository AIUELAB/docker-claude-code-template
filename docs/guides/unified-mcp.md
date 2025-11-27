# 統合MCP管理システム - 完全ガイド

**Unified MCP Management System - Complete Guide**

## 📋 目次

1. [概要](#概要)
2. [アーキテクチャ](#アーキテクチャ)
3. [クイックスタート](#クイックスタート)
4. [コマンドリファレンス](#コマンドリファレンス)
5. [設定ファイル](#設定ファイル)
6. [プロジェクト間競合防止](#プロジェクト間競合防止)
7. [トラブルシューティング](#トラブルシューティング)
8. [高度な使用例](#高度な使用例)

---

## 概要

統合MCP管理システム（UnifiedMCPManager）は、プロジェクト内の全てのMCPサーバーとサービスを一元管理するシステムです。

### 主な機能

- ✅ **統一されたインターフェース** - 全サービスを1つのツールで管理
- ✅ **プロジェクト間分離** - SHA256ハッシュによる競合防止
- ✅ **グローバルポート管理** - クロスプロジェクトのポート割り当て
- ✅ **依存関係解決** - サービス起動順序の自動最適化
- ✅ **ヘルスチェック** - システム状態のリアルタイム監視

### 従来の問題点

**Before (統合前)**:
- 5,029個の散在ファイル
- 11個の重複管理モジュール
- ポート競合が頻発
- プロジェクト間でのサービス競合
- 統一されていない起動・停止方法

**After (統合後)**:
- 6つのコアモジュールに集約
- 単一の管理ツール
- 完全なポート競合防止
- プロジェクト自動分離
- 統一されたCLI/API

---

## アーキテクチャ

### コンポーネント構成

```
統合MCP管理システム (UnifiedMCPManager)
│
├── PortManager          # グローバルポート管理
│   └── ~/.mcp_global/port_registry.json
│
├── ProcessManager       # プロセスライフサイクル管理
│   └── .mcp_pids/*.{pid,json}
│
├── ConfigManager        # 統一設定管理
│   └── mcp_unified_config.yaml
│
├── ProjectIsolator      # プロジェクト間分離
│   └── SHA256ハッシュによる識別
│
└── UnifiedMCPManager    # メインオーケストレーター
```

### データフロー

```
ユーザーコマンド
    ↓
UnifiedMCPManager (manager.py)
    ↓
┌───────────────┬──────────────┬────────────────┐
│               │              │                │
ConfigManager   PortManager    ProcessManager   ProjectIsolator
│               │              │                │
mcp_unified_    port_          .mcp_pids/       project_hash
config.yaml     registry.json  *.{pid,json}     (SHA256)
```

---

## クイックスタート

### 1. システム起動

```bash
# すべての自動起動サービスを起動
./scripts/start_unified_mcp.sh

# または直接Python CLIを使用
python3 scripts/mcp-unified-manager.py start
```

### 2. 状態確認

```bash
# システム状態を表示
python3 scripts/mcp-unified-manager.py status

# ヘルスチェック
python3 scripts/mcp-unified-manager.py health
```

### 3. システム停止

```bash
# すべてのサービスを停止
./scripts/stop_unified_mcp.sh

# または
python3 scripts/mcp-unified-manager.py stop
```

---

## コマンドリファレンス

### CLIツール: `mcp-unified-manager.py`

#### `status` - システム状態表示

```bash
python3 scripts/mcp-unified-manager.py status
```

**出力内容**:
- サービス一覧（名前、PID、ポート、状態）
- ポート使用状況
- システムヘルス状態

#### `health` - ヘルスチェック

```bash
python3 scripts/mcp-unified-manager.py health
```

**出力内容**:
- 総サービス数
- 稼働中/失敗サービス数
- ポート競合数
- 検出された問題一覧

**終了コード**:
- `0`: 正常
- `1`: 問題あり

#### `list` - サービス一覧

```bash
python3 scripts/mcp-unified-manager.py list
```

各サービスの詳細情報を表示。

#### `start` - サービス起動

```bash
# 全自動起動サービスを起動
python3 scripts/mcp-unified-manager.py start

# 特定サービスを起動
python3 scripts/mcp-unified-manager.py start consultation_api
```

#### `stop` - サービス停止

```bash
# 全サービスを停止
python3 scripts/mcp-unified-manager.py stop

# 特定サービスを停止
python3 scripts/mcp-unified-manager.py stop consultation_api
```

#### `restart` - サービス再起動

```bash
python3 scripts/mcp-unified-manager.py restart consultation_api
```

#### `cleanup` - システムクリーンアップ

```bash
python3 scripts/mcp-unified-manager.py cleanup
```

**実行内容**:
- 死んだプロセスのPIDファイル削除
- 無効なポート割り当ての解放
- 古いログファイルの整理

#### `discover` - サーバー自動検出

```bash
python3 scripts/mcp-unified-manager.py discover
```

**実行内容**:
- Pythonファイルスキャン（*_server.py, *_mcp.py）
- package.json依存関係スキャン
- Dockerfile EXPOSE スキャン
- 検出されたサーバーのレポート表示

#### `add` - 新規サーバー追加

```bash
python3 scripts/mcp-unified-manager.py add <name> --type <type> --port <port>
```

**オプション**:
- `--type`: サーバータイプ（api_server/dashboard/consultation/custom）
- `--port`: ポート番号（省略時は自動割り当て）
- `--template`: テンプレート名

**実行内容**:
- プラグイン雛形の作成
- manifest.jsonの生成
- プラグイン登録

#### `plugins` - プラグイン管理

```bash
# プラグイン一覧
python3 scripts/mcp-unified-manager.py plugins list

# プラグイン検出
python3 scripts/mcp-unified-manager.py plugins discover

# プラグインインストール
python3 scripts/mcp-unified-manager.py plugins install <name>

# プラグインアンインストール
python3 scripts/mcp-unified-manager.py plugins uninstall <name>
```

#### `validate` - 設定検証

```bash
python3 scripts/mcp-unified-manager.py validate
```

**検証項目**:
- 必須フィールドの存在
- コマンドパスの存在
- ポート範囲の妥当性
- 環境変数の設定確認
- 循環依存の検出
- ポート競合の検出

#### `registry` - サーバーレジストリ表示

```bash
python3 scripts/mcp-unified-manager.py registry
```

**表示内容**:
- 登録済みサーバータイプ
- ポート範囲定義
- プラグイン一覧

#### `generate` - テンプレート生成

```bash
python3 scripts/mcp-unified-manager.py generate <name> --template <template> --output <dir>
```

**オプション**:
- `--template`: テンプレート名（custom/api_server/dashboard）
- `--output`: 出力先ディレクトリ

---

## 設定ファイル

### mcp_unified_config.yaml

プロジェクトの全MCPサービスを定義します。

```yaml
project_name: "my-project"
project_root: "/path/to/project"

# グローバル環境変数
global_env:
  PYTHONUNBUFFERED: "1"
  LOG_LEVEL: "INFO"

# MCPサーバー設定
mcp_servers:
  my_service:
    name: "my_service"              # サービス名
    type: "api_server"              # サービスタイプ
    enabled: true                   # 有効/無効
    port: 8080                      # ポート番号（オプション）
    command:                        # 起動コマンド
      - "python3"
      - "src/my_service.py"
    env:                            # 環境変数（オプション）
      MY_VAR: "value"
    auto_start: true                # 自動起動の可否
    depends_on:                     # 依存サービス（オプション）
      - "other_service"
```

### サービスタイプとポート範囲

| タイプ | デフォルトポート範囲 | 説明 |
|--------|---------------------|------|
| `api_server` | 8000-8099 | REST APIサーバー |
| `dashboard` | 8100-8199 | Webダッシュボード |
| `consultation` | 8200-8299 | 協議システム |
| `custom` | 9000-9999 | カスタムサーバー |

**注意**: ServerRegistryにより動的に管理されます。プラグインで独自のポート範囲を定義可能。

---

## プラグインシステム 🔌

### 概要

統合MCP管理システムはプラグインベースのアーキテクチャを採用し、**新規MCPサーバーをドロップイン方式で追加**できます。

### プラグインの追加方法

#### 方法1: 対話型ウィザード（推奨）

```bash
./scripts/setup-new-mcp-server.sh
```

ステップバイステップでガイド:
1. サーバー名入力
2. サーバータイプ選択（api_server/dashboard/consultation/custom）
3. ポート番号設定（自動提案あり）
4. 説明入力
5. 環境変数設定（オプション）

#### 方法2: CLIコマンド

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

#### 方法3: 手動作成

```bash
# プラグインディレクトリ作成
mkdir -p plugins/my_server

# manifest.json作成
cat > plugins/my_server/manifest.json << 'EOF'
{
  "name": "my_server",
  "version": "1.0.0",
  "type": "custom",
  "description": "My custom MCP server",
  "command": ["python3", "plugins/my_server/my_server.py"]
}
EOF

# サーバーコード作成（テンプレートをコピー）
cp templates/custom_server_template.py plugins/my_server/my_server.py

# プラグイン検出
python3 scripts/mcp-unified-manager.py plugins discover
```

### プラグイン管理コマンド

```bash
# プラグイン一覧
python3 scripts/mcp-unified-manager.py plugins list

# プラグイン検出
python3 scripts/mcp-unified-manager.py plugins discover

# プラグインアンインストール
python3 scripts/mcp-unified-manager.py plugins uninstall my_server

# 設定検証
python3 scripts/mcp-unified-manager.py validate

# サーバーレジストリ表示
python3 scripts/mcp-unified-manager.py registry
```

### プラグイン構造

```
plugins/
└── {plugin_name}/
    ├── manifest.json       # プラグインメタデータ（必須）
    ├── {plugin_name}.py    # サーバー本体（必須）
    ├── README.md           # ドキュメント（推奨）
    └── requirements.txt    # Python依存関係（オプション）
```

### manifest.json仕様

```json
{
  "name": "server_name",              // 必須
  "version": "1.0.0",                 // 必須
  "type": "api_server",               // 必須: api_server/dashboard/consultation/custom
  "description": "Server description", // 必須
  "port_range": [8000, 8099],         // オプション: カスタムポート範囲
  "requires_port": true,              // オプション: ポート要否
  "command": ["python3", "..."],      // オプション: 起動コマンド
  "env_required": ["API_KEY"],        // オプション: 必須環境変数
  "dependencies": ["other_service"],  // オプション: 依存サービス
  "auto_start": false                 // オプション: 自動起動
}
```

詳細は[プラグイン開発ガイド](./PLUGIN_DEVELOPMENT_GUIDE.md)を参照してください。

---

## プロジェクト間競合防止

### プロジェクト識別

各プロジェクトはSHA256ハッシュで一意に識別されます。

```python
project_hash = hashlib.sha256(
    str(project_root).encode()
).hexdigest()[:12]
```

### グローバルポートレジストリ

**場所**: `~/.mcp_global/port_registry.json`

全プロジェクトのポート割り当てを記録します。

```json
{
  "8001": {
    "port": 8001,
    "service_name": "consultation_api",
    "project_root": "/path/to/project",
    "process_id": 12345,
    "allocated_at": "2025-10-01T08:00:00",
    "is_active": true
  }
}
```

### ポート競合の自動解決

1. 希望ポートが使用中か確認
2. 使用中の場合、同じ範囲内で空きポートを検索
3. 見つかったポートをグローバルレジストリに登録
4. ファイルロック（`fcntl.flock`）で同時アクセスを制御

---

## トラブルシューティング

### サービスが起動しない

```bash
# ログファイルを確認
tail -f logs/<service_name>.log

# プロセス状態を確認
python3 scripts/mcp-unified-manager.py list

# ポート競合を確認
lsof -i :<port_number>
```

### ポート競合エラー

```bash
# ポート使用状況を確認
python3 scripts/mcp-unified-manager.py status

# グローバルレジストリを確認
cat ~/.mcp_global/port_registry.json | python3 -m json.tool

# クリーンアップを実行
python3 scripts/mcp-unified-manager.py cleanup
```

### 古いPIDファイルが残っている

```bash
# クリーンアップで自動削除
python3 scripts/mcp-unified-manager.py cleanup

# 手動削除
rm -rf .mcp_pids/*.pid .mcp_pids/*.json
```

### 設定が反映されない

```bash
# 設定ファイルの再読み込み
python3 scripts/mcp-unified-manager.py stop
python3 scripts/mcp-unified-manager.py start
```

---

## 高度な使用例

### Pythonコードから使用

```python
from src.unified_mcp import UnifiedMCPManager

# マネージャーを初期化
manager = UnifiedMCPManager(".")

# サービスを起動
manager.start_service("consultation_api")

# 状態確認
status = manager.get_service_status("consultation_api")
print(f"Status: {status.value}")

# ヘルスチェック
health = manager.get_system_health()
if health.is_healthy:
    print("✅ All systems operational")
else:
    print("⚠️ Issues detected:")
    for issue in health.issues:
        print(f"  - {issue}")

# サービスを停止
manager.stop_service("consultation_api")
```

### カスタムサービスの追加

```python
from src.unified_mcp import UnifiedMCPManager
from src.unified_mcp.config_manager import MCPServerConfig

manager = UnifiedMCPManager(".")

# 新しいサービスを追加
new_service = MCPServerConfig(
    name="my_custom_service",
    type="custom",
    enabled=True,
    port=8500,
    command=["python3", "src/my_service.py"],
    auto_start=True
)

manager.config_manager.add_server_config(new_service)

# サービスを起動
manager.start_service("my_custom_service")
```

### 依存関係付きサービス

```yaml
# mcp_unified_config.yaml
mcp_servers:
  database:
    name: "database"
    type: "custom"
    enabled: true
    port: 5432
    command: ["postgres", "-D", "data"]
    auto_start: true

  api_server:
    name: "api_server"
    type: "api_server"
    enabled: true
    port: 8000
    command: ["python3", "src/api.py"]
    auto_start: true
    depends_on:
      - "database"  # databaseの起動を待つ

  frontend:
    name: "frontend"
    type: "dashboard"
    enabled: true
    port: 3000
    command: ["npm", "start"]
    auto_start: true
    depends_on:
      - "api_server"  # api_serverの起動を待つ
```

起動順序: `database` → `api_server` → `frontend`

### CI/CDでの使用

```yaml
# .github/workflows/test.yml
name: Test with Unified MCP

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Start MCP services
        run: |
          python3 scripts/mcp-unified-manager.py start
          python3 scripts/mcp-unified-manager.py health

      - name: Run tests
        run: pytest tests/

      - name: Stop MCP services
        run: python3 scripts/mcp-unified-manager.py stop
```

---

## まとめ

統合MCP管理システムにより、複雑なMCPサービス群を簡単かつ確実に管理できるようになりました。

**主な利点**:
1. **統一されたインターフェース** - 全サービスを1つのツールで管理
2. **自動競合解決** - ポートやプロジェクト間の競合を自動検出・解決
3. **依存関係管理** - サービス間の依存関係を自動解決
4. **保守性向上** - コードが集約され、バグ修正が容易
5. **拡張性** - 新しいサービスの追加が簡単

**次のステップ**:
- `mcp_unified_config.yaml`をカスタマイズ
- プロジェクト固有のサービスを追加
- ダッシュボードやモニタリングの実装

---

**作成日**: 2025-10-01
**バージョン**: 1.0.0
**ライセンス**: MIT

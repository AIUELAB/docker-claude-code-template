# Tech Auto-Adopter Dashboard 起動ガイド

## ✅ 安定化完了

Tech Auto-Adopter DashboardはUnifiedMCPManagerに完全統合され、安定した起動ルートが確立されました。

## 🚀 起動方法

### 推奨: UnifiedMCPManager経由（自動起動）

```bash
# プロジェクト起動時に自動起動
./scripts/unified_claude_startup_v5.sh

# または個別起動
python3 scripts/mcp-unified-manager.py start tech_dashboard
```

### 管理コマンド

```bash
# 状態確認
python3 scripts/mcp-unified-manager.py status

# 停止
python3 scripts/mcp-unified-manager.py stop tech_dashboard

# 再起動
python3 scripts/mcp-unified-manager.py restart tech_dashboard

# ログ表示
tail -f logs/aafe550ac4ee_tech_dashboard.log
```

## 📊 アクセス情報

- **メインURL**: http://localhost:8100
- **API Docs**: http://localhost:8100/docs
- **Health Check**: http://localhost:8100/health

## 🔧 設定ファイル

### プラグイン設定

場所: `plugins/tech_dashboard/manifest.json`

```json
{
  "name": "tech_dashboard",
  "version": "2.0.0",
  "type": "dashboard",
  "description": "Tech Auto-Adopter Dashboard - 技術発見システムの可視化",
  "port_range": [8100, 8199],
  "requires_port": true,
  "command": ["python3", "-m", "uvicorn", "src.tech_auto_adopter.web.app:app", "--host", "0.0.0.0", "--port", "8100", "--log-level", "info"],
  "env_required": [],
  "env_optional": {
    "DASHBOARD_ENV": "production",
    "CORS_ORIGINS": "http://localhost:8100,http://127.0.0.1:8100",
    "DASHBOARD_PORT": "8100",
    "LOG_LEVEL": "INFO"
  },
  "dependencies": [],
  "auto_start": true,
  "health_check": {
    "url": "http://localhost:8100/health",
    "interval": 30,
    "timeout": 5
  }
}
```

### 統合設定

場所: `mcp_unified_config.yaml`

```yaml
tech_dashboard:
  name: tech_dashboard
  type: dashboard
  enabled: true
  port: 8100
  command:
  - python3
  - -m
  - uvicorn
  - src.tech_auto_adopter.web.app:app
  - --host
  - 0.0.0.0
  - --port
  - "8100"
  - --log-level
  - info
  env:
    DASHBOARD_ENV: production
    CORS_ORIGINS: http://localhost:8100,http://127.0.0.1:8100
    DASHBOARD_PORT: "8100"
    LOG_LEVEL: INFO
  auto_start: true
  depends_on: null
  health_check:
    type: http
    url: http://localhost:8100/health
    timeout: 5
    interval: 30
```

## 🔄 起動ルートの変更点

### Before（不安定）

```
複数の起動スクリプトが混在:
- scripts/start-tech-dashboard.sh
- scripts/run-dashboard.sh
- scripts/unified_claude_startup_v5.sh（パス誤り）

問題点:
- 起動パスの不一致
- UnifiedMCPManager未統合
- 自動起動の不確実性
```

### After（安定）

```
UnifiedMCPManager完全統合:
- プラグインシステムによる一元管理
- 設定ファイルの統一
- 自動起動・自動監視
- ヘルスチェック自動実行
- プロセス管理の自動化

起動フロー:
unified_claude_startup_v5.sh
    ↓
UnifiedMCPManager
    ↓
tech_dashboard (プラグイン)
    ↓
uvicorn起動 (port 8100)
```

## 📁 ファイル構成

```
plugins/tech_dashboard/
├── manifest.json           # プラグイン設定
└── README.md              # プラグインドキュメント

mcp_unified_config.yaml    # 統合設定
logs/
└── aafe550ac4ee_tech_dashboard.log  # 実行ログ
.mcp_pids/
└── tech_dashboard.json    # PID情報

src/tech_auto_adopter/web/
├── app.py                 # FastAPIアプリ本体
├── models.py              # データモデル
└── routes/                # APIルート
```

## 🛠️ トラブルシューティング

### ポート8100が既に使用中

```bash
# プロセス確認
lsof -i :8100

# 強制停止
lsof -ti :8100 | xargs kill -9

# 再起動
python3 scripts/mcp-unified-manager.py restart tech_dashboard
```

### ダッシュボードが起動しない

```bash
# ログ確認
tail -100 logs/aafe550ac4ee_tech_dashboard.log

# 設定検証
python3 scripts/mcp-unified-manager.py validate

# プラグイン再検出
python3 scripts/mcp-unified-manager.py plugins discover

# クリーンアップして再起動
python3 scripts/mcp-unified-manager.py cleanup
python3 scripts/mcp-unified-manager.py start tech_dashboard
```

### ヘルスチェック失敗

```bash
# 手動ヘルスチェック
curl http://localhost:8100/health

# プロセス確認
python3 scripts/mcp-unified-manager.py status

# 詳細ログ
python3 scripts/mcp-unified-manager.py health
```

## 🎯 自動起動設定

### unified_claude_startup_v5.shへの統合

Tech Dashboardは`mcp_unified_config.yaml`で`auto_start: true`に設定されているため、
`unified_claude_startup_v5.sh`実行時に自動的に起動します。

```bash
# プロジェクト起動（全システム自動起動）
./scripts/unified_claude_startup_v5.sh
```

### 自動起動の確認

```bash
# 起動後にステータス確認
python3 scripts/mcp-unified-manager.py status | grep tech_dashboard
```

期待される出力:
```
✅ tech_dashboard (PID: XXXXX, Port: 8100)
```

## 📊 監視とメトリクス

### ヘルスチェック

UnifiedMCPManagerは30秒ごとに自動ヘルスチェックを実行:

```bash
# 手動ヘルスチェック
python3 scripts/mcp-unified-manager.py health
```

### ログローテーション

ログは自動的に`logs/`ディレクトリに保存されます：

```bash
# リアルタイムログ監視
tail -f logs/aafe550ac4ee_tech_dashboard.log

# 過去のログ確認
ls -lth logs/*tech_dashboard*
```

## 🔒 セキュリティ

### CORS設定

デフォルトでは`localhost:8100`からのアクセスのみ許可。

変更する場合は`mcp_unified_config.yaml`の`env.CORS_ORIGINS`を編集：

```yaml
env:
  CORS_ORIGINS: http://localhost:8100,http://127.0.0.1:8100,http://your-domain.com
```

### ポート変更

ポート8100を変更する場合：

1. `plugins/tech_dashboard/manifest.json`
2. `mcp_unified_config.yaml`
3. 両方で一致させる

## 📝 まとめ

✅ **統合完了**: UnifiedMCPManagerに完全統合
✅ **自動起動**: プロジェクト起動時に自動開始
✅ **安定稼働**: プロセス管理とヘルスチェック自動化
✅ **簡単管理**: 統一されたCLIコマンド
✅ **明確なログ**: 専用ログファイルで追跡可能

**次回から手動起動は不要です。**

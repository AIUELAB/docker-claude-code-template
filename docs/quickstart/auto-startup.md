# 🚀 統合自動起動システム - 完全ガイド

## 📋 概要

このガイドでは、Claude CodeおよびCursor起動時に4つの重要システムを**自動的にエラーなく起動**する機能について説明します。

## ✨ 自動起動される4つのシステム

### 1. **UnifiedMCPManager**（統合MCP管理システム）
- MCPサーバーの統合管理
- プロセス起動/停止/監視
- ポート管理と競合検出
- 設定管理とマイグレーション

### 2. **Serena MCP Server**
- 高度なコード操作（filesystem上位互換）
- セマンティック検索とLSP統合
- プロジェクトメモリ永続化
- Port: 8000, Dashboard: 24282

### 3. **Codex MCP Server**
- AI協調分析（Claude Code + Codex MCP）
- 複雑度判定による自動切り替え
- 信頼度評価とコンセンサス形成
- Port: 8765

### 4. **AI協調分析システム**（Consultation System）
- Claude APIとCodex MCPへの並列リクエスト
- 複雑度に応じた最適解導出
- API Port: 8001

### 5. **PDCAガーディアン**
- 品質ルールのリアルタイム監視
- 違反の自動検出と警告
- 過去の失敗パターン学習

### 6. **セッション記録・復元システム**
- リアルタイムセッション記録
- クラッシュ時の自動復元機能
- Serena MCPメモリ統合

## 🔧 セットアップ

### Claude Code用

Claude Code起動時に自動実行されるフックが設定されています：

**フック設定ファイル**: `~/.claude/hooks/user-prompt-submit.sh`

```bash
#!/bin/bash
# このフックはClaude Code起動時に自動実行されます

PROJECT_DIR="${PWD}"

# 000-claude-code-template-mcp プロジェクトの場合のみ実行
if [[ "$PROJECT_DIR" == *"000-claude-code-template-mcp"* ]]; then
    echo "🚀 統合自動起動システムを開始..."
    bash "$PROJECT_DIR/scripts/auto_startup_all_systems.sh"
fi
```

### Cursor用

Cursorでプロジェクトを開いた際に自動実行されるタスクが設定されています：

**設定ファイル**: `.vscode/settings.json`

```json
{
  "task.autoDetect": "on",
  "task.runOnFolderOpen": ["auto-startup-all-systems"]
}
```

**タスク定義**: `.vscode/tasks.json`

```json
{
  "label": "auto-startup-all-systems",
  "type": "shell",
  "command": "${workspaceFolder}/scripts/auto_startup_all_systems.sh",
  "runOptions": {
    "runOn": "folderOpen"
  }
}
```

## 📂 主要ファイル

### 統合起動スクリプト
**パス**: `scripts/auto_startup_all_systems.sh`

**機能**:
- ✅ 環境チェック（Python、必須ファイル確認）
- ✅ ポート競合診断と自動修正
- ✅ UnifiedMCPManagerによる統合起動
- ✅ 個別システムの起動確認とリトライ
- ✅ ヘルスチェックとステータス表示
- ✅ エラーハンドリングとクリーンアップ

### エラーハンドリング機能

```bash
# リトライ機能付きサービス起動
start_service_with_retry() {
    local service_name=$1
    local start_command=$2
    local max_retries=${3:-3}
    local retry_delay=${4:-2}

    # 最大3回リトライ、失敗時は2秒待機
}

# プロセス健全性チェック
check_process_health() {
    local pid=$1
    local service_name=$2
    local timeout=${3:-5}

    # 最大5秒間プロセスの起動を確認
}
```

## 🎯 起動フロー

### Phase 1: 環境チェック
1. Python3の確認
2. 仮想環境の有効化
3. 必須ファイルの確認

### Phase 2: ポート競合チェック
1. `diagnose_port_conflicts.sh` でポート診断
2. `auto_fix_port_conflicts.sh` で自動修正

### Phase 3: UnifiedMCPManager起動
1. 統合MCPマネージャーの起動
2. リトライ機能付き（最大3回）

### Phase 4: システム起動確認
1. Serena MCP確認/再起動
2. Codex MCP確認/再起動
3. AI協調分析確認/再起動
4. PDCAガーディアン確認/再起動

### Phase 5: ヘルスチェック
1. UnifiedMCPManagerヘルスチェック
2. システム安定化待機（3秒）

### Phase 6: 完了レポート
1. ステータス表示
2. 便利なコマンド一覧表示

## 📊 手動操作コマンド

### システム状態確認
```bash
# 統合ステータス表示
python3 scripts/mcp-unified-manager.py status

# ヘルスチェック
python3 scripts/mcp-unified-manager.py health

# サービス一覧
python3 scripts/mcp-unified-manager.py list
```

### システム制御
```bash
# 全サービス起動
python3 scripts/mcp-unified-manager.py start

# 特定サービス起動
python3 scripts/mcp-unified-manager.py start serena
python3 scripts/mcp-unified-manager.py start codex

# 全サービス停止
python3 scripts/mcp-unified-manager.py stop

# サービス再起動
python3 scripts/mcp-unified-manager.py restart serena
```

### 統合起動（手動）
```bash
# 統合自動起動スクリプトを直接実行
./scripts/auto_startup_all_systems.sh

# レガシー統合起動（v5.0）
./scripts/unified_claude_startup_v5.sh
```

## 🔍 トラブルシューティング

### Serena MCP起動失敗

**原因**: Port 8000が別プロセスに占有されている

**解決策**:
```bash
# ポート競合診断
./scripts/diagnose_port_conflicts.sh

# 自動修正
./scripts/auto_fix_port_conflicts.sh --auto-confirm

# 手動でSerena再起動
python3 scripts/mcp-unified-manager.py restart serena
```

### システム全体が起動しない

**解決策**:
```bash
# システムヘルスチェック
./scripts/check_system_health.sh

# 全システム停止
./scripts/stop_ai_collaboration.sh

# 再起動
./scripts/auto_startup_all_systems.sh
```

### ログ確認

```bash
# 起動ログ確認
tail -f logs/auto_startup_*.log

# 統合ログ
tail -f logs/unified_startup_*.log

# 個別サービスログ
tail -f logs/serena.log
tail -f logs/codex.log
tail -f logs/pdca_guardian.log
```

## ⚙️ カスタマイズ

### リトライ回数の変更

`scripts/auto_startup_all_systems.sh`を編集：

```bash
# デフォルト: 最大3回、2秒待機
start_service_with_retry "Service" "command" 3 2

# カスタム: 最大5回、5秒待機
start_service_with_retry "Service" "command" 5 5
```

### 自動起動の無効化

#### Claude Code
```bash
# フックを無効化
chmod -x ~/.claude/hooks/user-prompt-submit.sh
```

#### Cursor
`.vscode/settings.json`を編集：

```json
{
  "task.runOnFolderOpen": []
}
```

## 📈 ステータス確認

### システム稼働状況

```bash
python3 scripts/mcp-unified-manager.py status
```

**出力例**:
```
📋 サービス一覧 (7件):
  ✅ serena (PID: 18501, Port: 8000)
  ✅ consultation_api (PID: 91087, Port: 8001)
  ✅ consultation_monitor (PID: 91088)
  ✅ auto_consultation (PID: 91089)
  ✅ pdca_guardian (PID: 34688)
  ❌ figma (PID: 17465)
  ✅ codex (PID: 97139, Port: 8765)

🏥 ヘルス状態:
  総サービス数: 7
  稼働中: 6
  失敗: 1
  状態: ⚠️  問題あり
```

## 🛠️ メンテナンス

### 定期的なクリーンアップ

```bash
# システムクリーンアップ
python3 scripts/mcp-unified-manager.py cleanup

# 古いログ削除（7日以上前）
find logs/ -type f -name "*.log" -mtime +7 -delete

# PIDファイルクリーンアップ
rm -f .pids/*.pid
```

### アップデート

```bash
# 設定ファイルのバックアップ
cp mcp_unified_config.yaml mcp_unified_config.yaml.backup

# 最新の起動スクリプトを取得
git pull origin main

# 権限の再設定
chmod +x scripts/auto_startup_all_systems.sh
chmod +x ~/.claude/hooks/user-prompt-submit.sh
```

## 🔗 関連ドキュメント

- [統合MCP管理ガイド](UNIFIED_MCP_GUIDE.md)
- [プラグイン開発ガイド](PLUGIN_DEVELOPMENT_GUIDE.md)
- [ポート競合解決ガイド](PORT_CONFLICT_RESOLUTION.md)
- [PDCAガーディアンガイド](PDCA_GUARDIAN_GUIDE.md)

## 📝 補足

### セッション記録システムについて

セッション記録・復元システムは自動的に以下を実行します：

1. **リアルタイム記録**: `.session/SESSION_LOG.md`に自動記録
2. **自動復元**: クラッシュ時に前回のセッションを復元
3. **Serena統合**: Serena MCPメモリと統合
4. **スナップショット**: 定期的な状態保存

特別な設定は不要で、システム起動時に自動的に有効化されます。

## 🎉 まとめ

この統合自動起動システムにより、以下が実現されます：

✅ **完全自動化**: Claude Code/Cursor起動時に4システムが自動起動
✅ **エラー耐性**: リトライ機能とエラーハンドリング
✅ **ポート管理**: 自動ポート競合診断・修正
✅ **健全性監視**: ヘルスチェックとステータス表示
✅ **簡単管理**: UnifiedMCPManagerによる統合制御

**次回のClaude Code/Cursor起動時から、すべてのシステムが自動的に稼働します！** 🚀

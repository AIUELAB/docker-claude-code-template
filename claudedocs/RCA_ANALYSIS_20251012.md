# 根本原因分析レポート (RCA Analysis Report)

**日時**: 2025-10-12
**分析者**: Claude Code + RCA-Kaizen Loop
**対象システム**: 統合MCP管理システム (UnifiedMCPManager)

---

## 📋 エグゼクティブサマリー

システム全体の稼働率は **70%** (5/7サービス稼働中)。
4つの根本原因を特定し、それぞれに恒久対策を設計しました。

---

## 🔍 問題の詳細分析

### RC-1: プロジェクト間のポート競合 🚨 **CRITICAL**

#### 症状
```
- Codex MCP Server (PID 45423) が別プロジェクトのプロセス
- ソース: /Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/codex_mcp_server.py
- ポート8765を占有中
- 現プロジェクト (004-aiuelab-project-grow-up) のCodexが起動不可
```

#### 根本原因
1. **プロジェクト分離の不完全性**
   - `ProjectIsolator` は実装されているが、既存プロセスのプロジェクト所属を検証していない
   - ポート占有プロセスが「別プロジェクト」かを判定する機能がない

2. **ポート競合検出の限界**
   - `PortConflictDetector` はポート使用を検出できるが、
   - プロセスの起動元パス（プロジェクトルート）までは確認していない

#### 影響範囲
- Codex MCP完全停止
- AI協調分析システム機能不全
- 別プロジェクトのCodexが誤動作のリスク

#### 証拠
```bash
$ ps -p 45423 -o command
/usr/local/Cellar/python@3.13/.../Python
  /Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/codex_mcp_server.py
  --port 8765 --log-level INFO
```

---

### RC-2: 設定ファイルのポート二重管理 🟡 **HIGH**

#### 症状
```yaml
# mcp_unified_config.yaml

serena:
  port: 8300  # ← 設定上のポート
  health_check:
    url: http://localhost:8000/health  # ← 実際のポート

codex:
  port: 8400  # ← 設定上のポート
  health_check:
    url: http://localhost:8765/health  # ← 実際のポート
```

#### 根本原因
1. **DRY原則違反**
   - 同じポート情報が2箇所に記載（`port` フィールドと `health_check.url`）
   - 一方を変更しても他方が更新されない

2. **設定検証の欠如**
   - 起動前に設定ファイルの整合性をチェックする機構がない
   - ポート番号の不一致を検出できない

#### 影響範囲
- ヘルスチェックが常に失敗
- システム状態の誤判定
- 運用者の混乱

#### 証拠
- Serena: 実際はポート8000で稼働中だが、設定は8300
- Codex: 実際はポート8765を想定だが、設定は8400

---

### RC-3: ヘルスチェックエンドポイント未実装 🟢 **MEDIUM**

#### 症状
```log
[2025-10-12 15:37:28] [WARNING] ⚠️ ヘルスチェックは失敗しましたが起動は成功
[2025-10-12 15:37:28] [INFO] ℹ️ /healthエンドポイントが未実装の可能性があります
```

#### 根本原因
1. **前提条件の誤り**
   - Serena MCPサーバーが `/health` エンドポイントを持つと想定
   - 実際には実装されていない

2. **Graceful Degradation の欠如**
   - ヘルスチェック失敗 = サービス異常と誤判定
   - 代替手段（ポート応答確認のみ）が考慮されていない

#### 影響範囲
- ステータス表示が「失敗」と誤表示
- 実際は正常稼働中なのに異常と判定

---

### RC-4: PIDファイルと実プロセスの不一致 🟡 **HIGH**

#### 症状
```bash
$ cat .pids/codex.pid
88828

$ ps -p 88828
# プロセスなし（既に死亡）

$ lsof -i :8765
PID: 45423  # ← 全く別のプロセス
```

#### 根本原因
1. **クリーンアップの不完全性**
   - プロセス死亡時にPIDファイルが削除されない
   - `_sync_pid_files_with_registry` が起動時に実行されていない

2. **デッドプロセスの検出漏れ**
   - PIDファイルの整合性チェックが定期実行されていない

#### 影響範囲
- ポートレジストリの不整合
- 誤ったプロセス管理
- リソースリーク

---

## 🛠️ 恒久対策 (Kaizen - 改善)

### 対策1: プロジェクト所属検証システム

**実装内容**:
```python
# src/unified_mcp/process_validator.py
class ProcessProjectValidator:
    """プロセスのプロジェクト所属を検証"""

    def validate_process_ownership(self, pid: int, project_root: str) -> bool:
        """プロセスが現プロジェクトに所属するか検証"""
        try:
            proc = psutil.Process(pid)
            cmdline = proc.cmdline()

            # コマンドライン引数からプロジェクトルートを抽出
            for arg in cmdline:
                if project_root in arg:
                    return True
            return False
        except:
            return False
```

**導入箇所**:
- `UnifiedMCPManager.start_service()` 起動前
- `PortConflictDetector.auto_resolve_conflict()` 競合解決時

---

### 対策2: 設定検証スクリプト

**実装内容**:
```python
# scripts/validate_mcp_config.py
def validate_port_consistency(config: dict) -> list[str]:
    """ポート設定の整合性を検証"""
    issues = []

    for name, server in config.get('mcp_servers', {}).items():
        port = server.get('port')
        health_check = server.get('health_check', {})
        health_url = health_check.get('url', '')

        if port and health_url:
            # URLからポート番号を抽出
            import re
            match = re.search(r':(\d+)/', health_url)
            if match:
                health_port = int(match.group(1))
                if port != health_port:
                    issues.append(
                        f"{name}: port={port} but health_check uses port={health_port}"
                    )

    return issues
```

**導入タイミング**:
- プロジェクト起動時（必須）
- 設定ファイル保存時（自動）
- CI/CDパイプライン

---

### 対策3: ヘルスチェック戦略の改善

**実装内容**:
```python
# health_check設定を段階的に
health_check:
  type: http
  url: http://localhost:8000/health
  fallback_strategy:
    - endpoint_check: /health  # 理想
    - port_check: 8000         # フォールバック1
    - process_check: true      # フォールバック2
  timeout: 5
  retries: 3
```

**動作**:
1. `/health` エンドポイントをチェック
2. 失敗 → ポート応答確認
3. 失敗 → プロセス生存確認
4. すべて失敗 → サービス異常

---

### 対策4: 自動PID同期システム

**実装内容**:
```python
# src/unified_mcp/pid_sync_daemon.py
class PIDSyncDaemon:
    """PIDファイルと実プロセスを5分毎に同期"""

    def run_sync_loop(self):
        while True:
            self.manager._sync_pid_files_with_registry()
            time.sleep(300)  # 5分
```

**導入箇所**:
- `unified_claude_startup_v5.sh` でバックグラウンド起動
- `UnifiedMCPManager.__init__()` で即座に1回実行

---

## 📊 優先度と実装スケジュール

| 対策 | 優先度 | 実装工数 | リスク削減 |
|------|--------|----------|-----------|
| 対策1: プロジェクト所属検証 | P0 | 2時間 | 90% |
| 対策2: 設定検証スクリプト | P1 | 1時間 | 80% |
| 対策4: 自動PID同期 | P1 | 30分 | 70% |
| 対策3: ヘルスチェック改善 | P2 | 1時間 | 50% |

**推奨実装順序**: 対策1 → 対策4 → 対策2 → 対策3

---

## 🎯 成功基準 (Definition of Done)

1. **プロジェクト分離完全性**: 100%
   - 別プロジェクトのプロセスを自動検出・警告

2. **設定整合性**: 100%
   - ポート不一致が設定検証で即座に検出される

3. **PID同期精度**: 99%以上
   - デッドプロセスが5分以内にクリーンアップ

4. **ヘルスチェック信頼性**: 95%以上
   - フォールバック機構により誤判定を削減

---

## 📝 学習事項 (Lessons Learned)

1. **設定管理の原則**
   - 同じ情報を複数箇所に記載しない（DRY）
   - 設定変更時は必ず検証を実行

2. **プロセス管理の原則**
   - PIDファイルは「参照情報」であり「真実」ではない
   - 実プロセスとの同期を定期的に実施

3. **ヘルスチェックの原則**
   - 単一のチェック方法に依存しない
   - 段階的フォールバック戦略を用意

4. **プロジェクト分離の原則**
   - ポート番号だけでなくプロセス所属も検証
   - 環境変数、PIDファイル、レジストリで三重管理

---

## 🔄 次のアクション

1. **即座に実行**
   ```bash
   # 別プロジェクトのCodexを停止
   kill 45423

   # PIDファイル同期
   python3 scripts/mcp-unified-manager.py cleanup

   # 設定修正
   vim mcp_unified_config.yaml
   ```

2. **恒久対策の実装**
   - [ ] 対策1: プロジェクト所属検証システム
   - [ ] 対策2: 設定検証スクリプト
   - [ ] 対策3: ヘルスチェック戦略改善
   - [ ] 対策4: 自動PID同期システム

3. **検証とデプロイ**
   - [ ] 単体テスト作成
   - [ ] 統合テスト実行
   - [ ] 本番環境デプロイ
   - [ ] 監視ダッシュボード更新

---

**承認**: RCA-Kaizen Loop System
**次回レビュー**: 実装完了後

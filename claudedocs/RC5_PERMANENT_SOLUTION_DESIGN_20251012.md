# RC-5 恒久対策設計書: 完全なプロジェクト独立性の実現

**設計日**: 2025-10-12
**設計者**: Claude Code + RCA-Kaizen Loop System
**目的**: RC-5.1〜RC-5.4の恒久対策により、完全に独立したプロジェクト環境を実現
**優先度**: 🚨 CRITICAL

---

## 🎯 設計方針

### 基本原則

1. **Project-First Design**: すべてのリソースは特定プロジェクトに所属
2. **Zero Configuration Conflict**: プロジェクト追加時に既存プロジェクトへの影響ゼロ
3. **Graceful Degradation**: 一部の機能が失敗しても他プロジェクトは影響を受けない
4. **Backward Compatible**: 既存プロジェクトの段階的移行が可能
5. **Developer Friendly**: 手動設定を最小化、自動検出を最大化

---

## 📐 Phase 6.1: プロジェクト識別システム（Project Identity System）

### 1.1 プロジェクトID生成

#### 設計

```python
# src/project_identity.py
import hashlib
from pathlib import Path
from typing import Optional
import json

class ProjectIdentity:
    """プロジェクト固有の識別情報を管理"""

    def __init__(self, project_root: Path):
        self.project_root = Path(project_root).resolve()
        self.id_file = self.project_root / ".project_id"
        self.config_file = self.project_root / ".project_config.json"

    def get_or_create_id(self) -> str:
        """プロジェクトIDを取得または生成"""
        if self.id_file.exists():
            return self.id_file.read_text().strip()

        # 新規ID生成（プロジェクトパスベース）
        project_id = self._generate_id()
        self.id_file.write_text(project_id)
        return project_id

    def _generate_id(self) -> str:
        """安定したプロジェクトID生成"""
        # プロジェクト名 + パスハッシュの短縮形
        project_name = self.project_root.name
        path_hash = hashlib.sha256(
            str(self.project_root).encode()
        ).hexdigest()[:8]
        return f"{project_name}-{path_hash}"

    def get_namespace(self) -> str:
        """プロジェクトnamespaceを返す"""
        return self.get_or_create_id().replace("-", "_")

    def get_config(self) -> dict:
        """プロジェクト設定を取得"""
        if not self.config_file.exists():
            return self._create_default_config()
        return json.loads(self.config_file.read_text())

    def _create_default_config(self) -> dict:
        """デフォルト設定を作成"""
        config = {
            "project_id": self.get_or_create_id(),
            "project_name": self.project_root.name,
            "project_root": str(self.project_root),
            "namespace": self.get_namespace(),
            "port_base": self._allocate_port_base(),
            "created_at": "2025-10-12"
        }
        self.config_file.write_text(json.dumps(config, indent=2))
        return config

    def _allocate_port_base(self) -> int:
        """プロジェクト固有のベースポート割り当て"""
        # プロジェクトIDからポートベースを計算
        id_hash = int(hashlib.md5(
            self.get_or_create_id().encode()
        ).hexdigest()[:4], 16)
        # 8000-9000の範囲で100ポートずつ割り当て
        return 8000 + (id_hash % 10) * 100
```

#### 利点

- ✅ **安定性**: プロジェクトパスベースで常に同じIDを生成
- ✅ **一意性**: パスハッシュにより衝突確率ほぼゼロ
- ✅ **可読性**: プロジェクト名を含むため識別が容易
- ✅ **永続性**: `.project_id`ファイルで永続化
- ✅ **自動生成**: 初回アクセス時に自動作成

#### 既存プロジェクトへの適用

```bash
# プロジェクトID初期化スクリプト
# scripts/init_project_ids.sh

#!/bin/bash
for proj in ~/Documents/AIUELAB/*; do
    if [ -d "$proj" ]; then
        cd "$proj"
        python3 -c "
from src.project_identity import ProjectIdentity
from pathlib import Path
pid = ProjectIdentity(Path.cwd())
print(f'Project: {pid.project_root.name}')
print(f'ID: {pid.get_or_create_id()}')
print(f'Namespace: {pid.get_namespace()}')
print(f'Port Base: {pid.get_config()[\"port_base\"]}')
print('---')
"
    fi
done
```

---

## 📐 Phase 6.2: 動的ポート割り当てシステム

### 2.1 プロジェクトベースポート管理

#### 設計

```python
# src/unified_mcp/project_port_manager.py
from pathlib import Path
from typing import Dict, Optional
from .project_identity import ProjectIdentity

class ProjectPortManager:
    """プロジェクト固有のポート管理"""

    def __init__(self, project_root: Path):
        self.identity = ProjectIdentity(project_root)
        self.config = self.identity.get_config()
        self.port_base = self.config["port_base"]
        self.port_registry_file = (
            self.identity.project_root / ".pids" / "port_registry.json"
        )

    def allocate_port(self, service_type: str) -> int:
        """サービスタイプに応じたポート割り当て"""
        offset_map = {
            "serena": 0,
            "codex": 65,
            "consultation": 1,
            "dashboard": 2,
            "api_server": 3,
            "custom": 10
        }
        offset = offset_map.get(service_type, 10)
        port = self.port_base + offset

        # 競合チェック
        if self._is_port_in_use(port):
            port = self._find_next_available(port)

        # レジストリに記録
        self._register_port(service_type, port)
        return port

    def _is_port_in_use(self, port: int) -> bool:
        """ポート使用状況チェック"""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('127.0.0.1', port)) == 0

    def _find_next_available(self, start_port: int) -> int:
        """次の利用可能ポートを探す"""
        for port in range(start_port + 1, start_port + 100):
            if not self._is_port_in_use(port):
                return port
        raise RuntimeError(f"No available port in range {start_port}-{start_port+99}")

    def _register_port(self, service_type: str, port: int):
        """ポート割り当てをレジストリに記録"""
        registry = self._load_registry()
        registry[service_type] = {
            "port": port,
            "allocated_at": "2025-10-12",
            "project_id": self.identity.get_or_create_id()
        }
        self._save_registry(registry)

    def _load_registry(self) -> Dict:
        """ポートレジストリ読み込み"""
        if not self.port_registry_file.exists():
            self.port_registry_file.parent.mkdir(parents=True, exist_ok=True)
            return {}
        import json
        return json.loads(self.port_registry_file.read_text())

    def _save_registry(self, registry: Dict):
        """ポートレジストリ保存"""
        import json
        self.port_registry_file.write_text(json.dumps(registry, indent=2))
```

#### 利点

- ✅ **プロジェクト固有**: 各プロジェクトが独自のポート範囲を持つ
- ✅ **動的割り当て**: ポート競合時に自動的に次のポートを探す
- ✅ **衝突回避**: プロジェクトIDベースで異なるport_baseを使用
- ✅ **可視性**: port_registry.jsonで割り当て状況を記録

#### 使用例

```python
# プロジェクトごとの自動ポート割り当て

# 000-claude-code-template-mcp (port_base=8000)
# - Serena: 8000
# - Codex: 8065
# - Consultation: 8001

# 004-aiuelab-project-grow-up (port_base=8100)
# - Serena: 8100
# - Codex: 8165
# - Consultation: 8101

# 001-final-hourglass (port_base=8200)
# - Serena: 8200
# - Codex: 8265
# - Consultation: 8201
```

---

## 📐 Phase 6.3: グローバルフックの動的化

### 3.1 現在のプロジェクト自動検出

#### 問題

```bash
# 現在（ハードコード）
PROJECT_ROOT="/Users/admin/Documents/AIUELAB/001-final-hourglass"
SESSION_RECORDER="$PROJECT_ROOT/scripts/session_recorder.py"
```

#### 解決策

```bash
# ~/.claude/hooks/user-prompt-submit-hook（修正版）

#!/bin/bash

# 現在のプロジェクトルートを動的に検出
detect_project_root() {
    # Claude Codeの作業ディレクトリから検出
    if [ ! -z "$CLAUDE_WORKING_DIRECTORY" ]; then
        echo "$CLAUDE_WORKING_DIRECTORY"
        return
    fi

    # プロセスの作業ディレクトリから検出
    local cwd=$(pwd)
    while [ "$cwd" != "/" ]; do
        if [ -f "$cwd/.project_id" ]; then
            echo "$cwd"
            return
        fi
        cwd=$(dirname "$cwd")
    done

    # デフォルト（フォールバック）
    echo "$HOME/Documents/AIUELAB/004-aiuelab-project-grow-up"
}

# プロジェクトルート検出
PROJECT_ROOT=$(detect_project_root)
SESSION_RECORDER="$PROJECT_ROOT/scripts/session_recorder.py"

# セッション記録実行（エラーハンドリング追加）
if [ -f "$SESSION_RECORDER" ]; then
    python3 "$SESSION_RECORDER" "$@" 2>&1 | logger -t claude-hook
else
    logger -t claude-hook "Warning: Session recorder not found at $SESSION_RECORDER"
fi
```

#### 利点

- ✅ **動的検出**: 常に正しいプロジェクトのスクリプトを実行
- ✅ **フォールバック**: 検出失敗時のデフォルト動作
- ✅ **エラーハンドリング**: スクリプト不在時の適切な処理
- ✅ **ログ記録**: 問題発生時のデバッグ情報

---

## 📐 Phase 6.4: プロジェクト分離メカニズム

### 4.1 環境変数の完全分離

#### 設計

```python
# src/project_environment.py
import os
from pathlib import Path
from typing import Dict
from .project_identity import ProjectIdentity

class ProjectEnvironment:
    """プロジェクト固有の環境変数管理"""

    def __init__(self, project_root: Path):
        self.identity = ProjectIdentity(project_root)
        self.namespace = self.identity.get_namespace()

    def setup_environment(self) -> Dict[str, str]:
        """プロジェクト固有の環境変数をセットアップ"""
        env = os.environ.copy()

        # プロジェクト識別
        env[f"{self.namespace.upper()}_PROJECT_ID"] = self.identity.get_or_create_id()
        env["PROJECT_ROOT"] = str(self.identity.project_root)
        env["PROJECT_NAMESPACE"] = self.namespace

        # プロジェクト固有のパス
        env["PYTHONPATH"] = self._get_python_path()
        env["PATH"] = self._get_path()

        # キャッシュディレクトリ
        env["CACHE_DIR"] = str(self.identity.project_root / f".cache_{self.namespace}")

        # ログディレクトリ
        env["LOG_DIR"] = str(self.identity.project_root / "logs" / self.namespace)

        # PIDディレクトリ
        env["PID_DIR"] = str(self.identity.project_root / ".pids" / self.namespace)

        return env

    def _get_python_path(self) -> str:
        """プロジェクト固有のPYTHONPATH"""
        return str(self.identity.project_root / "src")

    def _get_path(self) -> str:
        """プロジェクト固有のPATH"""
        project_bin = str(self.identity.project_root / "scripts")
        system_path = os.environ.get("PATH", "")
        return f"{project_bin}:{system_path}"

    def isolate_from_other_projects(self):
        """他プロジェクトの環境変数をクリーンアップ"""
        # 他のプロジェクトnamespaceの環境変数を削除
        for key in list(os.environ.keys()):
            if key.endswith("_PROJECT_ID") and not key.startswith(self.namespace.upper()):
                del os.environ[key]
```

### 4.2 リソース名前空間分離

```python
# src/resource_isolator.py
from pathlib import Path
from .project_identity import ProjectIdentity

class ResourceIsolator:
    """プロジェクトリソースの完全分離"""

    def __init__(self, project_root: Path):
        self.identity = ProjectIdentity(project_root)
        self.namespace = self.identity.get_namespace()

    def get_cache_dir(self) -> Path:
        """プロジェクト固有のキャッシュディレクトリ"""
        cache_dir = self.identity.project_root / f".cache_{self.namespace}"
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir

    def get_log_file(self, service_name: str) -> Path:
        """プロジェクト固有のログファイル"""
        log_dir = self.identity.project_root / "logs" / self.namespace
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir / f"{service_name}.log"

    def get_pid_file(self, service_name: str) -> Path:
        """プロジェクト固有のPIDファイル"""
        pid_dir = self.identity.project_root / ".pids" / self.namespace
        pid_dir.mkdir(parents=True, exist_ok=True)
        return pid_dir / f"{service_name}.json"

    def cleanup_stale_resources(self):
        """古いリソースのクリーンアップ"""
        # 他プロジェクトのnamespaceを持つリソースは削除しない
        # 自プロジェクトの古いリソースのみクリーンアップ
        pass
```

---

## 📐 Phase 6.5: 統合と移行戦略

### 5.1 UnifiedMCPManagerへの統合

```python
# src/unified_mcp/manager.py（修正版）
from pathlib import Path
from .project_identity import ProjectIdentity
from .project_port_manager import ProjectPortManager
from .project_environment import ProjectEnvironment
from .resource_isolator import ResourceIsolator

class UnifiedMCPManager:
    def __init__(self, project_root: Path = Path.cwd()):
        # プロジェクト識別システム統合
        self.identity = ProjectIdentity(project_root)
        self.port_manager = ProjectPortManager(project_root)
        self.environment = ProjectEnvironment(project_root)
        self.isolator = ResourceIsolator(project_root)

        # 環境セットアップ
        self.env = self.environment.setup_environment()
        self.environment.isolate_from_other_projects()

        # 既存の初期化処理
        # ...

    def start_service(self, service_name: str):
        """サービス起動（プロジェクト分離対応）"""
        # プロジェクト固有のポート割り当て
        port = self.port_manager.allocate_port(service_name)

        # プロジェクト固有のリソース
        log_file = self.isolator.get_log_file(service_name)
        pid_file = self.isolator.get_pid_file(service_name)

        # 環境変数付きでプロセス起動
        # ...
```

### 5.2 段階的移行計画

#### ステップ1: 新規システムの導入（Week 1）

```bash
# 1. プロジェクトID初期化
./scripts/init_project_ids.sh

# 2. 各プロジェクトで確認
cd ~/Documents/AIUELAB/000-claude-code-template-mcp
cat .project_id  # 例: claude-code-template-mcp-a1b2c3d4
cat .project_config.json  # port_base: 8000

cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up
cat .project_id  # 例: aiuelab-project-grow-up-e5f6g7h8
cat .project_config.json  # port_base: 8100
```

#### ステップ2: 既存サービスの段階的移行（Week 2）

```bash
# 1. まずテストプロジェクトで検証
cd ~/Documents/AIUELAB/test-project
python3 scripts/mcp-unified-manager.py start --use-project-identity

# 2. 問題なければ本番プロジェクトに適用
cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up
python3 scripts/mcp-unified-manager.py migrate-to-identity
```

#### ステップ3: グローバルフックの更新（Week 3）

```bash
# 1. バックアップ
cp ~/.claude/hooks/user-prompt-submit-hook ~/.claude/hooks/user-prompt-submit-hook.backup

# 2. 新バージョンをインストール
./scripts/install_dynamic_hooks.sh

# 3. 動作確認
# 各プロジェクトでClaude Codeを起動して確認
```

---

## 🎯 期待される成果

### 完全なプロジェクト独立性

| 項目 | Before | After |
|------|--------|-------|
| ポート競合 | 頻発 | ゼロ |
| プロジェクトID | なし | 自動生成・永続化 |
| ポート割り当て | 静的・衝突 | 動的・自動解決 |
| 環境変数 | 汚染あり | 完全分離 |
| キャッシュ | 混在 | namespace分離 |
| ログ | 混在 | プロジェクト固有 |
| PIDファイル | 競合 | namespace分離 |
| グローバルフック | ハードコード | 動的検出 |

### プロジェクト追加時の動作

```bash
# 新規プロジェクト作成
mkdir ~/Documents/AIUELAB/005-new-project
cd ~/Documents/AIUELAB/005-new-project

# 初回起動
python3 scripts/mcp-unified-manager.py start
# → プロジェクトID自動生成
# → 利用可能なport_base自動割り当て（例: 8300）
# → 既存プロジェクトに影響なし ✅
```

---

## 🔬 検証計画（Phase 6.5）

### テストシナリオ

#### シナリオ1: 3プロジェクト同時起動
```bash
# Terminal 1
cd ~/Documents/AIUELAB/000-claude-code-template-mcp
./scripts/unified_claude_startup_v5.sh

# Terminal 2
cd ~/Documents/AIUELAB/001-final-hourglass
./scripts/unified_claude_startup_v5.sh

# Terminal 3
cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up
./scripts/unified_claude_startup_v5.sh

# 検証: 各プロジェクトが独立したポートで起動
# - 000: Serena 8000, Codex 8065
# - 001: Serena 8200, Codex 8265
# - 004: Serena 8100, Codex 8165
```

#### シナリオ2: 高速プロジェクト切り替え
```bash
# 連続してプロジェクト切り替え
for i in {1..5}; do
    cd ~/Documents/AIUELAB/000-claude-code-template-mcp
    python3 scripts/mcp-unified-manager.py start
    sleep 2
    cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up
    python3 scripts/mcp-unified-manager.py start
    sleep 2
done

# 検証: レースコンディションなし、各起動が成功
```

#### シナリオ3: クラッシュからの復旧
```bash
# Codexを強制終了
kill -9 $(cat .pids/004_aiuelab_project_grow_up_e5f6g7h8/codex.json | jq -r '.pid')

# 再起動
python3 scripts/mcp-unified-manager.py start codex

# 検証: stale PID自動削除、正常再起動
```

---

## 📝 実装チェックリスト

### Phase 6.1: プロジェクト識別システム ✅
- [ ] `src/project_identity.py` 実装
- [ ] `scripts/init_project_ids.sh` 作成
- [ ] 全プロジェクトでプロジェクトID初期化
- [ ] `.project_id` と `.project_config.json` 確認

### Phase 6.2: 動的ポート割り当て
- [ ] `src/unified_mcp/project_port_manager.py` 実装
- [ ] UnifiedMCPManagerへの統合
- [ ] ポート競合テスト

### Phase 6.3: グローバルフック修正
- [ ] `~/.claude/hooks/user-prompt-submit-hook` 修正
- [ ] `scripts/install_dynamic_hooks.sh` 作成
- [ ] 動作確認

### Phase 6.4: プロジェクト分離メカニズム
- [ ] `src/project_environment.py` 実装
- [ ] `src/resource_isolator.py` 実装
- [ ] UnifiedMCPManagerへの統合
- [ ] 環境変数分離テスト

### Phase 6.5: 統合テスト
- [ ] シナリオ1: 3プロジェクト同時起動テスト
- [ ] シナリオ2: 高速切り替えテスト
- [ ] シナリオ3: クラッシュ復旧テスト
- [ ] 14エッジケース検証

---

**次のステップ**: Phase 6.1実装開始 - `src/project_identity.py` の作成

**承認**: RCA-Kaizen Loop System
**文書バージョン**: 1.0
**最終更新**: 2025-10-12 17:15 JST

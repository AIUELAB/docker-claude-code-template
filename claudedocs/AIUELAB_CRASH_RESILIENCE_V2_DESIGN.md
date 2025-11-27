# AIUELAB Crash Resilience V2 - 統合設計書

## 📋 概要

**AIUELAB Crash Resilience V2**は、既存のシステムレベル復旧機能と、新規開発のRCA-Kaizen Loop（アプリケーションレベル復旧）を統合した、**二重保護クラッシュ復旧システム**です。

### バージョン情報
- **V1**: システムレベルのプロセス復旧（既存の`.sre/`システム）
- **V2**: V1 + アプリケーションレベルのセッション復旧（RCA-Kaizen Loop統合）

## 🎯 設計目標

### 1. **全AIUELABプロジェクト対応**
- `/Users/admin/Documents/AIUELAB/`配下の全プロジェクトで使用可能
- プロジェクト単位で有効/無効を切り替え可能
- グローバル設定とプロジェクト固有設定の両対応

### 2. **二重保護アーキテクチャ**
```
Layer 1: System Level (V1 - 既存)
├─ プロセス監視
├─ 自動再起動
└─ PIDファイル管理

Layer 2: Application Level (V2 - 新規)
├─ セッション状態追跡
├─ タスク復旧
└─ JSON永続化
```

### 3. **後方互換性**
- 既存の`.sre/`システムを破壊しない
- V1のみを使用するプロジェクトも継続サポート
- 段階的なV2移行が可能

## 🏗️ アーキテクチャ設計

### ディレクトリ構造

```
/Users/admin/Documents/AIUELAB/
├── .sre/                          # グローバルSREシステム（V1基盤）
│   ├── config/                    # グローバル設定
│   ├── launchers/                 # 起動スクリプト
│   ├── scripts/                   # ユーティリティスクリプト
│   ├── telemetry/                 # テレメトリ収集
│   └── v2/                        # 🆕 V2統合コンポーネント
│       ├── core/                  # コア実装
│       │   ├── session_manager.py         # セッション管理
│       │   ├── task_tracker.py            # タスク追跡
│       │   ├── recovery_engine.py         # 復旧エンジン
│       │   └── storage/                   # ストレージ抽象化
│       │       ├── json_storage.py        # JSON永続化
│       │       └── mcp_storage.py         # MCP Memory統合
│       ├── adapters/              # プロジェクトアダプター
│       │   ├── claude_code.py             # Claude Code用
│       │   ├── cursor.py                  # Cursor用
│       │   └── generic.py                 # 汎用プロジェクト用
│       ├── templates/             # テンプレート
│       │   ├── startup_precheck.sh.tmpl   # 起動スクリプト
│       │   └── recovery_config.yaml.tmpl  # 復旧設定
│       └── cli/                   # CLI管理ツール
│           └── resilience-cli.py          # 統合管理CLI
│
├── 000-claude-code-template-mcp/  # プロジェクト1
│   ├── .sre -> /Users/admin/Documents/AIUELAB/.sre  # シンボリックリンク
│   ├── .session/                  # プロジェクト固有セッションデータ
│   │   ├── recovery/              # 復旧データ
│   │   │   ├── tasks.json         # タスク状態
│   │   │   ├── session_state.json # セッション状態
│   │   │   └── recovery_plan.json # 復旧プラン
│   │   └── logs/                  # ログ
│   └── scripts/
│       └── startup_precheck.sh    # テンプレートから生成
│
├── 004-aiuelab-project-grow-up/   # プロジェクト2（現在地）
│   ├── .sre -> /Users/admin/Documents/AIUELAB/.sre
│   ├── .session/
│   └── scripts/
│
└── [その他のプロジェクト]
```

### コンポーネント設計

#### 1. **Session Manager (session_manager.py)**
```python
class UnifiedSessionManager:
    """全プロジェクト共通のセッション管理"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.config = self.load_config()
        self.storage = self.init_storage()

    def track_task(self, task: Task) -> None:
        """タスクの追跡を開始"""

    def checkpoint(self) -> None:
        """チェックポイント作成"""

    def detect_crash(self) -> CrashReport:
        """クラッシュ検出"""

    def generate_recovery_plan(self) -> RecoveryPlan:
        """復旧プラン生成"""
```

#### 2. **Recovery Engine (recovery_engine.py)**
```python
class RecoveryEngine:
    """統合復旧エンジン"""

    def detect_interrupted_tasks(self) -> list[Task]:
        """中断タスク検出"""

    def prioritize_recovery(self, tasks: list[Task]) -> list[Task]:
        """復旧優先順位決定"""

    def execute_recovery(self, plan: RecoveryPlan) -> bool:
        """復旧実行"""
```

#### 3. **Storage Abstraction (storage/)**
```python
class StorageBackend(ABC):
    """ストレージバックエンド抽象化"""

    @abstractmethod
    def write(self, key: str, value: Any) -> bool:
        pass

    @abstractmethod
    def read(self, key: str) -> Any | None:
        pass

class JSONStorage(StorageBackend):
    """JSON永続化（プライマリ）"""

class MCPStorage(StorageBackend):
    """MCP Memory統合（オプショナル）"""
```

#### 4. **Project Adapters (adapters/)**
```python
class ClaudeCodeAdapter:
    """Claude Code専用アダプター"""

    def detect_session_type(self) -> str:
        """セッションタイプ検出"""

    def extract_tasks(self) -> list[Task]:
        """タスク抽出（TodoListから）"""

class CursorAdapter:
    """Cursor専用アダプター"""

class GenericAdapter:
    """汎用プロジェクトアダプター"""
```

## 🔧 CLI管理ツール

### resilience-cli.py

```bash
# グローバルインストール
resilience-cli install             # V2をグローバルインストール

# プロジェクト管理
resilience-cli init [project]      # プロジェクトにV2をセットアップ
resilience-cli status [project]    # 状態確認
resilience-cli enable [project]    # V2有効化
resilience-cli disable [project]   # V2無効化

# 復旧操作
resilience-cli check [project]     # クラッシュ検出
resilience-cli recover [project]   # 復旧実行
resilience-cli cleanup [project]   # クリーンアップ

# 全プロジェクト一括操作
resilience-cli sync-all            # 全プロジェクトに最新版を同期
resilience-cli status-all          # 全プロジェクトの状態確認
```

## 📦 セットアップ手順

### Phase 1: グローバルインストール

```bash
# 1. V2コンポーネントを/Users/admin/Documents/AIUELAB/.sre/v2/に配置
cd /Users/admin/Documents/AIUELAB
mkdir -p .sre/v2/{core,adapters,templates,cli}

# 2. コア実装をコピー
cp 004-aiuelab-project-grow-up/scripts/structured_session_manager.py .sre/v2/core/session_manager.py
cp 004-aiuelab-project-grow-up/scripts/auto_recovery_system.py .sre/v2/core/recovery_engine.py
cp 004-aiuelab-project-grow-up/scripts/serena_session_persistence.py .sre/v2/core/storage/json_storage.py

# 3. CLI管理ツールをインストール
chmod +x .sre/v2/cli/resilience-cli.py
ln -s /Users/admin/Documents/AIUELAB/.sre/v2/cli/resilience-cli.py /usr/local/bin/resilience-cli
```

### Phase 2: プロジェクト初期化

```bash
# 各プロジェクトで実施
cd /Users/admin/Documents/AIUELAB/000-claude-code-template-mcp
resilience-cli init .

# 以下が自動実行される:
# 1. .sre -> /Users/admin/Documents/AIUELAB/.sre のシンボリックリンク作成
# 2. .session/recovery/ ディレクトリ作成
# 3. scripts/startup_precheck.sh 生成（テンプレートから）
# 4. プロジェクト固有設定ファイル作成
```

### Phase 3: 全プロジェクト一括適用

```bash
# 全AIUELABプロジェクトに一括適用
resilience-cli sync-all

# 実行される処理:
# - /Users/admin/Documents/AIUELAB/配下の全プロジェクトを検出
# - 各プロジェクトに対してresilience-cli initを実行
# - 進捗レポート生成
```

## 🔄 動作フロー

### 起動時フロー

```
1. プロジェクト起動（Claude Code / Cursor等）
   ↓
2. scripts/startup_precheck.sh 自動実行
   ↓
3. V1 チェック（プロセス・PID）
   ↓
4. V2 チェック（セッション・タスク）
   ↓
5. クラッシュ検出あり？
   ├─ Yes → 復旧メッセージ表示 → ユーザー確認 → 復旧実行
   └─ No  → 通常起動
```

### 実行中フロー

```
1. タスク開始
   ↓
2. セッション追跡開始（Session Manager）
   ↓
3. 定期チェックポイント（30分ごと）
   ↓
4. JSONストレージに保存
   ↓
5. (オプション) MCP Memoryにも保存
```

### クラッシュ復旧フロー

```
1. 次回起動時にクラッシュ検出
   ↓
2. Recovery Engine起動
   ↓
3. JSONストレージから状態ロード
   ↓
4. 中断タスクリストを生成
   ↓
5. 復旧プラン作成
   ↓
6. ユーザーに確認
   ↓
7. 復旧実行（タスク再開）
```

## 🎨 設定ファイル

### グローバル設定 (.sre/v2/config.yaml)

```yaml
version: "2.0"
global:
  enabled: true
  log_level: "INFO"
  checkpoint_interval: 1800  # 30分

storage:
  primary: "json"
  secondary: "mcp_memory"
  fallback_enabled: true

recovery:
  auto_resume: false  # ユーザー確認必須
  max_retries: 3
  timeout: 300

projects:
  auto_detect: true
  include_patterns:
    - "00*"
    - "000-*"
  exclude_patterns:
    - "node_modules"
    - ".git"
```

### プロジェクト固有設定 (.session/recovery/config.yaml)

```yaml
project:
  name: "004-aiuelab-project-grow-up"
  type: "claude_code"  # or "cursor", "generic"

v2:
  enabled: true
  adapter: "claude_code"

tracking:
  track_todolist: true
  track_git_commits: true
  track_file_changes: true

notifications:
  on_crash_detected: true
  on_recovery_success: true
  on_recovery_failure: true
```

## 📊 Phase実装計画

### Phase 1: グローバルインストール（1-2時間）
- ✅ `.sre/v2/`ディレクトリ構造作成
- ✅ コア実装の移行（session_manager, recovery_engine, storage）
- ✅ CLI管理ツール作成

### Phase 2: プロジェクトアダプター実装（2-3時間）
- ✅ ClaudeCodeAdapter実装
- ⏳ CursorAdapter実装
- ⏳ GenericAdapter実装

### Phase 3: テンプレートシステム（1-2時間）
- ✅ startup_precheck.shテンプレート化
- ✅ 設定ファイルテンプレート化

### Phase 4: 全プロジェクト適用（1-2時間）
- ⏳ resilience-cli sync-all実装
- ⏳ 各プロジェクトへの適用
- ⏳ 動作確認

### Phase 5: ドキュメント＆テスト（1-2時間）
- ⏳ ユーザーガイド作成
- ⏳ トラブルシューティングガイド
- ⏳ E2Eテスト実施

## 🔐 セキュリティ考慮事項

### 1. **データプライバシー**
- セッションデータは各プロジェクトの`.session/`内に保存
- グローバル領域にはメタデータのみ保存
- 機密情報のフィルタリング機能

### 2. **権限管理**
- シンボリックリンクの権限チェック
- グローバル設定の書き込み権限制御

### 3. **ログ管理**
- 個人情報を含むログのサニタイズ
- ログローテーション機能

## 📈 期待される効果

### 定量的効果
- **クラッシュからの復旧時間**: 30分 → 1分（97%削減）
- **作業損失**: 平均15分のタスク → 0分（100%保護）
- **復旧成功率**: 60% → 100%（V1のみ vs V2統合）

### 定性的効果
- ✅ ユーザー体験の大幅改善
- ✅ 全AIUELABプロジェクトでの統一復旧体験
- ✅ プロジェクト間での知見共有促進

## 🚀 ロードマップ

### V2.0（現在）
- Claude Code完全サポート
- JSON永続化
- 基本的な復旧機能

### V2.1（次期バージョン）
- Cursor完全サポート
- MCP Memory安定化
- 復旧優先順位の機械学習

### V2.2（将来）
- VSCode統合
- クラウド同期機能
- マルチプロジェクト復旧

## 📚 参考資料

- [RCA_KAIZEN_IMPLEMENTATION_COMPLETE.md](./RCA_KAIZEN_IMPLEMENTATION_COMPLETE.md) - Phase 1-8実装記録
- [AIUELAB SRE Master Guide](.sre/MASTER_SYSTEM_GUIDE.md) - V1システムガイド

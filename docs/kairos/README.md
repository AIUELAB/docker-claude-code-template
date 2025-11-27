# KAIROS (カイロス) システム

**Kaizen Automated Intelligent Root-cause Orchestration System**

適切なタイミングで適切なエージェントを自動起動し、二度手間を防止する知的オーケストレーションシステム

## 🎯 概要

KAIROSは、LangChainの[Context Engineering for Agents](https://blog.langchain.com/context-engineering-for-agents/)のベストプラクティスに基づき、Claude Codeでのタスク実行を最適化するシステムです。

### 主な機能

- ✅ **自動複雑度判定**: タスクの複雑度を自動的に分析（TRIVIAL → CRITICAL）
- ✅ **サブエージェント自動起動**: 複雑度に応じて最適なエージェントを自動選択
- ✅ **Context Engineering**: 4つの戦略（Write/Select/Compress/Isolate）でコンテキスト最適化
- ✅ **メトリクス収集**: タスク分析、委譲、トークン使用量を記録
- ⏳ **二度手間検出**: 類似タスクの重複実行を防止（Phase 3で実装予定）
- ⏳ **RCA-Kaizen統合**: 過去の失敗から学習（Phase 3で実装予定）

## 📦 実装状況

### ✅ Phase 1: Core Foundation（完了）

1. **KAIROSディレクトリ構造**
   - `src/kairos/` - メインパッケージ
   - `bin/` - CLIツール
   - `tests/unit/kairos/` - ユニットテスト
   - `.kairos/` - データストレージ

2. **ComplexityAnalyzer** (`src/kairos/complexity_analyzer.py`)
   - 5段階の複雑度レベル: TRIVIAL, SIMPLE, MODERATE, COMPLEX, CRITICAL
   - スコアリングアルゴリズム（最大100点）:
     - ファイル数: 最大20点
     - ディレクトリ数: 最大15点
     - 依存関係: 最大20点
     - キーワード: 最大25点
     - 失敗履歴: 最大20点

3. **ContextManager** (`src/kairos/context_manager.py`)
   - **Write**: スクラッチパッドへの永続化
   - **Select**: 必要な情報のみを選択
   - **Compress**: トークン使用量削減（リスト/文字列圧縮）
   - **Isolate**: サブエージェント用分離コンテキスト

4. **MetricsCollector** (`src/kairos/metrics_collector.py`)
   - タスク分析メトリクス
   - 委譲成功率
   - トークン使用統計
   - 時系列データ取得

### ✅ Phase 2: Agent Orchestration（完了）

5. **AgentOrchestrator** (`src/kairos/agent_orchestrator.py`)
   - サブエージェント自動選択
   - エージェントタイプ: general-purpose, root-cause-analyst, refactoring-expert, security-engineer, performance-engineer
   - 委譲プロンプト最適化
   - 委譲統計収集

6. **CLI Tool** (`bin/kairos-analyze`)
   - タスク複雑度分析
   - 委譲判定
   - 人間が読みやすいレポート/JSON出力

### ✅ Phase 3: Memory & Learning（完了）

7. **DuplicateDetector** (`src/kairos/duplicate_detector.py`)
   - タスク履歴管理（`.kairos/task_history.json`）
   - テキスト + コンテキスト類似度計算
   - 85%類似度閾値での重複検出
   - 推奨アクション生成（SKIP/RETRY/MODIFY/PROCEED）
   - タスク結果記録（success/failure/cancelled）

8. **MemoryManager** (`src/kairos/memory_manager.py`)
   - カテゴリ別メモリ管理（general/task/analysis/decision）
   - Serena MCP統合準備
   - SuperClaudeフレームワーク互換API
   - メモリ検索機能

9. **LearningEngine** (`src/kairos/learning_engine.py`)
   - 失敗パターン学習
   - 既知の問題チェック
   - 重要度判定（low/medium/high/critical）
   - RCA-Kaizen統合準備
   - エラータイプ別推奨アクション

### ✅ Phase 4: Proactive Prevention（完了）

10. **PreventionEngine** (`src/kairos/prevention_engine.py`)
   - 5段階リスクレベル（SAFE/LOW/MEDIUM/HIGH/CRITICAL）
   - 多要素リスク評価（重複30pt + 既知問題40pt + 履歴20pt + コンテキスト10pt）
   - 自動実行防止（CRITICALリスクで警告）
   - 詳細な警告と推奨アクション生成
   - 統計収集（評価回数、警告発行、実行防止）

11. **Core Engine Phase 4統合** (`src/kairos/core_engine.py`)
   - `enable_phase4`パラメータ（Phase 3必須）
   - `analyze_task()`でのリスク評価
   - 重複計算の回避（結果再利用）
   - リスクレベル別のログ出力

### ✅ Phase 5: Existing System Integration & E2E Tests（完了）

12. **SystemIntegrationManager** (`src/kairos/system_integrations.py`)
   - Serena MCP統合（メモリ永続化・セマンティック検索）
   - RCA-Kaizen統合（失敗パターン記録）
   - PDCA Guardian統合（リスクルール登録）
   - 非同期統合（非ブロッキング動作）
   - グレースフルデグラデーション

13. **E2Eテストスイート** (`tests/e2e/test_kairos_end_to_end.py`)
   - 8つの包括的なテストシナリオ
   - Phase 1-5の統合動作検証
   - セッション永続化テスト
   - 100%テスト成功率

14. **Core Engine Phase 5統合** (`src/kairos/core_engine.py`)
   - `enable_integrations`パラメータ
   - `record_failure()`での自動統合記録
   - `get_session_summary()`での統合統計

### ✅ Phase 6: Dashboard & Reporting（完了）

15. **DashboardManager** (`src/kairos/dashboard_manager.py`)
   - 全セッションデータ取得と集計
   - Phase 1-5の統計集計
   - Markdown/HTMLレポート自動生成
   - 統合システムステータス監視

16. **Streamlit Dashboard** (`src/kairos/dashboard.py`)
   - 5ページ構成のWebダッシュボード:
     - Overview: KPIサマリー
     - Sessions: セッション一覧と詳細
     - Phase Statistics: Phase別詳細統計
     - Integration Status: Serena/PDCA/RCA-Kaizen接続状態
     - Reports: レポート生成とダウンロード

17. **CLI Tools**
   - `bin/kairos-dashboard` - Streamlitダッシュボード起動（port 8502）
   - `bin/kairos-report` - セッションレポート生成CLI

### ⏳ Phase 7（計画中）

- 統合分析プラットフォーム（RCA-Kaizen + KAIROS + OpenAI Cost統合）
- クロスシステム相関分析
- 統一ダッシュボード（port 8500）
- 統合RESTful/GraphQL API

## 🚀 使い方

### 基本的な使い方（CLI）

```bash
# シンプルなタスクの分析
./bin/kairos-analyze "Fix typo in README"

# 複雑なタスクの分析
./bin/kairos-analyze "Refactor auth system with OAuth 2.0" \
  --files 15 \
  --dirs 5 \
  --deps flask sqlalchemy redis
```

### Python APIとして使う

#### Phase 1-2: 基本的なタスク分析

```python
from src.kairos import KairosEngine

# KAIROSエンジン初期化
engine = KairosEngine(".")

# タスク分析
context = {
    "file_count": 15,
    "directory_count": 5,
    "dependencies": ["flask", "sqlalchemy"]
}

analysis = engine.analyze_task(
    "Implement user authentication system",
    context
)

print(f"Complexity: {analysis['complexity_level']}")
print(f"Should delegate: {analysis['should_delegate']}")
```

#### Phase 3: 二度手間検出と失敗学習

```python
# 二度手間検出
analysis = engine.analyze_task("Deploy to production", {"file_count": 5})

if analysis["duplicate_check"]["is_duplicate"]:
    print(f"⚠️ Similar task found: {analysis['duplicate_check']['similarity']:.1%}")
    print(f"Recommendation: {analysis['duplicate_check']['recommendation']}")

# 失敗パターン学習
engine.record_failure(
    "Deploy to production",
    "connection_error",
    "Database connection timeout",
    {"file_count": 5}
)

# 既知の問題チェック
analysis = engine.analyze_task("Deploy to production", {"file_count": 5})
if analysis["known_issues"]["has_warnings"]:
    print(f"⚠️ {len(analysis['known_issues']['warnings'])} known issues detected")
```

#### Phase 4: プロアクティブリスク評価

```python
# Phase 4有効でエンジン初期化
engine = KairosEngine(".", enable_phase3=True, enable_phase4=True)

# タスク分析（リスク評価含む）
analysis = engine.analyze_task(
    "Critical deployment task",
    {"file_count": 20}
)

risk = analysis["risk_assessment"]

print(f"🛡️ Risk Level: {risk['risk_level']}")
print(f"📊 Risk Score: {risk['risk_score']}/100")
print(f"🚨 Should Prevent: {risk['should_prevent']}")

# 警告表示
if risk["warnings"]:
    print("\n⚠️ Warnings:")
    for warning in risk["warnings"]:
        print(f"  - {warning}")

# 推奨アクション
if risk["recommendations"]:
    print("\n💡 Recommendations:")
    for rec in risk["recommendations"]:
        print(f"  • {rec}")

print(f"\n🎯 Action: {risk['action']}")

# 人間が読めるレポート生成
report = engine.prevention_engine.generate_prevention_report(risk)
print(report)
```

#### Phase 5: 既存システム統合

```python
# Phase 5有効でエンジン初期化
engine = KairosEngine(
    ".",
    enable_phase3=True,
    enable_phase4=True,
    enable_integrations=True  # Phase 5
)

# タスク分析と統合
task = "Deploy critical update"
context = {"file_count": 20}

analysis = engine.analyze_task(task, context)

# 失敗記録（自動的にSerena/RCA-Kaizenに保存）
engine.record_failure(
    task,
    "deployment_error",
    "Database migration failed",
    context
)

# 統合統計確認
summary = engine.get_session_summary()
integration_stats = summary["integration_stats"]

print(f"Serena saves: {integration_stats['serena_saves']}")
print(f"PDCA registrations: {integration_stats['pdca_registrations']}")
print(f"RCA-Kaizen records: {integration_stats['rca_kaizen_records']}")
print(f"Serena enabled: {integration_stats['serena_enabled']}")
print(f"PDCA enabled: {integration_stats['pdca_enabled']}")
```

#### Phase 6: ダッシュボードとレポート生成

```python
# Phase 6有効でエンジン初期化
engine = KairosEngine(
    ".",
    enable_phase3=True,
    enable_phase4=True,
    enable_integrations=True
)

# タスク実行とセッション記録
engine.analyze_task("Deploy to production", {"file_count": 10})
engine.record_success("Deploy to production", "Deployment successful")

# セッションクリーンアップ（自動保存）
session_id = engine.session_id
engine.cleanup()

# ダッシュボードマネージャーでレポート生成
from src.kairos import DashboardManager

dashboard = DashboardManager(".")

# セッション一覧取得
sessions = dashboard.get_all_sessions()
print(f"Total sessions: {len(sessions)}")

# 集計統計取得
stats = dashboard.get_aggregate_statistics()
print(f"Total tasks: {stats['total_tasks']}")
print(f"Duplicate rate: {stats['duplicate_rate']:.1%}")

# Markdownレポート生成
report = dashboard.generate_session_report(session_id, format="markdown")
print(report)

# HTMLレポート生成
html_report = dashboard.generate_session_report(session_id, format="html")

# 統合システムステータス確認
integration_status = dashboard.get_integration_status()
print(f"Serena available: {integration_status['serena_available']}")
```

**CLI使用例**:

```bash
# Webダッシュボード起動
./bin/kairos-dashboard
# → http://localhost:8502 にアクセス

# セッション一覧表示
./bin/kairos-report --list

# Markdownレポート生成（標準出力）
./bin/kairos-report --session 20251011_143000

# HTMLレポート生成（ファイル保存）
./bin/kairos-report --session 20251011_143000 \
  --format html \
  --output reports/kairos_session_20251011.html
```

## 📊 複雑度判定アルゴリズム

### スコアリング要素

| 要素 | 最大点 | 評価基準 |
|------|--------|----------|
| ファイル数 | 20点 | 0: 0点, 1: 5点, 2-3: 10点, 4-10: 15点, 11+: 20点 |
| ディレクトリ数 | 15点 | 1: 5点, 2-5: 10点, 6+: 15点 |
| 依存関係 | 20点 | キーワードマッチング + リスト長 |
| キーワード | 25点 | refactor: 5点, implement: 3点, fix: 1点など |
| 失敗履歴 | 20点 | RCA-Kaizen統合時に実装 |

### 閾値

- **TRIVIAL** (0-14点): 即座に実行可能
- **SIMPLE** (15-34点): 単純なタスク
- **MODERATE** (35-59点): 中程度の複雑さ（委譲推奨）
- **COMPLEX** (60-79点): 複雑なタスク（委譲推奨）
- **CRITICAL** (80-100点): 非常に複雑（委譲必須）

## 🧪 テスト

```bash
# Phase 1-2テスト（コアエンジン）
python -m pytest tests/unit/kairos/test_core_engine.py -v

# Phase 3テスト（メモリ・学習）
python -m pytest tests/unit/kairos/test_phase3_integration.py -v

# Phase 4テスト（再発防止）
python -m pytest tests/unit/kairos/test_phase4_integration.py -v

# Phase 5テスト（E2E統合）
python -m pytest tests/e2e/test_kairos_end_to_end.py -v

# 全単体テスト実行
python -m pytest tests/unit/kairos/ -v

# 全テスト実行（単体 + E2E）
python -m pytest tests/unit/kairos/ tests/e2e/ -v

# カバレッジ付き実行
python -m pytest tests/unit/kairos/ tests/e2e/ -v --cov=src/kairos --cov-report=html
```

### テスト統計（Phase 1-6）
- **Phase 1-2**: 20テスト（コア機能）
- **Phase 3**: 11テスト（メモリ・学習）
- **Phase 4**: 14テスト（リスク評価）
- **Phase 5**: 8テスト（E2E統合）
- **Phase 6**: DashboardManager/CLI動作確認済み
- **合計**: 53テスト、100%合格 ✅

## 📁 ファイル構造

```
src/kairos/
├── __init__.py                 # パッケージ初期化（v1.4.0）
├── core_engine.py              # KAIROSコアエンジン（Phase 1-6統合）
├── complexity_analyzer.py      # 複雑度分析（Phase 1）
├── context_manager.py          # コンテキスト最適化（Phase 1）
├── metrics_collector.py        # メトリクス収集（Phase 1）
├── agent_orchestrator.py       # エージェントオーケストレーション（Phase 2）
├── duplicate_detector.py       # 二度手間検出（Phase 3）
├── memory_manager.py           # メモリ管理（Phase 3）
├── learning_engine.py          # 失敗パターン学習（Phase 3）
├── prevention_engine.py        # プロアクティブ再発防止（Phase 4）
├── system_integrations.py      # 既存システム統合（Phase 5）
├── dashboard_manager.py        # ダッシュボード管理（Phase 6）
└── dashboard.py                # Streamlitダッシュボード（Phase 6）

bin/
├── kairos-analyze              # タスク分析CLIツール
├── kairos-dashboard            # ダッシュボード起動
└── kairos-report               # レポート生成CLI

tests/unit/kairos/
├── test_core_engine.py         # Phase 1-2テスト（20テスト）
├── test_phase3_integration.py  # Phase 3テスト（11テスト）
└── test_phase4_integration.py  # Phase 4テスト（14テスト）

tests/e2e/
└── test_kairos_end_to_end.py   # Phase 5 E2Eテスト（8テスト）

docs/kairos/
├── README.md                           # メインドキュメント
├── PHASE_1_2_COMPLETION_REPORT.md      # Phase 1-2完了レポート
├── PHASE_3_COMPLETION_REPORT.md        # Phase 3完了レポート
├── PHASE_4_COMPLETION_REPORT.md        # Phase 4完了レポート
├── PHASE_5_COMPLETION_REPORT.md        # Phase 5完了レポート
└── PHASE_6_COMPLETION_REPORT.md        # Phase 6完了レポート

scripts/
└── generate_test_sessions.py           # テストセッションデータ生成

.kairos/                        # 実行時に自動作成
├── scratchpad.json             # スクラッチパッド（永続メモリ）
├── kairos_metrics.json         # メトリクスデータ
├── task_history.json           # タスク履歴（Phase 3）
├── project_memory.json         # プロジェクトメモリ（Phase 3）
├── learning_data.json          # 学習データ（Phase 3）
├── context_cache/              # コンテキストキャッシュ
└── session_*.json              # セッションサマリー
```

## 🔧 設定

### 環境変数（オプション）

```bash
# KAIROSデータディレクトリ
export KAIROS_DIR=".kairos"

# ログレベル
export KAIROS_LOG_LEVEL="INFO"
```

## 📖 Context Engineering 4つの戦略

### 1. Write（書き込み）
重要な情報をスクラッチパッドに永続化し、セッション間で記憶を保持

### 2. Select（選択）
タスクに関連する情報のみを選択し、不要な情報を除外

### 3. Compress（圧縮）
リストや文字列を圧縮してトークン使用量を削減

### 4. Isolate（分離）
サブエージェント用に最小限のコンテキストを分離

## 🎯 実装状況と次のステップ

### ✅ 完了（Phase 1-6）

- [x] **Phase 1**: Core Foundation（基盤構築）
  - ComplexityAnalyzer - 複雑度分析
  - ContextManager - コンテキスト最適化
  - MetricsCollector - メトリクス収集

- [x] **Phase 2**: Agent Orchestration（エージェント管理）
  - AgentOrchestrator - サブエージェント自動選択

- [x] **Phase 3**: Memory & Learning（メモリ・学習）
  - DuplicateDetector - 二度手間検出（85%類似度閾値）
  - MemoryManager - 永続メモリ管理
  - LearningEngine - 失敗パターン学習

- [x] **Phase 4**: Proactive Prevention（プロアクティブ防止）
  - PreventionEngine - 多要素リスク評価（4要因・5段階）
  - 自動実行防止（CRITICALリスク検出）

- [x] **Phase 5**: Existing System Integration（既存システム統合）
  - SystemIntegrationManager - 統合マネージャー
  - Serena MCP統合（メモリ永続化・セマンティック検索）
  - RCA-Kaizen統合（失敗パターン記録）
  - PDCA Guardian統合（リスクルール登録）
  - E2Eテストスイート（8テスト・100%合格）

- [x] **Phase 6**: Dashboard & Reporting（ダッシュボード・レポート生成）
  - DashboardManager - データ管理・レポート生成
  - Streamlit Webダッシュボード（5ページ構成、port 8502）
  - CLIツール（kairos-dashboard、kairos-report）
  - Markdown/HTMLレポート自動生成

### 🔄 次のステップ（Phase 7）

- [ ] **Phase 7**: Unified Analytics Platform（統合分析プラットフォーム）
  - [ ] RCA-Kaizen + KAIROS + OpenAI Cost統合ダッシュボード
  - [ ] クロスシステム相関分析
  - [ ] 統一RESTful/GraphQL API（port 8500）
  - [ ] 統合レポート生成とアラート管理

## 📚 参考資料

- [LangChain: Context Engineering for Agents](https://blog.langchain.com/context-engineering-for-agents/)
- [Claude Code Documentation](https://docs.anthropic.com/claude-code)
- [RCA-Kaizen Loop](../RCA_KAIZEN_QUICKSTART.md)

## 🤝 貢献

KAIROSはAIUELABプロジェクトの一部です。Issue報告や機能追加のPRを歓迎します！

## ライセンス

MITライセンス

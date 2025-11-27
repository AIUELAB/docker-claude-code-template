# RCA-Kaizen Loop API リファレンス

**Version**: 2.0.0
**最終更新**: 2025-10-08

## 目次

- [Core API](#core-api)
  - [FailureDetector](#failuredetector)
  - [FailureEvent](#failureevent)
- [ML/AI API](#mlai-api)
  - [MLAnalyzer](#mlanalyzer)
  - [ProactiveMonitor](#proactivemonitor)
  - [KnowledgeGraph](#knowledgegraph)
- [Integration API](#integration-api)
  - [CodexIntegration](#codexintegration)
  - [SerenaIntegration](#serenaintegration)
  - [PDCAIntegration](#pdcaintegration)
- [Utilities](#utilities)

---

## Core API

### FailureDetector

失敗イベントの検出エンジン

#### `create_detector(project_root: Optional[Path] = None) -> FailureDetector`

ファクトリ関数。`FailureDetector`インスタンスを作成します。

**パラメータ**:
- `project_root` (Optional[Path]): プロジェクトルートディレクトリ。デフォルトは`Path.cwd()`

**戻り値**: `FailureDetector`インスタンス

**使用例**:
```python
from src.rca_kaizen import create_detector

detector = create_detector()
```

#### `FailureDetector.detect_from_logs(log_content: str) -> List[FailureEvent]`

ログ内容から失敗イベントを検出します。

**パラメータ**:
- `log_content` (str): ログファイルの内容

**戻り値**: `List[FailureEvent]` - 検出された失敗イベントのリスト

**使用例**:
```python
with open('app.log') as f:
    events = detector.detect_from_logs(f.read())
```

#### `FailureDetector.detect_from_test_results(test_results_file: Path) -> List[FailureEvent]`

テスト結果ファイル（JSON）から失敗を検出します。

**パラメータ**:
- `test_results_file` (Path): pytest JSONレポートのパス

**戻り値**: `List[FailureEvent]`

**使用例**:
```python
events = detector.detect_from_test_results(Path('pytest_report.json'))
```

#### `FailureDetector.detect_expectation_mismatch(...) -> FailureEvent`

期待値と実際の結果の不一致を検出します。

**パラメータ**:
- `expected` (str): 期待される動作
- `actual` (str): 実際の動作
- `context` (str): 文脈情報

**戻り値**: `FailureEvent`

**使用例**:
```python
event = detector.detect_expectation_mismatch(
    expected="ユーザーがログインできる",
    actual="500 Internal Server Error",
    context="ログイン機能テスト"
)
```

---

### FailureEvent

失敗イベントのデータクラス

**属性**:
- `title` (str): 失敗のタイトル
- `description` (str): 詳細説明
- `category` (FailureCategory): カテゴリー
- `severity` (FailureSeverity): 深刻度
- `stack_trace` (str): スタックトレース
- `affected_modules` (Optional[List[str]]): 影響を受けるモジュール
- `timestamp` (datetime): 発生時刻

**FailureCategory（Enum）**:
- `CODE_ERROR`: コードエラー
- `TEST_FAILURE`: テスト失敗
- `PERFORMANCE_ISSUE`: パフォーマンス問題
- `SECURITY_VULNERABILITY`: セキュリティ脆弱性
- `EXTERNAL_DEPENDENCY_FAILURE`: 外部依存失敗
- `RESOURCE_LEAK`: リソースリーク
- `DATA_INTEGRITY_ISSUE`: データ整合性問題
- `CONFIGURATION_ERROR`: 設定エラー

**FailureSeverity（Enum）**:
- `P0_CRITICAL`: クリティカル（即座対応）
- `P1_HIGH`: 高（24時間以内）
- `P2_MEDIUM`: 中（1週間以内）
- `P3_LOW`: 低（次回リリース）

**使用例**:
```python
from src.rca_kaizen import FailureEvent, FailureCategory, FailureSeverity

event = FailureEvent(
    title="Database timeout",
    description="Connection timed out after 30s",
    category=FailureCategory.EXTERNAL_DEPENDENCY_FAILURE,
    severity=FailureSeverity.P1_HIGH,
    stack_trace="",
    affected_modules=["database", "api"],
)
```

---

## ML/AI API

### MLAnalyzer

機械学習ベースの失敗分析エンジン

**前提条件**: `pip install -e '.[rca-ml]'`

#### `create_ml_analyzer(project_root: Optional[Path] = None) -> MLAnalyzer`

ファクトリ関数。

**使用例**:
```python
from src.rca_kaizen import ML_AVAILABLE, create_ml_analyzer

if ML_AVAILABLE:
    ml_analyzer = create_ml_analyzer()
```

#### `MLAnalyzer.analyze_failure(event: FailureEvent) -> RCAInsight`

失敗イベントをAI分析します。

**パラメータ**:
- `event` (FailureEvent): 分析対象イベント

**戻り値**: `RCAInsight` - 分析結果

**RCAInsight属性**:
- `confidence` (float): 信頼度 (0.0-1.0)
- `root_causes` (List[str]): 推定される根本原因
- `suggested_actions` (List[str]): 推奨対策
- `risk_score` (float): リスクスコア (0.0-10.0)
- `similar_incidents` (List[Dict]): 類似インシデント

**使用例**:
```python
insight = ml_analyzer.analyze_failure(event)

print(f"信頼度: {insight.confidence:.1%}")
print(f"リスクスコア: {insight.risk_score}/10")
for cause in insight.root_causes:
    print(f"原因: {cause}")
```

#### `MLAnalyzer.get_insight_stats() -> Dict[str, Any]`

インサイト統計を取得します。

**戻り値**: 統計情報の辞書

**使用例**:
```python
stats = ml_analyzer.get_insight_stats()
print(f"総インサイト: {stats['total_insights']}")
print(f"平均信頼度: {stats['avg_confidence']:.1%}")
```

---

### ProactiveMonitor

プロアクティブ異常検出と監視

**前提条件**: `pip install -e '.[rca-ml]'`

#### `create_proactive_monitor(project_root: Optional[Path] = None) -> ProactiveMonitor`

ファクトリ関数。

#### `async ProactiveMonitor.start_monitoring(interval_seconds: int = 60)`

非同期監視を開始します。

**パラメータ**:
- `interval_seconds` (int): 監視間隔（秒）

**使用例**:
```python
import asyncio
from src.rca_kaizen.proactive_monitor import create_proactive_monitor

async def monitor():
    monitor = create_proactive_monitor()
    await monitor.start_monitoring(interval_seconds=60)

asyncio.run(monitor())
```

#### `async ProactiveMonitor.record_metric(name: str, value: float)`

メトリクスを記録します。

**パラメータ**:
- `name` (str): メトリクス名
- `value` (float): 値

**使用例**:
```python
await monitor.record_metric("error_rate", 0.02)
await monitor.record_metric("response_time", 150.0)
```

#### `ProactiveMonitor.get_health_status() -> Dict[str, Any]`

ヘルスステータスを取得します。

**戻り値**:
```python
{
    "status": "healthy" | "warning" | "degraded" | "critical",
    "health_score": 85.0,  # 0-100
    "p0_count": 0,
    "p1_count": 1,
    # ...
}
```

---

### KnowledgeGraph

失敗パターンと対策の知識グラフ

**前提条件**: `pip install -e '.[rca-ml]'`

#### `create_knowledge_graph(project_root: Optional[Path] = None) -> KnowledgeGraph`

ファクトリ関数。

#### `KnowledgeGraph.add_failure(event: FailureEvent, insight: Optional[RCAInsight] = None) -> str`

失敗をグラフに追加します。

**パラメータ**:
- `event` (FailureEvent): 失敗イベント
- `insight` (Optional[RCAInsight]): AI分析結果

**戻り値**: `str` - 失敗ID

**使用例**:
```python
from src.rca_kaizen.knowledge_graph import create_knowledge_graph

kg = create_knowledge_graph()
failure_id = kg.add_failure(event, insight)
```

#### `KnowledgeGraph.recommend_countermeasures(event: FailureEvent, top_k: int = 5) -> List[Dict]`

対策を推薦します。

**パラメータ**:
- `event` (FailureEvent): 失敗イベント
- `top_k` (int): 推薦数

**戻り値**: 推薦リスト
```python
[
    {
        "action": "Increase connection pool size",
        "score": 2.5,
        "confidence": 0.83
    },
    # ...
]
```

**使用例**:
```python
recommendations = kg.recommend_countermeasures(event, top_k=3)
for rec in recommendations:
    print(f"[{rec['confidence']:.1%}] {rec['action']}")
```

#### `KnowledgeGraph.detect_patterns() -> List[Dict]`

失敗パターンを検出します。

**戻り値**: パターンリスト

**使用例**:
```python
patterns = kg.detect_patterns()
for pattern in patterns:
    print(f"{pattern['pattern_id']}: {pattern['size']} failures")
```

#### `KnowledgeGraph.get_graph_stats() -> Dict[str, Any]`

グラフ統計を取得します。

**戻り値**:
```python
{
    "total_nodes": 150,
    "total_edges": 320,
    "failures": 45,
    "root_causes": 78,
    "countermeasures": 92,
    "density": 0.032,
    "avg_degree": 4.2
}
```

---

## Integration API

### CodexIntegration

Codex MCP協議システム統合

#### `create_codex_integration(project_root: Optional[Path] = None, codex_api_url: str = "http://localhost:8765") -> CodexIntegration`

ファクトリ関数。

**パラメータ**:
- `project_root` (Optional[Path]): プロジェクトルート
- `codex_api_url` (str): Codex MCP APIのURL

#### `async CodexIntegration.consult_on_failure(event: FailureEvent, claude_insight: Optional[RCAInsight] = None) -> Dict[str, Any]`

Codex MCPと協議します。

**パラメータ**:
- `event` (FailureEvent): 失敗イベント
- `claude_insight` (Optional[RCAInsight]): Claude Code分析結果

**戻り値**: 協議結果
```python
{
    "timestamp": "2025-10-08T12:00:00",
    "sources": ["claude_code", "codex_mcp"],
    "confidence": 0.85,
    "root_causes": [...],
    "suggested_actions": [...],
    "agreements": ["cause1", "cause2"],
    "disagreements": [
        {"source": "claude_only", "items": [...]},
        {"source": "codex_only", "items": [...]}
    ],
    "risk_score": 7.5
}
```

**使用例**:
```python
import asyncio
from src.rca_kaizen.integrations import create_codex_integration

async def consult():
    codex = create_codex_integration()
    consensus = await codex.consult_on_failure(event, claude_insight)
    print(f"協議信頼度: {consensus['confidence']:.1%}")

asyncio.run(consult())
```

#### `CodexIntegration.get_consultation_stats(hours: int = 24) -> Dict[str, Any]`

協議統計を取得します。

**戻り値**:
```python
{
    "total": 15,
    "avg_confidence": 0.82,
    "agreement_rate": 75.0,
    "avg_agreements": 2.3
}
```

---

### SerenaIntegration

Serena MCPメモリ永続化統合

#### `create_serena_integration(project_root: Optional[Path] = None, serena_api_url: str = "http://localhost:8000") -> SerenaIntegration`

ファクトリ関数。

#### `async SerenaIntegration.save_failure_pattern(event: FailureEvent, insight: Optional[RCAInsight] = None) -> Dict[str, Any]`

失敗パターンをSerenaメモリに保存します。

**戻り値**:
```python
{
    "status": "saved",
    "key": "failure_P1_HIGH_20251008_120000"
}
```

**使用例**:
```python
from src.rca_kaizen.integrations import create_serena_integration

async def save():
    serena = create_serena_integration()
    result = await serena.save_failure_pattern(event, insight)
    print(f"保存: {result['key']}")

asyncio.run(save())
```

#### `async SerenaIntegration.search_similar_failures(query: str, severity_filter: Optional[FailureSeverity] = None, limit: int = 10) -> List[Dict]`

セマンティック検索で類似失敗を検索します。

**パラメータ**:
- `query` (str): 検索クエリ
- `severity_filter` (Optional[FailureSeverity]): 深刻度フィルター
- `limit` (int): 最大結果数

**戻り値**: 類似失敗のリスト

**使用例**:
```python
results = await serena.search_similar_failures(
    query="database timeout",
    severity_filter=FailureSeverity.P1_HIGH,
    limit=5
)
```

#### `async SerenaIntegration.get_learning_insights(hours: int = 168) -> Dict[str, Any]`

学習インサイトを取得します。

**パラメータ**:
- `hours` (int): 対象期間（時間）

**戻り値**:
```python
{
    "total_failures": 25,
    "common_categories": [
        ("EXTERNAL_DEPENDENCY_FAILURE", 10),
        ("PERFORMANCE_ISSUE", 8),
        # ...
    ],
    "severity_distribution": {
        "P0_CRITICAL": 2,
        "P1_HIGH": 8,
        # ...
    },
    "effectiveness": {
        "total_applied": 15,
        "validated": 12,
        "pending": 3
    }
}
```

---

### PDCAIntegration

PDCAガーディアン連携統合

#### `create_pdca_integration(project_root: Optional[Path] = None, pdca_config_path: Optional[Path] = None) -> PDCAIntegration`

ファクトリ関数。

#### `async PDCAIntegration.register_failure_pattern(event: FailureEvent, insight: Optional[RCAInsight] = None) -> Dict[str, Any]`

失敗パターンをPDCAルールに登録します。

**戻り値**:
```python
{
    "status": "registered",
    "rule_id": "RCA_P1_HIGH_20251008_120000"
}
```

**使用例**:
```python
from src.rca_kaizen.integrations import create_pdca_integration

async def register():
    pdca = create_pdca_integration()
    result = await pdca.register_failure_pattern(event, insight)
    print(f"ルールID: {result['rule_id']}")

asyncio.run(register())
```

#### `async PDCAIntegration.get_prevention_suggestions(category: FailureCategory) -> List[Dict]`

カテゴリー別の予防策を取得します。

**戻り値**:
```python
[
    {
        "rule_id": "RCA_P1_HIGH_...",
        "prevention": ["action1", "action2"],
        "detection_count": 5,
        "last_detected": "2025-10-08T12:00:00"
    },
    # ...
]
```

#### `async PDCAIntegration.update_rule_effectiveness(rule_id: str, effectiveness: float, notes: str = "") -> Dict[str, Any]`

ルールの効果を更新します。

**パラメータ**:
- `rule_id` (str): ルールID
- `effectiveness` (float): 効果 (0.0-1.0)
- `notes` (str): メモ

**使用例**:
```python
await pdca.update_rule_effectiveness(
    rule_id="RCA_P1_HIGH_20251008_120000",
    effectiveness=0.85,
    notes="Applied successfully, no recurrence"
)
```

---

## Utilities

### get_capabilities()

利用可能な機能を取得します。

**戻り値**:
```python
{
    "core": True,
    "ml_analysis": True,
    "proactive_monitoring": True,
    "knowledge_graph": True,
    "version": "2.0.0"
}
```

**使用例**:
```python
from src.rca_kaizen import get_capabilities

capabilities = get_capabilities()
print(f"ML Analysis: {capabilities['ml_analysis']}")
```

### print_status()

システムステータスを表示します。

**使用例**:
```python
from src.rca_kaizen import print_status

print_status()
```

**出力**:
```
============================================================
RCA-Kaizen Loop v2.0.0
============================================================
✅ Core: True
✅ ML Analysis: True
✅ Proactive Monitoring: True
✅ Knowledge Graph: True
============================================================
```

---

## 型定義

### Optional Dependencies Flags

```python
from src.rca_kaizen import (
    ML_AVAILABLE,               # bool: ML機能が利用可能か
    PROACTIVE_AVAILABLE,        # bool: プロアクティブ監視が利用可能か
    KNOWLEDGE_GRAPH_AVAILABLE,  # bool: 知識グラフが利用可能か
)
```

**使用例**:
```python
if ML_AVAILABLE:
    # ML機能を使用
    from src.rca_kaizen import create_ml_analyzer
    ml_analyzer = create_ml_analyzer()
else:
    # Core機能のみ使用
    print("⚠️ ML機能が無効です")
```

---

## エラーハンドリング

### ImportError

ML依存関係がインストールされていない場合:

```python
try:
    from src.rca_kaizen import create_ml_analyzer
    ml_analyzer = create_ml_analyzer()
except ImportError as e:
    print(f"ML機能が利用できません: {e}")
    print("インストール: pip install -e '.[rca-ml]'")
```

### 統合システム未起動

```python
from src.rca_kaizen.integrations import create_codex_integration

codex = create_codex_integration()

if not codex.enabled:
    print("⚠️ Codex MCPが起動していません")
    print("起動: python3 scripts/start_codex_server.py")
```

---

**作成者**: Claude Code RCA-Kaizen Team
**最終更新**: 2025-10-08

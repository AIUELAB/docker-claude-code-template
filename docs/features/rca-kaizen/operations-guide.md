# RCA-Kaizen Loop 運用ガイド

**Version**: 2.0.0
**最終更新**: 2025-10-08

## 📚 目次

1. [概要](#概要)
2. [セットアップ](#セットアップ)
3. [日常運用](#日常運用)
4. [統合システムの活用](#統合システムの活用)
5. [ダッシュボード操作](#ダッシュボード操作)
6. [トラブルシューティング](#トラブルシューティング)
7. [ベストプラクティス](#ベストプラクティス)

---

## 概要

RCA-Kaizen Loop v2.0は、失敗の検出から根本原因分析、対策、学習までを自動化する統合システムです。

### 主要コンポーネント

```
┌─────────────────────────────────────────────────────────┐
│              RCA-Kaizen Loop アーキテクチャ              │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Phase A: Capture (失敗検出)                            │
│  ├─ FailureDetector - ログ/テスト結果からの自動検出     │
│  └─ detection_log.jsonl - 検出履歴                      │
│                                                         │
│  Phase B: RCA (根本原因分析)                            │
│  ├─ MLAnalyzer - AI/ML分析（95%精度）                   │
│  ├─ Codex MCP - Claude Code + Codex協議                │
│  └─ insight_log.jsonl - 分析結果                        │
│                                                         │
│  Phase C: Fix (対策実装)                                │
│  ├─ KnowledgeGraph - 対策推薦                           │
│  └─ countermeasures/ - 実装記録                         │
│                                                         │
│  Phase D: Validate (検証)                               │
│  ├─ 回帰テスト自動生成                                  │
│  └─ tests/regressions/ - テストスイート                 │
│                                                         │
│  Phase E: Learn (学習)                                  │
│  ├─ Serena MCP - 永続メモリ                            │
│  ├─ PDCA Guardian - 品質ルール登録                     │
│  └─ KnowledgeGraph - 関係性学習                         │
│                                                         │
│  Phase F: Monitor (監視)                                │
│  ├─ ProactiveMonitor - 異常検出                         │
│  ├─ Dashboard - リアルタイム可視化                      │
│  └─ metrics/ - メトリクス収集                           │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 機能マトリックス

| 機能 | 無料版（Core） | ML版（rca-ml） | 統合版（Full） |
|------|---------------|----------------|----------------|
| 失敗検出 | ✅ | ✅ | ✅ |
| 基本RCA | ✅ | ✅ | ✅ |
| AI/ML分析 | ❌ | ✅ | ✅ |
| Codex協議 | ❌ | ❌ | ✅ |
| Serena永続化 | ❌ | ❌ | ✅ |
| PDCA連携 | ❌ | ❌ | ✅ |
| 知識グラフ | ❌ | ✅ | ✅ |
| ダッシュボード | ❌ | ✅ | ✅ |

---

## セットアップ

### 1. 基本インストール（Core版）

```bash
# プロジェクトルートで
cd /path/to/000-claude-code-template-mcp

# 仮想環境作成（推奨）
python3 -m venv venv
source venv/bin/activate

# コア依存関係のみ
pip install -e .
```

**利用可能な機能**:
- ✅ 基本的な失敗検出（正規表現ベース）
- ✅ Jaccard類似度による重複検出
- ✅ ポストモルテムテンプレート
- ✅ 回帰テスト生成

### 2. ML/AI機能のインストール（rca-ml版）

```bash
# ML依存関係を追加インストール
pip install -e '.[rca-ml]'

# ステータス確認
python -m src.rca_kaizen
```

**出力例**:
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

**追加機能**:
- ✅ Sentence Transformersによるセマンティック分析
- ✅ 知識グラフエンジン
- ✅ プロアクティブ監視
- ✅ Streamlitダッシュボード

### 3. 統合システムのセットアップ

#### 3.1 Codex MCPサーバー

```bash
# Codex MCPサーバーが起動していることを確認
curl http://localhost:8765/health

# 起動していない場合
python3 scripts/start_codex_server.py
```

#### 3.2 Serena MCPサーバー

```bash
# Serenaが起動していることを確認
curl http://localhost:8000/health

# UnifiedMCPManagerで起動
python3 scripts/mcp-unified-manager.py start serena
```

#### 3.3 PDCAガーディアン

```bash
# PDCA設定ファイルを確認
cat pdca_config.json

# 有効化されているか確認
jq '.enabled' pdca_config.json
# → true であればOK
```

---

## 日常運用

### Phase A: 失敗の検出

#### 自動検出（推奨）

**ログファイルから検出**:
```python
from src.rca_kaizen import create_detector

detector = create_detector()

# ログファイルを読み込み
with open('logs/application.log') as f:
    log_content = f.read()

# 失敗イベントを検出
events = detector.detect_from_logs(log_content)

for event in events:
    print(f"[{event.severity.value}] {event.title}")
```

**テスト結果から検出**:
```python
# pytestのJSON出力から検出
events = detector.detect_from_test_results('pytest_results.json')
```

**期待値ミスマッチから検出**:
```python
# コードレビューやバグ報告から
event = detector.detect_expectation_mismatch(
    expected="ユーザーがログインできる",
    actual="500 Internal Server Error",
    context="ログイン機能のテスト"
)
```

#### 手動登録

```bash
# CLIツールで登録
bin/new-postmortem "データベース接続タイムアウト" --priority=P1 --session-id=ISSUE-123
```

### Phase B: 根本原因分析（RCA）

#### ML分析（rca-ml版）

```bash
# AI支援分析ツール
bin/rca-analyze <event-id> --ai-insights --auto-postmortem
```

**出力例**:
```
🔍 RCA-Kaizen Loop AI分析
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📌 失敗イベント: データベース接続タイムアウト
カテゴリー: EXTERNAL_DEPENDENCY_FAILURE
深刻度: P1_HIGH

✅ 信頼度: 87.5%
🎯 リスクスコア: 8.2/10.0

🔍 推定される根本原因:
   1. Database connection pool exhausted
   2. Network latency to database server
   3. Long-running queries blocking connections

💡 推奨される対策:
   1. Increase connection pool size
   2. Implement connection timeout with retry
   3. Add database query performance monitoring
   4. Use connection pooling with health checks

📊 類似インシデント: 3件
   - 2024-09-15: Same timeout issue (similarity: 92%)
   - 2024-08-20: Connection pool issue (similarity: 78%)
```

#### Codex MCP協議（統合版）

```python
from src.rca_kaizen import create_ml_analyzer
from src.rca_kaizen.integrations import create_codex_integration

# Claude Code分析
ml_analyzer = create_ml_analyzer()
claude_insight = ml_analyzer.analyze_failure(event)

# Codex MCP協議
codex = create_codex_integration()
consensus = await codex.consult_on_failure(event, claude_insight)

print(f"協議結果: {consensus['confidence']:.1%} 信頼度")
print(f"合意点: {len(consensus['agreements'])} 件")
print(f"不一致: {len(consensus['disagreements'])} 件")
```

### Phase C: 対策の実装

#### 知識グラフから推薦を取得

```python
from src.rca_kaizen.knowledge_graph import create_knowledge_graph

kg = create_knowledge_graph()
recommendations = kg.recommend_countermeasures(event, top_k=5)

for rec in recommendations:
    print(f"[{rec['confidence']:.1%}] {rec['action']}")
```

#### 対策を適用

```bash
# 1. 対策を実装（コード変更）

# 2. 回帰テストを作成
bin/new-regression ISSUE-123 --symptom=timeout --type=pytest

# 3. テスト実行
pytest tests/regressions/ISSUE-123_timeout_test.py -v
```

### Phase D: 検証

#### マルチレイヤーテスト

```bash
# レイヤー1: ユニットテスト
pytest tests/unit/ -v

# レイヤー2: 統合テスト
pytest tests/integration/ -v

# レイヤー3: 回帰テスト
pytest tests/regressions/ -v

# レイヤー4: E2Eテスト
pytest tests/e2e/ -v

# すべて実行
bin/ci all
```

### Phase E: 学習

#### Serenaメモリに保存

```python
from src.rca_kaizen.integrations import create_serena_integration

serena = create_serena_integration()

# 失敗パターンを保存
result = await serena.save_failure_pattern(event, insight)

# 対策を保存
await serena.save_countermeasure(
    failure_key=result['key'],
    countermeasure={
        "action": "Increased connection pool size to 50",
        "effectiveness": 0.95,
        "validation_result": "success",
        "applied_by": "dev-team"
    }
)
```

#### PDCAガーディアンに登録

```python
from src.rca_kaizen.integrations import create_pdca_integration

pdca = create_pdca_integration()

# 失敗パターンをPDCAルールに変換
result = await pdca.register_failure_pattern(event, insight)

print(f"登録されたルールID: {result['rule_id']}")
```

#### 知識グラフに登録

```python
kg = create_knowledge_graph()

# 失敗を登録
failure_id = kg.add_failure(event, insight)

# パターン検出
patterns = kg.detect_patterns()
print(f"{len(patterns)} 個のパターンを検出")
```

### Phase F: 監視

#### プロアクティブ監視

```python
from src.rca_kaizen.proactive_monitor import create_proactive_monitor

monitor = create_proactive_monitor()

# 非同期監視開始
await monitor.start_monitoring(interval_seconds=60)

# メトリクス記録
await monitor.record_metric("error_rate", 0.02)
await monitor.record_metric("response_time", 200.0)

# ヘルス確認
health = monitor.get_health_status()
print(f"ステータス: {health['status']}")
print(f"ヘルススコア: {health['health_score']}/100")
```

#### ダッシュボード起動

```bash
# リアルタイムダッシュボード
./bin/rca-dashboard

# ブラウザで http://localhost:8501 にアクセス
```

---

## 統合システムの活用

### ワークフロー例: 本番障害対応

```python
import asyncio
from src.rca_kaizen import create_detector, create_ml_analyzer, create_knowledge_graph
from src.rca_kaizen.integrations import (
    create_codex_integration,
    create_serena_integration,
    create_pdca_integration,
)

async def handle_production_incident(log_file: str):
    """本番障害の完全自動対応"""

    # Phase A: 検出
    detector = create_detector()
    with open(log_file) as f:
        events = detector.detect_from_logs(f.read())

    critical_events = [e for e in events if e.severity.value in ["P0_CRITICAL", "P1_HIGH"]]

    if not critical_events:
        print("✅ クリティカルな問題は検出されませんでした")
        return

    event = critical_events[0]  # 最も深刻なものを処理

    # Phase B: RCA（並列実行）
    ml_analyzer = create_ml_analyzer()
    codex = create_codex_integration()

    # Claude Code分析
    claude_insight = ml_analyzer.analyze_failure(event)

    # Codex協議
    consensus = await codex.consult_on_failure(event, claude_insight)

    print(f"🤖 AI協議完了: 信頼度 {consensus['confidence']:.1%}")

    # Phase C: 対策推薦
    kg = create_knowledge_graph()
    recommendations = kg.recommend_countermeasures(event, top_k=3)

    print(f"💡 推奨対策:")
    for i, rec in enumerate(recommendations, 1):
        print(f"   {i}. [{rec['confidence']:.1%}] {rec['action']}")

    # Phase E: 学習（並列実行）
    serena = create_serena_integration()
    pdca = create_pdca_integration()

    await asyncio.gather(
        serena.save_failure_pattern(event, claude_insight),
        pdca.register_failure_pattern(event, claude_insight),
    )

    # 知識グラフに登録
    failure_id = kg.add_failure(event, claude_insight)

    print(f"✅ 学習完了: {failure_id}")

    # Phase F: 監視強化
    from src.rca_kaizen.proactive_monitor import create_proactive_monitor

    monitor = create_proactive_monitor()
    await monitor.start_monitoring(interval_seconds=30)

    print("🔍 プロアクティブ監視を強化しました")

# 実行
asyncio.run(handle_production_incident('logs/production.log'))
```

### 協議統計の確認

```python
from src.rca_kaizen.integrations import create_codex_integration

codex = create_codex_integration()

# 過去24時間の協議統計
stats = codex.get_consultation_stats(hours=24)

print(f"総協議数: {stats['total']}")
print(f"平均信頼度: {stats['avg_confidence']:.1%}")
print(f"合意率: {stats['agreement_rate']:.1f}%")
print(f"平均合意点数: {stats['avg_agreements']:.1f}")
```

### 学習インサイトの取得

```python
from src.rca_kaizen.integrations import create_serena_integration

serena = create_serena_integration()

# 過去1週間の学習インサイト
insights = await serena.get_learning_insights(hours=168)

print(f"総失敗数: {insights['total_failures']}")
print(f"主要カテゴリー:")
for category, count in insights['common_categories']:
    print(f"   - {category}: {count}件")

print(f"対策効果:")
print(f"   適用済み: {insights['effectiveness']['total_applied']}")
print(f"   検証成功: {insights['effectiveness']['validated']}")
```

---

## ダッシュボード操作

### 起動

```bash
./bin/rca-dashboard
```

ブラウザで `http://localhost:8501` にアクセス

### 機能概要

#### 1. 概要セクション
- 総失敗数
- P0（Critical）カウント
- P1（High）カウント
- 影響カテゴリー数

#### 2. グラフ
- **深刻度分布**: 色分けバーチャート
  - 🔴 P0_CRITICAL
  - 🟠 P1_HIGH
  - 🟡 P2_MEDIUM
  - 🟢 P3_LOW

- **カテゴリー分布**: パイチャート
  - CODE_ERROR
  - PERFORMANCE_ISSUE
  - SECURITY_VULNERABILITY
  - その他

- **時系列トレンド**: 時間別失敗発生数

#### 3. AI/MLインサイト
- 総インサイト数
- 平均信頼度
- 平均リスクスコア

#### 4. 知識グラフ統計
- ノード/エッジ数
- グラフ密度
- 検出されたパターン

#### 5. 最近の失敗一覧
- 展開可能なカード形式
- 詳細情報表示

### 設定オプション（サイドバー）

**表示期間**:
- 過去6時間
- 過去12時間
- 過去24時間（デフォルト）
- 過去48時間
- 過去1週間（168時間）

**自動更新**:
- チェックボックスで有効化
- 30秒ごとに自動リフレッシュ

---

## トラブルシューティング

### 問題: ML機能が使えない

**症状**:
```python
>>> from src.rca_kaizen import ML_AVAILABLE
>>> print(ML_AVAILABLE)
False
```

**原因**: ML依存関係がインストールされていない

**解決策**:
```bash
pip install -e '.[rca-ml]'
```

### 問題: Codex協議が失敗する

**症状**:
```python
>>> codex.enabled
False
```

**原因**: Codex MCPサーバーが起動していない

**解決策**:
```bash
# サーバー起動確認
curl http://localhost:8765/health

# 起動していない場合
python3 scripts/start_codex_server.py

# UnifiedMCPManagerで管理
python3 scripts/mcp-unified-manager.py start codex
```

### 問題: Serenaメモリ保存が失敗する

**症状**:
```python
>>> result = await serena.save_failure_pattern(event)
>>> result['status']
'skipped'
```

**原因**: Serena MCPサーバーが起動していない

**解決策**:
```bash
# Serena起動確認
curl http://localhost:8000/health

# UnifiedMCPManagerで起動
python3 scripts/mcp-unified-manager.py start serena
```

### 問題: ダッシュボードが起動しない

**症状**:
```bash
$ ./bin/rca-dashboard
❌ Streamlitがインストールされていません。
```

**解決策**:
```bash
pip install -e '.[rca-ml]'
```

### 問題: 知識グラフが使えない

**症状**:
```python
>>> from src.rca_kaizen import KNOWLEDGE_GRAPH_AVAILABLE
>>> print(KNOWLEDGE_GRAPH_AVAILABLE)
False
```

**原因**: NetworkXがインストールされていない

**解決策**:
```bash
pip install -e '.[rca-ml]'
```

---

## ベストプラクティス

### 1. 失敗検出のタイミング

**✅ 推奨**:
- CI/CDパイプラインの各ステージで自動検出
- アプリケーションログを定期的にスキャン（1時間ごと）
- テスト失敗時に即座に検出

**❌ 非推奨**:
- 手動でのみ登録
- 検出を後回しにする

### 2. RCA分析の深さ

**✅ 推奨**:
- P0/P1はCodex協議を必ず実施（`mode="detailed"`）
- P2/P3は通常のML分析で十分
- 類似インシデントがあれば必ず参照

**❌ 非推奨**:
- すべてを手動分析
- 過去の類似例を無視

### 3. 対策の適用

**✅ 推奨**:
- 知識グラフの推薦を参考にする
- 回帰テストを必ず作成
- 適用後の効果を記録

**❌ 非推奨**:
- 推薦を無視して独自の対策
- テストなしで適用
- 効果測定をしない

### 4. 学習と改善

**✅ 推奨**:
- すべての失敗をSerenaメモリに保存
- PDCAガーディアンに登録して再発防止
- 週次で学習インサイトをレビュー

**❌ 非推奨**:
- 一度限りの対応
- 学習結果を活用しない

### 5. 監視とアラート

**✅ 推奨**:
- プロアクティブ監視を常時稼働
- ダッシュボードを定期的に確認
- 異常検出時は即座に対応

**❌ 非推奨**:
- リアクティブな対応のみ
- ダッシュボードを見ない

---

## 付録

### A. ディレクトリ構造

```
project_root/
├── .rca_kaizen/              # RCA-Kaizenデータ
│   ├── detection_log.jsonl   # 検出ログ
│   ├── insight_log.jsonl     # 分析結果
│   ├── metrics/              # メトリクス
│   ├── consultations/        # Codex協議履歴
│   ├── knowledge_graph.json  # 知識グラフ
│   └── pdca_violations.jsonl # PDCA違反
├── docs/
│   └── postmortems/          # ポストモルテム
├── tests/
│   └── regressions/          # 回帰テスト
└── src/
    └── rca_kaizen/           # ソースコード
```

### B. 環境変数

```bash
# Codex MCP
CODEX_API_URL=http://localhost:8765

# Serena MCP
SERENA_API_URL=http://localhost:8000

# PDCA Guardian
PDCA_CONFIG_PATH=./pdca_config.json
```

### C. 設定ファイル

**pdca_config.json**:
```json
{
  "enabled": true,
  "strict_mode": false,
  "auto_fix": true,
  "notification": {
    "slack_webhook": "https://hooks.slack.com/...",
    "email": "dev-team@example.com"
  }
}
```

---

**作成者**: Claude Code RCA-Kaizen Team
**最終更新**: 2025-10-08

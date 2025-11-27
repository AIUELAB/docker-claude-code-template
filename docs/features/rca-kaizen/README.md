# RCA-Kaizen Loop クイックスタートガイド

**所要時間**: 10分
**難易度**: 初級

## 🚀 3ステップで開始

### ステップ1: インストール（2分）

```bash
# プロジェクトルートに移動
cd /path/to/000-claude-code-template-mcp

# ML機能込みでインストール
pip install -e '.[rca-ml]'

# ステータス確認
python -m src.rca_kaizen
```

**期待される出力**:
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

### ステップ2: 最初の失敗を検出（3分）

#### オプション A: ログファイルから自動検出

```python
from src.rca_kaizen import create_detector

# 検出器を作成
detector = create_detector()

# サンプルログ
log_content = """
2024-01-01 10:00:00 INFO Starting application
2024-01-01 10:00:05 ERROR Database connection failed: timeout
2024-01-01 10:00:06 ERROR Retry attempt 1 failed
2024-01-01 10:00:10 CRITICAL Service unavailable
"""

# 失敗を検出
events = detector.detect_from_logs(log_content)

# 結果表示
for event in events:
    print(f"[{event.severity.value}] {event.title}")
```

**出力例**:
```
[P2_MEDIUM] Database connection failed
[P2_MEDIUM] Retry attempt 1 failed
[P0_CRITICAL] Service unavailable
```

#### オプション B: 手動で登録

```bash
# ポストモルテム作成
bin/new-postmortem "API rate limit exceeded" --priority=P2 --session-id=ISSUE-456
```

### ステップ3: AI分析と対策推薦（5分）

```python
from src.rca_kaizen import create_ml_analyzer, create_knowledge_graph
from src.rca_kaizen import FailureEvent, FailureSeverity, FailureCategory

# 失敗イベントを作成（または検出結果を使用）
event = FailureEvent(
    title="Database connection timeout",
    description="Connection to PostgreSQL timed out after 30 seconds",
    category=FailureCategory.EXTERNAL_DEPENDENCY_FAILURE,
    severity=FailureSeverity.P1_HIGH,
    stack_trace="",
    affected_modules=["database", "api"],
)

# AI分析
ml_analyzer = create_ml_analyzer()
insight = ml_analyzer.analyze_failure(event)

print(f"✅ 信頼度: {insight.confidence * 100:.1f}%")
print(f"🎯 リスクスコア: {insight.risk_score:.1f}/10.0")
print("\n🔍 推定される根本原因:")
for i, cause in enumerate(insight.root_causes[:3], 1):
    print(f"   {i}. {cause}")

print("\n💡 推奨される対策:")
for i, action in enumerate(insight.suggested_actions[:3], 1):
    print(f"   {i}. {action}")

# 知識グラフに登録
kg = create_knowledge_graph()
failure_id = kg.add_failure(event, insight)

print(f"\n📝 知識グラフに登録: {failure_id}")
```

**出力例**:
```
✅ 信頼度: 85.3%
🎯 リスクスコア: 7.5/10.0

🔍 推定される根本原因:
   1. Database connection pool exhausted
   2. Network latency to database server
   3. Long-running queries blocking connections

💡 推奨される対策:
   1. Increase connection pool size
   2. Implement connection timeout with retry
   3. Add database query performance monitoring

📝 知識グラフに登録: failure_20251008_120000
```

---

## 📊 ダッシュボードで可視化

```bash
# ダッシュボード起動
./bin/rca-dashboard
```

ブラウザで `http://localhost:8501` を開く

**表示される情報**:
- 📈 失敗の推移グラフ
- 🎯 深刻度別分布
- 📂 カテゴリー別分類
- 🤖 AI分析統計
- 🕸️ 知識グラフ統計

---

## 🔧 統合システムの活用（オプション）

### Codex MCP協議

```python
import asyncio
from src.rca_kaizen.integrations import create_codex_integration

async def consult_with_codex():
    codex = create_codex_integration()

    if not codex.enabled:
        print("⚠️ Codex MCPが起動していません")
        print("起動: python3 scripts/start_codex_server.py")
        return

    # 協議実行
    consensus = await codex.consult_on_failure(event, insight)

    print(f"🤝 協議完了: 信頼度 {consensus['confidence']:.1%}")
    print(f"✅ 合意点: {len(consensus['agreements'])} 件")

asyncio.run(consult_with_codex())
```

### Serenaメモリ永続化

```python
async def save_to_serena():
    from src.rca_kaizen.integrations import create_serena_integration

    serena = create_serena_integration()

    if not serena.enabled:
        print("⚠️ Serena MCPが起動していません")
        print("起動: python3 scripts/mcp-unified-manager.py start serena")
        return

    # メモリに保存
    result = await serena.save_failure_pattern(event, insight)

    print(f"💾 Serenaに保存: {result['key']}")

asyncio.run(save_to_serena())
```

### PDCAガーディアン連携

```python
async def register_to_pdca():
    from src.rca_kaizen.integrations import create_pdca_integration

    pdca = create_pdca_integration()

    # PDCAルール登録
    result = await pdca.register_failure_pattern(event, insight)

    print(f"📋 PDCAルール登録: {result['rule_id']}")

asyncio.run(register_to_pdca())
```

---

## 📝 回帰テストの作成

```bash
# 回帰テスト生成
bin/new-regression ISSUE-456 --symptom=timeout --type=pytest

# テスト実行
pytest tests/regressions/ISSUE-456_timeout_test.py -v
```

**生成されるテスト**:
```python
def test_ISSUE_456_reproduction():
    """元の問題を再現するテスト"""
    pass

def test_ISSUE_456_boundary_conditions():
    """境界条件のテスト"""
    pass

def test_ISSUE_456_edge_cases():
    """エッジケースのテスト"""
    pass

def test_ISSUE_456_negative_cases():
    """ネガティブケースのテスト"""
    pass
```

---

## 🎯 次のステップ

### 1. 完全なワークフロー

[統合運用ガイド](RCA_KAIZEN_OPERATIONS_GUIDE.md)を参照して、Phase A-Fの完全なワークフローを実行

### 2. 統合システムのセットアップ

```bash
# UnifiedMCPManagerでサービス起動
python3 scripts/mcp-unified-manager.py start

# サービス状態確認
python3 scripts/mcp-unified-manager.py status
```

### 3. プロアクティブ監視

```python
from src.rca_kaizen.proactive_monitor import create_proactive_monitor
import asyncio

async def start_monitoring():
    monitor = create_proactive_monitor()
    await monitor.start_monitoring(interval_seconds=60)

asyncio.run(start_monitoring())
```

### 4. 詳細ドキュメント

- [運用ガイド](RCA_KAIZEN_OPERATIONS_GUIDE.md) - 完全な運用手順
- [API リファレンス](RCA_KAIZEN_API_REFERENCE.md) - 全API詳細
- [トラブルシューティング](RCA_KAIZEN_TROUBLESHOOTING.md) - 問題解決

---

## 💡 よくある質問

### Q1: ML機能なしで使える？

はい、Core版（無料）でも基本的な失敗検出とRCAは可能です。

```bash
# Core版のみインストール
pip install -e .
```

### Q2: 既存のログを一括で分析したい

```python
import glob
from src.rca_kaizen import create_detector

detector = create_detector()

# すべてのログファイルを処理
for log_file in glob.glob('logs/*.log'):
    with open(log_file) as f:
        events = detector.detect_from_logs(f.read())
        print(f"{log_file}: {len(events)} 件の失敗を検出")
```

### Q3: ダッシュボードのポートを変更したい

```bash
streamlit run src/rca_kaizen/dashboard.py --server.port=8080
```

### Q4: 統合システムが必須？

いいえ、オプションです。Core版 → ML版 → 統合版と段階的に拡張できます。

### Q5: プロアクティブ監視の間隔は？

デフォルトは60秒ですが、カスタマイズ可能です。

```python
await monitor.start_monitoring(interval_seconds=30)  # 30秒
```

---

## 🎓 学習パス

**初心者向け（Core版）**:
1. ✅ このクイックスタート
2. ✅ 基本的な失敗検出
3. ✅ ポストモルテム作成
4. ✅ 回帰テスト生成

**中級者向け（ML版）**:
1. ✅ AI/ML分析
2. ✅ 知識グラフ活用
3. ✅ ダッシュボード運用
4. ✅ プロアクティブ監視

**上級者向け（統合版）**:
1. ✅ Codex MCP協議
2. ✅ Serenaメモリ永続化
3. ✅ PDCAガーディアン連携
4. ✅ 完全自動化ワークフロー

---

**作成者**: Claude Code RCA-Kaizen Team
**最終更新**: 2025-10-08

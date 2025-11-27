# RCA-Kaizen Loop ベストプラクティス

**Version**: 2.0.0
**最終更新**: 2025-10-08

## 📚 目次

1. [全体方針](#全体方針)
2. [Phase別ベストプラクティス](#phase別ベストプラクティス)
3. [統合システム活用](#統合システム活用)
4. [チーム運用](#チーム運用)
5. [セキュリティ](#セキュリティ)
6. [パフォーマンス最適化](#パフォーマンス最適化)
7. [アンチパターン](#アンチパターン)

---

## 全体方針

### 原則1: すべての失敗を記録する

**✅ Good**:
```python
# CI/CDパイプラインに組み込み
from src.rca_kaizen import create_detector

detector = create_detector()

# ビルドログを自動スキャン
with open('build.log') as f:
    events = detector.detect_from_logs(f.read())

if events:
    # Slack通知などで即座にアラート
    notify_team(f"{len(events)} failures detected")
```

**❌ Bad**:
```python
# 重大な失敗のみ手動で記録
# → 小さな問題が積み重なって大問題に
```

**理由**: 小さな失敗も積み重なれば大きな問題に。すべてを記録することでパターンが見えてくる。

### 原則2: AI分析を信頼しつつも検証する

**✅ Good**:
```python
insight = ml_analyzer.analyze_failure(event)

if insight.confidence > 0.8:
    # 高信頼度の場合は推薦を参考にする
    print("推薦される対策:")
    for action in insight.suggested_actions:
        print(f"  - {action}")

    # ただし人間がレビュー
    if confirm("これらの対策を適用しますか？"):
        apply_countermeasures(insight.suggested_actions)
else:
    # 低信頼度の場合は人間が判断
    print(f"⚠️ 信頼度が低い ({insight.confidence:.1%})")
    print("手動でRCAを実施してください")
```

**❌ Bad**:
```python
# AI分析結果を無条件に適用
apply_countermeasures(insight.suggested_actions)  # 危険
```

**理由**: AIは強力だが完璧ではない。信頼度に応じて人間の判断を組み合わせる。

### 原則3: 学習結果を活用する

**✅ Good**:
```python
# 類似インシデントを必ず確認
similar = insight.similar_incidents

if similar:
    print(f"📊 類似インシデント: {len(similar)} 件")
    for incident in similar[:3]:
        print(f"  - {incident['title']} (類似度: {incident['similarity']:.1%})")

    # 過去の対策を参照
    past_actions = get_past_countermeasures(similar)
    print("過去に有効だった対策:")
    for action in past_actions:
        print(f"  - {action} (効果: {action['effectiveness']:.1%})")
```

**❌ Bad**:
```python
# 類似インシデントを無視して毎回ゼロから分析
# → 車輪の再発明
```

**理由**: 過去の知識を活用することで時間短縮と品質向上を実現。

---

## Phase別ベストプラクティス

### Phase A: Capture（失敗検出）

#### 1. 自動検出を優先

**✅ Good**:
```bash
# GitHub Actions
name: RCA-Kaizen Monitoring
on:
  push:
  schedule:
    - cron: '0 * * * *'  # 1時間ごと

jobs:
  detect-failures:
    runs-on: ubuntu-latest
    steps:
      - name: Scan logs
        run: |
          python -c "
          from src.rca_kaizen import create_detector
          import glob

          detector = create_detector()
          for log_file in glob.glob('logs/*.log'):
              with open(log_file) as f:
                  events = detector.detect_from_logs(f.read())
                  if events:
                      print(f'{log_file}: {len(events)} failures')
          "
```

**❌ Bad**:
```bash
# 手動でログを確認
tail -f application.log  # 見逃しが発生
```

#### 2. 適切な深刻度を設定

**✅ Good**:
```python
# 影響範囲とビジネスインパクトで判断
if "production" in event.context and "database" in event.affected_modules:
    severity = FailureSeverity.P0_CRITICAL  # 即座対応
elif "staging" in event.context:
    severity = FailureSeverity.P2_MEDIUM  # 1週間以内
```

**❌ Bad**:
```python
# すべてP3（低）として扱う
# → クリティカルな問題を見逃す
```

#### 3. コンテキストを豊富に記録

**✅ Good**:
```python
event = FailureEvent(
    title="API timeout",
    description="User authentication API timeout after 30s",
    category=FailureCategory.EXTERNAL_DEPENDENCY_FAILURE,
    severity=FailureSeverity.P1_HIGH,
    stack_trace=full_stack_trace,
    affected_modules=["auth", "api", "database"],  # 詳細に
    # 追加情報
    metadata={
        "environment": "production",
        "user_count": 1500,
        "endpoint": "/api/v1/auth/login",
        "response_time": "30.2s"
    }
)
```

**❌ Bad**:
```python
event = FailureEvent(
    title="Error",  # 曖昧
    description="Something went wrong",  # 具体性なし
    # ...
)
```

### Phase B: RCA（根本原因分析）

#### 1. 5 Whysを徹底する

**✅ Good**:
```
WHY_1: なぜAPIがタイムアウトしたか？
→ データベース接続プールが枯渇したから

WHY_2: なぜ接続プールが枯渇したか？
→ 長時間実行されるクエリが複数同時に走ったから

WHY_3: なぜ長時間クエリが発生したか？
→ インデックスが適切に設定されていなかったから

WHY_4: なぜインデックスが設定されていなかったか？
→ スキーマ変更時のレビュープロセスが不十分だったから

WHY_5: なぜレビュープロセスが不十分だったか？
→ チェックリストにインデックス確認項目がなかったから

→ 根本原因: レビューチェックリストの不備
```

**❌ Bad**:
```
WHY_1: なぜエラーが出たか？
→ バグがあったから

→ 根本原因: バグ（浅すぎる）
```

#### 2. Codex協議を効果的に活用

**✅ Good**:
```python
# P0/P1は必ずCodex協議
if event.severity in [FailureSeverity.P0_CRITICAL, FailureSeverity.P1_HIGH]:
    consensus = await codex.consult_on_failure(event, claude_insight)

    # 合意点を重視
    if consensus['agreements']:
        print("✅ 両者が合意した根本原因:")
        for cause in consensus['agreements']:
            print(f"  - {cause}")

    # 不一致があれば人間が判断
    if consensus['disagreements']:
        print("⚠️ 見解の相違あり - 人間のレビューが必要")
        review_disagreements(consensus['disagreements'])
```

**❌ Bad**:
```python
# すべてClaude単独で分析
# → Codexの知見を活用できない
```

#### 3. 技術的原因と組織的原因の両方を探る

**✅ Good**:
```python
root_causes = {
    "technical": [
        "インデックスの欠如",
        "接続プール設定不足"
    ],
    "organizational": [
        "レビュープロセスの不備",
        "パフォーマンステスト欠如"
    ]
}
```

**❌ Bad**:
```python
root_causes = ["バグ"]  # 技術的な表面原因のみ
```

### Phase C: Fix（対策実装）

#### 1. 多層防御を実装

**✅ Good**:
```python
# Layer 1: 即座の対処（対症療法）
increase_connection_pool_size(50)

# Layer 2: 根本対策（恒久対策）
add_database_indexes()
optimize_slow_queries()

# Layer 3: 再発防止（プロセス改善）
update_review_checklist()
add_performance_tests()
```

**❌ Bad**:
```python
# Layer 1のみ
increase_connection_pool_size(50)  # 対症療法だけ
```

#### 2: 対策前に影響範囲を評価

**✅ Good**:
```python
# 影響範囲分析
def assess_impact(countermeasure):
    affected_systems = identify_dependencies(countermeasure)
    risk_score = calculate_risk(countermeasure)

    if risk_score > 0.7:
        print("⚠️ 高リスクの変更")
        print(f"影響システム: {affected_systems}")
        print("段階的なロールアウトを推奨")
        return "staged_rollout"
    else:
        return "full_deployment"

# 段階的適用
rollout_strategy = assess_impact(countermeasure)
apply_countermeasure(countermeasure, strategy=rollout_strategy)
```

**❌ Bad**:
```python
# いきなり本番に適用
apply_to_production(countermeasure)  # 危険
```

### Phase D: Validate（検証）

#### 1. マルチレイヤーテストを必ず作成

**✅ Good**:
```bash
# 回帰テスト生成
bin/new-regression ISSUE-123 --symptom=timeout

# 4つのテストレイヤーすべてを実装
# 1. 再現テスト
def test_reproduction():
    # 元の問題を再現

# 2. 境界値テスト
def test_boundary():
    # 境界条件で失敗しないか

# 3. エッジケース
def test_edge_cases():
    # 極端な状況での動作

# 4. ネガティブテスト
def test_negative():
    # 異常系での動作
```

**❌ Bad**:
```python
# 再現テストのみ
def test_fix():
    assert True  # パスするだけ
```

#### 2. パフォーマンス検証を含める

**✅ Good**:
```python
import time

def test_performance_improvement():
    """対策前後のパフォーマンス比較"""

    # ベースライン（対策前）
    start = time.time()
    result_before = query_without_index()
    time_before = time.time() - start

    # 対策後
    start = time.time()
    result_after = query_with_index()
    time_after = time.time() - start

    # 改善を検証
    improvement = (time_before - time_after) / time_before
    assert improvement > 0.5, f"50%以上の改善を期待したが {improvement:.1%}"
```

**❌ Bad**:
```python
# 機能テストのみ
assert result == expected  # パフォーマンスは未検証
```

### Phase E: Learn（学習）

#### 1. すべてをSerenaに保存

**✅ Good**:
```python
# 失敗パターン保存
await serena.save_failure_pattern(event, insight)

# 対策と効果も保存
await serena.save_countermeasure(
    failure_key=failure_id,
    countermeasure={
        "action": "Added database index on user_id column",
        "effectiveness": 0.92,  # 92%の改善
        "validation_result": "success",
        "performance_improvement": "Query time: 5s → 0.4s",
        "applied_by": "dev-team",
        "applied_at": datetime.now().isoformat()
    }
)
```

**❌ Bad**:
```python
# 何も保存しない
# → 次回同じ問題が起きたときに車輪の再発明
```

#### 2. PDCAルールを積極的に登録

**✅ Good**:
```python
# すべての失敗をPDCAルールに
await pdca.register_failure_pattern(event, insight)

# 効果を定期的に更新
await pdca.update_rule_effectiveness(
    rule_id=rule_id,
    effectiveness=0.85,
    notes="No recurrence in 2 weeks"
)
```

**❌ Bad**:
```python
# 重大な失敗のみPDCA登録
# → 小さな問題の再発を防げない
```

#### 3. 知識グラフで関係性を可視化

**✅ Good**:
```python
# 定期的にパターン検出
patterns = kg.detect_patterns()

if patterns:
    print("📊 検出されたパターン:")
    for pattern in patterns:
        if pattern['size'] >= 3:  # 3件以上の共通パターン
            print(f"  - {pattern['pattern_id']}: {pattern['size']} failures")
            print(f"    カテゴリー: {pattern['common_categories']}")

            # パターンに対する包括的な対策を検討
            plan_comprehensive_fix(pattern)
```

**❌ Bad**:
```python
# 個別の失敗のみ対処
# → 共通パターンを見逃す
```

### Phase F: Monitor（監視）

#### 1. プロアクティブ監視を常時稼働

**✅ Good**:
```python
import asyncio
from src.rca_kaizen.proactive_monitor import create_proactive_monitor

async def continuous_monitoring():
    monitor = create_proactive_monitor()

    # 重要メトリクスを定期的に記録
    while True:
        await monitor.record_metric("error_rate", get_error_rate())
        await monitor.record_metric("response_time", get_avg_response_time())
        await monitor.record_metric("queue_depth", get_queue_depth())

        # ヘルスチェック
        health = monitor.get_health_status()
        if health['status'] in ['degraded', 'critical']:
            alert_team(health)

        await asyncio.sleep(60)  # 1分ごと

asyncio.run(continuous_monitoring())
```

**❌ Bad**:
```python
# リアクティブなログ確認のみ
# → 問題が顕在化してから気づく
```

#### 2. ダッシュボードを定期的にレビュー

**✅ Good**:
```bash
# 毎朝のスタンドアップでダッシュボード確認
./bin/rca-dashboard

# 週次レビュー
# - 失敗トレンド
# - 再発率
# - 対策の効果
# - 知識グラフの成長
```

**❌ Bad**:
```bash
# ダッシュボードを起動しない
# → データを可視化しても見ない
```

---

## 統合システム活用

### Codex協議の効果的な使い方

**✅ Good**:
```python
# 1. Claude Codeで初期分析
claude_insight = ml_analyzer.analyze_failure(event)

# 2. Codex MCPと協議（P0/P1のみ）
if event.severity in [FailureSeverity.P0_CRITICAL, FailureSeverity.P1_HIGH]:
    consensus = await codex.consult_on_failure(event, claude_insight)

    # 3. 合意点を採用、不一致は人間判断
    final_actions = consensus['agreements']

    if consensus['disagreements']:
        final_actions.extend(
            human_review(consensus['disagreements'])
        )
else:
    # P2/P3はClaude単独で十分
    final_actions = claude_insight.suggested_actions
```

### Serena活用のタイミング

**✅ Good**:
```python
# タイミング1: 失敗検出直後
await serena.save_failure_pattern(event, insight)

# タイミング2: 対策適用時
await serena.save_countermeasure(failure_key, countermeasure)

# タイミング3: 新しい失敗発生時に類似検索
similar = await serena.search_similar_failures(
    query=event.description,
    severity_filter=event.severity
)

if similar:
    print("過去に類似した失敗あり → 対策を参照")
```

### PDCAガーディアン連携のコツ

**✅ Good**:
```python
# 1. 失敗発生時に即座登録
await pdca.register_failure_pattern(event, insight)

# 2. 週次で予防策レビュー
for category in FailureCategory:
    suggestions = await pdca.get_prevention_suggestions(category)

    if suggestions:
        print(f"{category.value}の予防策:")
        for sug in suggestions[:3]:
            print(f"  - {sug['prevention']}")
            print(f"    (過去 {sug['detection_count']} 回検出)")

# 3. 効果測定と更新
await pdca.update_rule_effectiveness(rule_id, 0.90, "Very effective")
```

---

## チーム運用

### 1. ポストモルテムカルチャー

**✅ Good**:
- 週次ポストモルテムミーティング
- Blame-free（責任追及しない）
- 学びを共有する場にする
- 対策の進捗追跡

**❌ Bad**:
- 障害発生時のみ実施
- 責任者を探す場にする
- 記録するだけで振り返らない

### 2. 知識の民主化

**✅ Good**:
```bash
# ダッシュボードを全員が見られる場所に
./bin/rca-dashboard
# → Slack/Teamsに共有

# ポストモルテムはWikiに
docs/postmortems/20251008_database_timeout.md
# → Notionに同期
```

**❌ Bad**:
- 特定の人だけが知っている
- ドキュメントが分散

### 3. 継続的な改善

**✅ Good**:
- 月次で学習インサイトをレビュー
- 四半期でプロセス改善
- RCA-Kaizen Loop自体の改善

**❌ Bad**:
- システムを導入したら終わり
- 改善サイクルが回らない

---

## セキュリティ

### 1. センシティブ情報の扱い

**✅ Good**:
```python
# スタックトレースから秘密情報を除外
def sanitize_stack_trace(trace: str) -> str:
    # API キー、パスワード、トークンをマスク
    trace = re.sub(r'api_key=\w+', 'api_key=***', trace)
    trace = re.sub(r'password=\w+', 'password=***', trace)
    return trace

event = FailureEvent(
    # ...
    stack_trace=sanitize_stack_trace(raw_trace)
)
```

**❌ Bad**:
```python
# 生のスタックトレースをそのまま保存
stack_trace=full_trace  # API keyやパスワードが含まれる可能性
```

### 2. アクセス制御

**✅ Good**:
```bash
# .rca_kaizen/ ディレクトリのパーミッション
chmod 700 .rca_kaizen/
chmod 600 .rca_kaizen/*.jsonl

# Serena/Codex APIへのアクセスを制限
export CODEX_API_KEY="***"  # 環境変数で管理
```

**❌ Bad**:
```bash
# 誰でも読み書き可能
chmod 777 .rca_kaizen/  # 危険
```

---

## パフォーマンス最適化

### 1. バッチ処理

**✅ Good**:
```python
# 複数ログファイルを一括処理
import concurrent.futures

def process_log(log_file):
    with open(log_file) as f:
        return detector.detect_from_logs(f.read())

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    results = executor.map(process_log, log_files)
```

**❌ Bad**:
```python
# 順次処理
for log_file in log_files:
    process_log(log_file)  # 遅い
```

### 2. キャッシング

**✅ Good**:
```python
# MLAnalyzerはエンベディングをキャッシュ（すでに実装済み）
# 追加でRedis等を使うとさらに高速化

from functools import lru_cache

@lru_cache(maxsize=100)
def get_similar_failures(event_hash):
    # 計算結果をキャッシュ
    return ml_analyzer.analyze_failure(event)
```

**❌ Bad**:
```python
# 毎回再計算
for event in events:
    analyze(event)  # キャッシュなし
```

---

## アンチパターン

### アンチパターン1: 「とりあえず動けばOK」

**問題**: 対症療法のみで根本原因を放置

**影響**: 同じ問題が再発し続ける

**解決**: Phase Bで5 Whysを徹底

### アンチパターン2: 「AIに丸投げ」

**問題**: AI分析結果を無検証で適用

**影響**: 不適切な対策により新たな問題発生

**解決**: 信頼度に応じた人間のレビュー

### アンチパターン3: 「個別最適」

**問題**: 各失敗を独立して対処

**影響**: 共通パターンを見逃す

**解決**: 知識グラフでパターン検出

### アンチパターン4: 「記録するだけ」

**問題**: ポストモルテムを書いて満足

**影響**: 学びが活用されない

**解決**: Serena/PDCA/知識グラフに統合

### アンチパターン5: 「手動運用」

**問題**: すべて手動で実施

**影響**: スケールしない、属人化

**解決**: CI/CD統合と自動化

---

## まとめ

### RCA-Kaizen Loop成功の3原則

1. **記録**: すべての失敗を記録する
2. **学習**: AIと人間の知見を組み合わせる
3. **活用**: 過去の知識を次に活かす

### 実践チェックリスト

- [ ] CI/CDに失敗検出を統合
- [ ] P0/P1でCodex協議を実施
- [ ] すべての失敗をSerenaに保存
- [ ] PDCAガーディアンで再発防止
- [ ] 回帰テストを必ず作成
- [ ] ダッシュボードを週次レビュー
- [ ] プロアクティブ監視を常時稼働
- [ ] ポストモルテムカルチャーを醸成

---

**作成者**: Claude Code RCA-Kaizen Team
**最終更新**: 2025-10-08

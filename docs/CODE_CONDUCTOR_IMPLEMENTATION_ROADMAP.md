# Code Conductor V2 - 実装ロードマップ

## ドキュメント情報
- **バージョン**: 2.0
- **作成日**: 2025-10-29
- **実装方式**: 5段階（細分化）
- **推定総工数**: 40-50時間

---

## 実装方針

### 基本原則

1. **インクリメンタル開発**: 各Phaseで動作可能な状態を維持
2. **テストファースト**: Phase完了前に必ずテストを実装
3. **ドキュメント同期**: コード変更と同時にドキュメント更新
4. **バックワード互換**: 既存のV1.0機能を壊さない
5. **早期統合**: 統合システムは早い段階でスタブ実装

### 実装順序の理由

```
Phase 1 (Providers)    → 実際のレビュー機能を実現（最重要）
    ↓
Phase 2 (Arbiter)      → 判定ロジックの洗練
    ↓
Phase 3 (並列化)        → パフォーマンス向上
    ↓
Phase 4 (Apply)        → 実用機能の完成
    ↓
Phase 5 (統合)         → エコシステム完成
```

---

## Phase 1: Providers実装（LLM統合）

### 📋 概要

**目的**: Reviewer-Alpha/Betaを実際のLLMと統合し、スタブを本実装に置き換える

**期間**: 8-10時間

**優先度**: 🔴 最高

### 🎯 実装スコープ

#### 1.1 Anthropic Claude API統合（Reviewer-Alpha）

```typescript
// src/tools/code-conductor/reviewerAlpha.ts

必須実装:
├─ Anthropic SDK初期化
├─ プロンプトテンプレート適用
├─ API呼び出しとレスポンス処理
├─ Unified Diff生成
├─ 自己信頼度評価の解析
└─ エラーハンドリング

実装ファイル:
- reviewerAlpha.ts (新規作成)
- types.ts (ReviewProposal型の拡張)
- promptTemplates.ts (既存を活用)
```

#### 1.2 OpenAI API統合（Reviewer-Beta）

```typescript
// src/tools/code-conductor/reviewerBeta.ts

必須実装:
├─ OpenAI SDK初期化
├─ プロンプトテンプレート適用
├─ API呼び出しとレスポンス処理
├─ Unified Diff生成
├─ 自己信頼度評価の解析
└─ エラーハンドリング

実装ファイル:
- reviewerBeta.ts (新規作成)
- types.ts (同上)
```

#### 1.3 共通ユーティリティ

```typescript
// src/tools/code-conductor/diffUtils.ts (新規)

必須実装:
├─ generateUnifiedDiff(original, modified)
├─ parseDiff(unifiedDiff)
├─ calculateChangeMetrics(unifiedDiff)
└─ validateDiff(unifiedDiff)
```

### ✅ 成功基準

| 項目 | 基準 | 検証方法 |
|-----|------|---------|
| **API呼び出し** | Claude/OpenAI APIが正常に呼び出せる | 手動テスト |
| **プロンプト適用** | プロンプトテンプレートが正しく展開される | ユニットテスト |
| **Diff生成** | Unified Diff形式が正しく生成される | スナップショットテスト |
| **エラーハンドリング** | ネットワークエラー時に適切にフォールバック | 統合テスト |
| **信頼度評価** | 0-1の範囲で数値が返される | ユニットテスト |

### 🧪 テスト計画

#### ユニットテスト

```typescript
// tests/reviewerAlpha.test.ts

describe('ReviewerAlpha', () => {
  test('APIキーが正しく読み込まれる', async () => {
    const reviewer = new ReviewerAlpha();
    expect(reviewer.apiKey).toBeTruthy();
  });

  test('プロンプトが正しく構築される', () => {
    const reviewer = new ReviewerAlpha();
    const prompt = reviewer.buildPrompt('test.ts', 'const x = 1;', defaultConfig);
    expect(prompt.system).toContain('経験豊富なシニアエンジニア');
    expect(prompt.user).toContain('test.ts');
  });

  test('Unified Diffが正しく生成される', () => {
    const original = 'const x = 1;';
    const modified = 'const x = 2;';
    const diff = generateUnifiedDiff(original, modified);
    expect(diff).toContain('-const x = 1;');
    expect(diff).toContain('+const x = 2;');
  });

  test('自己信頼度が0-1の範囲', async () => {
    const reviewer = new ReviewerAlpha();
    const proposal = await reviewer.review('test.ts', 'const x = 1;', defaultConfig);
    expect(proposal.confidence).toBeGreaterThanOrEqual(0);
    expect(proposal.confidence).toBeLessThanOrEqual(1);
  });
});
```

#### 統合テスト

```typescript
// tests/integration/providers.test.ts

describe('Providers Integration', () => {
  test('Alpha/Betaが並列で実行される', async () => {
    const filePath = 'test.ts';
    const content = 'const x = 1;';

    const [alpha, beta] = await Promise.all([
      reviewerAlpha.review(filePath, content, defaultConfig),
      reviewerBeta.review(filePath, content, defaultConfig)
    ]);

    expect(alpha.provider).toBe('ALPHA');
    expect(beta.provider).toBe('BETA');
    expect(alpha.unifiedDiff).toBeTruthy();
    expect(beta.unifiedDiff).toBeTruthy();
  });

  test('ネットワークエラー時にリトライする', async () => {
    // APIをモックしてエラーを投げる
    mockApiError();

    const reviewer = new ReviewerAlpha();
    const proposal = await reviewer.review('test.ts', 'const x = 1;', {
      ...defaultConfig,
      retryAttempts: 3
    });

    // リトライ後に成功することを確認
    expect(proposal).toBeTruthy();
  });
});
```

### 📦 デリバラブル

- [ ] `reviewerAlpha.ts` - Anthropic Claude統合
- [ ] `reviewerBeta.ts` - OpenAI統合
- [ ] `diffUtils.ts` - Diff生成ユーティリティ
- [ ] `tests/reviewerAlpha.test.ts` - ユニットテスト
- [ ] `tests/reviewerBeta.test.ts` - ユニットテスト
- [ ] `tests/integration/providers.test.ts` - 統合テスト
- [ ] `README.md` - 更新（使い方セクション）

### ⏱️ 推定工数

| タスク | 時間 |
|--------|------|
| Reviewer-Alpha実装 | 3時間 |
| Reviewer-Beta実装 | 2.5時間 |
| diffUtils実装 | 1.5時間 |
| ユニットテスト | 2時間 |
| 統合テスト | 1時間 |
| **合計** | **10時間** |

---

## Phase 2: Arbiter実装（LLMベース判定）

### 📋 概要

**目的**: 独立したArbiterコンポーネントを実装し、LLMベースの高度な判定を実現

**期間**: 10-12時間

**優先度**: 🔴 最高

### 🎯 実装スコープ

#### 2.1 Arbiterコア実装

```typescript
// src/tools/code-conductor/arbiter.ts (新規)

必須実装:
├─ LLMArbiterクラス
├─ judge()メソッド
├─ コンセンサス分析ロジック
├─ 信頼度評価ロジック
├─ 判定プロンプト構築
└─ レスポンスパース

実装ファイル:
- arbiter.ts (新規作成)
- arbiterPrompts.ts (新規作成)
- types.ts (ArbiterDecision型追加)
```

#### 2.2 コンセンサスアルゴリズム

```typescript
// src/tools/code-conductor/consensusAlgorithm.ts (新規)

必須実装:
├─ calculateConsensus(proposals)
├─ findCommonChanges(diffs)
├─ findConflictingChanges(diffs)
├─ calculateAgreementScore(diffs)
└─ determineConsensusLevel(score)

実装ファイル:
- consensusAlgorithm.ts (新規作成)
```

#### 2.3 信頼度スコアリング

```typescript
// src/tools/code-conductor/confidenceScoring.ts (新規)

必須実装:
├─ calculateConfidence(proposals, consensus, guardrail)
├─ evaluateProposalQuality(proposal)
├─ evaluateConsensusStrength(consensus)
├─ evaluateRiskLevel(proposal, guardrail)
└─ aggregateConfidenceScore(components)

実装ファイル:
- confidenceScoring.ts (新規作成)
```

### ✅ 成功基準

| 項目 | 基準 | 検証方法 |
|-----|------|---------|
| **コンセンサス判定** | Full/Partial/Noneが正しく判定される | ユニットテスト |
| **信頼度計算** | 0-1の範囲で妥当な値が算出される | ユニットテスト |
| **最適提案選定** | 複数提案から最適なものを選択できる | 統合テスト |
| **LLM判定** | Arbiter用LLMが正常に呼び出せる | 手動テスト |
| **人間介入判断** | リスクが高い場合に人間レビューを推奨 | ユニットテスト |

### 🧪 テスト計画

#### ユニットテスト

```typescript
// tests/arbiter.test.ts

describe('Arbiter', () => {
  test('完全一致の提案でFull Consensusを返す', async () => {
    const proposals = [
      createProposal({ diff: '+const x = 2;', confidence: 0.9 }),
      createProposal({ diff: '+const x = 2;', confidence: 0.85 })
    ];

    const arbiter = new LLMArbiter();
    const decision = await arbiter.judge(proposals, defaultConfig);

    expect(decision.consensusLevel).toBe('full');
    expect(decision.accepted).toBe(true);
  });

  test('不一致の提案でNo Consensusを返す', async () => {
    const proposals = [
      createProposal({ diff: '+const x = 2;', confidence: 0.9 }),
      createProposal({ diff: '+const y = 3;', confidence: 0.85 })
    ];

    const arbiter = new LLMArbiter();
    const decision = await arbiter.judge(proposals, defaultConfig);

    expect(decision.consensusLevel).toBe('none');
    expect(decision.recommendHumanReview).toBe(true);
  });

  test('信頼度が正しく計算される', () => {
    const proposals = [
      { confidence: 0.9, riskAssessment: { overall: 0.1 } },
      { confidence: 0.8, riskAssessment: { overall: 0.2 } }
    ];
    const consensus = { agreementScore: 0.85 };

    const confidence = calculateConfidence(proposals, consensus, {});

    expect(confidence.total).toBeGreaterThan(0);
    expect(confidence.total).toBeLessThanOrEqual(1);
  });
});
```

#### 統合テスト

```typescript
// tests/integration/arbiter.test.ts

describe('Arbiter Integration', () => {
  test('実際のLLMで判定が行われる', async () => {
    const proposals = await Promise.all([
      reviewerAlpha.review('test.ts', 'const x = 1;', defaultConfig),
      reviewerBeta.review('test.ts', 'const x = 1;', defaultConfig)
    ]);

    const arbiter = new LLMArbiter();
    const decision = await arbiter.judge(proposals, defaultArbiterConfig);

    expect(decision.consensusLevel).toBeDefined();
    expect(decision.confidence).toBeGreaterThanOrEqual(0);
    expect(decision.reasoning).toBeTruthy();
  });
});
```

### 📦 デリバラブル

- [ ] `arbiter.ts` - Arbiterコア実装
- [ ] `arbiterPrompts.ts` - Arbiter用プロンプト
- [ ] `consensusAlgorithm.ts` - コンセンサスアルゴリズム
- [ ] `confidenceScoring.ts` - 信頼度スコアリング
- [ ] `tests/arbiter.test.ts` - ユニットテスト
- [ ] `tests/integration/arbiter.test.ts` - 統合テスト
- [ ] `docs/ARBITER_DESIGN.md` - Arbiter詳細設計

### ⏱️ 推定工数

| タスク | 時間 |
|--------|------|
| Arbiterコア実装 | 4時間 |
| コンセンサスアルゴリズム | 2時間 |
| 信頼度スコアリング | 2時間 |
| プロンプト設計 | 1.5時間 |
| ユニットテスト | 2時間 |
| 統合テスト | 1.5時間 |
| **合計** | **13時間** |

---

## Phase 3: 並列化とパフォーマンス

### 📋 概要

**目的**: 並列処理を実装し、大量ファイルを効率的に処理できるようにする

**期間**: 6-8時間

**優先度**: 🟡 高

### 🎯 実装スコープ

#### 3.1 並列オーケストレーション

```typescript
// src/tools/code-conductor/orchestrator.ts (更新)

必須実装:
├─ processFilesInParallel()
├─ createBatches(files, concurrency)
├─ Promise.allSettled活用
├─ バッチ処理ロジック
├─ プログレスバー表示
└─ タイムアウト制御

更新ファイル:
- orchestrator.ts (既存を更新)
- config.ts (concurrency設定を反映)
```

#### 3.2 リトライメカニズム

```typescript
// src/tools/code-conductor/retryUtils.ts (新規)

必須実装:
├─ retryWithBackoff(fn, config)
├─ isRetryable(error)
├─ calculateDelay(attempt, config)
└─ withTimeout(promise, ms)

実装ファイル:
- retryUtils.ts (新規作成)
```

#### 3.3 パフォーマンス監視

```typescript
// src/tools/code-conductor/performanceMonitor.ts (新規)

必須実装:
├─ trackExecutionTime(label, fn)
├─ recordMetric(name, value)
├─ getPerformanceReport()
└─ exportMetrics(format)

実装ファイル:
- performanceMonitor.ts (新規作成)
```

### ✅ 成功基準

| 項目 | 基準 | 検証方法 |
|-----|------|---------|
| **並列実行** | concurrency設定通りに並列実行される | ユニットテスト |
| **スループット** | 10ファイルを2分以内に処理 | パフォーマンステスト |
| **リトライ** | ネットワークエラー時に自動リトライ | 統合テスト |
| **タイムアウト** | 長時間実行をタイムアウトで中断 | ユニットテスト |
| **プログレスバー** | 進捗が視覚的に表示される | 手動テスト |

### 🧪 テスト計画

#### パフォーマンステスト

```typescript
// tests/performance/orchestrator.test.ts

describe('Orchestrator Performance', () => {
  test('10ファイルを並列処理（concurrency=3）', async () => {
    const files = Array.from({ length: 10 }, (_, i) => `file${i}.ts`);
    const config = { ...defaultConfig, concurrency: 3 };

    const startTime = Date.now();
    const results = await conductor.run(config);
    const duration = Date.now() - startTime;

    // 並列化により、逐次処理の1/3程度の時間で完了
    expect(duration).toBeLessThan(120000); // 2分以内
    expect(results.length).toBe(10);
  });

  test('リトライが指数バックオフで動作', async () => {
    let attemptCount = 0;
    const fn = async () => {
      attemptCount++;
      if (attemptCount < 3) throw new Error('Network error');
      return 'success';
    };

    const result = await retryWithBackoff(fn, {
      maxAttempts: 5,
      baseDelay: 100,
      maxDelay: 1000,
      factor: 2
    });

    expect(result).toBe('success');
    expect(attemptCount).toBe(3);
  });
});
```

### 📦 デリバラブル

- [ ] `orchestrator.ts` - 並列処理対応
- [ ] `retryUtils.ts` - リトライメカニズム
- [ ] `performanceMonitor.ts` - パフォーマンス監視
- [ ] `tests/performance/orchestrator.test.ts` - パフォーマンステスト
- [ ] `docs/PERFORMANCE_GUIDE.md` - パフォーマンスガイド

### ⏱️ 推定工数

| タスク | 時間 |
|--------|------|
| 並列オーケストレーション | 2.5時間 |
| リトライメカニズム | 1.5時間 |
| パフォーマンス監視 | 2時間 |
| パフォーマンステスト | 2時間 |
| **合計** | **8時間** |

---

## Phase 4: Apply機能とRollback

### 📋 概要

**目的**: dry-runだけでなく、実際にファイルを変更するApply機能を実装

**期間**: 6-8時間

**優先度**: 🟡 高

### 🎯 実装スコープ

#### 4.1 Apply機能

```typescript
// src/tools/code-conductor/applyChanges.ts (新規)

必須実装:
├─ applyUnifiedDiff(filePath, diff)
├─ validateBeforeApply(filePath, diff)
├─ backupFile(filePath)
├─ applyPatch(filePath, patch)
└─ verifyApplied(filePath, expectedContent)

実装ファイル:
- applyChanges.ts (新規作成)
```

#### 4.2 Rollback機能

```typescript
// src/tools/code-conductor/rollback.ts (新規)

必須実装:
├─ createRollbackPoint(filePath)
├─ rollbackFile(filePath, backupId)
├─ rollbackAll(sessionId)
├─ listRollbackPoints()
└─ cleanupOldBackups(daysOld)

実装ファイル:
- rollback.ts (新規作成)
```

#### 4.3 トランザクション管理

```typescript
// src/tools/code-conductor/transaction.ts (新規)

必須実装:
├─ beginTransaction()
├─ commitTransaction(transactionId)
├─ abortTransaction(transactionId)
├─ getTransactionStatus(transactionId)
└─ listActiveTransactions()

実装ファイル:
- transaction.ts (新規作成)
```

### ✅ 成功基準

| 項目 | 基準 | 検証方法 |
|-----|------|---------|
| **Apply成功** | Unified Diffが正しくファイルに適用される | 統合テスト |
| **バックアップ** | Apply前に自動バックアップが作成される | ユニットテスト |
| **Rollback** | バックアップから元に戻せる | 統合テスト |
| **トランザクション** | 複数ファイルの変更を一括管理 | 統合テスト |
| **検証** | Apply後の内容が期待通りか検証 | ユニットテスト |

### 🧪 テスト計画

#### 統合テスト

```typescript
// tests/integration/apply.test.ts

describe('Apply Integration', () => {
  test('Unified Diffが正しく適用される', async () => {
    const filePath = 'test.ts';
    const original = 'const x = 1;';
    const diff = generateUnifiedDiff(original, 'const x = 2;');

    await fs.writeFile(filePath, original);
    await applyUnifiedDiff(filePath, diff);

    const result = await fs.readFile(filePath, 'utf-8');
    expect(result).toBe('const x = 2;');
  });

  test('Rollbackで元に戻る', async () => {
    const filePath = 'test.ts';
    const original = 'const x = 1;';

    await fs.writeFile(filePath, original);
    const backupId = await createRollbackPoint(filePath);

    await fs.writeFile(filePath, 'const x = 2;');

    await rollbackFile(filePath, backupId);

    const result = await fs.readFile(filePath, 'utf-8');
    expect(result).toBe(original);
  });

  test('トランザクション中断で全ファイルがロールバック', async () => {
    const files = ['file1.ts', 'file2.ts', 'file3.ts'];
    const originals = files.map((f, i) => `const x${i} = 1;`);

    // 初期状態セットアップ
    await Promise.all(files.map((f, i) => fs.writeFile(f, originals[i])));

    // トランザクション開始
    const txId = await beginTransaction();

    // 変更適用
    await Promise.all(files.map((f, i) =>
      applyUnifiedDiff(f, generateUnifiedDiff(originals[i], `const x${i} = 2;`))
    ));

    // トランザクション中断
    await abortTransaction(txId);

    // 全ファイルが元に戻っていることを確認
    const results = await Promise.all(files.map(f => fs.readFile(f, 'utf-8')));
    expect(results).toEqual(originals);
  });
});
```

### 📦 デリバラブル

- [ ] `applyChanges.ts` - Apply機能
- [ ] `rollback.ts` - Rollback機能
- [ ] `transaction.ts` - トランザクション管理
- [ ] `tests/integration/apply.test.ts` - 統合テスト
- [ ] `docs/APPLY_GUIDE.md` - Apply機能ガイド

### ⏱️ 推定工数

| タスク | 時間 |
|--------|------|
| Apply機能実装 | 2時間 |
| Rollback機能実装 | 2時間 |
| トランザクション管理 | 2時間 |
| 統合テスト | 2時間 |
| **合計** | **8時間** |

---

## Phase 5: システム統合（KAIROS/PDCA/セッション）

### 📋 概要

**目的**: Code ConductorをKAIROS、PDCAガーディアン、セッション記録システムと統合

**期間**: 8-10時間

**優先度**: 🟢 中

### 🎯 実装スコープ

#### 5.1 KAIROS統合

```typescript
// src/tools/code-conductor/integrations/kairosIntegration.ts (新規)

必須実装:
├─ recordTask(result)
├─ getProjectContext(filePath)
├─ saveTaskHistory(summary)
└─ updateProjectMemory(filePath, changes)

実装ファイル:
- integrations/kairosIntegration.ts (新規作成)
```

#### 5.2 PDCA統合

```typescript
// src/tools/code-conductor/integrations/pdcaIntegration.ts (新規)

必須実装:
├─ checkViolations(result)
├─ updateQualityMetrics(summary)
├─ triggerActionRules(violations)
└─ notifyGuardian(event)

実装ファイル:
- integrations/pdcaIntegration.ts (新規作成)
```

#### 5.3 セッション記録統合

```typescript
// src/tools/code-conductor/integrations/sessionIntegration.ts (新規)

必須実装:
├─ logToSession(result)
├─ updateSessionSummary(summary)
├─ createSnapshot(results)
└─ recordCrashRecovery(state)

実装ファイル:
- integrations/sessionIntegration.ts (新規作成)
```

### ✅ 成功基準

| 項目 | 基準 | 検証方法 |
|-----|------|---------|
| **KAIROS記録** | タスク履歴が.kairos/に記録される | 統合テスト |
| **PDCA通知** | 違反が検出されてPDCAに通知される | 統合テスト |
| **セッション記録** | .session/に実行ログが記録される | 統合テスト |
| **プロジェクトメモリ** | KAIROS メモリから コンテキストを取得 | ユニットテスト |
| **品質メトリクス** | PDCA品質メトリクスが更新される | 統合テスト |

### 🧪 テスト計画

#### 統合テスト

```typescript
// tests/integration/integrations.test.ts

describe('System Integrations', () => {
  test('KAIROS にタスクが記録される', async () => {
    const result = createMockResult();
    const integration = new KairosIntegration();

    await integration.recordTask(result);

    const taskHistory = await fs.readFile('.kairos/task_history.json', 'utf-8');
    const tasks = taskHistory.split('\n').filter(Boolean).map(JSON.parse);

    const recorded = tasks.find(t => t.filePath === result.filePath);
    expect(recorded).toBeDefined();
    expect(recorded.status).toBe('success');
  });

  test('PDCA 違反が検出される', async () => {
    const result = createMockResult({ riskScore: 0.8 });
    const integration = new PdcaIntegration();

    const violations = await integration.checkViolations(result);

    expect(violations.length).toBeGreaterThan(0);
    expect(violations[0].type).toBe('high_risk_change');
  });

  test('セッションログに記録される', async () => {
    const result = createMockResult();
    const integration = new SessionIntegration();

    await integration.logToSession(result);

    const sessionLog = await fs.readFile('.session/SESSION_LOG.md', 'utf-8');
    expect(sessionLog).toContain(result.filePath);
    expect(sessionLog).toContain('Code Conductor');
  });
});
```

### 📦 デリバラブル

- [ ] `integrations/kairosIntegration.ts` - KAIROS統合
- [ ] `integrations/pdcaIntegration.ts` - PDCA統合
- [ ] `integrations/sessionIntegration.ts` - セッション記録統合
- [ ] `tests/integration/integrations.test.ts` - 統合テスト
- [ ] `docs/INTEGRATION_GUIDE.md` - 統合ガイド

### ⏱️ 推定工数

| タスク | 時間 |
|--------|------|
| KAIROS統合 | 2.5時間 |
| PDCA統合 | 2.5時間 |
| セッション記録統合 | 2時間 |
| 統合テスト | 2時間 |
| ドキュメント | 1時間 |
| **合計** | **10時間** |

---

## 全体スケジュール

### タイムライン

```
Week 1
├─ Phase 1: Providers実装      (Day 1-2)
└─ Phase 2: Arbiter実装        (Day 3-4)

Week 2
├─ Phase 3: 並列化            (Day 1)
├─ Phase 4: Apply機能         (Day 2)
└─ Phase 5: 統合              (Day 3-4)

Week 3
├─ 総合テスト                (Day 1)
├─ ドキュメント整備           (Day 2)
└─ リリース準備               (Day 3)
```

### マイルストーン

| マイルストーン | 完了条件 | 日付目標 |
|--------------|---------|---------|
| **M1: 実用化** | Phase 1完了、実際のレビューが可能 | Day 2 |
| **M2: 洗練化** | Phase 2完了、高度な判定が可能 | Day 4 |
| **M3: 高速化** | Phase 3完了、並列処理が動作 | Day 6 |
| **M4: 本番化** | Phase 4完了、Apply機能が利用可能 | Day 8 |
| **M5: 完成** | Phase 5完了、全システム統合 | Day 10 |

### リスクと軽減策

| リスク | 影響 | 確率 | 軽減策 |
|-------|------|------|--------|
| **LLM APIの不安定性** | 高 | 中 | リトライ機構、フォールバック実装 |
| **Diff生成の複雑性** | 中 | 高 | ライブラリ使用（diff/patch） |
| **統合システムの変更** | 低 | 低 | インターフェース定義を早期に確定 |
| **パフォーマンス未達** | 中 | 中 | プロファイリングと最適化 |
| **テストカバレッジ不足** | 高 | 中 | CI/CDでカバレッジ監視 |

---

## 次のステップ

このロードマップを元に、実装を開始します。

次に作成するドキュメント:
- **コード例集** (`CODE_CONDUCTOR_CODE_EXAMPLES.md`)
  - 各コンポーネントの実装例
  - テストコード例
  - 統合例

---

**ドキュメント終了**

# Code Conductor V2 - 洗練化設計ドキュメント

## ドキュメント情報
- **バージョン**: 2.0
- **作成日**: 2025-10-29
- **ステータス**: 設計フェーズ
- **対象**: Code Conductor システム全体の洗練化

---

## Part 1: システム概要

### 1.1 現状分析サマリー

#### 現在の実装状態（V1.0）

| コンポーネント | 実装状況 | 主な課題 |
|--------------|---------|---------|
| **Conductor** | ✅ 基本実装済み | 逐次処理、設定値が反映されない |
| **Reviewer-Alpha** | ❌ スタブのみ | LLM統合なし、常に無変更を返す |
| **Reviewer-Beta** | ❌ スタブのみ | LLM統合なし、常に無変更を返す |
| **Arbiter** | ❌ 未実装 | 判定ロジックがGuardrailと混在 |
| **Guardrail** | ✅ 完全実装 | glob対応が限定的 |
| **統合** | ❌ 未実装 | KAIROS/PDCA/セッション未連携 |

#### V1.0の主要な制限事項

```
🚫 実装されていない機能:
├─ LLM統合（Anthropic/OpenAI API呼び出し）
├─ Apply モード（ファイル変更機能）
├─ Arbiter 判定（独立した最終判定者）
├─ 並列処理（Promise.all/race）
├─ 統合システム（KAIROS/PDCA/セッション）
└─ 設定管理（環境変数/設定ファイル対応）
```

### 1.2 洗練化の目的と目標

#### ビジョン
> Code Conductorを、信頼性の高いAI駆動型コードレビューシステムに進化させ、
> 人間のレビュアーと同等以上の品質を提供しながら、
> 安全性を最優先とした自動修正機能を実現する。

#### 洗練化の3本柱

1. **実用性の向上**
   - LLM統合による実際のレビュー機能
   - Apply機能による自動修正
   - 並列化によるパフォーマンス向上

2. **アーキテクチャの洗練**
   - Arbiterの独立実装
   - 信頼度評価システム
   - コンセンサスアルゴリズム

3. **統合の強化**
   - KAIROS タスク管理統合
   - PDCA ガーディアン連携
   - セッション記録システム統合

### 1.3 新アーキテクチャの全体像

```
┌─────────────────────────────────────────────────────────────┐
│                      Conductor                               │
│              (オーケストレーション層)                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ ・並列タスク管理                                      │  │
│  │ ・エラーハンドリング                                  │  │
│  │ ・メトリクス収集                                      │  │
│  │ ・進捗追跡                                            │  │
│  └──────────────────────────────────────────────────────┘  │
└────────┬─────────────────────┬──────────────────────────────┘
         │                     │
         ↓                     ↓
┌─────────────────┐   ┌─────────────────┐
│ Reviewer-Alpha  │   │ Reviewer-Beta   │
│ (Claude Sonnet) │   │ (GPT-4o/Codex)  │
├─────────────────┤   ├─────────────────┤
│ ・コード分析    │   │ ・コード分析    │
│ ・改善提案生成  │   │ ・改善提案生成  │
│ ・Unified Diff  │   │ ・Unified Diff  │
│ ・信頼度自己評価│   │ ・信頼度自己評価│
└────────┬────────┘   └────────┬────────┘
         │                     │
         │  Proposal          │  Proposal
         │  + Confidence      │  + Confidence
         ↓                     ↓
┌──────────────────────────────────────────┐
│            Arbiter (LLMベース判定者)      │
│        (Claude Opus / GPT-4o)            │
├──────────────────────────────────────────┤
│ 1. コンセンサス分析                       │
│    ├─ 完全一致 (Full Consensus)          │
│    ├─ 部分一致 (Partial Consensus)       │
│    └─ 不一致 (No Consensus)              │
│                                          │
│ 2. 信頼度評価                             │
│    ├─ 提案品質スコア                      │
│    ├─ リスク評価スコア                    │
│    └─ 総合信頼度スコア                    │
│                                          │
│ 3. 最終判定生成                           │
│    ├─ 採用提案の選定                      │
│    ├─ 判定理由の生成                      │
│    └─ 人間介入判断                        │
└───────────┬──────────────────────────────┘
            │
            │  Decision
            ↓
┌──────────────────────────────────────────┐
│         Guardrail (安全検証層)            │
├──────────────────────────────────────────┤
│ ・パス許可/禁止チェック                   │
│ ・危険パターン検出                        │
│ ・変更量制限                              │
│ ・最終承認/拒否                           │
└───────────┬──────────────────────────────┘
            │
            │  Final Decision
            ↓
┌──────────────────────────────────────────┐
│       統合レイヤー (Integration)          │
├──────────────────────────────────────────┤
│ ・KAIROS タスク管理                       │
│ ・PDCA ガーディアン通知                   │
│ ・セッション記録                          │
│ ・メトリクス永続化                        │
└──────────────────────────────────────────┘
```

---

## Part 2: コンポーネント詳細設計

### 2.1 Conductor (オーケストレーター)

#### 責務
- 複数ファイルの並列レビュー管理
- Reviewer-Alpha/Betaへのタスク割り振り
- エラーハンドリングとリトライ制御
- 進捗追跡とロギング
- 統合システムへの通知

#### インターフェース定義

```typescript
/**
 * Conductor設定
 */
interface ConductorConfig {
  // 並列処理設定
  concurrency: number;              // 同時実行数 (1-10)
  timeout: number;                  // タスクタイムアウト (ms)
  retryAttempts: number;            // リトライ回数
  retryDelay: number;               // リトライ間隔 (ms)

  // モード設定
  mode: 'dry-run' | 'apply';       // 実行モード

  // ファイル選択
  targetGlobs: string[];            // 対象ファイルパターン
  excludeGlobs: string[];           // 除外パターン

  // ロギング
  logLevel: 'debug' | 'info' | 'warn' | 'error';
  logDir: string;                   // ログ出力先

  // 統合設定
  enableKairosIntegration: boolean;
  enablePdcaIntegration: boolean;
  enableSessionRecording: boolean;
}

/**
 * タスク実行結果
 */
interface ConductorResult {
  // 基本情報
  filePath: string;
  status: 'success' | 'error' | 'skipped';

  // レビュー結果
  proposals: ReviewProposal[];      // Reviewer提案
  arbiterDecision: ArbiterDecision; // Arbiter判定
  guardrailDecision: GuardrailDecision; // Guardrail判定

  // 実行情報
  executionTime: number;            // 実行時間 (ms)
  applied: boolean;                 // 適用済みフラグ
  error?: Error;                    // エラー情報

  // メトリクス
  metrics: {
    proposalCount: number;
    consensusLevel: 'full' | 'partial' | 'none';
    confidenceScore: number;       // 0-1
    riskScore: number;             // 0-1
  };
}

/**
 * Conductor実行サマリー
 */
interface ConductorSummary {
  // 全体統計
  totalFiles: number;
  processedFiles: number;
  successFiles: number;
  errorFiles: number;
  skippedFiles: number;

  // 適用統計
  proposalsGenerated: number;
  proposalsAccepted: number;
  proposalsRejected: number;
  changesApplied: number;

  // パフォーマンス
  totalExecutionTime: number;      // ms
  averageFileTime: number;         // ms

  // 品質メトリクス
  averageConfidence: number;       // 0-1
  averageRiskScore: number;        // 0-1
  consensusRate: {
    full: number;                  // %
    partial: number;               // %
    none: number;                  // %
  };
}
```

#### 主要メソッド

```typescript
class Conductor {
  /**
   * メイン実行フロー
   */
  async run(config: ConductorConfig): Promise<ConductorResult[]> {
    // 1. 初期化
    await this.initialize(config);

    // 2. ファイル列挙
    const files = await this.listTargetFiles(config);

    // 3. 並列レビュー実行
    const results = await this.processFilesInParallel(files, config);

    // 4. サマリー生成
    const summary = this.generateSummary(results);

    // 5. 統合システム通知
    await this.notifyIntegrations(summary, config);

    return results;
  }

  /**
   * 並列ファイル処理
   */
  private async processFilesInParallel(
    files: string[],
    config: ConductorConfig
  ): Promise<ConductorResult[]> {
    // concurrency数ごとにバッチ処理
    const batches = this.createBatches(files, config.concurrency);
    const results: ConductorResult[] = [];

    for (const batch of batches) {
      const batchResults = await Promise.allSettled(
        batch.map(file => this.processFile(file, config))
      );

      // 成功/失敗を分類して結果に追加
      results.push(...this.processBatchResults(batchResults));
    }

    return results;
  }

  /**
   * 単一ファイル処理
   */
  private async processFile(
    filePath: string,
    config: ConductorConfig
  ): Promise<ConductorResult> {
    const startTime = Date.now();

    try {
      // 1. Reviewerから提案取得
      const proposals = await this.getReviewProposals(filePath, config);

      // 2. Arbiterで判定
      const arbiterDecision = await this.getArbiterDecision(proposals, config);

      // 3. Guardrailで安全性検証
      const guardrailDecision = await this.verifyWithGuardrail(
        arbiterDecision,
        config
      );

      // 4. Apply（モードがapplyの場合のみ）
      const applied = config.mode === 'apply' && guardrailDecision.accepted
        ? await this.applyChanges(filePath, guardrailDecision.chosenProposal)
        : false;

      return {
        filePath,
        status: 'success',
        proposals,
        arbiterDecision,
        guardrailDecision,
        executionTime: Date.now() - startTime,
        applied,
        metrics: this.calculateMetrics(proposals, arbiterDecision, guardrailDecision)
      };

    } catch (error) {
      return {
        filePath,
        status: 'error',
        error: error as Error,
        executionTime: Date.now() - startTime,
        // ... その他デフォルト値
      };
    }
  }
}
```

### 2.2 Reviewer-Alpha / Reviewer-Beta (AIレビュアー)

#### 責務
- ファイルコードの分析
- 改善提案の生成（Unified Diff形式）
- 提案の自己信頼度評価
- プロンプトエンジニアリング

#### 共通インターフェース

```typescript
/**
 * レビュー提案
 */
interface ReviewProposal {
  // プロバイダー情報
  provider: 'ALPHA' | 'BETA';
  providerModel: string;            // 例: "claude-sonnet-4.5", "gpt-4o"

  // ファイル情報
  filePath: string;
  originalContent: string;

  // 提案内容
  unifiedDiff: string;              // Unified Diff形式
  summary: string;                  // 変更の概要
  reasoning: string;                // 変更理由の詳細説明

  // メタデータ
  changedLines: number;
  addedLines: number;
  removedLines: number;

  // 自己評価
  confidence: number;               // 0-1: 提案の自信度
  riskAssessment: {
    overall: number;                // 0-1: 総合リスク
    breaking: number;               // 0-1: 破壊的変更リスク
    security: number;               // 0-1: セキュリティリスク
    performance: number;            // 0-1: パフォーマンス影響
  };

  // タイミング情報
  generatedAt: string;              // ISO 8601
  executionTime: number;            // ms
}

/**
 * Reviewerインターフェース
 */
interface IReviewer {
  /**
   * コードレビューを実行
   */
  review(
    filePath: string,
    content: string,
    config: ReviewerConfig
  ): Promise<ReviewProposal>;

  /**
   * プロバイダー情報取得
   */
  getProviderInfo(): ProviderInfo;
}

interface ReviewerConfig {
  // LLM設定
  model: string;
  temperature: number;
  maxTokens: number;

  // レビュー設定
  focusAreas: FocusArea[];         // ['performance', 'security', 'readability', ...]
  strictness: 'lenient' | 'moderate' | 'strict';

  // コンテキスト
  projectContext?: string;         // プロジェクト固有のコンテキスト
  fileContext?: string;            // ファイル周辺のコンテキスト
}

type FocusArea =
  | 'performance'
  | 'security'
  | 'readability'
  | 'maintainability'
  | 'type-safety'
  | 'error-handling'
  | 'best-practices';
```

#### Reviewer-Alpha実装ガイド

```typescript
/**
 * Reviewer-Alpha: Claude Sonnet 4.5 ベース
 */
class ReviewerAlpha implements IReviewer {
  private client: Anthropic;

  constructor(apiKey: string) {
    this.client = new Anthropic({ apiKey });
  }

  async review(
    filePath: string,
    content: string,
    config: ReviewerConfig
  ): Promise<ReviewProposal> {
    const startTime = Date.now();

    // 1. プロンプト構築
    const prompt = this.buildPrompt(filePath, content, config);

    // 2. Claude API呼び出し
    const response = await this.client.messages.create({
      model: config.model || 'claude-sonnet-4.5-20250929',
      max_tokens: config.maxTokens || 4096,
      temperature: config.temperature || 0.3,
      system: prompt.system,
      messages: [{ role: 'user', content: prompt.user }]
    });

    // 3. レスポンスをパース
    const parsed = this.parseResponse(response.content[0].text);

    // 4. Unified Diffを生成
    const unifiedDiff = this.generateUnifiedDiff(
      content,
      parsed.proposedContent
    );

    // 5. メタデータ計算
    const metrics = this.calculateChangeMetrics(unifiedDiff);

    return {
      provider: 'ALPHA',
      providerModel: config.model || 'claude-sonnet-4.5-20250929',
      filePath,
      originalContent: content,
      unifiedDiff,
      summary: parsed.summary,
      reasoning: parsed.reasoning,
      ...metrics,
      confidence: parsed.confidence,
      riskAssessment: parsed.riskAssessment,
      generatedAt: new Date().toISOString(),
      executionTime: Date.now() - startTime
    };
  }

  /**
   * プロンプト構築
   */
  private buildPrompt(
    filePath: string,
    content: string,
    config: ReviewerConfig
  ): { system: string; user: string } {
    const system = `あなたは経験豊富なシニアエンジニアです。
TypeScript/Next.jsプロジェクトのコードレビューを担当しています。

# レビュー方針
- 最小限の変更で最大の効果を目指す
- 安全性を最優先する
- 既存のコード構造を尊重する
- なぜその変更が必要かを明確に説明する

# フォーカスエリア
${config.focusAreas.map(area => `- ${area}`).join('\n')}

# 厳密度: ${config.strictness}

# 出力形式
以下のJSON形式で出力してください:
{
  "proposedContent": "改善後のコード全文",
  "summary": "変更の概要（1-2行）",
  "reasoning": "変更理由の詳細説明",
  "confidence": 0.95,  // 0-1
  "riskAssessment": {
    "overall": 0.1,
    "breaking": 0.05,
    "security": 0.0,
    "performance": 0.2
  }
}`;

    const user = `# ファイル: ${filePath}

\`\`\`typescript
${content}
\`\`\`

上記コードをレビューし、改善提案を生成してください。
変更が不要な場合は、proposedContentに元のコードをそのまま返してください。`;

    return { system, user };
  }
}
```

### 2.3 Arbiter (LLMベース判定者)

#### 責務
- 複数のレビュー提案を比較分析
- コンセンサスレベルの判定
- 信頼度の総合評価
- 最適な提案の選定
- 人間介入判断

#### インターフェース定義

```typescript
/**
 * Arbiter判定結果
 */
interface ArbiterDecision {
  // 判定結果
  accepted: boolean;                // 提案を受け入れるか
  chosenProposal: ReviewProposal | null; // 選択された提案

  // コンセンサス分析
  consensusLevel: ConsensusLevel;
  consensusAnalysis: {
    agreementScore: number;         // 0-1: 提案間の一致度
    conflictPoints: string[];       // 不一致箇所
    commonChanges: string[];        // 共通変更
  };

  // 信頼度評価
  confidence: number;               // 0-1: 総合信頼度
  confidenceBreakdown: {
    proposalQuality: number;        // 0-1
    consensusStrength: number;      // 0-1
    riskLevel: number;              // 0-1 (低いほど良い)
  };

  // 判定理由
  reasoning: string;                // 詳細な判定理由
  recommendHumanReview: boolean;    // 人間レビュー推奨フラグ
  humanReviewReason?: string;       // 人間レビューが必要な理由

  // メタデータ
  comparedProposals: number;        // 比較した提案数
  executionTime: number;            // ms
  arbiterModel: string;             // 使用したLLMモデル
  timestamp: string;                // ISO 8601
}

/**
 * コンセンサスレベル
 */
type ConsensusLevel =
  | 'full'      // 完全一致: 両者が実質的に同じ変更を提案
  | 'partial'   // 部分一致: 一部が重複、一部が異なる
  | 'none';     // 不一致: 提案が大きく異なる

/**
 * Arbiterインターフェース
 */
interface IArbiter {
  /**
   * 複数提案を判定
   */
  judge(
    proposals: ReviewProposal[],
    config: ArbiterConfig
  ): Promise<ArbiterDecision>;
}

interface ArbiterConfig {
  // LLM設定
  model: string;                    // 例: "claude-opus-4", "gpt-4o"
  temperature: number;
  maxTokens: number;

  // 判定設定
  consensusThreshold: number;       // 0-1: 一致とみなす閾値
  confidenceThreshold: number;      // 0-1: 受け入れに必要な信頼度

  // リスク設定
  maxRiskScore: number;             // 0-1: 許容最大リスク
  requireHumanReviewIfNoConsensus: boolean;
}
```

#### Arbiter実装ガイド

```typescript
/**
 * LLMベースArbiter実装
 */
class LLMArbiter implements IArbiter {
  private client: Anthropic;  // or OpenAI

  async judge(
    proposals: ReviewProposal[],
    config: ArbiterConfig
  ): Promise<ArbiterDecision> {
    const startTime = Date.now();

    // 提案が0の場合
    if (proposals.length === 0) {
      return this.createNoProposalDecision();
    }

    // 提案が1つの場合
    if (proposals.length === 1) {
      return this.createSingleProposalDecision(proposals[0], config);
    }

    // 複数提案の場合 → LLM判定
    return this.judgeMultipleProposals(proposals, config, startTime);
  }

  /**
   * 複数提案のLLM判定
   */
  private async judgeMultipleProposals(
    proposals: ReviewProposal[],
    config: ArbiterConfig,
    startTime: number
  ): Promise<ArbiterDecision> {
    // 1. コンセンサス分析プロンプト構築
    const prompt = this.buildJudgmentPrompt(proposals, config);

    // 2. LLM呼び出し
    const response = await this.client.messages.create({
      model: config.model || 'claude-opus-4-20250514',
      max_tokens: config.maxTokens || 8192,
      temperature: config.temperature || 0.2,
      system: prompt.system,
      messages: [{ role: 'user', content: prompt.user }]
    });

    // 3. レスポンスをパース
    const judgment = this.parseJudgmentResponse(response.content[0].text);

    // 4. 最終判定を作成
    return {
      accepted: judgment.shouldAccept,
      chosenProposal: judgment.chosenProposal,
      consensusLevel: judgment.consensusLevel,
      consensusAnalysis: judgment.consensusAnalysis,
      confidence: judgment.confidence,
      confidenceBreakdown: judgment.confidenceBreakdown,
      reasoning: judgment.reasoning,
      recommendHumanReview: judgment.recommendHumanReview,
      humanReviewReason: judgment.humanReviewReason,
      comparedProposals: proposals.length,
      executionTime: Date.now() - startTime,
      arbiterModel: config.model || 'claude-opus-4-20250514',
      timestamp: new Date().toISOString()
    };
  }

  /**
   * 判定プロンプト構築
   */
  private buildJudgmentPrompt(
    proposals: ReviewProposal[],
    config: ArbiterConfig
  ): { system: string; user: string } {
    const system = `あなたは経験豊富なテックリードです。
複数のAIレビュアーから提出されたコードレビュー提案を評価し、
最適な提案を選定する役割を担っています。

# 評価基準
1. **コンセンサス分析**
   - 提案間の一致度を評価
   - 共通点と相違点を特定

2. **品質評価**
   - 各提案の技術的品質
   - 安全性とリスク
   - コードの保守性への影響

3. **最適提案の選定**
   - 最もバランスの取れた提案を選択
   - またはNo Consensusの場合は人間レビューを推奨

# 判定基準
- コンセンサス閾値: ${config.consensusThreshold}
- 信頼度閾値: ${config.confidenceThreshold}
- 最大リスクスコア: ${config.maxRiskScore}

# 出力形式
以下のJSON形式で出力してください:
{
  "consensusLevel": "full" | "partial" | "none",
  "consensusAnalysis": {
    "agreementScore": 0.85,
    "conflictPoints": ["説明文"],
    "commonChanges": ["説明文"]
  },
  "chosenProposalIndex": 0,  // または null
  "confidence": 0.9,
  "confidenceBreakdown": {
    "proposalQuality": 0.95,
    "consensusStrength": 0.85,
    "riskLevel": 0.1
  },
  "shouldAccept": true,
  "reasoning": "詳細な判定理由",
  "recommendHumanReview": false,
  "humanReviewReason": null
}`;

    const user = `# 提案の比較評価

${proposals.map((p, i) => `
## 提案 ${i + 1}: ${p.provider} (${p.providerModel})

### 概要
${p.summary}

### 変更理由
${p.reasoning}

### 変更内容 (Unified Diff)
\`\`\`diff
${p.unifiedDiff}
\`\`\`

### 自己評価
- 信頼度: ${p.confidence}
- 総合リスク: ${p.riskAssessment.overall}
- 破壊的変更リスク: ${p.riskAssessment.breaking}
- セキュリティリスク: ${p.riskAssessment.security}

### メトリクス
- 変更行数: ${p.changedLines}
- 追加行数: ${p.addedLines}
- 削除行数: ${p.removedLines}
`).join('\n---\n')}

上記の提案を評価し、最適な判定を行ってください。`;

    return { system, user };
  }
}
```

### 2.4 Guardrail (安全検証層)

#### 責務（V1.0から継承）
- パス許可/禁止チェック
- 危険パターン検出
- 変更量制限
- 最終承認/拒否判定

#### 拡張インターフェース

```typescript
/**
 * Guardrail判定結果（拡張版）
 */
interface GuardrailDecision {
  // 基本判定
  accepted: boolean;
  reasons: string[];                // 許可/拒否理由

  // 詳細分析
  pathCheck: {
    allowed: boolean;
    matchedRule: string | null;
  };

  dangerousPatternCheck: {
    detected: boolean;
    patterns: string[];
  };

  changeLimitCheck: {
    withinLimit: boolean;
    changedLines: number;
    limit: number;
  };

  // リスク評価
  riskScore: number;                // 0-1 (Arbiterのリスクも考慮)
  riskFactors: string[];

  // メタデータ
  timestamp: string;
}

/**
 * Guardrail設定（拡張版）
 */
interface GuardrailConfig {
  // パス制限
  allowDirs: string[];
  denyPaths: string[];

  // 変更量制限
  maxChangedFiles: number;
  maxChangedLines: number;

  // 危険パターン
  rejectIf: {
    addedMatches?: string[];
    filePathMatches?: string[];
    filePathEquals?: string[];
  };

  // リスク評価
  maxRiskScore: number;             // 0-1: 許容最大リスク

  // 緊急停止
  emergencyStop: {
    enabled: boolean;
    triggerPatterns: string[];      // これらにマッチしたら即座に拒否
  };
}
```

---

## Part 3: データフローとアルゴリズム

### 3.1 並列レビューフロー

```
タスク実行フロー:

1. ファイルリスト取得
   ├─ targetGlobs でマッチ
   ├─ excludeGlobs で除外
   └─ 結果: ['file1.ts', 'file2.ts', ...]

2. バッチ分割
   ├─ concurrency=3 の場合
   ├─ Batch 1: [file1, file2, file3]
   ├─ Batch 2: [file4, file5, file6]
   └─ ...

3. バッチごとの並列実行
   ┌─────────────────────────────────────┐
   │ Promise.allSettled([                │
   │   processFile(file1),  ← 並列      │
   │   processFile(file2),  ← 並列      │
   │   processFile(file3)   ← 並列      │
   │ ])                                  │
   └─────────────────────────────────────┘

4. 単一ファイル処理 (processFile)
   ┌────────────────────────────────────────┐
   │ Promise.all([                          │
   │   reviewerAlpha.review(file),  ← 並列│
   │   reviewerBeta.review(file)    ← 並列│
   │ ])                                     │
   └───────────┬────────────────────────────┘
               │
               ↓ [ProposalAlpha, ProposalBeta]
               │
   ┌───────────┴────────────────────────────┐
   │ arbiter.judge([proposals])              │
   │  → ArbiterDecision                      │
   └───────────┬────────────────────────────┘
               │
               ↓ ArbiterDecision
               │
   ┌───────────┴────────────────────────────┐
   │ guardrail.verify(decision)              │
   │  → GuardrailDecision                    │
   └───────────┬────────────────────────────┘
               │
               ↓ GuardrailDecision
               │
   ┌───────────┴────────────────────────────┐
   │ if (mode === 'apply' && accepted) {     │
   │   applyChanges(file, proposal)          │
   │ }                                       │
   └────────────────────────────────────────┘
```

### 3.2 コンセンサスアルゴリズム

#### アルゴリズムの概要

```
入力: proposals = [ProposalA, ProposalB, ...]

出力: {
  consensusLevel: 'full' | 'partial' | 'none',
  agreementScore: 0-1,
  chosenProposal: Proposal | null
}

手順:

1. 差分比較
   ├─ 各提案のUnified Diffを解析
   ├─ 変更箇所を抽出
   └─ 重複箇所を特定

2. 一致度計算
   agreementScore = (共通変更行数) / (全変更行数の平均)

3. コンセンサスレベル判定
   if agreementScore >= 0.9:
     consensusLevel = 'full'
   elif agreementScore >= 0.5:
     consensusLevel = 'partial'
   else:
     consensusLevel = 'none'

4. 提案選定
   if consensusLevel === 'full':
     # 信頼度が高い方を選択
     chosen = max(proposals, key=lambda p: p.confidence)

   elif consensusLevel === 'partial':
     # LLMに判断を委ねる（Arbiter）
     chosen = arbiter.selectBestProposal(proposals)

   else:  # none
     # 人間レビューを推奨
     chosen = null
     recommendHumanReview = true
```

#### 実装疑似コード

```typescript
function calculateConsensus(
  proposals: ReviewProposal[]
): ConsensusAnalysis {
  // 差分を解析
  const diffs = proposals.map(p => parseDiff(p.unifiedDiff));

  // 共通変更行を特定
  const commonChanges = findCommonChanges(diffs);
  const totalChanges = diffs.reduce((sum, d) => sum + d.changedLines, 0) / diffs.length;

  // 一致度計算
  const agreementScore = commonChanges.length / totalChanges;

  // コンセンサスレベル判定
  let consensusLevel: ConsensusLevel;
  if (agreementScore >= 0.9) {
    consensusLevel = 'full';
  } else if (agreementScore >= 0.5) {
    consensusLevel = 'partial';
  } else {
    consensusLevel = 'none';
  }

  // 不一致箇所を特定
  const conflictPoints = findConflictingChanges(diffs);

  return {
    agreementScore,
    consensusLevel,
    commonChanges: commonChanges.map(c => c.description),
    conflictPoints: conflictPoints.map(c => c.description)
  };
}
```

### 3.3 信頼度スコアリングシステム

#### 信頼度計算式

```
総合信頼度 = weighted_average([
  提案品質スコア    × 0.4,
  コンセンサス強度  × 0.3,
  (1 - リスクレベル) × 0.3
])

各スコアの計算:

1. 提案品質スコア (0-1)
   ├─ Reviewer自己評価の信頼度
   ├─ 変更内容の明確性
   ├─ 説明の論理性
   └─ → LLMで評価

2. コンセンサス強度 (0-1)
   ├─ agreementScore を使用
   └─ full=1.0, partial=0.5, none=0.0

3. リスクレベル (0-1)
   ├─ Reviewer自己評価のriskAssessment
   ├─ 変更行数の多さ
   ├─ 危険パターンの有無
   └─ Guardrailの検出結果
```

#### 実装例

```typescript
function calculateConfidence(
  proposals: ReviewProposal[],
  consensusAnalysis: ConsensusAnalysis,
  guardrailDecision: GuardrailDecision
): ConfidenceBreakdown {
  // 1. 提案品質スコア
  const proposalQuality = proposals.reduce(
    (sum, p) => sum + p.confidence,
    0
  ) / proposals.length;

  // 2. コンセンサス強度
  const consensusStrength = consensusAnalysis.agreementScore;

  // 3. リスクレベル（低いほど良い）
  const avgRisk = proposals.reduce(
    (sum, p) => sum + p.riskAssessment.overall,
    0
  ) / proposals.length;

  const riskLevel = Math.max(
    avgRisk,
    guardrailDecision.riskScore
  );

  // 総合信頼度
  const totalConfidence =
    proposalQuality * 0.4 +
    consensusStrength * 0.3 +
    (1 - riskLevel) * 0.3;

  return {
    proposalQuality,
    consensusStrength,
    riskLevel,
    total: totalConfidence
  };
}
```

### 3.4 エラーハンドリング戦略

#### エラー分類と対応

| エラー種別 | 対応戦略 | リトライ | 通知 |
|-----------|---------|---------|------|
| **ネットワークエラー** | 指数バックオフでリトライ | ✅ 3回 | ⚠️ |
| **LLM API制限** | レート制限待機 | ✅ 5回 | ⚠️ |
| **タイムアウト** | タイムアウト延長してリトライ | ✅ 2回 | ⚠️ |
| **パースエラー** | デフォルト値で続行 | ❌ | 🚨 |
| **ファイル読み込みエラー** | スキップ | ❌ | 🚨 |
| **Guardrail拒否** | ログのみ | ❌ | ℹ️ |
| **予期しないエラー** | スキップ、詳細ログ | ❌ | 🚨 |

#### リトライロジック

```typescript
async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  config: {
    maxAttempts: number;
    baseDelay: number;    // ms
    maxDelay: number;     // ms
    factor: number;       // 指数係数
  }
): Promise<T> {
  let attempt = 0;
  let delay = config.baseDelay;

  while (attempt < config.maxAttempts) {
    try {
      return await fn();
    } catch (error) {
      attempt++;

      // リトライ可能なエラーか判定
      if (!isRetryable(error) || attempt >= config.maxAttempts) {
        throw error;
      }

      // 指数バックオフ
      await sleep(delay);
      delay = Math.min(delay * config.factor, config.maxDelay);

      console.log(`Retry attempt ${attempt}/${config.maxAttempts}...`);
    }
  }

  throw new Error(`Failed after ${config.maxAttempts} attempts`);
}

function isRetryable(error: Error): boolean {
  // ネットワークエラー、タイムアウト、レート制限はリトライ可能
  return (
    error.message.includes('ECONNRESET') ||
    error.message.includes('ETIMEDOUT') ||
    error.message.includes('rate_limit') ||
    error.message.includes('429')
  );
}
```

---

## Part 4: API仕様

### 4.1 主要な型定義まとめ

```typescript
// ========================================
// Core Types
// ========================================

export type CodeConductorMode = 'dry-run' | 'apply';
export type ConsensusLevel = 'full' | 'partial' | 'none';
export type FocusArea =
  | 'performance'
  | 'security'
  | 'readability'
  | 'maintainability'
  | 'type-safety'
  | 'error-handling'
  | 'best-practices';

// ========================================
// Configuration Types
// ========================================

export interface ConductorConfig {
  concurrency: number;
  timeout: number;
  retryAttempts: number;
  retryDelay: number;
  mode: CodeConductorMode;
  targetGlobs: string[];
  excludeGlobs: string[];
  logLevel: 'debug' | 'info' | 'warn' | 'error';
  logDir: string;
  enableKairosIntegration: boolean;
  enablePdcaIntegration: boolean;
  enableSessionRecording: boolean;
}

export interface ReviewerConfig {
  model: string;
  temperature: number;
  maxTokens: number;
  focusAreas: FocusArea[];
  strictness: 'lenient' | 'moderate' | 'strict';
  projectContext?: string;
  fileContext?: string;
}

export interface ArbiterConfig {
  model: string;
  temperature: number;
  maxTokens: number;
  consensusThreshold: number;
  confidenceThreshold: number;
  maxRiskScore: number;
  requireHumanReviewIfNoConsensus: boolean;
}

export interface GuardrailConfig {
  allowDirs: string[];
  denyPaths: string[];
  maxChangedFiles: number;
  maxChangedLines: number;
  rejectIf: {
    addedMatches?: string[];
    filePathMatches?: string[];
    filePathEquals?: string[];
  };
  maxRiskScore: number;
  emergencyStop: {
    enabled: boolean;
    triggerPatterns: string[];
  };
}

// ========================================
// Result Types
// ========================================

export interface ReviewProposal {
  provider: 'ALPHA' | 'BETA';
  providerModel: string;
  filePath: string;
  originalContent: string;
  unifiedDiff: string;
  summary: string;
  reasoning: string;
  changedLines: number;
  addedLines: number;
  removedLines: number;
  confidence: number;
  riskAssessment: {
    overall: number;
    breaking: number;
    security: number;
    performance: number;
  };
  generatedAt: string;
  executionTime: number;
}

export interface ArbiterDecision {
  accepted: boolean;
  chosenProposal: ReviewProposal | null;
  consensusLevel: ConsensusLevel;
  consensusAnalysis: {
    agreementScore: number;
    conflictPoints: string[];
    commonChanges: string[];
  };
  confidence: number;
  confidenceBreakdown: {
    proposalQuality: number;
    consensusStrength: number;
    riskLevel: number;
  };
  reasoning: string;
  recommendHumanReview: boolean;
  humanReviewReason?: string;
  comparedProposals: number;
  executionTime: number;
  arbiterModel: string;
  timestamp: string;
}

export interface GuardrailDecision {
  accepted: boolean;
  reasons: string[];
  pathCheck: {
    allowed: boolean;
    matchedRule: string | null;
  };
  dangerousPatternCheck: {
    detected: boolean;
    patterns: string[];
  };
  changeLimitCheck: {
    withinLimit: boolean;
    changedLines: number;
    limit: number;
  };
  riskScore: number;
  riskFactors: string[];
  timestamp: string;
}

export interface ConductorResult {
  filePath: string;
  status: 'success' | 'error' | 'skipped';
  proposals: ReviewProposal[];
  arbiterDecision: ArbiterDecision;
  guardrailDecision: GuardrailDecision;
  executionTime: number;
  applied: boolean;
  error?: Error;
  metrics: {
    proposalCount: number;
    consensusLevel: ConsensusLevel;
    confidenceScore: number;
    riskScore: number;
  };
}

export interface ConductorSummary {
  totalFiles: number;
  processedFiles: number;
  successFiles: number;
  errorFiles: number;
  skippedFiles: number;
  proposalsGenerated: number;
  proposalsAccepted: number;
  proposalsRejected: number;
  changesApplied: number;
  totalExecutionTime: number;
  averageFileTime: number;
  averageConfidence: number;
  averageRiskScore: number;
  consensusRate: {
    full: number;
    partial: number;
    none: number;
  };
}

// ========================================
// Interface Definitions
// ========================================

export interface IReviewer {
  review(
    filePath: string,
    content: string,
    config: ReviewerConfig
  ): Promise<ReviewProposal>;

  getProviderInfo(): ProviderInfo;
}

export interface IArbiter {
  judge(
    proposals: ReviewProposal[],
    config: ArbiterConfig
  ): Promise<ArbiterDecision>;
}

export interface IGuardrail {
  verify(
    proposal: ReviewProposal,
    arbiterDecision: ArbiterDecision,
    config: GuardrailConfig
  ): Promise<GuardrailDecision>;
}

export interface IConductor {
  run(config: ConductorConfig): Promise<ConductorResult[]>;
  getSummary(): ConductorSummary;
}
```

---

## Part 5: 統合設計

### 5.1 KAIROS連携仕様

#### 目的
- Code Conductorのタスクを KAIROS タスク管理システムに統合
- プロジェクトメモリとの連携
- タスク履歴の永続化

#### 統合ポイント

```typescript
/**
 * KAIROS統合インターフェース
 */
interface KairosIntegration {
  /**
   * タスクを KAIROS に登録
   */
  recordTask(result: ConductorResult): Promise<void>;

  /**
   * プロジェクトメモリから関連情報取得
   */
  getProjectContext(filePath: string): Promise<string>;

  /**
   * タスク履歴をKAIROSに保存
   */
  saveTaskHistory(summary: ConductorSummary): Promise<void>;
}

/**
 * 実装例
 */
class KairosIntegrationImpl implements KairosIntegration {
  async recordTask(result: ConductorResult): Promise<void> {
    // .kairos/task_history.json に記録
    const task = {
      type: 'code_review',
      filePath: result.filePath,
      status: result.status,
      confidence: result.metrics.confidenceScore,
      consensusLevel: result.metrics.consensusLevel,
      applied: result.applied,
      timestamp: new Date().toISOString()
    };

    await appendToFile('.kairos/task_history.json', JSON.stringify(task) + '\n');
  }

  async getProjectContext(filePath: string): Promise<string> {
    // .kairos/project_memory.json から関連情報取得
    const memory = await readJSON('.kairos/project_memory.json');

    // ファイルパスに関連するコンテキストを検索
    const relevantContext = memory.files[filePath] || {
      description: '',
      relatedFiles: [],
      conventions: []
    };

    return `
# プロジェクトコンテキスト
- 説明: ${relevantContext.description}
- 関連ファイル: ${relevantContext.relatedFiles.join(', ')}
- コーディング規約: ${relevantContext.conventions.join(', ')}
    `.trim();
  }
}
```

### 5.2 PDCAガーディアン連携仕様

#### 目的
- Code Conductorの判定結果を PDCA サイクルに統合
- ルール違反の検出と通知
- 品質メトリクスの更新

#### 統合ポイント

```typescript
/**
 * PDCA統合インターフェース
 */
interface PdcaIntegration {
  /**
   * ルール違反をチェック
   */
  checkViolations(result: ConductorResult): Promise<PdcaViolation[]>;

  /**
   * 品質メトリクスを更新
   */
  updateQualityMetrics(summary: ConductorSummary): Promise<void>;

  /**
   * アクションルールをトリガー
   */
  triggerActionRules(violations: PdcaViolation[]): Promise<void>;
}

/**
 * 実装例
 */
class PdcaIntegrationImpl implements PdcaIntegration {
  async checkViolations(result: ConductorResult): Promise<PdcaViolation[]> {
    const violations: PdcaViolation[] = [];

    // 1. リスクスコアが高い場合
    if (result.metrics.riskScore > 0.7) {
      violations.push({
        type: 'high_risk_change',
        severity: 'warning',
        message: `高リスクな変更が検出されました: ${result.filePath}`,
        data: { riskScore: result.metrics.riskScore }
      });
    }

    // 2. コンセンサスがない場合
    if (result.metrics.consensusLevel === 'none') {
      violations.push({
        type: 'no_consensus',
        severity: 'info',
        message: `レビュアー間でコンセンサスが得られませんでした: ${result.filePath}`,
        data: { consensusLevel: result.metrics.consensusLevel }
      });
    }

    // 3. Guardrailで拒否された場合
    if (!result.guardrailDecision.accepted) {
      violations.push({
        type: 'guardrail_rejection',
        severity: 'critical',
        message: `Guardrailによって拒否されました: ${result.filePath}`,
        data: { reasons: result.guardrailDecision.reasons }
      });
    }

    return violations;
  }

  async updateQualityMetrics(summary: ConductorSummary): Promise<void> {
    // .pdca/quality_metrics.json を更新
    const metrics = await readJSON('.pdca/quality_metrics.json');

    metrics.code_review_metrics = {
      ...metrics.code_review_metrics,
      average_confidence: summary.averageConfidence,
      average_risk_score: summary.averageRiskScore,
      consensus_rate: summary.consensusRate,
      last_updated: new Date().toISOString()
    };

    await writeJSON('.pdca/quality_metrics.json', metrics);
  }
}
```

### 5.3 セッション記録システム連携仕様

#### 目的
- Code Conductorの実行履歴を セッション記録 に統合
- クラッシュ時の復元
- セッションサマリーへの反映

#### 統合ポイント

```typescript
/**
 * セッション記録統合インターフェース
 */
interface SessionIntegration {
  /**
   * セッションログに記録
   */
  logToSession(result: ConductorResult): Promise<void>;

  /**
   * セッションサマリーを更新
   */
  updateSessionSummary(summary: ConductorSummary): Promise<void>;

  /**
   * スナップショットを作成
   */
  createSnapshot(results: ConductorResult[]): Promise<void>;
}

/**
 * 実装例
 */
class SessionIntegrationImpl implements SessionIntegration {
  async logToSession(result: ConductorResult): Promise<void> {
    // .session/SESSION_LOG.md にマークダウン形式で記録
    const log = `
## Code Conductor: ${result.filePath}

- **ステータス**: ${result.status}
- **コンセンサス**: ${result.metrics.consensusLevel}
- **信頼度**: ${(result.metrics.confidenceScore * 100).toFixed(1)}%
- **リスク**: ${(result.metrics.riskScore * 100).toFixed(1)}%
- **適用**: ${result.applied ? '✅' : '❌'}

### 判定理由
${result.arbiterDecision.reasoning}

### Guardrail判定
${result.guardrailDecision.reasons.join('\n')}

---
    `.trim();

    await appendToFile('.session/SESSION_LOG.md', log + '\n\n');
  }

  async updateSessionSummary(summary: ConductorSummary): Promise<void> {
    // .session/CURRENT_SESSION.md を更新
    const sessionSummary = `
# Code Conductor 実行サマリー

- **総ファイル数**: ${summary.totalFiles}
- **処理成功**: ${summary.successFiles}
- **エラー**: ${summary.errorFiles}
- **スキップ**: ${summary.skippedFiles}

## 提案統計
- **生成された提案**: ${summary.proposalsGenerated}
- **承認された提案**: ${summary.proposalsAccepted}
- **拒否された提案**: ${summary.proposalsRejected}
- **適用された変更**: ${summary.changesApplied}

## 品質メトリクス
- **平均信頼度**: ${(summary.averageConfidence * 100).toFixed(1)}%
- **平均リスク**: ${(summary.averageRiskScore * 100).toFixed(1)}%

## コンセンサス率
- **完全一致**: ${summary.consensusRate.full.toFixed(1)}%
- **部分一致**: ${summary.consensusRate.partial.toFixed(1)}%
- **不一致**: ${summary.consensusRate.none.toFixed(1)}%
    `.trim();

    await writeFile('.session/CURRENT_SESSION.md', sessionSummary);
  }

  async createSnapshot(results: ConductorResult[]): Promise<void> {
    // .session/snapshots/ に JSON形式で保存
    const timestamp = new Date().toISOString().replace(/:/g, '-');
    const snapshot = {
      timestamp,
      results,
      summary: this.calculateSummary(results)
    };

    await writeJSON(
      `.session/snapshots/code-conductor-${timestamp}.json`,
      snapshot
    );
  }
}
```

---

## まとめ

### 設計の要点

1. **LLMベースArbiter**: Claude Opus等を使用した高品質な最終判定
2. **5段階実装計画**: Providers → Arbiter → 並列化 → Apply → 統合
3. **詳細な型定義**: TypeScriptの型安全性を最大限活用
4. **包括的な統合**: KAIROS、PDCA、セッション記録との完全連携
5. **堅牢なエラーハンドリング**: リトライ、ログ、通知の3層防御

### 次のステップ

このドキュメントを元に、以下を作成します：

1. **実装ロードマップ** (`CODE_CONDUCTOR_IMPLEMENTATION_ROADMAP.md`)
   - 5段階の詳細な実装計画
   - 各Phaseの成功基準とテスト計画

2. **コード例集** (`CODE_CONDUCTOR_CODE_EXAMPLES.md`)
   - 実装の疑似コード
   - テストコード例

---

**ドキュメント終了**

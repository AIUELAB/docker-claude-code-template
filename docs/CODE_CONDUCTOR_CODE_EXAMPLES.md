# Code Conductor - コード実装例集

## 目次

1. [型定義の拡張例](#型定義の拡張例)
2. [Reviewer実装例](#reviewer実装例)
3. [Arbiter実装例](#arbiter実装例)
4. [Consensus Algorithm実装例](#consensus-algorithm実装例)
5. [Confidence Scoring実装例](#confidence-scoring実装例)
6. [Guardrail実装例](#guardrail実装例)
7. [Conductor実装例](#conductor実装例)
8. [テストコード例](#テストコード例)
9. [統合例](#統合例)

---

## 型定義の拡張例

### types.ts の拡張

```typescript
// src/tools/code-conductor/types.ts

// ============================================
// 基本型定義
// ============================================

export const SYSTEM_NAME = "Code Conductor" as const;

export const ROLE_NAMES = {
  orchestrator: "Conductor",
  reviewerAlpha: "Reviewer-Alpha",
  reviewerBeta: "Reviewer-Beta",
  judge: "Arbiter",
  guard: "Guardrail",
} as const;

export type CodeConductorMode = "dry-run" | "apply";
export type ConsensusLevel = "full" | "partial" | "none";
export type ReviewProvider = "ALPHA" | "BETA";

// ============================================
// 設定型
// ============================================

export interface ConductorConfig {
  mode: CodeConductorMode;
  concurrency: number;
  timeout: number;
  retryAttempts: number;
  targetGlobs: string[];
  logDir: string;
  guards: GuardrailConfig;
  arbiter: ArbiterConfig;
  reviewers: {
    alpha: ReviewerConfig;
    beta: ReviewerConfig;
  };
  integrations: {
    kairos: boolean;
    pdca: boolean;
    sessionRecording: boolean;
  };
}

export interface ReviewerConfig {
  model: string;
  apiKey: string;
  temperature: number;
  maxTokens: number;
  timeout: number;
}

export interface ArbiterConfig {
  model: string;
  apiKey: string;
  temperature: number;
  maxTokens: number;
  confidenceThreshold: number;
  consensusThresholds: {
    full: number;
    partial: number;
  };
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
}

// ============================================
// データ型
// ============================================

export interface ReviewProposal {
  provider: ReviewProvider;
  providerModel: string;
  filePath: string;
  unifiedDiff: string;
  summary: string;
  reasoning: string;
  changedLines: number;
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
  comparedProposals: number;
  arbiterModel: string;
}

export interface GuardrailDecision {
  accepted: boolean;
  reasons: string[];
  changedLines: number;
  violations: string[];
}

export interface ConductorResult {
  filePath: string;
  status: "success" | "error" | "skipped";
  proposals: ReviewProposal[];
  arbiterDecision: ArbiterDecision | null;
  guardrailDecision: GuardrailDecision;
  executionTime: number;
  applied: boolean;
  error?: string;
}
```

---

## Reviewer実装例

### reviewerAlpha.ts - Anthropic Claude統合

```typescript
// src/tools/code-conductor/reviewers/reviewerAlpha.ts

import Anthropic from "@anthropic-ai/sdk";
import { ReviewProposal, ReviewerConfig } from "../types";
import { generateUnifiedDiff } from "../utils/diffUtils";
import { calculateRiskScore } from "../utils/riskUtils";
import { REVIEW_PROMPTS } from "../prompts/reviewerPrompts";

export class ReviewerAlpha {
  private client: Anthropic;
  private config: ReviewerConfig;

  constructor(config: ReviewerConfig) {
    this.config = config;
    this.client = new Anthropic({
      apiKey: config.apiKey,
    });
  }

  async review(filePath: string, content: string): Promise<ReviewProposal> {
    const startTime = Date.now();

    try {
      // 1. プロンプトの構築
      const prompt = this.buildPrompt(filePath, content);

      // 2. Claude APIの呼び出し
      const response = await this.client.messages.create({
        model: this.config.model,
        max_tokens: this.config.maxTokens,
        temperature: this.config.temperature,
        system: prompt.system,
        messages: [
          {
            role: "user",
            content: prompt.user,
          },
        ],
      });

      // 3. レスポンスのパース
      const result = this.parseResponse(response);

      // 4. Unified Diffの生成
      const unifiedDiff = generateUnifiedDiff(
        filePath,
        content,
        result.modifiedContent
      );

      // 5. 変更行数の計算
      const changedLines = this.countChangedLines(unifiedDiff);

      // 6. リスク評価
      const riskAssessment = calculateRiskScore(unifiedDiff, filePath);

      // 7. ReviewProposalの構築
      const proposal: ReviewProposal = {
        provider: "ALPHA",
        providerModel: this.config.model,
        filePath,
        unifiedDiff,
        summary: result.summary,
        reasoning: result.reasoning,
        changedLines,
        confidence: result.confidence,
        riskAssessment,
        generatedAt: new Date().toISOString(),
        executionTime: Date.now() - startTime,
      };

      return proposal;
    } catch (error) {
      throw new Error(
        `Reviewer-Alpha failed for ${filePath}: ${error.message}`
      );
    }
  }

  private buildPrompt(
    filePath: string,
    content: string
  ): { system: string; user: string } {
    return {
      system: REVIEW_PROMPTS.ALPHA.system,
      user: REVIEW_PROMPTS.ALPHA.user
        .replace("{FILE_PATH}", filePath)
        .replace("{FILE_CONTENT}", content),
    };
  }

  private parseResponse(response: Anthropic.Message): {
    modifiedContent: string;
    summary: string;
    reasoning: string;
    confidence: number;
  } {
    const content = response.content[0];
    if (content.type !== "text") {
      throw new Error("Unexpected response type from Claude");
    }

    // JSON形式のレスポンスをパース
    const parsed = JSON.parse(content.text);

    return {
      modifiedContent: parsed.modified_content,
      summary: parsed.summary,
      reasoning: parsed.reasoning,
      confidence: parsed.confidence,
    };
  }

  private countChangedLines(unifiedDiff: string): number {
    const lines = unifiedDiff.split("\n");
    return lines.filter((line) => line.startsWith("+") || line.startsWith("-"))
      .length;
  }
}
```

### reviewerBeta.ts - OpenAI統合

```typescript
// src/tools/code-conductor/reviewers/reviewerBeta.ts

import OpenAI from "openai";
import { ReviewProposal, ReviewerConfig } from "../types";
import { generateUnifiedDiff } from "../utils/diffUtils";
import { calculateRiskScore } from "../utils/riskUtils";
import { REVIEW_PROMPTS } from "../prompts/reviewerPrompts";

export class ReviewerBeta {
  private client: OpenAI;
  private config: ReviewerConfig;

  constructor(config: ReviewerConfig) {
    this.config = config;
    this.client = new OpenAI({
      apiKey: config.apiKey,
    });
  }

  async review(filePath: string, content: string): Promise<ReviewProposal> {
    const startTime = Date.now();

    try {
      // OpenAI APIの呼び出し
      const response = await this.client.chat.completions.create({
        model: this.config.model,
        max_tokens: this.config.maxTokens,
        temperature: this.config.temperature,
        response_format: { type: "json_object" },
        messages: [
          {
            role: "system",
            content: REVIEW_PROMPTS.BETA.system,
          },
          {
            role: "user",
            content: REVIEW_PROMPTS.BETA.user
              .replace("{FILE_PATH}", filePath)
              .replace("{FILE_CONTENT}", content),
          },
        ],
      });

      // レスポンスのパース
      const result = JSON.parse(response.choices[0].message.content!);

      // Unified Diffの生成
      const unifiedDiff = generateUnifiedDiff(
        filePath,
        content,
        result.modified_content
      );

      const changedLines = this.countChangedLines(unifiedDiff);
      const riskAssessment = calculateRiskScore(unifiedDiff, filePath);

      const proposal: ReviewProposal = {
        provider: "BETA",
        providerModel: this.config.model,
        filePath,
        unifiedDiff,
        summary: result.summary,
        reasoning: result.reasoning,
        changedLines,
        confidence: result.confidence,
        riskAssessment,
        generatedAt: new Date().toISOString(),
        executionTime: Date.now() - startTime,
      };

      return proposal;
    } catch (error) {
      throw new Error(
        `Reviewer-Beta failed for ${filePath}: ${error.message}`
      );
    }
  }

  private countChangedLines(unifiedDiff: string): number {
    const lines = unifiedDiff.split("\n");
    return lines.filter((line) => line.startsWith("+") || line.startsWith("-"))
      .length;
  }
}
```

---

## Arbiter実装例

### arbiter.ts - LLMベース判定システム

```typescript
// src/tools/code-conductor/arbiter/arbiter.ts

import Anthropic from "@anthropic-ai/sdk";
import {
  ArbiterConfig,
  ArbiterDecision,
  ReviewProposal,
  ConsensusLevel,
} from "../types";
import { calculateConsensus } from "./consensusAlgorithm";
import { calculateConfidence } from "./confidenceScoring";
import { ARBITER_PROMPTS } from "../prompts/arbiterPrompts";

export class LLMArbiter {
  private client: Anthropic;
  private config: ArbiterConfig;

  constructor(config: ArbiterConfig) {
    this.config = config;
    this.client = new Anthropic({
      apiKey: config.apiKey,
    });
  }

  async judge(proposals: ReviewProposal[]): Promise<ArbiterDecision> {
    // 1. Consensus分析
    const consensus = calculateConsensus(proposals);

    // 2. Full consensusの場合は自動承認
    if (consensus.level === "full" && consensus.agreementScore >= 0.9) {
      return this.createFullConsensusDecision(proposals, consensus);
    }

    // 3. LLMによる判定（Partial/Noneの場合）
    const llmJudgment = await this.llmJudge(proposals, consensus);

    // 4. Confidence scoring
    const confidence = calculateConfidence(
      proposals,
      consensus,
      llmJudgment.riskLevel
    );

    // 5. 最終決定の構築
    const decision: ArbiterDecision = {
      accepted:
        llmJudgment.shouldAccept && confidence.total >= this.config.confidenceThreshold,
      chosenProposal: llmJudgment.chosenProposal,
      consensusLevel: consensus.level,
      consensusAnalysis: {
        agreementScore: consensus.agreementScore,
        conflictPoints: consensus.conflictPoints,
        commonChanges: consensus.commonChanges,
      },
      confidence: confidence.total,
      confidenceBreakdown: {
        proposalQuality: confidence.proposalQuality,
        consensusStrength: confidence.consensusStrength,
        riskLevel: confidence.riskLevel,
      },
      reasoning: llmJudgment.reasoning,
      recommendHumanReview:
        consensus.level === "none" || confidence.total < 0.7,
      comparedProposals: proposals.length,
      arbiterModel: this.config.model,
    };

    return decision;
  }

  private async llmJudge(
    proposals: ReviewProposal[],
    consensus: { level: ConsensusLevel; agreementScore: number }
  ): Promise<{
    shouldAccept: boolean;
    chosenProposal: ReviewProposal | null;
    reasoning: string;
    riskLevel: number;
  }> {
    // プロンプトの構築
    const prompt = this.buildJudgmentPrompt(proposals, consensus);

    // Claude APIの呼び出し
    const response = await this.client.messages.create({
      model: this.config.model,
      max_tokens: this.config.maxTokens,
      temperature: this.config.temperature,
      system: ARBITER_PROMPTS.system,
      messages: [
        {
          role: "user",
          content: prompt,
        },
      ],
    });

    // レスポンスのパース
    const content = response.content[0];
    if (content.type !== "text") {
      throw new Error("Unexpected response type from Arbiter");
    }

    const result = JSON.parse(content.text);

    return {
      shouldAccept: result.should_accept,
      chosenProposal: result.chosen_proposal_index !== null
        ? proposals[result.chosen_proposal_index]
        : null,
      reasoning: result.reasoning,
      riskLevel: result.risk_level,
    };
  }

  private buildJudgmentPrompt(
    proposals: ReviewProposal[],
    consensus: { level: ConsensusLevel; agreementScore: number }
  ): string {
    const proposalsText = proposals
      .map((p, i) => {
        return `
## Proposal ${i + 1} (${p.provider})
- Model: ${p.providerModel}
- Summary: ${p.summary}
- Reasoning: ${p.reasoning}
- Changed Lines: ${p.changedLines}
- Confidence: ${p.confidence}
- Risk Assessment:
  - Overall: ${p.riskAssessment.overall}
  - Breaking: ${p.riskAssessment.breaking}
  - Security: ${p.riskAssessment.security}
  - Performance: ${p.riskAssessment.performance}
- Unified Diff:
\`\`\`diff
${p.unifiedDiff}
\`\`\`
`;
      })
      .join("\n---\n");

    return ARBITER_PROMPTS.user
      .replace("{CONSENSUS_LEVEL}", consensus.level)
      .replace("{AGREEMENT_SCORE}", consensus.agreementScore.toFixed(2))
      .replace("{PROPOSALS}", proposalsText);
  }

  private createFullConsensusDecision(
    proposals: ReviewProposal[],
    consensus: any
  ): ArbiterDecision {
    // Full consensusの場合、最も信頼度の高い提案を選択
    const bestProposal = proposals.reduce((best, current) =>
      current.confidence > best.confidence ? current : best
    );

    const confidence = calculateConfidence(proposals, consensus, 0.1);

    return {
      accepted: true,
      chosenProposal: bestProposal,
      consensusLevel: "full",
      consensusAnalysis: {
        agreementScore: consensus.agreementScore,
        conflictPoints: [],
        commonChanges: consensus.commonChanges,
      },
      confidence: confidence.total,
      confidenceBreakdown: {
        proposalQuality: confidence.proposalQuality,
        consensusStrength: confidence.consensusStrength,
        riskLevel: confidence.riskLevel,
      },
      reasoning: "Full consensus achieved. All reviewers agree on changes.",
      recommendHumanReview: false,
      comparedProposals: proposals.length,
      arbiterModel: this.config.model,
    };
  }
}
```

---

## Consensus Algorithm実装例

### consensusAlgorithm.ts

```typescript
// src/tools/code-conductor/arbiter/consensusAlgorithm.ts

import { ReviewProposal, ConsensusLevel } from "../types";

interface ConsensusResult {
  level: ConsensusLevel;
  agreementScore: number;
  conflictPoints: string[];
  commonChanges: string[];
}

export function calculateConsensus(
  proposals: ReviewProposal[]
): ConsensusResult {
  if (proposals.length === 0) {
    return {
      level: "none",
      agreementScore: 0,
      conflictPoints: [],
      commonChanges: [],
    };
  }

  if (proposals.length === 1) {
    return {
      level: "full",
      agreementScore: 1.0,
      conflictPoints: [],
      commonChanges: extractChanges(proposals[0].unifiedDiff),
    };
  }

  // 2つの提案を比較
  const [proposalA, proposalB] = proposals;

  // 各提案の変更行を抽出
  const changesA = extractChanges(proposalA.unifiedDiff);
  const changesB = extractChanges(proposalB.unifiedDiff);

  // 共通変更と競合を分析
  const { common, conflicts } = analyzeChanges(changesA, changesB);

  // 一致度スコアの計算
  const totalChanges = changesA.length + changesB.length;
  const commonCount = common.length * 2; // 両方に存在するので2倍
  const agreementScore = totalChanges > 0 ? commonCount / totalChanges : 0;

  // Consensus levelの決定
  let level: ConsensusLevel;
  if (agreementScore >= 0.9) {
    level = "full";
  } else if (agreementScore >= 0.5) {
    level = "partial";
  } else {
    level = "none";
  }

  return {
    level,
    agreementScore,
    conflictPoints: conflicts,
    commonChanges: common,
  };
}

function extractChanges(unifiedDiff: string): string[] {
  const lines = unifiedDiff.split("\n");
  const changes: string[] = [];

  for (const line of lines) {
    if (line.startsWith("+") && !line.startsWith("+++")) {
      changes.push(line.substring(1).trim());
    } else if (line.startsWith("-") && !line.startsWith("---")) {
      changes.push(line.substring(1).trim());
    }
  }

  return changes;
}

function analyzeChanges(
  changesA: string[],
  changesB: string[]
): { common: string[]; conflicts: string[] } {
  const setA = new Set(changesA);
  const setB = new Set(changesB);

  const common: string[] = [];
  const conflicts: string[] = [];

  // 共通変更を検出
  for (const change of changesA) {
    if (setB.has(change)) {
      common.push(change);
    }
  }

  // 競合を検出（一方にしか存在しない変更）
  for (const change of changesA) {
    if (!setB.has(change)) {
      conflicts.push(`ALPHA only: ${change}`);
    }
  }

  for (const change of changesB) {
    if (!setA.has(change)) {
      conflicts.push(`BETA only: ${change}`);
    }
  }

  return { common, conflicts };
}
```

---

## Confidence Scoring実装例

### confidenceScoring.ts

```typescript
// src/tools/code-conductor/arbiter/confidenceScoring.ts

import { ReviewProposal } from "../types";

interface ConfidenceScore {
  total: number;
  proposalQuality: number;
  consensusStrength: number;
  riskLevel: number;
}

export function calculateConfidence(
  proposals: ReviewProposal[],
  consensus: { level: string; agreementScore: number },
  llmRiskLevel: number
): ConfidenceScore {
  // 1. 提案品質スコア（各提案の自己評価信頼度の平均）
  const proposalQuality =
    proposals.reduce((sum, p) => sum + p.confidence, 0) / proposals.length;

  // 2. コンセンサス強度（agreement scoreをそのまま使用）
  const consensusStrength = consensus.agreementScore;

  // 3. リスクレベル（提案のリスク評価とLLM判定の総合）
  const avgProposalRisk =
    proposals.reduce((sum, p) => sum + p.riskAssessment.overall, 0) /
    proposals.length;
  const combinedRisk = (avgProposalRisk + llmRiskLevel) / 2;
  const riskLevel = 1 - combinedRisk; // 反転（高リスク = 低スコア）

  // 4. 重み付け平均による総合スコア
  const total =
    proposalQuality * 0.4 + consensusStrength * 0.3 + riskLevel * 0.3;

  return {
    total: Math.max(0, Math.min(1, total)), // 0-1の範囲にクランプ
    proposalQuality,
    consensusStrength,
    riskLevel,
  };
}
```

---

## Guardrail実装例

### guardrail.ts の拡張

```typescript
// src/tools/code-conductor/guardrail/guardrail.ts

import { GuardrailConfig, GuardrailDecision } from "../types";
import * as minimatch from "minimatch";

export class Guardrail {
  private config: GuardrailConfig;

  constructor(config: GuardrailConfig) {
    this.config = config;
  }

  verify(filePath: string, unifiedDiff: string): GuardrailDecision {
    const reasons: string[] = [];
    const violations: string[] = [];
    let accepted = true;

    // 1. パスチェック
    if (!this.isPathAllowed(filePath)) {
      accepted = false;
      reasons.push(`Path not allowed: ${filePath}`);
      violations.push("PATH_DENIED");
    }

    // 2. 変更行数チェック
    const changedLines = this.countChangedLines(unifiedDiff);
    if (changedLines > this.config.maxChangedLines) {
      accepted = false;
      reasons.push(
        `Too many changed lines: ${changedLines} > ${this.config.maxChangedLines}`
      );
      violations.push("MAX_LINES_EXCEEDED");
    }

    // 3. 危険パターンチェック
    const dangerousPatterns = this.checkDangerousPatterns(
      filePath,
      unifiedDiff
    );
    if (dangerousPatterns.length > 0) {
      accepted = false;
      reasons.push(...dangerousPatterns);
      violations.push("DANGEROUS_PATTERN");
    }

    // 4. 安全な場合のメッセージ
    if (accepted) {
      reasons.push(`Safe to apply: ${changedLines} lines changed`);
    }

    return {
      accepted,
      reasons,
      changedLines,
      violations,
    };
  }

  private isPathAllowed(filePath: string): boolean {
    const { allowDirs, denyPaths, rejectIf } = this.config;

    // denyPathsとの照合
    for (const pattern of denyPaths) {
      if (minimatch(filePath, pattern)) {
        return false;
      }
    }

    // rejectIf.filePathEqualsとの完全一致チェック
    if (rejectIf.filePathEquals?.includes(filePath)) {
      return false;
    }

    // rejectIf.filePathMatchesとの正規表現チェック
    if (rejectIf.filePathMatches) {
      for (const pattern of rejectIf.filePathMatches) {
        if (new RegExp(pattern).test(filePath)) {
          return false;
        }
      }
    }

    // allowDirsとの照合
    for (const pattern of allowDirs) {
      if (minimatch(filePath, pattern)) {
        return true;
      }
    }

    return false;
  }

  private countChangedLines(unifiedDiff: string): number {
    const lines = unifiedDiff.split("\n");
    return lines.filter((line) => line.startsWith("+") || line.startsWith("-"))
      .length;
  }

  private checkDangerousPatterns(
    filePath: string,
    unifiedDiff: string
  ): string[] {
    const reasons: string[] = [];
    const { rejectIf } = this.config;

    if (!rejectIf.addedMatches) return reasons;

    // 追加された行を抽出
    const addedLines = unifiedDiff
      .split("\n")
      .filter((line) => line.startsWith("+") && !line.startsWith("+++"));

    // 危険パターンとの照合
    for (const pattern of rejectIf.addedMatches) {
      const regex = new RegExp(pattern);
      for (const line of addedLines) {
        if (regex.test(line)) {
          reasons.push(`Dangerous pattern detected: ${pattern} in "${line}"`);
        }
      }
    }

    return reasons;
  }
}
```

---

## Conductor実装例

### orchestrator.ts の並列化実装

```typescript
// src/tools/code-conductor/orchestrator.ts

import { glob } from "glob";
import { ReviewerAlpha } from "./reviewers/reviewerAlpha";
import { ReviewerBeta } from "./reviewers/reviewerBeta";
import { LLMArbiter } from "./arbiter/arbiter";
import { Guardrail } from "./guardrail/guardrail";
import { ConductorConfig, ConductorResult, ReviewProposal } from "./types";
import { readFile, writeFile } from "fs/promises";
import { applyUnifiedDiff } from "./utils/diffUtils";

export class Conductor {
  private config: ConductorConfig;
  private reviewerAlpha: ReviewerAlpha;
  private reviewerBeta: ReviewerBeta;
  private arbiter: LLMArbiter;
  private guardrail: Guardrail;

  constructor(config: ConductorConfig) {
    this.config = config;
    this.reviewerAlpha = new ReviewerAlpha(config.reviewers.alpha);
    this.reviewerBeta = new ReviewerBeta(config.reviewers.beta);
    this.arbiter = new LLMArbiter(config.arbiter);
    this.guardrail = new Guardrail(config.guards);
  }

  async run(): Promise<ConductorResult[]> {
    // 1. ファイルの収集
    const files = await this.collectFiles();
    console.log(`Found ${files.length} files to process`);

    // 2. 並列処理（concurrency制限付き）
    const results = await this.processFilesInBatches(files);

    return results;
  }

  private async collectFiles(): Promise<string[]> {
    const allFiles: string[] = [];

    for (const pattern of this.config.targetGlobs) {
      const files = await glob(pattern);
      allFiles.push(...files);
    }

    return [...new Set(allFiles)]; // 重複削除
  }

  private async processFilesInBatches(
    files: string[]
  ): Promise<ConductorResult[]> {
    const results: ConductorResult[] = [];
    const { concurrency } = this.config;

    // バッチに分割
    for (let i = 0; i < files.length; i += concurrency) {
      const batch = files.slice(i, i + concurrency);

      // 並列処理
      const batchResults = await Promise.allSettled(
        batch.map((file) => this.processFile(file))
      );

      // 結果の収集
      for (const result of batchResults) {
        if (result.status === "fulfilled") {
          results.push(result.value);
        } else {
          console.error("File processing failed:", result.reason);
          results.push({
            filePath: "unknown",
            status: "error",
            proposals: [],
            arbiterDecision: null,
            guardrailDecision: {
              accepted: false,
              reasons: [result.reason.message],
              changedLines: 0,
              violations: ["PROCESSING_ERROR"],
            },
            executionTime: 0,
            applied: false,
            error: result.reason.message,
          });
        }
      }
    }

    return results;
  }

  private async processFile(filePath: string): Promise<ConductorResult> {
    const startTime = Date.now();

    try {
      // 1. ファイル読み込み
      const content = await readFile(filePath, "utf-8");

      // 2. 並列レビュー実行
      const proposals = await this.getReviewProposals(filePath, content);

      // 3. 提案がない場合はスキップ
      if (proposals.length === 0) {
        return {
          filePath,
          status: "skipped",
          proposals: [],
          arbiterDecision: null,
          guardrailDecision: {
            accepted: false,
            reasons: ["No proposals generated"],
            changedLines: 0,
            violations: [],
          },
          executionTime: Date.now() - startTime,
          applied: false,
        };
      }

      // 4. Arbiter判定
      const arbiterDecision = await this.arbiter.judge(proposals);

      // 5. Guardrail検証
      const guardrailDecision = arbiterDecision.chosenProposal
        ? this.guardrail.verify(
            filePath,
            arbiterDecision.chosenProposal.unifiedDiff
          )
        : {
            accepted: false,
            reasons: ["No proposal chosen by Arbiter"],
            changedLines: 0,
            violations: [],
          };

      // 6. 適用（applyモードかつ全チェックパスの場合）
      let applied = false;
      if (
        this.config.mode === "apply" &&
        arbiterDecision.accepted &&
        guardrailDecision.accepted &&
        arbiterDecision.chosenProposal
      ) {
        await this.applyChanges(
          filePath,
          arbiterDecision.chosenProposal.unifiedDiff
        );
        applied = true;
      }

      return {
        filePath,
        status: "success",
        proposals,
        arbiterDecision,
        guardrailDecision,
        executionTime: Date.now() - startTime,
        applied,
      };
    } catch (error) {
      return {
        filePath,
        status: "error",
        proposals: [],
        arbiterDecision: null,
        guardrailDecision: {
          accepted: false,
          reasons: [error.message],
          changedLines: 0,
          violations: ["PROCESSING_ERROR"],
        },
        executionTime: Date.now() - startTime,
        applied: false,
        error: error.message,
      };
    }
  }

  private async getReviewProposals(
    filePath: string,
    content: string
  ): Promise<ReviewProposal[]> {
    // 並列レビュー実行
    const results = await Promise.allSettled([
      this.reviewerAlpha.review(filePath, content),
      this.reviewerBeta.review(filePath, content),
    ]);

    const proposals: ReviewProposal[] = [];

    for (const result of results) {
      if (result.status === "fulfilled") {
        proposals.push(result.value);
      } else {
        console.warn(`Reviewer failed: ${result.reason.message}`);
      }
    }

    return proposals;
  }

  private async applyChanges(
    filePath: string,
    unifiedDiff: string
  ): Promise<void> {
    const content = await readFile(filePath, "utf-8");
    const modifiedContent = applyUnifiedDiff(content, unifiedDiff);
    await writeFile(filePath, modifiedContent, "utf-8");
  }
}
```

---

## テストコード例

### arbiter.test.ts

```typescript
// src/tools/code-conductor/__tests__/arbiter.test.ts

import { describe, it, expect, beforeEach } from "@jest/globals";
import { LLMArbiter } from "../arbiter/arbiter";
import { ReviewProposal, ArbiterConfig } from "../types";

describe("LLMArbiter", () => {
  let arbiter: LLMArbiter;
  let config: ArbiterConfig;

  beforeEach(() => {
    config = {
      model: "claude-sonnet-4.5-20250929",
      apiKey: process.env.ANTHROPIC_API_KEY!,
      temperature: 0.2,
      maxTokens: 4096,
      confidenceThreshold: 0.7,
      consensusThresholds: {
        full: 0.9,
        partial: 0.5,
      },
    };
    arbiter = new LLMArbiter(config);
  });

  describe("judge", () => {
    it("should auto-accept with full consensus", async () => {
      const proposals: ReviewProposal[] = [
        createMockProposal("ALPHA", "function foo() { return 42; }"),
        createMockProposal("BETA", "function foo() { return 42; }"),
      ];

      const decision = await arbiter.judge(proposals);

      expect(decision.accepted).toBe(true);
      expect(decision.consensusLevel).toBe("full");
      expect(decision.confidence).toBeGreaterThan(0.8);
    });

    it("should request LLM judgment with partial consensus", async () => {
      const proposals: ReviewProposal[] = [
        createMockProposal("ALPHA", "function foo() { return 42; }"),
        createMockProposal("BETA", "function foo() { return 43; }"),
      ];

      const decision = await arbiter.judge(proposals);

      expect(decision.consensusLevel).toBe("partial");
      expect(decision.reasoning).toBeTruthy();
      expect(decision.comparedProposals).toBe(2);
    });

    it("should recommend human review with no consensus", async () => {
      const proposals: ReviewProposal[] = [
        createMockProposal(
          "ALPHA",
          "function foo() { console.log('alpha'); }"
        ),
        createMockProposal("BETA", "function bar() { console.log('beta'); }"),
      ];

      const decision = await arbiter.judge(proposals);

      expect(decision.consensusLevel).toBe("none");
      expect(decision.recommendHumanReview).toBe(true);
    });

    it("should reject if confidence below threshold", async () => {
      const proposals: ReviewProposal[] = [
        {
          ...createMockProposal("ALPHA", "risky change"),
          confidence: 0.3,
          riskAssessment: {
            overall: 0.9,
            breaking: 0.8,
            security: 0.9,
            performance: 0.5,
          },
        },
      ];

      const decision = await arbiter.judge(proposals);

      expect(decision.accepted).toBe(false);
      expect(decision.confidence).toBeLessThan(config.confidenceThreshold);
    });
  });
});

function createMockProposal(
  provider: "ALPHA" | "BETA",
  diffContent: string
): ReviewProposal {
  return {
    provider,
    providerModel: provider === "ALPHA" ? "claude-sonnet" : "gpt-4o",
    filePath: "test.ts",
    unifiedDiff: `--- test.ts\n+++ test.ts\n@@ -1,1 +1,1 @@\n-old\n+${diffContent}`,
    summary: "Test proposal",
    reasoning: "Test reasoning",
    changedLines: 2,
    confidence: 0.8,
    riskAssessment: {
      overall: 0.2,
      breaking: 0.1,
      security: 0.1,
      performance: 0.1,
    },
    generatedAt: new Date().toISOString(),
    executionTime: 1000,
  };
}
```

### consensusAlgorithm.test.ts

```typescript
// src/tools/code-conductor/__tests__/consensusAlgorithm.test.ts

import { describe, it, expect } from "@jest/globals";
import { calculateConsensus } from "../arbiter/consensusAlgorithm";
import { ReviewProposal } from "../types";

describe("calculateConsensus", () => {
  it("should return full consensus for identical proposals", () => {
    const proposals: ReviewProposal[] = [
      createProposal("ALPHA", "+function foo() { return 42; }"),
      createProposal("BETA", "+function foo() { return 42; }"),
    ];

    const result = calculateConsensus(proposals);

    expect(result.level).toBe("full");
    expect(result.agreementScore).toBeGreaterThan(0.9);
    expect(result.conflictPoints).toHaveLength(0);
  });

  it("should return partial consensus for similar proposals", () => {
    const proposals: ReviewProposal[] = [
      createProposal("ALPHA", "+function foo() { return 42; }\n+const x = 1;"),
      createProposal("BETA", "+function foo() { return 42; }\n+const y = 2;"),
    ];

    const result = calculateConsensus(proposals);

    expect(result.level).toBe("partial");
    expect(result.agreementScore).toBeGreaterThan(0.4);
    expect(result.agreementScore).toBeLessThan(0.9);
    expect(result.commonChanges.length).toBeGreaterThan(0);
  });

  it("should return no consensus for completely different proposals", () => {
    const proposals: ReviewProposal[] = [
      createProposal("ALPHA", "+function foo() { return 42; }"),
      createProposal("BETA", "+function bar() { return 'hello'; }"),
    ];

    const result = calculateConsensus(proposals);

    expect(result.level).toBe("none");
    expect(result.agreementScore).toBeLessThan(0.5);
    expect(result.conflictPoints.length).toBeGreaterThan(0);
  });
});

function createProposal(
  provider: "ALPHA" | "BETA",
  diffContent: string
): ReviewProposal {
  return {
    provider,
    providerModel: "test-model",
    filePath: "test.ts",
    unifiedDiff: `--- test.ts\n+++ test.ts\n@@ -1,1 +1,1 @@\n${diffContent}`,
    summary: "Test",
    reasoning: "Test",
    changedLines: diffContent.split("\n").length,
    confidence: 0.8,
    riskAssessment: {
      overall: 0.2,
      breaking: 0.1,
      security: 0.1,
      performance: 0.1,
    },
    generatedAt: new Date().toISOString(),
    executionTime: 1000,
  };
}
```

---

## 統合例

### bootstrap.ts - エントリーポイント

```typescript
// src/tools/code-conductor/bootstrap.ts

import { Conductor } from "./orchestrator";
import { ConductorConfig } from "./types";
import { loadConfig } from "./config";

async function main() {
  try {
    // 1. 設定のロード
    const config: ConductorConfig = loadConfig();

    console.log("🎼 Code Conductor starting...");
    console.log(`Mode: ${config.mode}`);
    console.log(`Concurrency: ${config.concurrency}`);
    console.log(`Target globs: ${config.targetGlobs.join(", ")}`);

    // 2. Conductorの初期化
    const conductor = new Conductor(config);

    // 3. 実行
    const results = await conductor.run();

    // 4. 結果サマリー
    const summary = {
      total: results.length,
      success: results.filter((r) => r.status === "success").length,
      error: results.filter((r) => r.status === "error").length,
      skipped: results.filter((r) => r.status === "skipped").length,
      applied: results.filter((r) => r.applied).length,
    };

    console.log("\n📊 Summary:");
    console.log(`  Total files: ${summary.total}`);
    console.log(`  Success: ${summary.success}`);
    console.log(`  Error: ${summary.error}`);
    console.log(`  Skipped: ${summary.skipped}`);
    console.log(`  Applied: ${summary.applied}`);

    // 5. 詳細結果の出力
    for (const result of results) {
      if (result.status === "success" && result.arbiterDecision) {
        console.log(`\n✅ ${result.filePath}`);
        console.log(`  Consensus: ${result.arbiterDecision.consensusLevel}`);
        console.log(
          `  Confidence: ${result.arbiterDecision.confidence.toFixed(2)}`
        );
        console.log(
          `  Accepted: ${result.arbiterDecision.accepted ? "Yes" : "No"}`
        );
        console.log(`  Applied: ${result.applied ? "Yes" : "No"}`);
      } else if (result.status === "error") {
        console.log(`\n❌ ${result.filePath}`);
        console.log(`  Error: ${result.error}`);
      }
    }

    process.exit(0);
  } catch (error) {
    console.error("Fatal error:", error);
    process.exit(1);
  }
}

main();
```

### KAIROS統合例

```typescript
// src/tools/code-conductor/integrations/kairosIntegration.ts

import { ConductorResult } from "../types";

export class KairosIntegration {
  async recordTask(result: ConductorResult): Promise<void> {
    // KAIROSタスク管理システムへの記録
    const task = {
      type: "code_review",
      file: result.filePath,
      status: result.status,
      proposals_count: result.proposals.length,
      consensus: result.arbiterDecision?.consensusLevel,
      confidence: result.arbiterDecision?.confidence,
      applied: result.applied,
      execution_time: result.executionTime,
      timestamp: new Date().toISOString(),
    };

    // KAIROSメモリへ保存
    await this.saveToKairosMemory(task);
  }

  private async saveToKairosMemory(task: any): Promise<void> {
    // 実装例: project_memory.jsonへの追記
    // 実際の実装ではKAIROS APIを使用
    console.log("KAIROS記録:", task);
  }
}
```

### PDCA統合例

```typescript
// src/tools/code-conductor/integrations/pdcaIntegration.ts

import { ConductorResult } from "../types";

export class PdcaIntegration {
  async recordMetrics(results: ConductorResult[]): Promise<void> {
    // 品質メトリクスの計算
    const metrics = {
      total_reviews: results.length,
      success_rate:
        results.filter((r) => r.status === "success").length / results.length,
      avg_confidence:
        results.reduce(
          (sum, r) => sum + (r.arbiterDecision?.confidence || 0),
          0
        ) / results.length,
      consensus_distribution: {
        full: results.filter(
          (r) => r.arbiterDecision?.consensusLevel === "full"
        ).length,
        partial: results.filter(
          (r) => r.arbiterDecision?.consensusLevel === "partial"
        ).length,
        none: results.filter(
          (r) => r.arbiterDecision?.consensusLevel === "none"
        ).length,
      },
      apply_rate: results.filter((r) => r.applied).length / results.length,
      timestamp: new Date().toISOString(),
    };

    // PDCAガーディアンへメトリクス送信
    await this.sendToPdca(metrics);
  }

  private async sendToPdca(metrics: any): Promise<void> {
    // 実装例: quality_metrics.jsonへの記録
    console.log("PDCA記録:", metrics);
  }
}
```

---

## まとめ

このコード例集では、Code Conductor V2.0の全コンポーネントについて実装例を提供しました。

### 主要コンポーネント

1. **Reviewer** - Anthropic Claude / OpenAI統合
2. **Arbiter** - LLMベース判定システム
3. **Consensus Algorithm** - 提案間の一致度分析
4. **Confidence Scoring** - 信頼度評価システム
5. **Guardrail** - 安全検証システム
6. **Conductor** - 並列処理オーケストレーション

### 実装のポイント

- **並列処理**: Promise.allSettledによる並列レビュー
- **エラーハンドリング**: 失敗時も処理を継続
- **段階的判定**: Consensus level に応じた処理
- **安全第一**: Guardrailによる多段階チェック
- **統合性**: KAIROS/PDCA/Sessionとの連携

この実装により、Code Conductorは**実用的なAI協調コードレビューシステム**として機能します。

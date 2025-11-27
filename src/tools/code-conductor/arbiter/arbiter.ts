import Anthropic from "@anthropic-ai/sdk";
import {
  ArbiterConfig,
  ArbiterDecision,
  ReviewProposal,
  ConsensusLevel,
} from "../types";
import { calculateConsensus, ConsensusResult } from "./consensusAlgorithm";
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
        llmJudgment.shouldAccept &&
        confidence.total >= this.config.confidenceThreshold,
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
        llmJudgment.recommendHumanReview ||
        consensus.level === "none" ||
        confidence.total < 0.7,
      comparedProposals: proposals.length,
      arbiterModel: this.config.model,
    };

    return decision;
  }

  private async llmJudge(
    proposals: ReviewProposal[],
    consensus: ConsensusResult
  ): Promise<{
    shouldAccept: boolean;
    chosenProposal: ReviewProposal | null;
    reasoning: string;
    riskLevel: number;
    recommendHumanReview: boolean;
  }> {
    // プロンプトの構築
    const prompt = this.buildJudgmentPrompt(proposals, consensus);

    try {
      // Claude APIの呼び出し
      const response = await this.client.messages.create(
        {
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
        },
        {
          timeout: 60000, // Arbiterは重要なので長めのタイムアウト
        }
      );

      // レスポンスのパース
      const content = response.content[0];
      if (content.type !== "text") {
        throw new Error("Unexpected response type from Arbiter");
      }

      const result = JSON.parse(content.text);

      // バリデーション
      if (typeof result.should_accept !== "boolean") {
        throw new Error("Missing or invalid 'should_accept' in response");
      }
      if (
        result.chosen_proposal_index !== null &&
        typeof result.chosen_proposal_index !== "number"
      ) {
        throw new Error("Invalid 'chosen_proposal_index' in response");
      }
      if (!result.reasoning) {
        throw new Error("Missing 'reasoning' in response");
      }
      if (typeof result.risk_level !== "number") {
        throw new Error("Missing or invalid 'risk_level' in response");
      }

      return {
        shouldAccept: result.should_accept,
        chosenProposal:
          result.chosen_proposal_index !== null &&
          result.chosen_proposal_index >= 0 &&
          result.chosen_proposal_index < proposals.length
            ? proposals[result.chosen_proposal_index]
            : null,
        reasoning: result.reasoning,
        riskLevel: Math.max(0, Math.min(1, result.risk_level)),
        recommendHumanReview: result.recommend_human_review || false,
      };
    } catch (error) {
      if (error instanceof Error) {
        throw new Error(`Arbiter judgment failed: ${error.message}`);
      }
      throw error;
    }
  }

  private buildJudgmentPrompt(
    proposals: ReviewProposal[],
    consensus: ConsensusResult
  ): string {
    const proposalsText = proposals
      .map((p, i) => {
        return `
## Proposal ${i + 1} (${p.provider})
- **Model**: ${p.providerModel}
- **Summary**: ${p.summary}
- **Reasoning**: ${p.reasoning}
- **Changed Lines**: ${p.changedLines}
- **Confidence**: ${p.confidence.toFixed(2)}
- **Risk Assessment**:
  - Overall: ${p.riskAssessment.overall.toFixed(2)}
  - Breaking: ${p.riskAssessment.breaking.toFixed(2)}
  - Security: ${p.riskAssessment.security.toFixed(2)}
  - Performance: ${p.riskAssessment.performance.toFixed(2)}

**Unified Diff**:
\`\`\`diff
${p.unifiedDiff.split("\n").slice(0, 50).join("\n")}
${p.unifiedDiff.split("\n").length > 50 ? "\n... (truncated)" : ""}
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
    consensus: ConsensusResult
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
      reasoning:
        "Full consensus achieved between reviewers. All proposals agree on the changes. Automatically accepting the highest-confidence proposal.",
      recommendHumanReview: false,
      comparedProposals: proposals.length,
      arbiterModel: this.config.model,
    };
  }
}

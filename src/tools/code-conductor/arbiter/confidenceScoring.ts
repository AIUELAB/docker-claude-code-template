import { ReviewProposal } from "../types";
import { ConsensusResult } from "./consensusAlgorithm";

export interface ConfidenceScore {
  total: number;
  proposalQuality: number;
  consensusStrength: number;
  riskLevel: number;
}

/**
 * 総合信頼度スコアを計算
 */
export function calculateConfidence(
  proposals: ReviewProposal[],
  consensus: ConsensusResult,
  llmRiskLevel: number
): ConfidenceScore {
  // 1. 提案品質スコア（各提案の自己評価信頼度の平均）
  const proposalQuality = calculateProposalQuality(proposals);

  // 2. コンセンサス強度（agreement scoreをそのまま使用）
  const consensusStrength = consensus.agreementScore;

  // 3. リスクレベル（提案のリスク評価とLLM判定の総合）
  const avgProposalRisk = calculateAverageRisk(proposals);
  const combinedRisk = (avgProposalRisk + llmRiskLevel) / 2;
  const riskLevel = 1 - combinedRisk; // 反転（高リスク = 低スコア）

  // 4. 重み付け平均による総合スコア
  // 提案品質: 40%, コンセンサス: 30%, リスク: 30%
  const total =
    proposalQuality * 0.4 + consensusStrength * 0.3 + riskLevel * 0.3;

  return {
    total: clamp(total, 0, 1),
    proposalQuality: clamp(proposalQuality, 0, 1),
    consensusStrength: clamp(consensusStrength, 0, 1),
    riskLevel: clamp(riskLevel, 0, 1),
  };
}

/**
 * 提案品質スコアを計算
 */
function calculateProposalQuality(proposals: ReviewProposal[]): number {
  if (proposals.length === 0) {
    return 0;
  }

  // 各提案の信頼度の加重平均
  let totalConfidence = 0;
  let totalWeight = 0;

  for (const proposal of proposals) {
    // 変更行数が少ないほど重みを高く（小規模な変更の方が信頼できる）
    const weight = 1 / (1 + Math.log(proposal.changedLines + 1));
    totalConfidence += proposal.confidence * weight;
    totalWeight += weight;
  }

  return totalWeight > 0 ? totalConfidence / totalWeight : 0;
}

/**
 * 平均リスクスコアを計算
 */
function calculateAverageRisk(proposals: ReviewProposal[]): number {
  if (proposals.length === 0) {
    return 0;
  }

  const totalRisk = proposals.reduce(
    (sum, p) => sum + p.riskAssessment.overall,
    0
  );

  return totalRisk / proposals.length;
}

/**
 * 値を指定範囲にクランプ
 */
function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

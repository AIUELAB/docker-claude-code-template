import { describe, it, expect } from "@jest/globals";
import { calculateConfidence } from "../../arbiter/confidenceScoring";
import { ReviewProposal } from "../../types";
import { ConsensusResult } from "../../arbiter/consensusAlgorithm";

describe("confidenceScoring", () => {
  describe("calculateConfidence", () => {
    it("should calculate high confidence for high-quality proposals with full consensus", () => {
      const proposals: ReviewProposal[] = [
        createProposal(0.9, 0.1, 10),
        createProposal(0.85, 0.15, 12),
      ];

      const consensus: ConsensusResult = {
        level: "full",
        agreementScore: 0.95,
        conflictPoints: [],
        commonChanges: ["change1", "change2"],
      };

      const confidence = calculateConfidence(proposals, consensus, 0.1);

      expect(confidence.total).toBeGreaterThan(0.7);
      expect(confidence.proposalQuality).toBeGreaterThan(0.8);
      expect(confidence.consensusStrength).toBe(0.95);
      expect(confidence.riskLevel).toBeGreaterThan(0.8);
    });

    it("should calculate low confidence for low-quality proposals", () => {
      const proposals: ReviewProposal[] = [
        createProposal(0.3, 0.8, 100),
        createProposal(0.4, 0.7, 90),
      ];

      const consensus: ConsensusResult = {
        level: "partial",
        agreementScore: 0.6,
        conflictPoints: ["conflict1"],
        commonChanges: ["change1"],
      };

      const confidence = calculateConfidence(proposals, consensus, 0.6);

      expect(confidence.total).toBeLessThan(0.6);
      expect(confidence.riskLevel).toBeLessThan(0.5);
    });

    it("should calculate medium confidence for partial consensus", () => {
      const proposals: ReviewProposal[] = [
        createProposal(0.75, 0.3, 20),
        createProposal(0.7, 0.25, 25),
      ];

      const consensus: ConsensusResult = {
        level: "partial",
        agreementScore: 0.65,
        conflictPoints: ["minor conflict"],
        commonChanges: ["common1", "common2"],
      };

      const confidence = calculateConfidence(proposals, consensus, 0.3);

      expect(confidence.total).toBeGreaterThan(0.5);
      expect(confidence.total).toBeLessThan(0.8);
      expect(confidence.consensusStrength).toBe(0.65);
    });

    it("should weight smaller changes more heavily", () => {
      const smallChange = createProposal(0.8, 0.2, 5);
      const largeChange = createProposal(0.8, 0.2, 100);

      const consensus: ConsensusResult = {
        level: "full",
        agreementScore: 0.9,
        conflictPoints: [],
        commonChanges: [],
      };

      const confidenceSmall = calculateConfidence(
        [smallChange],
        consensus,
        0.2
      );
      const confidenceLarge = calculateConfidence(
        [largeChange],
        consensus,
        0.2
      );

      // 小規模変更の方が提案品質が高く評価される
      expect(confidenceSmall.proposalQuality).toBeGreaterThanOrEqual(
        confidenceLarge.proposalQuality
      );
    });

    it("should keep all scores within 0-1 range", () => {
      const proposals: ReviewProposal[] = [
        createProposal(1.5, -0.5, 1000), // 異常値
      ];

      const consensus: ConsensusResult = {
        level: "none",
        agreementScore: 1.5, // 異常値
        conflictPoints: [],
        commonChanges: [],
      };

      const confidence = calculateConfidence(proposals, consensus, 2.0);

      expect(confidence.total).toBeGreaterThanOrEqual(0);
      expect(confidence.total).toBeLessThanOrEqual(1);
      expect(confidence.proposalQuality).toBeGreaterThanOrEqual(0);
      expect(confidence.proposalQuality).toBeLessThanOrEqual(1);
      expect(confidence.consensusStrength).toBeGreaterThanOrEqual(0);
      expect(confidence.consensusStrength).toBeLessThanOrEqual(1);
      expect(confidence.riskLevel).toBeGreaterThanOrEqual(0);
      expect(confidence.riskLevel).toBeLessThanOrEqual(1);
    });

    it("should handle empty proposals", () => {
      const consensus: ConsensusResult = {
        level: "none",
        agreementScore: 0,
        conflictPoints: [],
        commonChanges: [],
      };

      const confidence = calculateConfidence([], consensus, 0);

      // 提案がない場合、consensusStrengthとriskLevelのみが考慮される
      // 0.4 * 0 (proposalQuality) + 0.3 * 0 (consensusStrength) + 0.3 * 1 (riskLevel) = 0.3
      expect(confidence.total).toBeCloseTo(0.3, 1);
      expect(confidence.proposalQuality).toBe(0);
    });
  });
});

function createProposal(
  confidence: number,
  riskOverall: number,
  changedLines: number
): ReviewProposal {
  return {
    provider: "ALPHA",
    providerModel: "test-model",
    filePath: "test.ts",
    unifiedDiff: "test diff",
    summary: "Test",
    reasoning: "Test",
    changedLines,
    confidence,
    riskAssessment: {
      overall: riskOverall,
      breaking: riskOverall * 0.5,
      security: riskOverall * 0.3,
      performance: riskOverall * 0.2,
    },
    generatedAt: new Date().toISOString(),
    executionTime: 1000,
  };
}

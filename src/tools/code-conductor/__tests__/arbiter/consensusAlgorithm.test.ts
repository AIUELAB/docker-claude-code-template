import { describe, it, expect } from "@jest/globals";
import { calculateConsensus } from "../../arbiter/consensusAlgorithm";
import { ReviewProposal } from "../../types";

describe("consensusAlgorithm", () => {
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
        createProposal(
          "ALPHA",
          "+function foo() { return 42; }\n+const x = 1;"
        ),
        createProposal(
          "BETA",
          "+function foo() { return 42; }\n+const y = 2;"
        ),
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

    it("should handle single proposal", () => {
      const proposals: ReviewProposal[] = [
        createProposal("ALPHA", "+function foo() { return 42; }"),
      ];

      const result = calculateConsensus(proposals);

      expect(result.level).toBe("full");
      expect(result.agreementScore).toBe(1.0);
      expect(result.conflictPoints).toHaveLength(0);
    });

    it("should handle empty proposals", () => {
      const result = calculateConsensus([]);

      expect(result.level).toBe("none");
      expect(result.agreementScore).toBe(0);
      expect(result.conflictPoints).toHaveLength(0);
      expect(result.commonChanges).toHaveLength(0);
    });

    it("should detect similar changes with whitespace differences", () => {
      const proposals: ReviewProposal[] = [
        createProposal("ALPHA", "+function foo(){return 42;}"),
        createProposal("BETA", "+function foo() { return 42; }"),
      ];

      const result = calculateConsensus(proposals);

      expect(result.level).toBe("full");
      expect(result.agreementScore).toBeGreaterThan(0.8);
    });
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
    summary: "Test proposal",
    reasoning: "Test reasoning",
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

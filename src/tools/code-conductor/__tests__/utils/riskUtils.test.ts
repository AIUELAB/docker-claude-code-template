import { describe, it, expect } from "@jest/globals";
import { calculateRiskScore } from "../../utils/riskUtils";
import { generateUnifiedDiff } from "../../utils/diffUtils";

describe("riskUtils", () => {
  describe("calculateRiskScore", () => {
    it("should detect low risk for simple changes", () => {
      const original = "const x = 1;";
      const modified = "const x = 2;";
      const diff = generateUnifiedDiff("test.js", original, modified);

      const risk = calculateRiskScore(diff, "test.js");

      expect(risk.overall).toBeLessThan(0.3);
    });

    it("should detect high security risk for eval usage", () => {
      const original = "const x = 1;";
      const modified = "const x = 1;\neval(userInput);";
      const diff = generateUnifiedDiff("test.js", original, modified);

      const risk = calculateRiskScore(diff, "test.js");

      expect(risk.security).toBeGreaterThan(0.2);
    });

    it("should detect breaking change risk for API files", () => {
      const original = "export function foo() { return 42; }";
      const modified = "export function bar() { return 43; }";
      const diff = generateUnifiedDiff("api/index.ts", original, modified);

      const risk = calculateRiskScore(diff, "api/index.ts");

      expect(risk.breaking).toBeGreaterThan(0.3);
    });

    it("should detect performance risk for nested loops", () => {
      const original = "const x = 1;";
      const modified = "for (let i = 0; i < n; i++) {\n  for (let j = 0; j < m; j++) {}\n}";
      const diff = generateUnifiedDiff("test.js", original, modified);

      const risk = calculateRiskScore(diff, "test.js");

      expect(risk.performance).toBeGreaterThan(0.2);
    });

    it("should detect hardcoded credentials", () => {
      const original = "const config = {};";
      const modified = 'const password = "secret123";';
      const diff = generateUnifiedDiff("config.js", original, modified);

      const risk = calculateRiskScore(diff, "config.js");

      expect(risk.security).toBeGreaterThan(0.3);
    });

    it("should keep risk scores within 0-1 range", () => {
      const original = "const x = 1;";
      const modified = 'eval(userInput); password = "secret"; for(;;) { for(;;) {} }';
      const diff = generateUnifiedDiff("test.js", original, modified);

      const risk = calculateRiskScore(diff, "test.js");

      expect(risk.overall).toBeGreaterThanOrEqual(0);
      expect(risk.overall).toBeLessThanOrEqual(1);
      expect(risk.breaking).toBeGreaterThanOrEqual(0);
      expect(risk.breaking).toBeLessThanOrEqual(1);
      expect(risk.security).toBeGreaterThanOrEqual(0);
      expect(risk.security).toBeLessThanOrEqual(1);
      expect(risk.performance).toBeGreaterThanOrEqual(0);
      expect(risk.performance).toBeLessThanOrEqual(1);
    });
  });
});

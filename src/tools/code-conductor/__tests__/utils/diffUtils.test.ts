import { describe, it, expect } from "@jest/globals";
import {
  generateUnifiedDiff,
  applyUnifiedDiff,
  countChangedLines,
  extractAddedLines,
  extractRemovedLines,
  isEmptyDiff,
} from "../../utils/diffUtils";

describe("diffUtils", () => {
  describe("generateUnifiedDiff", () => {
    it("should generate unified diff for simple changes", () => {
      const original = "function foo() {\n  return 42;\n}";
      const modified = "function foo() {\n  return 43;\n}";

      const diff = generateUnifiedDiff("test.js", original, modified);

      expect(diff).toContain("--- test.js");
      expect(diff).toContain("+++ test.js");
      expect(diff).toContain("-  return 42;");
      expect(diff).toContain("+  return 43;");
    });

    it("should generate empty diff for identical content", () => {
      const content = "function foo() {\n  return 42;\n}";

      const diff = generateUnifiedDiff("test.js", content, content);

      expect(isEmptyDiff(diff)).toBe(true);
    });
  });

  describe("applyUnifiedDiff", () => {
    it("should apply unified diff correctly", () => {
      const original = "function foo() {\n  return 42;\n}";
      const modified = "function foo() {\n  return 43;\n}";

      const diff = generateUnifiedDiff("test.js", original, modified);
      const result = applyUnifiedDiff(original, diff);

      expect(result).toBe(modified);
    });

    it("should handle malformed diff gracefully", () => {
      const original = "function foo() {\n  return 42;\n}";
      // 正しい形式のdiffだが適用できないケース
      const badDiff = `--- test.js
+++ test.js
@@ -10,3 +10,3 @@
-nonexistent line
+new line`;

      // diffライブラリはパッチが適用できない場合にfalseを返す
      expect(() => applyUnifiedDiff(original, badDiff)).toThrow();
    });
  });

  describe("countChangedLines", () => {
    it("should count added and removed lines", () => {
      const original = "line1\nline2\nline3";
      const modified = "line1\nline2_modified\nline4";

      const diff = generateUnifiedDiff("test.txt", original, modified);
      const count = countChangedLines(diff);

      expect(count).toBeGreaterThan(0);
    });

    it("should return 0 for empty diff", () => {
      const content = "unchanged content";
      const diff = generateUnifiedDiff("test.txt", content, content);

      expect(countChangedLines(diff)).toBe(0);
    });
  });

  describe("extractAddedLines", () => {
    it("should extract only added lines", () => {
      const original = "line1\nline2";
      const modified = "line1\nline2\nline3";

      const diff = generateUnifiedDiff("test.txt", original, modified);
      const added = extractAddedLines(diff);

      expect(added.length).toBeGreaterThan(0);
      expect(added.some((line) => line.includes("line3"))).toBe(true);
    });
  });

  describe("extractRemovedLines", () => {
    it("should extract only removed lines", () => {
      const original = "line1\nline2\nline3";
      const modified = "line1\nline3";

      const diff = generateUnifiedDiff("test.txt", original, modified);
      const removed = extractRemovedLines(diff);

      expect(removed.length).toBeGreaterThan(0);
      expect(removed.some((line) => line.includes("line2"))).toBe(true);
    });
  });

  describe("isEmptyDiff", () => {
    it("should return true for no changes", () => {
      const content = "unchanged";
      const diff = generateUnifiedDiff("test.txt", content, content);

      expect(isEmptyDiff(diff)).toBe(true);
    });

    it("should return false for changes", () => {
      const original = "old";
      const modified = "new";
      const diff = generateUnifiedDiff("test.txt", original, modified);

      expect(isEmptyDiff(diff)).toBe(false);
    });
  });
});

import * as minimatch from "minimatch";
import { GuardrailConfig, GuardrailDecision } from "../types";
import { countChangedLines } from "../utils/diffUtils";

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
    const changedLines = countChangedLines(unifiedDiff);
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
      if (minimatch.minimatch(filePath, pattern)) {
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
      if (minimatch.minimatch(filePath, pattern)) {
        return true;
      }
    }

    return false;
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
          const preview = line.substring(0, 80);
          reasons.push(`Dangerous pattern detected: ${pattern} in "${preview}"`);
          break; // 同じパターンで複数回報告しない
        }
      }
    }

    return reasons;
  }
}

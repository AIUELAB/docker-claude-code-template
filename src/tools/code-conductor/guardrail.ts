import { GuardrailConfig, GuardrailDecision } from "./types";

function globToRegex(glob: string): RegExp {
  // 非常に単純化したglob→regex（** と * のみ対応）
  const escaped = glob
    .replace(/[.+^${}()|\[\]\\]/g, "\\$&")
    .replace(/\*\*\//g, "(?:.*/)?")
    .replace(/\*\*/g, ".*")
    .replace(/\*/g, "[^/]*");
  return new RegExp(`^${escaped}$`);
}

function pathMatchesAny(filePath: string, globs: string[]): boolean {
  return globs.some((g) => globToRegex(g).test(filePath));
}

function countChangedLines(unifiedDiff: string): number {
  const lines = unifiedDiff.split(/\r?\n/);
  let count = 0;
  for (const line of lines) {
    if (line.startsWith("+++") || line.startsWith("---")) continue;
    if (line.startsWith("+")) count += 1;
    else if (line.startsWith("-")) count += 1;
  }
  return count;
}

function checkAddedMatches(unifiedDiff: string, patterns: string[]): string[] {
  const reasons: string[] = [];
  const regexes = patterns.map((p) => new RegExp(p));
  const lines = unifiedDiff.split(/\r?\n/);
  for (const line of lines) {
    if (!line.startsWith("+")) continue;
    for (const r of regexes) {
      if (r.test(line)) {
        reasons.push(`追加行に危険パターン検出: ${r}`);
      }
    }
  }
  return reasons;
}

export function guardUnifiedDiff(
  filePath: string,
  unifiedDiff: string,
  config: GuardrailConfig
): GuardrailDecision {
  const reasons: string[] = [];

  // パス許可/禁止
  const allowed = pathMatchesAny(filePath, config.allowDirs);
  if (!allowed) reasons.push(`許可対象外のパス: ${filePath}`);
  if (pathMatchesAny(filePath, config.denyPaths)) reasons.push(`禁止パスに一致: ${filePath}`);

  // 危険パターン
  if (config.rejectIf.filePathEquals?.includes(filePath)) {
    reasons.push(`禁止ファイルの直接編集: ${filePath}`);
  }
  for (const p of config.rejectIf.filePathMatches ?? []) {
    if (new RegExp(p).test(filePath)) reasons.push(`禁止パターンに一致するファイル: ${p}`);
  }
  reasons.push(
    ...checkAddedMatches(unifiedDiff, config.rejectIf.addedMatches ?? [])
  );

  const changedLines = countChangedLines(unifiedDiff);
  if (changedLines > config.maxChangedLines) {
    reasons.push(`変更行数超過: ${changedLines} > ${config.maxChangedLines}`);
  }

  return {
    accepted: reasons.length === 0,
    reasons,
    changedLines,
  };
}



import * as Diff from "diff";

/**
 * Unified Diff形式を生成
 */
export function generateUnifiedDiff(
  filePath: string,
  originalContent: string,
  modifiedContent: string
): string {
  const patch = Diff.createPatch(
    filePath,
    originalContent,
    modifiedContent,
    "original",
    "modified"
  );

  return patch;
}

/**
 * Unified Diffを適用
 */
export function applyUnifiedDiff(
  originalContent: string,
  unifiedDiff: string
): string {
  const result = Diff.applyPatch(originalContent, unifiedDiff);

  if (result === false) {
    throw new Error("Failed to apply unified diff");
  }

  return result;
}

/**
 * 変更行数をカウント
 */
export function countChangedLines(unifiedDiff: string): number {
  const lines = unifiedDiff.split("\n");
  let count = 0;

  for (const line of lines) {
    if (line.startsWith("+") && !line.startsWith("+++")) {
      count++;
    } else if (line.startsWith("-") && !line.startsWith("---")) {
      count++;
    }
  }

  return count;
}

/**
 * 追加された行を抽出
 */
export function extractAddedLines(unifiedDiff: string): string[] {
  const lines = unifiedDiff.split("\n");
  const added: string[] = [];

  for (const line of lines) {
    if (line.startsWith("+") && !line.startsWith("+++")) {
      added.push(line.substring(1));
    }
  }

  return added;
}

/**
 * 削除された行を抽出
 */
export function extractRemovedLines(unifiedDiff: string): string[] {
  const lines = unifiedDiff.split("\n");
  const removed: string[] = [];

  for (const line of lines) {
    if (line.startsWith("-") && !line.startsWith("---")) {
      removed.push(line.substring(1));
    }
  }

  return removed;
}

/**
 * 変更が空かどうかをチェック
 */
export function isEmptyDiff(unifiedDiff: string): boolean {
  const changedLines = countChangedLines(unifiedDiff);
  return changedLines === 0;
}

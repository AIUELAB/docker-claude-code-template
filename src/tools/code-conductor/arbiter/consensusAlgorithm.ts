import { ReviewProposal, ConsensusLevel } from "../types";

export interface ConsensusResult {
  level: ConsensusLevel;
  agreementScore: number;
  conflictPoints: string[];
  commonChanges: string[];
}

/**
 * 複数の提案間のコンセンサスを計算
 */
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

  // 全提案の変更を抽出
  const allChanges = proposals.map((p) => ({
    provider: p.provider,
    changes: extractChanges(p.unifiedDiff),
  }));

  // 3つ以上の提案の場合
  if (proposals.length >= 3) {
    return analyzeMultipleProposals(allChanges);
  }

  // 2つの提案を比較（既存のロジック）
  const [proposalA, proposalB] = proposals;
  const changesA = allChanges[0].changes;
  const changesB = allChanges[1].changes;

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

/**
 * 3つ以上の提案を分析（多数決ベース）
 */
function analyzeMultipleProposals(
  allChanges: Array<{ provider: string; changes: string[] }>
): ConsensusResult {
  // 全変更を収集
  const allUniqueChanges = new Set<string>();
  for (const { changes } of allChanges) {
    changes.forEach((c) => allUniqueChanges.add(c));
  }

  // 各変更が何人のレビューワーに支持されているかをカウント
  const changeSupport = new Map<string, number>();
  for (const change of allUniqueChanges) {
    let supportCount = 0;
    for (const { changes } of allChanges) {
      if (changes.includes(change)) {
        supportCount++;
      }
    }
    changeSupport.set(change, supportCount);
  }

  // 多数決による共通変更（2人以上が支持）
  const commonChanges: string[] = [];
  const conflictPoints: string[] = [];

  for (const [change, supportCount] of changeSupport.entries()) {
    if (supportCount >= 2) {
      // 2人以上が支持
      commonChanges.push(change);
    } else {
      // 1人だけが提案（競合）
      const supporter = allChanges.find((ac) =>
        ac.changes.includes(change)
      )?.provider;
      conflictPoints.push(`${supporter} only: ${change.substring(0, 80)}`);
    }
  }

  // 一致度スコアの計算
  const totalChanges = Array.from(allUniqueChanges).length;
  const agreementScore =
    totalChanges > 0 ? commonChanges.length / totalChanges : 0;

  // Consensus levelの決定
  let level: ConsensusLevel;
  if (agreementScore >= 0.8) {
    level = "full"; // 80%以上の合意
  } else if (agreementScore >= 0.5) {
    level = "partial"; // 50-80%の合意
  } else {
    level = "none"; // 50%未満の合意
  }

  return {
    level,
    agreementScore,
    conflictPoints,
    commonChanges,
  };
}

/**
 * Unified Diffから変更内容を抽出
 */
function extractChanges(unifiedDiff: string): string[] {
  const lines = unifiedDiff.split("\n");
  const changes: string[] = [];

  for (const line of lines) {
    // 追加行（+で始まる、ただし+++は除外）
    if (line.startsWith("+") && !line.startsWith("+++")) {
      changes.push(line.substring(1).trim());
    }
    // 削除行（-で始まる、ただし---は除外）
    else if (line.startsWith("-") && !line.startsWith("---")) {
      changes.push(line.substring(1).trim());
    }
  }

  return changes;
}

/**
 * 2つの変更セットを比較して共通点と競合を特定
 */
function analyzeChanges(
  changesA: string[],
  changesB: string[]
): { common: string[]; conflicts: string[] } {
  const setA = new Set(changesA);
  const setB = new Set(changesB);

  const common: string[] = [];
  const conflicts: string[] = [];

  // 共通変更を検出（完全一致）
  for (const change of changesA) {
    if (setB.has(change)) {
      common.push(change);
    }
  }

  // 部分一致も考慮（類似度チェック）
  for (const changeA of changesA) {
    if (!setB.has(changeA)) {
      // 完全一致しない場合、類似変更を探す
      let foundSimilar = false;
      for (const changeB of changesB) {
        if (isSimilar(changeA, changeB)) {
          common.push(changeA);
          foundSimilar = true;
          break;
        }
      }

      if (!foundSimilar) {
        conflicts.push(`ALPHA only: ${changeA.substring(0, 80)}`);
      }
    }
  }

  // BETA固有の変更を競合として記録
  for (const changeB of changesB) {
    if (!setA.has(changeB)) {
      let foundSimilar = false;
      for (const changeA of changesA) {
        if (isSimilar(changeA, changeB)) {
          foundSimilar = true;
          break;
        }
      }

      if (!foundSimilar) {
        conflicts.push(`BETA only: ${changeB.substring(0, 80)}`);
      }
    }
  }

  return { common, conflicts };
}

/**
 * 2つの変更が類似しているかをチェック
 */
function isSimilar(changeA: string, changeB: string): boolean {
  // 空白を除去して比較
  const normalizedA = changeA.replace(/\s+/g, "");
  const normalizedB = changeB.replace(/\s+/g, "");

  // 完全一致
  if (normalizedA === normalizedB) {
    return true;
  }

  // 短すぎる場合は類似判定しない
  if (normalizedA.length < 10 || normalizedB.length < 10) {
    return false;
  }

  // レーベンシュタイン距離ベースの類似度
  const similarity = calculateSimilarity(normalizedA, normalizedB);
  return similarity > 0.8; // 80%以上の類似度
}

/**
 * 2つの文字列の類似度を計算（0-1）
 */
function calculateSimilarity(str1: string, str2: string): number {
  const longer = str1.length > str2.length ? str1 : str2;
  const shorter = str1.length > str2.length ? str2 : str1;

  if (longer.length === 0) {
    return 1.0;
  }

  const distance = levenshteinDistance(longer, shorter);
  return (longer.length - distance) / longer.length;
}

/**
 * レーベンシュタイン距離を計算
 */
function levenshteinDistance(str1: string, str2: string): number {
  const matrix: number[][] = [];

  for (let i = 0; i <= str2.length; i++) {
    matrix[i] = [i];
  }

  for (let j = 0; j <= str1.length; j++) {
    matrix[0][j] = j;
  }

  for (let i = 1; i <= str2.length; i++) {
    for (let j = 1; j <= str1.length; j++) {
      if (str2.charAt(i - 1) === str1.charAt(j - 1)) {
        matrix[i][j] = matrix[i - 1][j - 1];
      } else {
        matrix[i][j] = Math.min(
          matrix[i - 1][j - 1] + 1, // substitution
          matrix[i][j - 1] + 1, // insertion
          matrix[i - 1][j] + 1 // deletion
        );
      }
    }
  }

  return matrix[str2.length][str1.length];
}

import { extractAddedLines, extractRemovedLines } from "./diffUtils";

interface RiskAssessment {
  overall: number;
  breaking: number;
  security: number;
  performance: number;
}

/**
 * コード変更のリスクスコアを計算
 */
export function calculateRiskScore(
  unifiedDiff: string,
  filePath: string
): RiskAssessment {
  const addedLines = extractAddedLines(unifiedDiff);
  const removedLines = extractRemovedLines(unifiedDiff);

  // 各カテゴリのリスクスコアを計算
  const breaking = calculateBreakingRisk(addedLines, removedLines, filePath);
  const security = calculateSecurityRisk(addedLines);
  const performance = calculatePerformanceRisk(addedLines);

  // 総合リスクスコア（重み付け平均）
  const overall = breaking * 0.4 + security * 0.4 + performance * 0.2;

  return {
    overall: Math.max(0, Math.min(1, overall)),
    breaking: Math.max(0, Math.min(1, breaking)),
    security: Math.max(0, Math.min(1, security)),
    performance: Math.max(0, Math.min(1, performance)),
  };
}

/**
 * Breaking changeのリスク評価
 */
function calculateBreakingRisk(
  addedLines: string[],
  removedLines: string[],
  filePath: string
): number {
  let riskScore = 0;

  // 公開APIファイルの変更
  if (
    filePath.includes("index.ts") ||
    filePath.includes("index.js") ||
    filePath.includes("/api/")
  ) {
    riskScore += 0.3;
  }

  // 関数シグネチャの変更
  for (const line of removedLines) {
    if (
      line.match(/export\s+(function|class|interface|type|const)/) ||
      line.match(/public\s+(function|class)/)
    ) {
      riskScore += 0.4;
    }
  }

  // 型定義の削除
  for (const line of removedLines) {
    if (line.match(/interface\s+\w+/) || line.match(/type\s+\w+\s*=/)) {
      riskScore += 0.3;
    }
  }

  return riskScore;
}

/**
 * セキュリティリスクの評価
 */
function calculateSecurityRisk(addedLines: string[]): number {
  let riskScore = 0;

  const dangerousPatterns = [
    /eval\s*\(/,
    /new\s+Function\s*\(/,
    /innerHTML\s*=/,
    /dangerouslySetInnerHTML/,
    /exec\s*\(/,
    /require\s*\(\s*[^'"]*\s*\+/,
    /import\s*\(\s*[^'"]*\s*\+/,
    /child_process/,
    /\.exec\s*\(/,
    /\.execFile\s*\(/,
    /fs\.readFileSync.*process\.env/,
    /process\.env\.\w+.*\+/,
  ];

  for (const line of addedLines) {
    for (const pattern of dangerousPatterns) {
      if (pattern.test(line)) {
        riskScore += 0.3;
        break;
      }
    }
  }

  // SQL injection risks
  if (addedLines.some((line) => line.match(/`SELECT.*\$\{/))) {
    riskScore += 0.5;
  }

  // Hardcoded credentials
  if (
    addedLines.some(
      (line) =>
        line.match(/password\s*=\s*['"]/) ||
        line.match(/api_key\s*=\s*['"]/) ||
        line.match(/secret\s*=\s*['"]/)
    )
  ) {
    riskScore += 0.6;
  }

  return riskScore;
}

/**
 * パフォーマンスリスクの評価
 */
function calculatePerformanceRisk(addedLines: string[]): number {
  let riskScore = 0;

  // ループ内での同期I/O
  const hasLoop = addedLines.some((line) => line.match(/for\s*\(|while\s*\(/));
  const hasSyncIO = addedLines.some(
    (line) => line.match(/Sync\(/) || line.match(/readFileSync|writeFileSync/)
  );

  if (hasLoop && hasSyncIO) {
    riskScore += 0.4;
  }

  // Nested loops
  let loopDepth = 0;
  for (const line of addedLines) {
    if (line.match(/for\s*\(|while\s*\(/)) {
      loopDepth++;
      if (loopDepth >= 2) {
        riskScore += 0.3;
      }
    }
  }

  // Blocking operations
  if (
    addedLines.some(
      (line) =>
        line.match(/\.forEach\s*\(.*await/) ||
        line.match(/for.*of.*await/) ||
        line.match(/while.*await/)
    )
  ) {
    riskScore += 0.3;
  }

  // Large data structures in memory
  if (
    addedLines.some(
      (line) => line.match(/new Array\(\d{4,}\)/) || line.match(/\.repeat\(\d{4,}\)/)
    )
  ) {
    riskScore += 0.2;
  }

  return riskScore;
}

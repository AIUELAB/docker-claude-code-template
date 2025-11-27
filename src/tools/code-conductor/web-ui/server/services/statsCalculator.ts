import type { LogEntry } from "./logReader.js";

export interface Stats {
  totalFiles: number;
  successCount: number;
  errorCount: number;
  skippedCount: number;
  successRate: number;
  avgExecutionTime: number;
  appliedCount: number;
  consensusDistribution: {
    full: number;
    partial: number;
    none: number;
  };
}

/**
 * ログから統計情報を計算
 */
export class StatsCalculator {
  /**
   * ログエントリから統計を計算
   */
  calculate(logs: LogEntry[]): Stats {
    if (logs.length === 0) {
      return this.getEmptyStats();
    }

    const successCount = logs.filter((l) => l.status === "success").length;
    const errorCount = logs.filter((l) => l.status === "error").length;
    const skippedCount = logs.filter((l) => l.status === "skipped").length;
    const appliedCount = logs.filter((l) => l.applied).length;

    const totalExecutionTime = logs.reduce(
      (sum, log) => sum + log.executionTime,
      0
    );
    const avgExecutionTime =
      logs.length > 0 ? totalExecutionTime / logs.length : 0;

    const consensusDistribution = {
      full: logs.filter((l) => l.consensusLevel === "full").length,
      partial: logs.filter((l) => l.consensusLevel === "partial").length,
      none: logs.filter((l) => l.consensusLevel === "none").length,
    };

    return {
      totalFiles: logs.length,
      successCount,
      errorCount,
      skippedCount,
      successRate: logs.length > 0 ? (successCount / logs.length) * 100 : 0,
      avgExecutionTime: Math.round(avgExecutionTime),
      appliedCount,
      consensusDistribution,
    };
  }

  /**
   * 空の統計
   */
  private getEmptyStats(): Stats {
    return {
      totalFiles: 0,
      successCount: 0,
      errorCount: 0,
      skippedCount: 0,
      successRate: 0,
      avgExecutionTime: 0,
      appliedCount: 0,
      consensusDistribution: {
        full: 0,
        partial: 0,
        none: 0,
      },
    };
  }
}

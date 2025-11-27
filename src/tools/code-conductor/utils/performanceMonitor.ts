export interface PerformanceMetrics {
  totalFiles: number;
  processedFiles: number;
  failedFiles: number;
  skippedFiles: number;
  totalExecutionTime: number;
  avgExecutionTimePerFile: number;
  proposalsGenerated: number;
  proposalsAccepted: number;
  proposalsRejected: number;
  arbiterDecisions: {
    full: number;
    partial: number;
    none: number;
  };
  guardrailRejections: number;
  appliedChanges: number;
}

export class PerformanceMonitor {
  private startTime: number = 0;
  private metrics: PerformanceMetrics = {
    totalFiles: 0,
    processedFiles: 0,
    failedFiles: 0,
    skippedFiles: 0,
    totalExecutionTime: 0,
    avgExecutionTimePerFile: 0,
    proposalsGenerated: 0,
    proposalsAccepted: 0,
    proposalsRejected: 0,
    arbiterDecisions: {
      full: 0,
      partial: 0,
      none: 0,
    },
    guardrailRejections: 0,
    appliedChanges: 0,
  };

  start(totalFiles: number): void {
    this.startTime = Date.now();
    this.metrics.totalFiles = totalFiles;
  }

  recordFileProcessed(result: {
    status: "success" | "error" | "skipped";
    proposals: any[];
    arbiterDecision: any | null;
    guardrailDecision: any;
    executionTime: number;
    applied: boolean;
  }): void {
    if (result.status === "success") {
      this.metrics.processedFiles++;
    } else if (result.status === "error") {
      this.metrics.failedFiles++;
    } else if (result.status === "skipped") {
      this.metrics.skippedFiles++;
    }

    this.metrics.totalExecutionTime += result.executionTime;
    this.metrics.proposalsGenerated += result.proposals.length;

    if (result.arbiterDecision) {
      if (result.arbiterDecision.accepted) {
        this.metrics.proposalsAccepted++;
      } else {
        this.metrics.proposalsRejected++;
      }

      const level = result.arbiterDecision.consensusLevel;
      if (level === "full") {
        this.metrics.arbiterDecisions.full++;
      } else if (level === "partial") {
        this.metrics.arbiterDecisions.partial++;
      } else if (level === "none") {
        this.metrics.arbiterDecisions.none++;
      }
    }

    if (!result.guardrailDecision.accepted) {
      this.metrics.guardrailRejections++;
    }

    if (result.applied) {
      this.metrics.appliedChanges++;
    }
  }

  getMetrics(): PerformanceMetrics {
    const processedCount =
      this.metrics.processedFiles +
      this.metrics.failedFiles +
      this.metrics.skippedFiles;

    return {
      ...this.metrics,
      avgExecutionTimePerFile:
        processedCount > 0
          ? this.metrics.totalExecutionTime / processedCount
          : 0,
    };
  }

  printSummary(): void {
    const metrics = this.getMetrics();
    const totalTime = Date.now() - this.startTime;

    console.log("\n" + "=".repeat(60));
    console.log("📊 Code Conductor Performance Summary");
    console.log("=".repeat(60));

    console.log("\n📁 Files:");
    console.log(`  Total:     ${metrics.totalFiles}`);
    console.log(`  Processed: ${metrics.processedFiles} ✅`);
    console.log(`  Failed:    ${metrics.failedFiles} ❌`);
    console.log(`  Skipped:   ${metrics.skippedFiles} ⏭️`);

    console.log("\n⏱️  Timing:");
    console.log(`  Total:     ${(totalTime / 1000).toFixed(2)}s`);
    console.log(
      `  Avg/file:  ${(metrics.avgExecutionTimePerFile / 1000).toFixed(2)}s`
    );

    console.log("\n📝 Proposals:");
    console.log(`  Generated: ${metrics.proposalsGenerated}`);
    console.log(`  Accepted:  ${metrics.proposalsAccepted} ✅`);
    console.log(`  Rejected:  ${metrics.proposalsRejected} ❌`);

    console.log("\n⚖️  Arbiter Decisions:");
    console.log(`  Full consensus:    ${metrics.arbiterDecisions.full}`);
    console.log(`  Partial consensus: ${metrics.arbiterDecisions.partial}`);
    console.log(`  No consensus:      ${metrics.arbiterDecisions.none}`);

    console.log("\n🛡️  Guardrail:");
    console.log(`  Rejections: ${metrics.guardrailRejections}`);

    console.log("\n✍️  Applied:");
    console.log(`  Changes: ${metrics.appliedChanges}`);

    console.log("\n" + "=".repeat(60) + "\n");
  }
}

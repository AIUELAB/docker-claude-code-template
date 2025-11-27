import { readFile, writeFile, mkdir } from "fs/promises";
import { join } from "path";
import { ReviewerAlpha } from "./reviewers/reviewerAlpha";
import { ReviewerBeta } from "./reviewers/reviewerBeta";
import { ReviewerGamma } from "./reviewers/reviewerGamma";
import { LLMArbiter } from "./arbiter/arbiter";
import { Guardrail } from "./guardrail/guardrail";
import {
  CodeConductorConfig,
  ConductorResult,
  ReviewProposal,
} from "./types";
import { applyUnifiedDiff } from "./utils/diffUtils";
import { listMatchingFiles } from "./fileUtils";
import { PerformanceMonitor } from "./utils/performanceMonitor";

export class CodeConductor {
  private config: CodeConductorConfig;
  private reviewerAlpha: ReviewerAlpha;
  private reviewerBeta: ReviewerBeta;
  private reviewerGamma?: ReviewerGamma; // オプショナル
  private arbiter: LLMArbiter;
  private guardrail: Guardrail;
  private monitor: PerformanceMonitor;

  constructor(config: CodeConductorConfig) {
    this.config = config;
    this.reviewerAlpha = new ReviewerAlpha(config.reviewers.alpha);
    this.reviewerBeta = new ReviewerBeta(config.reviewers.beta);
    // Gammaレビューワーが設定されている場合のみ初期化
    if (config.reviewers.gamma) {
      this.reviewerGamma = new ReviewerGamma(config.reviewers.gamma);
    }
    this.arbiter = new LLMArbiter(config.arbiter);
    this.guardrail = new Guardrail(config.guards);
    this.monitor = new PerformanceMonitor();
  }

  async run(): Promise<ConductorResult[]> {
    // 1. ログディレクトリの作成
    await mkdir(this.config.logDir, { recursive: true });

    // 2. ファイルの収集
    const files = await this.collectFiles();
    console.log(`🎼 Code Conductor: Found ${files.length} files to process`);

    // 3. パフォーマンスモニタリング開始
    this.monitor.start(files.length);

    // 4. 並列処理（concurrency制限付き）
    const results = await this.processFilesInBatches(files);

    // 5. サマリー表示
    this.monitor.printSummary();

    return results;
  }

  private async collectFiles(): Promise<string[]> {
    return await listMatchingFiles(this.config.targetGlobs);
  }

  private async processFilesInBatches(
    files: string[]
  ): Promise<ConductorResult[]> {
    const results: ConductorResult[] = [];
    const { concurrency } = this.config;

    // バッチに分割
    for (let i = 0; i < files.length; i += concurrency) {
      const batch = files.slice(i, i + concurrency);

      console.log(
        `\n📦 Processing batch ${Math.floor(i / concurrency) + 1}/${Math.ceil(files.length / concurrency)} (${batch.length} files)`
      );

      // 並列処理
      const batchResults = await Promise.allSettled(
        batch.map((file) => this.processFile(file))
      );

      // 結果の収集
      for (const result of batchResults) {
        if (result.status === "fulfilled") {
          results.push(result.value);
        } else {
          console.error(`❌ File processing failed: ${result.reason}`);
          results.push({
            filePath: "unknown",
            status: "error",
            proposals: [],
            arbiterDecision: null,
            guardrailDecision: {
              accepted: false,
              reasons: [result.reason.message],
              changedLines: 0,
              violations: ["PROCESSING_ERROR"],
            },
            executionTime: 0,
            applied: false,
            error: result.reason.message,
          });
        }
      }
    }

    return results;
  }

  private async processFile(filePath: string): Promise<ConductorResult> {
    const startTime = Date.now();

    try {
      console.log(`\n📄 Processing: ${filePath}`);

      // 1. ファイル読み込み
      const content = await readFile(filePath, "utf-8");

      // 2. 並列レビュー実行
      const proposals = await this.getReviewProposals(filePath, content);

      // 3. 提案がない場合はスキップ
      if (proposals.length === 0) {
        console.log(`  ⏭️  Skipped: No proposals generated`);
        return {
          filePath,
          status: "skipped",
          proposals: [],
          arbiterDecision: null,
          guardrailDecision: {
            accepted: false,
            reasons: ["No proposals generated"],
            changedLines: 0,
            violations: [],
          },
          executionTime: Date.now() - startTime,
          applied: false,
        };
      }

      console.log(`  📝 Received ${proposals.length} proposals`);

      // 4. Arbiter判定
      console.log(`  ⚖️  Arbiter judging...`);
      const arbiterDecision = await this.arbiter.judge(proposals);
      console.log(
        `  📊 Consensus: ${arbiterDecision.consensusLevel}, Confidence: ${arbiterDecision.confidence.toFixed(2)}`
      );

      // 5. Guardrail検証
      const guardrailDecision = arbiterDecision.chosenProposal
        ? this.guardrail.verify(
            filePath,
            arbiterDecision.chosenProposal.unifiedDiff
          )
        : {
            accepted: false,
            reasons: ["No proposal chosen by Arbiter"],
            changedLines: 0,
            violations: [],
          };

      if (!guardrailDecision.accepted) {
        console.log(
          `  🛡️  Guardrail rejected: ${guardrailDecision.reasons.join(", ")}`
        );
      }

      // 6. 適用（applyモードかつ全チェックパスの場合）
      let applied = false;
      if (
        this.config.mode === "apply" &&
        arbiterDecision.accepted &&
        guardrailDecision.accepted &&
        arbiterDecision.chosenProposal
      ) {
        console.log(`  ✍️  Applying changes...`);
        await this.applyChanges(
          filePath,
          arbiterDecision.chosenProposal.unifiedDiff
        );
        applied = true;
        console.log(`  ✅ Changes applied`);
      } else if (this.config.mode === "dry-run") {
        console.log(`  🔍 Dry-run mode: Changes not applied`);
      }

      // 7. ログ保存
      const result: ConductorResult = {
        filePath,
        status: "success",
        proposals,
        arbiterDecision,
        guardrailDecision,
        executionTime: Date.now() - startTime,
        applied,
      };

      await this.saveLog(result);

      // 8. メトリクス記録
      this.monitor.recordFileProcessed(result);

      return result;
    } catch (error) {
      console.error(`  ❌ Error processing ${filePath}: ${error}`);
      const errorResult: ConductorResult = {
        filePath,
        status: "error",
        proposals: [],
        arbiterDecision: null,
        guardrailDecision: {
          accepted: false,
          reasons: [error instanceof Error ? error.message : String(error)],
          changedLines: 0,
          violations: ["PROCESSING_ERROR"],
        },
        executionTime: Date.now() - startTime,
        applied: false,
        error: error instanceof Error ? error.message : String(error),
      };

      // メトリクス記録
      this.monitor.recordFileProcessed(errorResult);

      return errorResult;
    }
  }

  private async getReviewProposals(
    filePath: string,
    content: string
  ): Promise<ReviewProposal[]> {
    // 並列レビュー実行（Gammaが有効な場合は3レビューワー）
    const reviewTasks = [
      this.reviewerAlpha.review(filePath, content),
      this.reviewerBeta.review(filePath, content),
    ];

    // Gammaレビューワーが設定されている場合は追加
    if (this.reviewerGamma) {
      reviewTasks.push(this.reviewerGamma.review(filePath, content));
    }

    const results = await Promise.allSettled(reviewTasks);

    const proposals: ReviewProposal[] = [];

    for (const result of results) {
      if (result.status === "fulfilled") {
        proposals.push(result.value);
      } else {
        console.warn(
          `  ⚠️  Reviewer failed: ${result.reason.message}`
        );
      }
    }

    return proposals;
  }

  private async applyChanges(
    filePath: string,
    unifiedDiff: string
  ): Promise<void> {
    const content = await readFile(filePath, "utf-8");
    const modifiedContent = applyUnifiedDiff(content, unifiedDiff);
    await writeFile(filePath, modifiedContent, "utf-8");
  }

  private async saveLog(result: ConductorResult): Promise<void> {
    const timestamp = new Date().toISOString().replace(/[:.]/g, "-");
    const safePath = result.filePath.replace(/\//g, "_");
    const logPath = join(this.config.logDir, `${timestamp}-${safePath}.json`);

    await writeFile(logPath, JSON.stringify(result, null, 2), "utf-8");
  }
}

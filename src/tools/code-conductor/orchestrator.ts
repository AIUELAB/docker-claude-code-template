import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { defaultConfig } from "./config";
import { listMatchingFiles } from "./fileUtils";
import { guardUnifiedDiff } from "./guardrail";
import { reviewerAlpha, reviewerBeta } from "./providers";
import { ensureApiKeysFromTxtFiles } from "./env";
import { OrchestratorResult, ProviderProposal } from "./types";

// なぜ: Dry-runで提案と判定をログに残し、他作業と干渉しない安全運転を実現
export async function runCodeConductor(): Promise<OrchestratorResult[]> {
  await ensureApiKeysFromTxtFiles();
  const cfg = defaultConfig;

  await mkdir(cfg.logDir, { recursive: true });

  // 対象ファイル列挙
  const files = await listMatchingFiles(cfg.targetGlobs);
  const results: OrchestratorResult[] = [];

  for (const filePath of files) {
    // 並列は必要になればPromise.allSettledで対応（初期は逐次で安全）
    const proposals: ProviderProposal[] = [];
    try {
      proposals.push(await reviewerAlpha(filePath));
    } catch (e) {
      // 失敗は無視して次のプロバイダへ
    }
    try {
      proposals.push(await reviewerBeta(filePath));
    } catch (e) {
      // 無視
    }

    // Guardで評価し、最小変更を選定
    const decisions = proposals.map((p) => ({
      p,
      d: guardUnifiedDiff(p.filePath, p.unifiedDiff, cfg.guards),
    }));

    // 許可された中で変更行数が最小の案を選ぶ
    const accepted = decisions
      .filter((x) => x.d.accepted)
      .sort((a, b) => a.d.changedLines - b.d.changedLines)[0];

    const chosen = accepted ?? decisions.sort((a, b) => a.d.changedLines - b.d.changedLines)[0];

    const result: OrchestratorResult = {
      filePath,
      proposals,
      decision: chosen?.d ?? { accepted: false, reasons: ["提案なし"], changedLines: 0 },
      applied: false, // dry-run固定
    };
    results.push(result);

    // ログ保存（json）
    const stamp = Date.now();
    const logPath = join(cfg.logDir, `${stamp}-${filePath.replace(/\//g, "_")}.json`);
    await writeFile(logPath, JSON.stringify(result, null, 2), "utf8");
  }

  return results;
}



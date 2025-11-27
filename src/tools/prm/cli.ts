import { collectSystemMetrics } from "./metrics";
import { defaultDecisionConfig } from "./config";
import { decideCanStart } from "./decision";
import { mkdir, appendFile } from "node:fs/promises";
import { join } from "node:path";

async function main() {
  const [, , command, arg1] = process.argv;
  const logDir = "src/tools/prm/logs";
  await mkdir(logDir, { recursive: true });

  if (!command || ["status", "snapshot", "can-start"].indexOf(command) === -1) {
    // eslint-disable-next-line no-console
    console.log("Usage: tsx src/tools/prm/cli.ts <status|snapshot|can-start> [projectPath]");
    process.exit(1);
  }

  const metrics = await collectSystemMetrics();

  if (command === "status") {
    // eslint-disable-next-line no-console
    console.log(JSON.stringify({ kind: "status", metricsSummary: summarize(metrics) }, null, 2));
    return;
  }

  if (command === "snapshot") {
    const rec = { kind: "snapshot", at: new Date().toISOString(), metrics };
    await appendFile(join(logDir, "snapshots.jsonl"), JSON.stringify(rec) + "\n", "utf8");
    // eslint-disable-next-line no-console
    console.log(JSON.stringify({ saved: true, file: join(logDir, "snapshots.jsonl") }, null, 2));
    return;
  }

  if (command === "can-start") {
    const projectPath = arg1 || ".";
    const decision = decideCanStart(metrics, defaultDecisionConfig);
    const rec = { kind: "can-start", at: new Date().toISOString(), projectPath, decision, metrics: summarize(metrics) };
    await appendFile(join(logDir, "decisions.jsonl"), JSON.stringify(rec) + "\n", "utf8");
    // eslint-disable-next-line no-console
    console.log(JSON.stringify(rec, null, 2));
    process.exit(decision.canStart ? 0 : 2);
  }
}

function summarize(m: ReturnType<typeof toSummary>): ReturnType<typeof toSummary>;
function summarize(m: any): any { return toSummary(m); }

function toSummary(m: any) {
  // なぜ: 表示負荷を減らし、重要指標に絞った要約を作るため
  return {
    timestamp: m.timestamp,
    usedMemPercent: Number(m.usedMemPercent?.toFixed?.(1) ?? 0),
    totalMemMb: Math.round((m.totalMemBytes ?? 0) / (1024 * 1024)),
    freeMemMb: Math.round((m.freeMemBytes ?? 0) / (1024 * 1024)),
    loadAvg: m.loadAvg,
    topProcesses: (m.processes ?? [])
      .sort((a: any, b: any) => b.rssBytes - a.rssBytes)
      .slice(0, 8)
      .map((p: any) => ({ pid: p.pid, cmd: p.command, cpu: p.cpuPercent, mem: p.memPercent, rssMb: Math.round(p.rssBytes / (1024 * 1024)) })),
  };
}

main().catch((e) => { console.error(e); process.exit(1); });



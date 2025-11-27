import os from "node:os";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { SystemMetrics, ProcessSample } from "./types";

const execFileAsync = promisify(execFile);

// なぜ: システム全体の負荷を簡易に把握（Node標準+ps出力の解析で依存を増やさない）
export async function collectSystemMetrics(): Promise<SystemMetrics> {
  const totalMemBytes = os.totalmem();
  const freeMemBytes = os.freemem();
  const usedMemBytes = totalMemBytes - freeMemBytes;
  const usedMemPercent = (usedMemBytes / totalMemBytes) * 100;

  const loadAvg = os.loadavg() as [number, number, number];
  const processes = await listProcesses();

  return {
    timestamp: Date.now(),
    totalMemBytes,
    freeMemBytes,
    usedMemBytes,
    usedMemPercent,
    loadAvg,
    processes,
  };
}

async function listProcesses(): Promise<Array<ProcessSample>> {
  // macOS/Linux両対応の簡易ps（macのBSD psに合わせる）
  // pid,comm,pcpu,pmem,rss,vsz（rss/vszはKB単位）
  const { stdout } = await execFileAsync("ps", ["-axo", "pid,comm,pcpu,pmem,rss,vsz"], {
    timeout: 3000,
    maxBuffer: 1024 * 1024,
  });

  const lines = stdout.split(/\r?\n/).slice(1).filter(Boolean);
  const results: Array<ProcessSample> = [];
  for (const line of lines) {
    const parts = line.trim().split(/\s+/);
    if (parts.length < 6) continue;
    const pid = Number(parts[0]);
    const command = parts[1];
    const cpuPercent = Number(parts[2]);
    const memPercent = Number(parts[3]);
    const rssKb = Number(parts[4]);
    const vszKb = Number(parts[5]);
    if (!Number.isFinite(pid)) continue;
    results.push({
      pid,
      command,
      cpuPercent: Number.isFinite(cpuPercent) ? cpuPercent : 0,
      memPercent: Number.isFinite(memPercent) ? memPercent : 0,
      rssBytes: Number.isFinite(rssKb) ? rssKb * 1024 : 0,
      vszBytes: Number.isFinite(vszKb) ? vszKb * 1024 : 0,
    });
  }
  return results;
}



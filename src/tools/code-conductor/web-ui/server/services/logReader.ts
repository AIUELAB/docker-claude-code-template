import { readdir, readFile, stat } from "fs/promises";
import { join } from "path";
import type { ConductorResult } from "../../../types.js";

export interface LogEntry {
  id: string;
  filePath: string;
  timestamp: string;
  status: "success" | "error" | "skipped";
  consensusLevel: string;
  applied: boolean;
  executionTime: number;
}

export class LogReader {
  private logDir: string;
  private cache: Map<string, ConductorResult> = new Map();

  constructor(logDir: string = "src/tools/code-conductor/logs") {
    this.logDir = logDir;
  }

  /**
   * すべてのログファイルの一覧を取得
   */
  async getAllLogs(): Promise<LogEntry[]> {
    try {
      const files = await readdir(this.logDir);
      const jsonFiles = files.filter((f) => f.endsWith(".json"));

      const logs: LogEntry[] = [];

      for (const file of jsonFiles) {
        try {
          const result = await this.getLogById(file);
          logs.push(this.toLogEntry(file, result));
        } catch (error) {
          console.warn(`Failed to read log file ${file}:`, error);
        }
      }

      // タイムスタンプ降順（新しい順）
      return logs.sort(
        (a, b) =>
          new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
      );
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") {
        // ログディレクトリが存在しない場合は空配列を返す
        return [];
      }
      throw error;
    }
  }

  /**
   * 特定のログファイルを取得
   */
  async getLogById(id: string): Promise<ConductorResult> {
    // キャッシュチェック
    if (this.cache.has(id)) {
      return this.cache.get(id)!;
    }

    const filePath = join(this.logDir, id.endsWith(".json") ? id : `${id}.json`);

    try {
      const content = await readFile(filePath, "utf-8");
      const result: ConductorResult = JSON.parse(content);

      // キャッシュに保存（最大100エントリ）
      if (this.cache.size >= 100) {
        const firstKey = this.cache.keys().next().value;
        this.cache.delete(firstKey);
      }
      this.cache.set(id, result);

      return result;
    } catch (error) {
      throw new Error(`Failed to read log file ${id}: ${error}`);
    }
  }

  /**
   * ログディレクトリのサイズを取得
   */
  async getLogDirSize(): Promise<number> {
    try {
      const files = await readdir(this.logDir);
      let totalSize = 0;

      for (const file of files) {
        const filePath = join(this.logDir, file);
        const stats = await stat(filePath);
        totalSize += stats.size;
      }

      return totalSize;
    } catch (error) {
      return 0;
    }
  }

  /**
   * ConductorResultをLogEntryに変換
   */
  private toLogEntry(id: string, result: ConductorResult): LogEntry {
    // IDからタイムスタンプを抽出
    // 形式: 2025-10-30T12-27-31-975Z-types_ts.json
    const timestampMatch = id.match(
      /^(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}-\d{3}Z)/
    );
    const timestamp = timestampMatch
      ? timestampMatch[1].replace(/-/g, ":").replace(/T(\d{2}):(\d{2}):(\d{2}):/, "T$1:$2:$3.")
      : new Date().toISOString();

    return {
      id: id.replace(/\.json$/, ""),
      filePath: result.filePath,
      timestamp,
      status: result.status,
      consensusLevel:
        result.arbiterDecision?.consensusLevel || "none",
      applied: result.applied,
      executionTime: result.executionTime,
    };
  }

  /**
   * キャッシュをクリア
   */
  clearCache(): void {
    this.cache.clear();
  }
}

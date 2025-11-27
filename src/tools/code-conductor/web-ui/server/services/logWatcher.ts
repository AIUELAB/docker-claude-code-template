import chokidar, { type FSWatcher } from "chokidar";
import { EventEmitter } from "events";

export interface LogWatcherEvents {
  new: (filePath: string) => void;
  change: (filePath: string) => void;
  delete: (filePath: string) => void;
}

/**
 * ログファイルの変更を監視
 */
export class LogWatcher extends EventEmitter {
  private watcher: FSWatcher | null = null;
  private logDir: string;

  constructor(logDir: string = "../logs/code-conductor") {
    super();
    this.logDir = logDir;
  }

  /**
   * 監視を開始
   */
  start(): void {
    if (this.watcher) {
      return; // 既に監視中
    }

    this.watcher = chokidar.watch(`${this.logDir}/*.json`, {
      persistent: true,
      ignoreInitial: true, // 初回スキャンをスキップ
      awaitWriteFinish: {
        stabilityThreshold: 500,
        pollInterval: 100,
      },
    });

    this.watcher.on("add", (path) => {
      console.log(`[LogWatcher] New log file: ${path}`);
      this.emit("new", path);
    });

    this.watcher.on("change", (path) => {
      console.log(`[LogWatcher] Log file changed: ${path}`);
      this.emit("change", path);
    });

    this.watcher.on("unlink", (path) => {
      console.log(`[LogWatcher] Log file deleted: ${path}`);
      this.emit("delete", path);
    });

    this.watcher.on("error", (error) => {
      console.error("[LogWatcher] Error:", error);
    });

    console.log(`[LogWatcher] Started watching: ${this.logDir}`);
  }

  /**
   * 監視を停止
   */
  async stop(): Promise<void> {
    if (this.watcher) {
      await this.watcher.close();
      this.watcher = null;
      console.log("[LogWatcher] Stopped watching");
    }
  }

  /**
   * 監視中かどうか
   */
  isWatching(): boolean {
    return this.watcher !== null;
  }
}

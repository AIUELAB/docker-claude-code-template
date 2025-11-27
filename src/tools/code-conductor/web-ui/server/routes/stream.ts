import type { FastifyPluginAsync } from "fastify";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import { LogWatcher } from "../services/logWatcher.js";
import { LogReader } from "../services/logReader.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const streamRoutes: FastifyPluginAsync = async (fastify) => {
  // routes → server → web-ui → logs (3階層上)
  const logDir = resolve(__dirname, "../../../logs");
  const logWatcher = new LogWatcher(logDir);
  const logReader = new LogReader(logDir);

  // GET /api/stream - Server-Sent Events
  fastify.get("/", async (request, reply) => {
    // SSEヘッダー設定
    reply.raw.writeHead(200, {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      Connection: "keep-alive",
    });

    // 初期接続メッセージ
    reply.raw.write("data: {\"type\":\"connected\"}\n\n");

    // ログ監視を開始（まだ開始していない場合）
    if (!logWatcher.isWatching()) {
      logWatcher.start();
    }

    // 新しいログファイルが作成されたら通知
    const onNewLog = async (filePath: string) => {
      try {
        const fileName = filePath.split("/").pop()?.replace(".json", "") || "";
        const log = await logReader.getLogById(fileName);

        const event = JSON.stringify({
          type: "new_log",
          data: log,
        });

        reply.raw.write(`data: ${event}\n\n`);
      } catch (error) {
        fastify.log.error("Failed to read new log file:", error);
      }
    };

    logWatcher.on("new", onNewLog);

    // クライアント切断時のクリーンアップ
    request.raw.on("close", () => {
      logWatcher.off("new", onNewLog);
      reply.raw.end();
    });
  });
};

export default streamRoutes;

import type { FastifyPluginAsync } from "fastify";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import { LogReader } from "../services/logReader.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const logsRoutes: FastifyPluginAsync = async (fastify) => {
  // routes → server → web-ui → logs (3階層上)
  const logDir = resolve(__dirname, "../../../logs");
  const logReader = new LogReader(logDir);

  // GET /api/logs - ログ一覧取得
  fastify.get("/", async (request, reply) => {
    try {
      const logs = await logReader.getAllLogs();

      return {
        logs,
        total: logs.length,
      };
    } catch (error) {
      fastify.log.error(error);
      reply.code(500).send({
        error: "Failed to fetch logs",
        message: error instanceof Error ? error.message : String(error),
      });
    }
  });

  // GET /api/logs/:id - 個別ログ取得
  fastify.get<{ Params: { id: string } }>("/:id", async (request, reply) => {
    try {
      const { id } = request.params;
      const log = await logReader.getLogById(id);

      return log;
    } catch (error) {
      fastify.log.error(error);
      reply.code(404).send({
        error: "Log not found",
        message: error instanceof Error ? error.message : String(error),
      });
    }
  });

  // DELETE /api/logs/cache - キャッシュクリア
  fastify.delete("/cache", async (request, reply) => {
    try {
      logReader.clearCache();

      return { success: true, message: "Cache cleared" };
    } catch (error) {
      fastify.log.error(error);
      reply.code(500).send({
        error: "Failed to clear cache",
        message: error instanceof Error ? error.message : String(error),
      });
    }
  });
};

export default logsRoutes;

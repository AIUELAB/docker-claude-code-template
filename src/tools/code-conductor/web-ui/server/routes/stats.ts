import type { FastifyPluginAsync } from "fastify";
import { resolve, dirname } from "path";
import { fileURLToPath } from "url";
import { LogReader } from "../services/logReader.js";
import { StatsCalculator } from "../services/statsCalculator.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const statsRoutes: FastifyPluginAsync = async (fastify) => {
  // routes → server → web-ui → logs (3階層上)
  const logDir = resolve(__dirname, "../../../logs");
  const logReader = new LogReader(logDir);
  const statsCalculator = new StatsCalculator();

  // GET /api/stats - 統計情報取得
  fastify.get("/", async (request, reply) => {
    try {
      const logs = await logReader.getAllLogs();
      const stats = statsCalculator.calculate(logs);

      return stats;
    } catch (error) {
      fastify.log.error(error);
      reply.code(500).send({
        error: "Failed to calculate stats",
        message: error instanceof Error ? error.message : String(error),
      });
    }
  });
};

export default statsRoutes;

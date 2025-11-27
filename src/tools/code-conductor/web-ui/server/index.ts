import Fastify from "fastify";
import cors from "@fastify/cors";
import logsRoutes from "./routes/logs.js";
import statsRoutes from "./routes/stats.js";
import streamRoutes from "./routes/stream.js";

const PORT = process.env.PORT ? parseInt(process.env.PORT) : 3001;
const HOST = process.env.HOST || "0.0.0.0";

const fastify = Fastify({
  logger: {
    level: process.env.LOG_LEVEL || "info",
  },
});

// CORS設定 - ポート5173と5174の両方を許可
await fastify.register(cors, {
  origin: process.env.CORS_ORIGIN
    ? process.env.CORS_ORIGIN.split(',')
    : ["http://localhost:5173", "http://localhost:5174"],
  credentials: true,
});

// ルート登録
await fastify.register(logsRoutes, { prefix: "/api/logs" });
await fastify.register(statsRoutes, { prefix: "/api/stats" });
await fastify.register(streamRoutes, { prefix: "/api/stream" });

// ヘルスチェックエンドポイント
fastify.get("/health", async () => {
  return {
    status: "ok",
    timestamp: new Date().toISOString(),
    uptime: process.uptime(),
  };
});

// ルートエンドポイント
fastify.get("/", async () => {
  return {
    name: "Code Conductor Web UI API",
    version: "1.0.0",
    endpoints: {
      logs: "/api/logs",
      stats: "/api/stats",
      stream: "/api/stream",
      health: "/health",
    },
  };
});

// サーバー起動
try {
  await fastify.listen({ port: PORT, host: HOST });
  console.log(`
╔═══════════════════════════════════════════════════════╗
║  Code Conductor Web UI API Server                    ║
║  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ║
║  🚀 Server running at: http://${HOST}:${PORT}       ║
║  📊 Health check: http://${HOST}:${PORT}/health      ║
║  📝 API docs: http://${HOST}:${PORT}/                ║
║  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  ║
║  Available endpoints:                                 ║
║    GET  /api/logs          - ログ一覧                ║
║    GET  /api/logs/:id      - ログ詳細                ║
║    GET  /api/stats         - 統計情報                ║
║    GET  /api/stream        - リアルタイム更新(SSE)   ║
╚═══════════════════════════════════════════════════════╝
  `);
} catch (err) {
  fastify.log.error(err);
  process.exit(1);
}

// グレースフルシャットダウン
const shutdown = async () => {
  console.log("\nShutting down gracefully...");
  await fastify.close();
  process.exit(0);
};

process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);

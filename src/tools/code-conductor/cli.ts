import { runCodeConductor } from "./orchestrator";

async function main() {
  const results = await runCodeConductor();
  const total = results.length;
  const accepted = results.filter((r) => r.decision.accepted).length;
  const rejected = total - accepted;

  // なぜ: 走行サマリを簡潔に表示し、詳細はログファイル(JSON)を見る運用にする
  // eslint-disable-next-line no-console
  console.log(
    JSON.stringify(
      {
        system: "Code Conductor",
        mode: "dry-run",
        files: total,
        accepted,
        rejected,
        note: "詳細は src/tools/code-conductor/logs/*.json を参照",
      },
      null,
      2
    )
  );
}

main().catch((err) => {
  // eslint-disable-next-line no-console
  console.error("Code Conductor failed", err);
  process.exitCode = 1;
});



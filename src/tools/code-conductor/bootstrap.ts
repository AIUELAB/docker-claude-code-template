#!/usr/bin/env node
/**
 * Code Conductor Bootstrap
 *
 * Code Conductorシステムの初期化とエントリーポイント
 * CLIとOrchestratorを統合し、システム全体を起動
 */

import { mkdir } from "node:fs/promises";
import { defaultConfig } from "./config";
import { ensureApiKeysFromTxtFiles } from "./env";
import { runCodeConductor } from "./orchestrator";

/**
 * システムの初期化
 * ログディレクトリの作成、環境変数の確認など
 */
async function bootstrap(): Promise<void> {
  console.log("🎨 Code Conductor - 起動中...\n");

  try {
    // 環境変数の確認とロード
    await ensureApiKeysFromTxtFiles();
    console.log("✅ API Keys loaded");

    // ログディレクトリの作成
    const cfg = defaultConfig;
    await mkdir(cfg.logDir, { recursive: true });
    console.log(`✅ Log directory: ${cfg.logDir}\n`);

    // メインオーケストレーターを実行
    console.log("🚀 Starting Code Conductor orchestrator...\n");
    const results = await runCodeConductor();

    // 結果サマリーを表示
    console.log("\n" + "=".repeat(60));
    console.log("📊 Code Conductor - 実行結果");
    console.log("=".repeat(60));
    console.log(`総ファイル数: ${results.length}`);
    console.log(`提案あり: ${results.filter(r => r.proposals.length > 0).length}`);
    console.log(`承認済み: ${results.filter(r => r.decision.accepted).length}`);
    console.log(`適用済み: ${results.filter(r => r.applied).length}`);
    console.log("=".repeat(60) + "\n");

    // 詳細結果
    results.forEach(result => {
      const status = result.decision.accepted ? "✅" : "❌";
      console.log(`${status} ${result.filePath}`);
      if (result.decision.reasons.length > 0) {
        result.decision.reasons.forEach(reason => {
          console.log(`   → ${reason}`);
        });
      }
    });

    console.log("\n✨ Code Conductor - 完了\n");

  } catch (error) {
    console.error("❌ Code Conductor - エラー発生:");
    console.error(error);
    process.exit(1);
  }
}

// メイン実行
if (require.main === module) {
  bootstrap().catch(error => {
    console.error("Fatal error:", error);
    process.exit(1);
  });
}

export { bootstrap };

import { DecisionConfig } from "./types";
import os from "node:os";

// なぜ: デフォルト値を安全側に設定し、即時に判定を動かすため
const defaultAssumedMemMb = 600; // Next.js/Dev+周辺ツールの目安（保守的）

export const defaultDecisionConfig: DecisionConfig = {
  maxUsedMemPercentForStart: 85, // 85%未満なら余力ありとみなす
  maxLoadAvg1ForStart: Math.max(1, os.cpus().length * 0.9), // CPUコア数に応じて弾力
  assumedProjectMemBytes: defaultAssumedMemMb * 1024 * 1024,
};



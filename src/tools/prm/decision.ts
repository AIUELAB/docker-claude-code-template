import { DecisionConfig, StartDecision, SystemMetrics } from "./types";

// なぜ: 単純で説明可能なヒューリスティクスで安全側の判定を行うため
export function decideCanStart(
  metrics: SystemMetrics,
  cfg: DecisionConfig
): StartDecision {
  const reasons: string[] = [];

  const memOk = metrics.usedMemPercent < cfg.maxUsedMemPercentForStart;
  if (!memOk) reasons.push(`メモリ使用率が高すぎます（現在 ${metrics.usedMemPercent.toFixed(1)}%）`);

  const load1 = metrics.loadAvg[0];
  const loadOk = load1 < cfg.maxLoadAvg1ForStart;
  if (!loadOk) reasons.push(`直近1分のロードアベレージが高すぎます（${load1.toFixed(2)}）`);

  // 起動後の見込みメモリ（単純加算）
  const projectedUsedMemPercent = ((metrics.usedMemBytes + cfg.assumedProjectMemBytes) / metrics.totalMemBytes) * 100;
  const projectedOk = projectedUsedMemPercent < cfg.maxUsedMemPercentForStart;
  if (!projectedOk) reasons.push(`起動後の想定メモリ使用率が閾値を超えます（見込み ${projectedUsedMemPercent.toFixed(1)}%）`);

  // リスクスコア（0-10）：メモリ過多/ロード過多/見込み過多を合算（各最大≈3.3）
  const memOver = Math.max(0, metrics.usedMemPercent - cfg.maxUsedMemPercentForStart);
  const projOver = Math.max(0, projectedUsedMemPercent - cfg.maxUsedMemPercentForStart);
  const loadOver = Math.max(0, load1 - cfg.maxLoadAvg1ForStart);
  const riskScore10 = Math.min(10, (memOver / 5) + (projOver / 5) + (loadOver * 2));

  const canStart = memOk && loadOk && projectedOk;
  if (canStart) reasons.push("起動は許容範囲内です（しきい値内）");

  return {
    canStart,
    riskScore10: Number(riskScore10.toFixed(1)),
    reasons,
    projectedUsedMemPercent,
  };
}



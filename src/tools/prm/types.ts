// プロジェクトリソースマネージャの型定義

export interface SystemMetrics {
  timestamp: number; // epoch ms
  totalMemBytes: number;
  freeMemBytes: number;
  usedMemBytes: number;
  usedMemPercent: number; // 0-100
  loadAvg: [number, number, number]; // 1/5/15分
  processes: Array<ProcessSample>;
}

export interface ProcessSample {
  pid: number;
  command: string; // 実行コマンド名（短縮）
  cpuPercent: number; // ps由来（瞬間値）
  memPercent: number; // ps由来
  rssBytes: number; // Resident Set Size
  vszBytes: number; // Virtual Size
}

export interface DecisionConfig {
  // なぜ: 判定のしきい値を明示的に管理するため
  maxUsedMemPercentForStart: number; // 例: 85 以下なら起動許可
  maxLoadAvg1ForStart: number; // 例: 論理CPU数に応じて基準化（ここでは静的）
  assumedProjectMemBytes: number; // 起動候補プロジェクトの想定必要メモリ
}

export interface StartDecision {
  canStart: boolean;
  riskScore10: number; // 0(安全) - 10(高リスク)
  reasons: string[]; // 日本語要約（なぜ）
  projectedUsedMemPercent: number; // 起動後見込み
}



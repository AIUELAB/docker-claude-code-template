// ============================================
// 基本定数
// ============================================

export const SYSTEM_NAME = "Code Conductor" as const;

export const ROLE_NAMES = {
  orchestrator: "Conductor",
  reviewerAlpha: "Reviewer-Alpha",
  reviewerBeta: "Reviewer-Beta",
  reviewerGamma: "Reviewer-Gamma", // Gemini
  judge: "Arbiter",
  guard: "Guardrail",
} as const;

export type CodeConductorMode = "dry-run" | "apply";
export type ConsensusLevel = "full" | "partial" | "none";
export type ReviewProvider = "ALPHA" | "BETA" | "GAMMA";

// ============================================
// 設定型
// ============================================

export interface ReviewerConfig {
  model: string;
  apiKey: string;
  temperature: number;
  maxTokens: number;
  timeout: number;
}

export interface ArbiterConfig {
  model: string;
  apiKey: string;
  temperature: number;
  maxTokens: number;
  confidenceThreshold: number;
  consensusThresholds: {
    full: number;
    partial: number;
  };
}

export interface GuardrailConfig {
  allowDirs: string[];
  denyPaths: string[];
  maxChangedFiles: number;
  maxChangedLines: number;
  rejectIf: {
    addedMatches?: string[];
    filePathMatches?: string[];
    filePathEquals?: string[];
  };
}

export interface CodeConductorConfig {
  mode: CodeConductorMode;
  concurrency: number;
  timeout: number;
  retryAttempts: number;
  targetGlobs: string[];
  logDir: string;
  guards: GuardrailConfig;
  arbiter: ArbiterConfig;
  reviewers: {
    alpha: ReviewerConfig;
    beta: ReviewerConfig;
    gamma?: ReviewerConfig; // オプショナル（Gemini）
  };
  integrations: {
    kairos: boolean;
    pdca: boolean;
    sessionRecording: boolean;
  };
}

// ============================================
// データ型
// ============================================

export interface ReviewProposal {
  provider: ReviewProvider;
  providerModel: string;
  filePath: string;
  unifiedDiff: string;
  summary: string;
  reasoning: string;
  changedLines: number;
  confidence: number;
  riskAssessment: {
    overall: number;
    breaking: number;
    security: number;
    performance: number;
  };
  generatedAt: string;
  executionTime: number;
}

export interface ArbiterDecision {
  accepted: boolean;
  chosenProposal: ReviewProposal | null;
  consensusLevel: ConsensusLevel;
  consensusAnalysis: {
    agreementScore: number;
    conflictPoints: string[];
    commonChanges: string[];
  };
  confidence: number;
  confidenceBreakdown: {
    proposalQuality: number;
    consensusStrength: number;
    riskLevel: number;
  };
  reasoning: string;
  recommendHumanReview: boolean;
  comparedProposals: number;
  arbiterModel: string;
}

export interface GuardrailDecision {
  accepted: boolean;
  reasons: string[];
  changedLines: number;
  violations: string[];
}

export interface ConductorResult {
  filePath: string;
  status: "success" | "error" | "skipped";
  proposals: ReviewProposal[];
  arbiterDecision: ArbiterDecision | null;
  guardrailDecision: GuardrailDecision;
  executionTime: number;
  applied: boolean;
  error?: string;
}

// ============================================
// 後方互換性のためのエイリアス
// ============================================

/** @deprecated Use ReviewProposal instead */
export type ProviderProposal = Omit<
  ReviewProposal,
  | "providerModel"
  | "summary"
  | "reasoning"
  | "confidence"
  | "riskAssessment"
  | "generatedAt"
  | "executionTime"
>;

/** @deprecated Use ConductorResult instead */
export type OrchestratorResult = {
  filePath: string;
  proposals: ProviderProposal[];
  decision: GuardrailDecision;
  applied: boolean;
}

// ============================================
// Phase 4: Apply機能とロールバック型定義
// ============================================

export interface BackupMetadata {
  backupId: string;
  filePath: string;
  originalContent: string;
  timestamp: string;
  checksumBefore: string;
  checksumAfter?: string;
  proposal: ReviewProposal;
}

export interface ApplyResult {
  filePath: string;
  success: boolean;
  backupId?: string;
  error?: string;
  appliedLines: number;
  timestamp: string;
}

export interface RollbackResult {
  filePath: string;
  success: boolean;
  error?: string;
  restoredFromBackupId?: string;
  timestamp: string;
}

export interface FileManagerConfig {
  backupDir: string;
  maxBackups: number;
  autoCleanup: boolean;
  verifyChecksums: boolean;
}

export interface ApplyEngineConfig {
  dryRun: boolean;
  createBackups: boolean;
  verifyAfterApply: boolean;
  atomicWrites: boolean;
}

export interface RollbackManagerConfig {
  maxRollbackHistory: number;
  confirmBeforeRollback: boolean;
}

// ============================================
// Phase 5: システム統合型定義
// ============================================

export interface KAIROSIntegrationConfig {
  enabled: boolean;
  taskPrefix: string;
  memoryNamespace: string;
  autoRecordReviews: boolean;
  autoRecordApplies: boolean;
}

export interface PDCAIntegrationConfig {
  enabled: boolean;
  rulesPath: string;
  autoValidate: boolean;
  blockOnViolation: boolean;
  reportViolations: boolean;
}

export interface SessionRecordingIntegration {
  enabled: boolean;
  sessionDir: string;
  autoSnapshot: boolean;
  snapshotInterval: number; // minutes
  recordDecisions: boolean;
}

export interface IntegrationEvent {
  type: "review_started" | "review_completed" | "apply_started" | "apply_completed" | "rollback_started" | "rollback_completed" | "violation_detected";
  timestamp: string;
  data: Record<string, unknown>;
}

export interface IntegrationResult {
  success: boolean;
  integration: "kairos" | "pdca" | "session";
  message?: string;
  error?: string;
}

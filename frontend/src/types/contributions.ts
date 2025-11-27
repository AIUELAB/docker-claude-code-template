/**
 * Phase 18: Contributions API型定義
 * GitHub貢献管理関連の型定義
 */

export interface Contribution {
  contribution_id: string;
  type: 'issue' | 'pull_request';
  repository: string;
  number: number;
  title: string;
  url: string;
  status: 'open' | 'closed' | 'merged';
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
  merged_at?: string | null;
  labels: string[];
  metadata: Record<string, any>;
}

export interface ContributionStats {
  total_contributions: number;
  issues: number;
  pull_requests: number;
  open_count: number;
  closed_count: number;
  merged_count: number;
  merge_rate: number; // 0.0-1.0
  success_rate: number; // 0.0-1.0
  by_repository: Record<string, number>;
  recent_activity: Array<{
    type: string;
    repository: string;
    number: number;
    title: string;
    status: string;
    updated_at: string;
  }>;
  last_updated?: string | null;
}

// 貢献タイプラベル
export const CONTRIBUTION_TYPE_LABELS_JA: Record<string, string> = {
  issue: 'Issue',
  pull_request: 'Pull Request',
};

// ステータスラベル
export const CONTRIBUTION_STATUS_LABELS_JA: Record<string, string> = {
  open: 'オープン',
  closed: 'クローズ',
  merged: 'マージ済み',
};

// ステータスカラー
export const CONTRIBUTION_STATUS_COLORS: Record<string, string> = {
  open: 'text-green-700 bg-green-50 border-green-200',
  closed: 'text-gray-600 bg-gray-50 border-gray-200',
  merged: 'text-purple-600 bg-purple-50 border-purple-200',
};

// タイプアイコン
export const CONTRIBUTION_TYPE_ICONS: Record<string, string> = {
  issue: '🐛',
  pull_request: '🔀',
};

/**
 * Phase 18: Updates API型定義
 * リポジトリ更新履歴関連の型定義
 */

export interface ChangeDetail {
  field: string;
  old_value?: number | string | null;
  new_value?: number | string | null;
  diff?: number | null;
  severity: 'high' | 'medium' | 'low';
  reason: string;
}

export interface RepositoryUpdate {
  repository: string;
  timestamp: string;
  changes: ChangeDetail[];
  total_severity: 'high' | 'medium' | 'low';
}

export interface TrendingRepository {
  repository: string;
  stars_increase: number;
  period_days: number;
  current_stars: number;
  severity: 'high' | 'medium' | 'low';
}

export interface UpdateStats {
  total_updates: number;
  high_severity: number;
  medium_severity: number;
  low_severity: number;
  trending_repos: number;
  last_update?: string | null;
}

// 重要度ラベル
export const SEVERITY_LABELS_JA: Record<string, string> = {
  high: '高',
  medium: '中',
  low: '低',
};

// 重要度カラー
export const SEVERITY_COLORS: Record<string, string> = {
  high: 'text-red-600 bg-red-50 border-red-200',
  medium: 'text-yellow-600 bg-yellow-50 border-yellow-200',
  low: 'text-gray-600 bg-gray-50 border-gray-200',
};

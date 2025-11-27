/**
 * 共通フォーマッターユーティリティ
 * Phase 6: パフォーマンス最適化
 *
 * コンポーネント間で共有されるフォーマット関数を集約
 * React.memoの効果を最大化するため、関数を外部に定義
 */

/**
 * 数値を k 表記にフォーマット (例: 1500 -> "1.5k")
 */
export const formatNumber = (num: number): string => {
  const absNum = Math.abs(num);
  if (absNum >= 1000) {
    const sign = num < 0 ? '-' : '';
    return `${sign}${(absNum / 1000).toFixed(1)}k`;
  }
  return num.toString();
};

/**
 * 日付を日本語形式でフォーマット
 * @param dateStr ISO形式の日付文字列 or null
 * @param options 追加のフォーマットオプション
 */
export const formatDate = (
  dateStr: string | null,
  options?: {
    includeTime?: boolean;
    fallback?: string;
  }
): string => {
  if (!dateStr) return options?.fallback || 'N/A';

  const date = new Date(dateStr);
  const formatOptions: Intl.DateTimeFormatOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    ...(options?.includeTime && {
      hour: '2-digit',
      minute: '2-digit',
    }),
  };

  return date.toLocaleDateString('ja-JP', formatOptions);
};

/**
 * スコアに応じた色クラスを取得
 * @param score 0-100のスコア
 */
export const getScoreColor = (score: number): string => {
  if (score >= 80) return 'text-emerald-300';
  if (score >= 60) return 'text-yellow-300';
  return 'text-red-300';
};

/**
 * ブランチ名を短縮表示
 * @param branch ブランチ名
 * @param maxLength 最大文字数（デフォルト: 40）
 */
export const formatBranchName = (branch: string, maxLength: number = 40): string => {
  if (branch.length > maxLength) {
    return branch.substring(0, maxLength - 3) + '...';
  }
  return branch;
};

/**
 * バイト数を人間が読みやすい形式にフォーマット
 * @param bytes バイト数
 */
export const formatBytes = (bytes: number): string => {
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let size = bytes;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex++;
  }

  return `${size.toFixed(2)} ${units[unitIndex]}`;
};

/**
 * パーセンテージを小数点1桁でフォーマット
 * @param value パーセンテージ値（0-100）
 */
export const formatPercentage = (value: number): string => {
  return `${value.toFixed(1)}%`;
};

/**
 * 相対的な時間表現を取得（例: "2時間前", "3日前"）
 * @param dateStr ISO形式の日付文字列
 */
export const getRelativeTime = (dateStr: string): string => {
  const date = new Date(dateStr);
  const now = new Date();
  const diffInSeconds = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (diffInSeconds < 60) return `${diffInSeconds}秒前`;
  if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)}分前`;
  if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)}時間前`;
  if (diffInSeconds < 2592000) return `${Math.floor(diffInSeconds / 86400)}日前`;
  if (diffInSeconds < 31536000) return `${Math.floor(diffInSeconds / 2592000)}ヶ月前`;
  return `${Math.floor(diffInSeconds / 31536000)}年前`;
};

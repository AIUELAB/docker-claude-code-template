import React from 'react';
import {
  CONTRIBUTION_STATUS_LABELS_JA,
  CONTRIBUTION_STATUS_COLORS,
} from '../../types/contributions';

interface PRStatusBadgeProps {
  status: 'open' | 'closed' | 'merged';
  size?: 'sm' | 'md' | 'lg';
}

/**
 * PRステータスバッジ
 * - オープン/クローズ/マージ済み
 * - サイズバリエーション
 * - カラーコーディング
 */
export const PRStatusBadge: React.FC<PRStatusBadgeProps> = React.memo(({ status, size = 'md' }) => {
  const statusColor = CONTRIBUTION_STATUS_COLORS[status] || CONTRIBUTION_STATUS_COLORS.open;
  const statusLabel = CONTRIBUTION_STATUS_LABELS_JA[status] || status;

  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-3 py-1 text-sm',
    lg: 'px-4 py-1.5 text-base',
  };

  const iconSize = {
    sm: 'w-3 h-3',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
  };

  const getIcon = () => {
    switch (status) {
      case 'open':
        return (
          <svg className={iconSize[size]} fill="currentColor" viewBox="0 0 16 16">
            <path d="M8 9.5a1.5 1.5 0 100-3 1.5 1.5 0 000 3z" />
            <path fillRule="evenodd" d="M8 0a8 8 0 100 16A8 8 0 008 0zM1.5 8a6.5 6.5 0 1113 0 6.5 6.5 0 01-13 0z" />
          </svg>
        );
      case 'merged':
        return (
          <svg className={iconSize[size]} fill="currentColor" viewBox="0 0 16 16">
            <path fillRule="evenodd" d="M5 3.254V3.25v.005a.75.75 0 110-.005v.004zm.45 1.9a2.25 2.25 0 10-1.95.218v5.256a2.25 2.25 0 101.5 0V7.123A5.735 5.735 0 009.25 9h1.378a2.251 2.251 0 100-1.5H9.25a4.25 4.25 0 01-3.8-2.346zM12.75 9a.75.75 0 100-1.5.75.75 0 000 1.5zm-8.5 4.5a.75.75 0 100-1.5.75.75 0 000 1.5z" />
          </svg>
        );
      case 'closed':
        return (
          <svg className={iconSize[size]} fill="currentColor" viewBox="0 0 16 16">
            <path fillRule="evenodd" d="M2.343 13.657A8 8 0 1113.657 2.343 8 8 0 012.343 13.657zM6.03 4.97a.75.75 0 00-1.06 1.06L6.94 8 4.97 9.97a.75.75 0 101.06 1.06L8 9.06l1.97 1.97a.75.75 0 101.06-1.06L9.06 8l1.97-1.97a.75.75 0 10-1.06-1.06L8 6.94 6.03 4.97z" />
          </svg>
        );
    }
  };

  return (
    <span
      className={`pr-status-badge inline-flex items-center gap-1.5 font-medium rounded-md border ${statusColor} ${sizeClasses[size]}`}
      data-testid="pr-status-badge"
      data-status-badge={status}
      data-status={status}
    >
      {getIcon()}
      <span>{statusLabel}</span>
    </span>
  );
});

PRStatusBadge.displayName = 'PRStatusBadge';

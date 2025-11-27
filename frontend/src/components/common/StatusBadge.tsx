import React from 'react';

/**
 * StatusBadge - ステータスバッジコンポーネント
 *
 * 11/2のモダンデザインを踏襲したアニメーション付きバッジ
 *
 * Phase 6: パフォーマンス最適化
 * - React.memo適用
 * - statusConfigは既にコンポーネント外に定義済み（最適化済み）
 */

export type BadgeStatus = 'online' | 'offline' | 'loading' | 'success' | 'warning' | 'error';

interface StatusBadgeProps {
  status: BadgeStatus;
  text?: string;
  pulse?: boolean;
  className?: string;
}

// ステータス設定（既にコンポーネント外に定義済み）
const statusConfig: Record<BadgeStatus, { color: string; bg: string; text: string }> = {
  online: {
    color: 'text-white',
    bg: 'bg-gradient-to-r from-green-500 to-emerald-600',
    text: 'ONLINE',
  },
  offline: {
    color: 'text-white',
    bg: 'bg-gradient-to-r from-gray-500 to-gray-600',
    text: 'OFFLINE',
  },
  loading: {
    color: 'text-white',
    bg: 'bg-gradient-to-r from-blue-500 to-blue-600',
    text: 'LOADING',
  },
  success: {
    color: 'text-white',
    bg: 'bg-gradient-to-r from-green-500 to-emerald-600',
    text: 'SUCCESS',
  },
  warning: {
    color: 'text-white',
    bg: 'bg-gradient-to-r from-yellow-500 to-orange-600',
    text: 'WARNING',
  },
  error: {
    color: 'text-white',
    bg: 'bg-gradient-to-r from-red-500 to-red-600',
    text: 'ERROR',
  },
};

export const StatusBadge: React.FC<StatusBadgeProps> = React.memo(({
  status,
  text,
  pulse = true,
  className = '',
}) => {
  const config = statusConfig[status];
  const displayText = text || config.text;

  return (
    <span
      className={`
        inline-flex items-center gap-2
        px-4 py-1.5
        rounded-full
        text-sm font-semibold
        ${config.color}
        ${config.bg}
        ${pulse ? 'pulse-animation' : ''}
        shadow-md
        ${className}
      `}
    >
      {/* ステータスインジケーター */}
      <span className="relative flex h-2 w-2">
        {pulse && (
          <span
            className={`
              animate-ping absolute inline-flex h-full w-full rounded-full
              ${status === 'online' ? 'bg-white' : 'bg-white/50'}
              opacity-75
            `}
          />
        )}
        <span className="relative inline-flex rounded-full h-2 w-2 bg-white" />
      </span>

      {/* テキスト */}
      <span>{displayText}</span>
    </span>
  );
});

StatusBadge.displayName = 'StatusBadge';

/**
 * 使用例:
 *
 * <StatusBadge status="online" />
 * <StatusBadge status="loading" text="処理中..." />
 * <StatusBadge status="success" text="完了" pulse={false} />
 */

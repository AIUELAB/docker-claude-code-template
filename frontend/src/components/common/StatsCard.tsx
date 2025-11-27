import React from 'react';

interface StatsCardProps {
  title: string;
  value: string | number;
  icon?: string;
  trend?: {
    value: number;
    isPositive: boolean;
  };
  subtitle?: string;
  color?: 'blue' | 'green' | 'yellow' | 'purple' | 'red' | 'gray';
}

// グラデーション設定（コンポーネント外に定義してメモリ節約）
const GRADIENT_CLASSES = {
  blue: 'linear-gradient(135deg, rgba(59, 130, 246, 0.3) 0%, rgba(139, 92, 246, 0.3) 100%)',
  green: 'linear-gradient(135deg, rgba(16, 185, 129, 0.3) 0%, rgba(52, 211, 153, 0.3) 100%)',
  yellow: 'linear-gradient(135deg, rgba(245, 158, 11, 0.3) 0%, rgba(251, 191, 36, 0.3) 100%)',
  purple: 'linear-gradient(135deg, rgba(139, 92, 246, 0.3) 0%, rgba(167, 139, 250, 0.3) 100%)',
  red: 'linear-gradient(135deg, rgba(239, 68, 68, 0.3) 0%, rgba(248, 113, 113, 0.3) 100%)',
  gray: 'linear-gradient(135deg, rgba(107, 114, 128, 0.3) 0%, rgba(156, 163, 175, 0.3) 100%)',
} as const;

/**
 * 統計カードコンポーネント
 *
 * Phase 6: パフォーマンス最適化
 * - React.memo適用
 * - 静的設定をコンポーネント外に定義
 */
export const StatsCard: React.FC<StatsCardProps> = React.memo(({
  title,
  value,
  icon = '📊',
  trend,
  subtitle,
  color = 'blue',
}) => {

  return (
    <div
      className="rounded-xl p-6 transition-all duration-300 hover:scale-105 hover:shadow-2xl group relative overflow-hidden"
      style={{
        background: GRADIENT_CLASSES[color],
        backdropFilter: 'blur(20px)',
        border: '1px solid rgba(255, 255, 255, 0.3)',
        boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
      }}
    >
      {/* ホバー時のグロー効果 */}
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
        style={{
          background: 'linear-gradient(135deg, rgba(255,255,255,0.15) 0%, rgba(255,255,255,0.05) 100%)',
        }}
      />

      <div className="flex items-start justify-between relative z-10">
        <div className="flex-1">
          <div className="flex items-center space-x-2 mb-3">
            <div
              className="w-14 h-14 rounded-xl flex items-center justify-center text-3xl transition-all duration-300 group-hover:scale-110 group-hover:rotate-12"
              style={{
                background: 'rgba(255, 255, 255, 0.25)',
                backdropFilter: 'blur(10px)',
              }}
            >
              {icon}
            </div>
            <p className="text-sm font-semibold text-white/90">{title}</p>
          </div>
          <p className="text-5xl font-bold text-white mb-2 animate-pulse-slow">
            {typeof value === 'number' ? value.toLocaleString() : value}
          </p>
          {subtitle && (
            <p className="text-sm text-white/90 font-medium">{subtitle}</p>
          )}
        </div>
        {trend && (
          <div
            className={`flex items-center space-x-1 px-3 py-1 rounded-full ${
              trend.isPositive ? 'bg-green-500/30' : 'bg-red-500/30'
            } backdrop-blur-sm`}
          >
            <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
              {trend.isPositive ? (
                <path fillRule="evenodd" d="M5.293 9.707a1 1 0 010-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 01-1.414 1.414L11 7.414V15a1 1 0 11-2 0V7.414L6.707 9.707a1 1 0 01-1.414 0z" clipRule="evenodd" />
              ) : (
                <path fillRule="evenodd" d="M14.707 10.293a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 111.414-1.414L9 12.586V5a1 1 0 012 0v7.586l2.293-2.293a1 1 0 011.414 0z" clipRule="evenodd" />
              )}
            </svg>
            <span className="text-sm font-bold text-white">{Math.abs(trend.value)}%</span>
          </div>
        )}
      </div>
    </div>
  );
});

StatsCard.displayName = 'StatsCard';

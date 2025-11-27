import React from 'react';
import { ChangeDetail, SEVERITY_LABELS_JA } from '../../types/updates';

interface ChangeDetailCardProps {
  change: ChangeDetail;
  compact?: boolean;
}

/**
 * 変化詳細カード v2
 * Glassmorphism + ホバーアニメーション
 * - フィールド名
 * - 旧値→新値
 * - 差分
 * - 重要度バッジ
 */
export const ChangeDetailCard: React.FC<ChangeDetailCardProps> = React.memo(
  ({ change, compact = false }) => {
    const formatValue = (value: number | string | null | undefined): string => {
      if (value === null || value === undefined) return '-';
      if (typeof value === 'number') {
        return value.toLocaleString();
      }
      return String(value);
    };

    const getDiffDisplay = (): string | null => {
      if (change.diff === null || change.diff === undefined) return null;
      const sign = change.diff > 0 ? '+' : '';
      return `${sign}${change.diff.toLocaleString()}`;
    };

    // 重要度別スタイル
    const getSeverityBadgeStyle = () => {
      switch (change.severity) {
        case 'high':
          return {
            background: 'rgba(239, 68, 68, 0.3)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(239, 68, 68, 0.5)',
            color: 'white',
          };
        case 'medium':
          return {
            background: 'rgba(234, 179, 8, 0.3)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(234, 179, 8, 0.5)',
            color: 'white',
          };
        default: // low
          return {
            background: 'rgba(255, 255, 255, 0.25)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.4)',
            color: 'white',
          };
      }
    };

    const diffDisplay = getDiffDisplay();
    const badgeStyle = getSeverityBadgeStyle();

    if (compact) {
      return (
        <div
          className="change-detail-card-compact flex items-center justify-between py-3 px-2 border-b last:border-b-0 transition-all duration-200 hover:scale-[1.01]"
          style={{ borderColor: 'rgba(255, 255, 255, 0.15)' }}
          data-testid="change-detail"
        >
          <div className="flex-1">
            <span className="text-sm font-medium text-white/90">{change.field}</span>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-xs text-white/90">{formatValue(change.old_value)}</span>
              <svg className="w-3 h-3 text-white/85" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
              </svg>
              <span className="text-xs font-semibold text-white">{formatValue(change.new_value)}</span>
              {diffDisplay && (
                <span
                  className={`text-xs font-semibold ${
                    change.diff! > 0 ? 'text-green-300' : 'text-red-300'
                  }`}
                >
                  ({diffDisplay})
                </span>
              )}
            </div>
          </div>
          <span
            className="px-3 py-1 text-xs font-bold rounded-lg transition-all duration-200 hover:scale-105 ml-2"
            style={badgeStyle}
          >
            {SEVERITY_LABELS_JA[change.severity]}
          </span>
        </div>
      );
    }

    return (
      <div
        className="change-detail-card rounded-xl p-4 transition-all duration-200 hover:scale-[1.02]"
        style={{
          background: 'rgba(255, 255, 255, 0.1)',
          backdropFilter: 'blur(10px)',
          border: '1px solid rgba(255, 255, 255, 0.25)',
        }}
        data-testid="change-detail"
      >
        {/* ヘッダー */}
        <div className="flex items-center justify-between mb-3">
          <h4 className="text-sm font-semibold text-white">{change.field}</h4>
          <span
            className="px-3 py-1 text-xs font-bold rounded-lg transition-all duration-200 hover:scale-105"
            style={badgeStyle}
          >
            {SEVERITY_LABELS_JA[change.severity]}
          </span>
        </div>

        {/* 値の変化 */}
        <div className="flex items-center gap-3 mb-2">
          <div className="flex-1">
            <div className="text-xs text-white/90 mb-1">旧値</div>
            <div className="text-lg font-medium text-white/90">{formatValue(change.old_value)}</div>
          </div>
          <svg className="w-5 h-5 text-white/85 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
          </svg>
          <div className="flex-1">
            <div className="text-xs text-white/90 mb-1">新値</div>
            <div className="text-lg font-semibold text-white">{formatValue(change.new_value)}</div>
          </div>
        </div>

        {/* 差分 */}
        {diffDisplay && (
          <div className="mb-2">
            <div className="text-xs text-white/90 mb-1">差分</div>
            <div
              className={`text-xl font-bold ${
                change.diff! > 0 ? 'text-green-300' : 'text-red-300'
              }`}
            >
              {diffDisplay}
            </div>
          </div>
        )}

        {/* 理由 */}
        <div
          className="pt-3 border-t"
          style={{ borderColor: 'rgba(255, 255, 255, 0.2)' }}
        >
          <p className="text-sm text-white/80">{change.reason}</p>
        </div>
      </div>
    );
  }
);

ChangeDetailCard.displayName = 'ChangeDetailCard';

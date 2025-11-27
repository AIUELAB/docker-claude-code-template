import React, { useState } from 'react';
import {
  usePerformanceMonitoring,
  formatMetric,
  calculateMemoryUsage,
} from '../../hooks/usePerformanceMonitoring';

/**
 * パフォーマンスダッシュボード
 * Phase 6: パフォーマンス最適化とモニタリング
 *
 * 表示内容:
 * - Core Web Vitals (LCP, FID, CLS)
 * - ページロード時間
 * - メモリ使用量
 * - 全体的なパフォーマンススコア
 *
 * 開発モード専用（本番環境では非表示推奨）
 */

export const PerformanceDashboard: React.FC = () => {
  const [isExpanded, setIsExpanded] = useState(false);
  const { metrics, evaluation, getPerformanceScore } = usePerformanceMonitoring();

  const performanceScore = getPerformanceScore();
  const memoryUsagePercent = calculateMemoryUsage(metrics.memoryUsage);

  // 本番環境では非表示（開発/ステージング環境のみ）
  if (process.env.NODE_ENV === 'production') {
    return null;
  }

  /**
   * 評価に応じた色を取得
   */
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'good':
        return '#10b981'; // green-500
      case 'needs-improvement':
        return '#f59e0b'; // amber-500
      case 'poor':
        return '#ef4444'; // red-500
      default:
        return '#6b7280'; // gray-500
    }
  };

  /**
   * スコアに応じたグラデーション
   */
  const getScoreGradient = (score: number) => {
    if (score >= 80) {
      return 'linear-gradient(135deg, #10b981 0%, #059669 100%)'; // green
    } else if (score >= 50) {
      return 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)'; // amber
    } else {
      return 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)'; // red
    }
  };

  return (
    <div
      className="fixed bottom-20 right-4 z-50"
      role="region"
      aria-label="パフォーマンスダッシュボード"
    >
      {!isExpanded ? (
        /* 折りたたみ時: スコアバッジ */
        <button
          onClick={() => setIsExpanded(true)}
          className="flex items-center space-x-2 px-4 py-2 rounded-full shadow-lg transition-all duration-200 hover:scale-105"
          style={{
            background: getScoreGradient(performanceScore),
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          }}
          aria-label={`パフォーマンススコア: ${performanceScore}点 - ダッシュボードを表示`}
          aria-expanded={isExpanded}
        >
          <span className="text-white text-2xl" aria-hidden="true">
            ⚡
          </span>
          <span className="text-white font-bold text-sm">{performanceScore}</span>
        </button>
      ) : (
        /* 展開時: 詳細ダッシュボード */
        <div
          className="w-96 rounded-2xl shadow-2xl overflow-hidden"
          style={{
            background:
              'linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(240, 240, 250, 0.95) 100%)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.6)',
          }}
        >
          {/* ヘッダー */}
          <div
            className="flex items-center justify-between p-4 border-b border-gray-200"
            style={{
              background: getScoreGradient(performanceScore),
            }}
          >
            <div className="flex items-center space-x-2">
              <span className="text-2xl" aria-hidden="true">
                ⚡
              </span>
              <h3 className="text-lg font-bold text-white">Performance</h3>
              <span className="text-white/90 text-sm">({performanceScore}/100)</span>
            </div>
            <button
              onClick={() => setIsExpanded(false)}
              className="p-1 rounded-lg transition-all duration-200 hover:bg-white/20"
              aria-label="ダッシュボードを閉じる"
            >
              <svg
                className="w-5 h-5 text-white"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>

          {/* Core Web Vitals */}
          <div className="p-4 space-y-3">
            <h4 className="text-sm font-semibold text-gray-700 mb-3">
              📊 Core Web Vitals
            </h4>

            {/* LCP */}
            <MetricCard
              label="LCP"
              fullName="Largest Contentful Paint"
              value={formatMetric(metrics.lcp, 'ms')}
              status={evaluation.lcp}
              description="最大コンテンツの描画時間"
              threshold="< 2.5s が推奨"
            />

            {/* FID */}
            <MetricCard
              label="FID"
              fullName="First Input Delay"
              value={formatMetric(metrics.fid, 'ms')}
              status={evaluation.fid}
              description="初回入力遅延"
              threshold="< 100ms が推奨"
            />

            {/* CLS */}
            <MetricCard
              label="CLS"
              fullName="Cumulative Layout Shift"
              value={formatMetric(metrics.cls, 'score')}
              status={evaluation.cls}
              description="累積レイアウトシフト"
              threshold="< 0.1 が推奨"
            />
          </div>

          {/* その他のメトリクス */}
          <div className="p-4 pt-0 space-y-3">
            <h4 className="text-sm font-semibold text-gray-700 mb-3">
              🔍 その他のメトリクス
            </h4>

            {/* FCP */}
            <SimpleMetricCard
              label="FCP"
              fullName="First Contentful Paint"
              value={formatMetric(metrics.fcp, 'ms')}
            />

            {/* TTFB */}
            <SimpleMetricCard
              label="TTFB"
              fullName="Time to First Byte"
              value={formatMetric(metrics.ttfb, 'ms')}
            />

            {/* Page Load Time */}
            <SimpleMetricCard
              label="Load Time"
              fullName="Page Load Time"
              value={formatMetric(metrics.loadTime, 'ms')}
            />
          </div>

          {/* メモリ使用量 */}
          {metrics.memoryUsage && (
            <div className="p-4 pt-0">
              <h4 className="text-sm font-semibold text-gray-700 mb-3">
                💾 メモリ使用量
              </h4>
              <div
                className="p-3 rounded-lg"
                style={{
                  background: 'rgba(249, 250, 251, 0.8)',
                }}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-gray-700">JS Heap</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {formatMetric(metrics.memoryUsage.usedJSHeapSize, 'bytes')} /{' '}
                    {formatMetric(metrics.memoryUsage.jsHeapSizeLimit, 'bytes')}
                  </span>
                </div>
                {/* プログレスバー */}
                <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
                  <div
                    className="h-full transition-all duration-300"
                    style={{
                      width: `${memoryUsagePercent}%`,
                      background:
                        memoryUsagePercent > 80
                          ? '#ef4444'
                          : memoryUsagePercent > 60
                          ? '#f59e0b'
                          : '#10b981',
                    }}
                  />
                </div>
                <div className="text-xs text-gray-500 mt-1">
                  {memoryUsagePercent.toFixed(1)}% 使用中
                </div>
              </div>
            </div>
          )}

          {/* フッター */}
          <div
            className="p-4 border-t border-gray-200"
            style={{
              background: 'rgba(249, 250, 251, 0.8)',
            }}
          >
            <p className="text-xs text-gray-600 text-center">
              💡 開発モード専用 - 本番環境では非表示
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

/**
 * メトリクスカード（評価付き）
 */
interface MetricCardProps {
  label: string;
  fullName: string;
  value: string;
  status: 'good' | 'needs-improvement' | 'poor' | 'unknown';
  description: string;
  threshold: string;
}

const MetricCard: React.FC<MetricCardProps> = ({
  label,
  fullName,
  value,
  status,
  description,
  threshold,
}) => {
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'good':
        return '#10b981';
      case 'needs-improvement':
        return '#f59e0b';
      case 'poor':
        return '#ef4444';
      default:
        return '#6b7280';
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'good':
        return '良好';
      case 'needs-improvement':
        return '改善の余地';
      case 'poor':
        return '要改善';
      default:
        return '計測中';
    }
  };

  return (
    <div
      className="p-3 rounded-lg"
      style={{
        background: 'rgba(249, 250, 251, 0.8)',
        borderLeft: `4px solid ${getStatusColor(status)}`,
      }}
    >
      <div className="flex items-center justify-between mb-1">
        <div>
          <span className="text-sm font-bold text-gray-900">{label}</span>
          <span className="text-xs text-gray-500 ml-2">{fullName}</span>
        </div>
        <span className="text-lg font-bold text-gray-900">{value}</span>
      </div>
      <div className="flex items-center justify-between text-xs">
        <span className="text-gray-600">{description}</span>
        <span
          className="px-2 py-0.5 rounded-full text-white font-medium"
          style={{
            backgroundColor: getStatusColor(status),
          }}
        >
          {getStatusLabel(status)}
        </span>
      </div>
      <div className="text-xs text-gray-500 mt-1">{threshold}</div>
    </div>
  );
};

/**
 * シンプルなメトリクスカード
 */
interface SimpleMetricCardProps {
  label: string;
  fullName: string;
  value: string;
}

const SimpleMetricCard: React.FC<SimpleMetricCardProps> = ({ label, fullName, value }) => {
  return (
    <div
      className="p-3 rounded-lg flex items-center justify-between"
      style={{
        background: 'rgba(249, 250, 251, 0.8)',
      }}
    >
      <div>
        <span className="text-sm font-bold text-gray-900">{label}</span>
        <span className="text-xs text-gray-500 ml-2">{fullName}</span>
      </div>
      <span className="text-lg font-bold text-gray-900">{value}</span>
    </div>
  );
};

import React from 'react';
import { TipResponse } from '../../types/api';

interface TipCardProps {
  tip: TipResponse;
}

/**
 * Tipカード コンポーネント
 * Glassmorphism + パープルグラデーションデザイン
 */
export const TipCard: React.FC<TipCardProps> = ({ tip }) => {
  // カテゴリアイコン
  const getCategoryIcon = (category: string) => {
    const icons: Record<string, string> = {
      setting: '⚙️',
      prompt: '💬',
      shortcut: '⌨️',
      workflow: '🔄',
      command: '💻',
      config: '📝',
    };
    return icons[category] || '📌';
  };

  // タイプバッジの色
  const getTypeBadgeColor = (tipType: string) => {
    const colors: Record<string, string> = {
      quick_win: 'bg-gradient-to-r from-green-500/20 to-green-400/20 text-green-200',
      optimization: 'bg-gradient-to-r from-blue-500/20 to-blue-400/20 text-blue-200',
      troubleshooting: 'bg-gradient-to-r from-orange-500/20 to-orange-400/20 text-orange-200',
      best_practice: 'bg-gradient-to-r from-purple-500/20 to-purple-400/20 text-purple-200',
    };
    return colors[tipType] || 'bg-gray-500/20 text-gray-200';
  };

  // タイプ名（日本語）
  const getTypeLabel = (tipType: string) => {
    const labels: Record<string, string> = {
      quick_win: 'すぐに使える',
      optimization: '最適化',
      troubleshooting: 'トラブルシューティング',
      best_practice: 'ベストプラクティス',
    };
    return labels[tipType] || tipType;
  };

  // カテゴリ名（日本語）
  const getCategoryLabel = (category: string) => {
    const labels: Record<string, string> = {
      setting: '設定',
      prompt: 'プロンプト',
      shortcut: 'ショートカット',
      workflow: 'ワークフロー',
      command: 'コマンド',
      config: '設定ファイル',
    };
    return labels[category] || category;
  };

  // スコアの色
  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-400';
    if (score >= 60) return 'text-yellow-400';
    return 'text-orange-400';
  };

  return (
    <div
      className="group relative overflow-hidden rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-6 backdrop-blur-sm transition-all duration-300 hover:scale-[1.02] hover:border-purple-500/30 hover:shadow-xl hover:shadow-purple-500/10"
      style={{
        background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.05) 0%, rgba(196, 181, 253, 0.02) 100%)',
      }}
    >
      {/* カテゴリとタイプバッジ */}
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-2xl">{getCategoryIcon(tip.category)}</span>
          <span className="text-sm font-medium text-purple-300">
            {getCategoryLabel(tip.category)}
          </span>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${getTypeBadgeColor(tip.tip_type)}`}>
          {getTypeLabel(tip.tip_type)}
        </span>
      </div>

      {/* Tip内容 */}
      <p className="mb-4 text-base leading-relaxed text-gray-100">
        {tip.content_ja || tip.content}
      </p>

      {/* スコア表示 */}
      <div className="mb-4 flex items-center gap-4">
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-400">実用性</span>
          <span className={`text-sm font-bold ${getScoreColor(tip.practicality_score)}`}>
            {tip.practicality_score.toFixed(0)}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-gray-400">再現性</span>
          <span className={`text-sm font-bold ${getScoreColor(tip.reproducibility_score)}`}>
            {tip.reproducibility_score.toFixed(0)}
          </span>
        </div>
        <div className="ml-auto flex items-center gap-1 text-xs text-gray-500">
          {tip.extracted_by === 'ai' && '🤖 AI抽出'}
          {tip.extracted_by === 'pattern' && '🔍 パターン'}
          {tip.extracted_by === 'hybrid' && '⚡ ハイブリッド'}
        </div>
      </div>

      {/* ソース情報 */}
      {tip.source_url && (
        <div className="border-t border-white/10 pt-4">
          <a
            href={tip.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="group/link flex items-center gap-2 text-sm text-purple-400 transition-colors hover:text-purple-300"
          >
            <span className="truncate">{tip.source_title || 'ソース'}</span>
            <svg
              className="h-4 w-4 transition-transform group-hover/link:translate-x-1"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
            </svg>
          </a>
        </div>
      )}

      {/* ホバー時のグラデーション */}
      <div className="pointer-events-none absolute inset-0 rounded-xl bg-gradient-to-br from-purple-500/0 via-purple-500/0 to-purple-500/0 opacity-0 transition-opacity duration-300 group-hover:opacity-10" />
    </div>
  );
};

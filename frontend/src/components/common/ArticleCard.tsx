import React from 'react';
import { formatDate } from '../../utils/formatters';
import { TranslatedTitle } from './TranslatedTitle';

interface Article {
  canonical_url: string;
  site: string;
  lang: string;
  title: string;
  summary: string | null;
  published_at: string | null;
  reading_time: number | null;
  popularity_score: number;
  quality_score: number;
  security_score: number;
  compatibility_score: number;
  total_score: number;
  should_adopt: boolean;
  is_adopted: boolean;
}

interface ArticleCardProps {
  article: Article;
  onClick?: () => void;
  onCreatePR?: (articleUrl: string) => void;
}

// サイト設定（コンポーネント外に定義してメモリ節約）
const SITE_CONFIG = {
  openai: { icon: '🤖', name: 'OpenAI' },
  anthropic: { icon: '🔮', name: 'Anthropic' },
  cursor: { icon: '✨', name: 'Cursor' },
} as const;

/**
 * 記事カードコンポーネント v2
 * Glassmorphism + グリーングラデーション + ホバーアニメーション
 *
 * Phase 6: パフォーマンス最適化
 * - React.memo適用済み
 * - ヘルパー関数を外部ユーティリティ化
 * - 静的設定をコンポーネント外に定義
 */
export const ArticleCard: React.FC<ArticleCardProps> = React.memo(({ article, onClick, onCreatePR }) => {
  const config = SITE_CONFIG[article.site as keyof typeof SITE_CONFIG] || {
    icon: '📰',
    name: article.site.toUpperCase(),
  };

  return (
    <div
      onClick={onClick}
      className="article-card rounded-xl p-6 transition-all duration-300 hover:scale-[1.02] hover:shadow-2xl group relative overflow-hidden cursor-pointer"
      style={{
        background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(52, 211, 153, 0.15) 100%)',
        backdropFilter: 'blur(20px)',
        border: '1px solid rgba(255, 255, 255, 0.3)',
        boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
      }}
    >
      {/* ホバー時のグロー効果 */}
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
        style={{
          background: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%)',
        }}
      />

      {/* ヘッダー */}
      <div className="flex items-start justify-between mb-3 relative z-10">
        <div className="flex items-center space-x-2">
          <span
            className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold text-white transition-all duration-200 hover:scale-105"
            style={{
              background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.3) 0%, rgba(52, 211, 153, 0.3) 100%)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            {config.icon} {config.name}
          </span>
          {article.is_adopted && (
            <span
              className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold text-white transition-all duration-200 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(59, 130, 246, 0.3) 0%, rgba(147, 197, 253, 0.3) 100%)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              ✅ 採用済み
            </span>
          )}
          {article.should_adopt && !article.is_adopted && (
            <span
              className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold text-white transition-all duration-200 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(245, 158, 11, 0.3) 0%, rgba(251, 191, 36, 0.3) 100%)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              🌟 推奨
            </span>
          )}
        </div>
        <span className="text-xs text-white/85">{formatDate(article.published_at)}</span>
      </div>

      {/* タイトルとスコア */}
      <div className="flex items-start justify-between mb-3 relative z-10">
        <h3 className="text-lg font-semibold text-white mb-2 hover:text-white/90 transition-colors duration-200 flex-1 whitespace-normal break-words">
          <TranslatedTitle
            originalText={article.title}
            className="inline"
          />
        </h3>

        {/* 総合スコアバッジ */}
        <div className="ml-4">
          <div
            className="inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold text-white transition-all duration-300 group-hover:scale-110"
            style={{
              background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            <svg
              className="w-4 h-4 mr-1"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
            </svg>
            {article.total_score.toFixed(1)}
          </div>
        </div>
      </div>

      {/* サマリー */}
      {article.summary && (
        <p className="text-white/80 text-sm mb-4 relative z-10 whitespace-normal break-words">{article.summary}</p>
      )}

      {/* スコア詳細（プログレスバー） */}
      <div className="space-y-2 mb-4 relative z-10">
        <div className="grid grid-cols-2 gap-3 text-xs">
          <div>
            <div className="flex justify-between mb-1.5">
              <span className="text-white/90">人気度</span>
              <span className="font-medium text-white">{article.popularity_score.toFixed(0)}</span>
            </div>
            <div className="w-full bg-white/20 rounded-full h-1.5 overflow-hidden">
              <div
                className="h-1.5 rounded-full transition-all duration-500"
                style={{
                  width: `${article.popularity_score}%`,
                  background: 'linear-gradient(90deg, rgba(59, 130, 246, 0.8) 0%, rgba(147, 197, 253, 0.8) 100%)',
                }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between mb-1.5">
              <span className="text-white/90">品質</span>
              <span className="font-medium text-white">{article.quality_score.toFixed(0)}</span>
            </div>
            <div className="w-full bg-white/20 rounded-full h-1.5 overflow-hidden">
              <div
                className="h-1.5 rounded-full transition-all duration-500"
                style={{
                  width: `${article.quality_score}%`,
                  background: 'linear-gradient(90deg, rgba(16, 185, 129, 0.8) 0%, rgba(52, 211, 153, 0.8) 100%)',
                }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between mb-1.5">
              <span className="text-white/90">セキュリティ</span>
              <span className="font-medium text-white">{article.security_score.toFixed(0)}</span>
            </div>
            <div className="w-full bg-white/20 rounded-full h-1.5 overflow-hidden">
              <div
                className="h-1.5 rounded-full transition-all duration-500"
                style={{
                  width: `${article.security_score}%`,
                  background: 'linear-gradient(90deg, rgba(245, 158, 11, 0.8) 0%, rgba(251, 191, 36, 0.8) 100%)',
                }}
              />
            </div>
          </div>

          <div>
            <div className="flex justify-between mb-1.5">
              <span className="text-white/90">互換性</span>
              <span className="font-medium text-white">{article.compatibility_score.toFixed(0)}</span>
            </div>
            <div className="w-full bg-white/20 rounded-full h-1.5 overflow-hidden">
              <div
                className="h-1.5 rounded-full transition-all duration-500"
                style={{
                  width: `${article.compatibility_score}%`,
                  background: 'linear-gradient(90deg, rgba(139, 92, 246, 0.8) 0%, rgba(196, 181, 253, 0.8) 100%)',
                }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* フッター */}
      <div className="pt-3 border-t border-white/20 relative z-10">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center space-x-2 text-xs text-white/85">
            {article.reading_time && (
              <span>📖 {article.reading_time}分</span>
            )}
            <span className="inline-block w-1 h-1 rounded-full bg-white/40" />
            <span>{article.lang.toUpperCase()}</span>
          </div>
          <a
            href={article.canonical_url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="text-sm text-white hover:text-white/80 font-medium inline-flex items-center transition-colors duration-200"
          >
            詳細を見る
            <svg
              className="w-4 h-4 ml-1"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M14 5l7 7m0 0l-7 7m7-7H3"
              />
            </svg>
          </a>
        </div>

        {/* PR作成ボタン（高スコア記事のみ） */}
        {onCreatePR && article.total_score >= 70 && !article.is_adopted && (
          <button
            onClick={(e) => {
              e.stopPropagation();
              onCreatePR(article.canonical_url);
            }}
            className="w-full mt-2 px-4 py-2 rounded-lg text-white text-sm font-medium transition-all duration-300 hover:scale-105 flex items-center justify-center space-x-2 group/btn"
            style={{
              background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            <svg
              className="w-4 h-4 transition-transform duration-300 group-hover/btn:rotate-12"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            <span>GitHub PRを作成</span>
          </button>
        )}
      </div>
    </div>
  );
});

ArticleCard.displayName = 'ArticleCard';

export default ArticleCard;

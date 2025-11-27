import React from 'react';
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

interface ArticleGridCardProps {
  article: Article;
  onClick?: () => void;
  onCreatePR?: (articleUrl: string) => void;
}

export const ArticleGridCard: React.FC<ArticleGridCardProps> = ({ article, onClick, onCreatePR }) => {
  // サイト別設定（グラデーション＋バッジ）
  const siteConfig = {
    openai: {
      icon: '🤖',
      gradient: 'bg-gradient-to-r from-green-400 to-green-600',
      badgeColor: 'bg-green-100 text-green-800',
    },
    anthropic: {
      icon: '🔮',
      gradient: 'bg-gradient-to-r from-purple-400 to-purple-600',
      badgeColor: 'bg-purple-100 text-purple-800',
    },
    cursor: {
      icon: '✨',
      gradient: 'bg-gradient-to-r from-blue-400 to-blue-600',
      badgeColor: 'bg-blue-100 text-blue-800',
    },
  };

  const config = siteConfig[article.site as keyof typeof siteConfig] || {
    icon: '📰',
    gradient: 'bg-gradient-to-r from-gray-400 to-gray-600',
    badgeColor: 'bg-gray-100 text-gray-800',
  };

  // スコアの色判定
  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600';
    if (score >= 60) return 'text-yellow-600';
    return 'text-red-600';
  };

  // 日付フォーマット
  const formatDate = (dateStr: string | null) => {
    if (!dateStr) return 'N/A';
    const date = new Date(dateStr);
    return date.toLocaleDateString('ja-JP', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <div
      onClick={onClick}
      className="bg-white rounded-xl shadow-md hover:shadow-2xl transition-all duration-300 overflow-hidden card-hover cursor-pointer"
    >
      {/* カードヘッダー（サイトグラデーション帯） */}
      <div className={`h-2 ${config.gradient}`} />

      {/* カード本体 */}
      <div className="p-6">
        {/* ヘッダー行（サイトバッジ＋日付） */}
        <div className="flex items-center justify-between mb-3">
          <span className={`px-3 py-1 rounded-full text-xs font-semibold ${config.badgeColor}`}>
            {config.icon} {article.site.toUpperCase()}
          </span>
          <span className="text-xs text-gray-500">📅 {formatDate(article.published_at)}</span>
        </div>

        {/* タイトル */}
        <h3 className="text-lg font-bold text-gray-900 mb-3 hover:text-blue-600 whitespace-normal break-words">
          <a href={article.canonical_url} target="_blank" rel="noopener noreferrer">
            <TranslatedTitle
              originalText={article.title}
              className="inline"
            />
          </a>
        </h3>

        {/* 要約 */}
        {article.summary && (
          <p className="text-sm text-gray-600 mb-4 whitespace-normal break-words">
            📝 {article.summary}
          </p>
        )}

        {/* スコア表示 */}
        <div className="space-y-2 mb-4">
          {/* 総合スコア */}
          <div className="flex items-center text-sm">
            <span className="mr-2">⭐</span>
            <span className="font-bold">総合:</span>
            <span className={`ml-2 font-bold ${getScoreColor(article.total_score)}`}>
              {article.total_score.toFixed(1)}
            </span>
            <span className="text-gray-500 ml-1">/ 100</span>
          </div>

          {/* サブスコア（2行x2列） */}
          <div className="grid grid-cols-2 gap-2 text-xs text-gray-600">
            <div className="flex items-center">
              <span className="mr-1">🎯</span>
              <span className="font-medium">品質:</span>
              <span className={`ml-1 font-semibold ${getScoreColor(article.quality_score)}`}>
                {article.quality_score.toFixed(0)}
              </span>
            </div>
            <div className="flex items-center">
              <span className="mr-1">🛡️</span>
              <span className="font-medium">安全:</span>
              <span className={`ml-1 font-semibold ${getScoreColor(article.security_score)}`}>
                {article.security_score.toFixed(0)}
              </span>
            </div>
            <div className="flex items-center">
              <span className="mr-1">⚡</span>
              <span className="font-medium">互換:</span>
              <span className={`ml-1 font-semibold ${getScoreColor(article.compatibility_score)}`}>
                {article.compatibility_score.toFixed(0)}
              </span>
            </div>
            <div className="flex items-center">
              <span className="mr-1">📊</span>
              <span className="font-medium">人気:</span>
              <span className={`ml-1 font-semibold ${getScoreColor(article.popularity_score)}`}>
                {article.popularity_score.toFixed(0)}
              </span>
            </div>
          </div>

          {/* 読了時間 */}
          {article.reading_time && (
            <div className="text-xs text-gray-500">
              🕒 読了時間: 約{article.reading_time}分
            </div>
          )}
        </div>

        {/* ステータスバッジとアクション */}
        <div className="pt-4 border-t border-gray-200 space-y-2">
          {/* ステータスバッジ */}
          <div className="flex items-center space-x-2">
            {article.is_adopted && (
              <span className="px-3 py-1 inline-flex items-center text-xs font-bold rounded-full bg-gradient-to-r from-green-400 to-green-600 text-white">
                ✅ 採用済み
              </span>
            )}
            {article.should_adopt && !article.is_adopted && (
              <span className="px-3 py-1 inline-flex items-center text-xs font-bold rounded-full bg-gradient-to-r from-yellow-400 to-yellow-600 text-white">
                🌟 推奨
              </span>
            )}
          </div>

          {/* PR作成ボタン */}
          {!article.is_adopted && onCreatePR && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onCreatePR(article.canonical_url);
              }}
              className="w-full px-4 py-2 bg-gradient-to-r from-blue-500 to-blue-600 text-white text-sm font-semibold rounded-md hover:from-blue-600 hover:to-blue-700 transition-all duration-200 shadow-sm hover:shadow-md"
            >
              📄 PR作成
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

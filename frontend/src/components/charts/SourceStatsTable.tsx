import React from 'react';

interface SourceStat {
  site: string;
  article_count: number;
  evaluated_count: number;
  avg_score: number | null;
  latest_article_date: string | null;
}

interface SourceStatsTableProps {
  sources: SourceStat[];
}

export const SourceStatsTable: React.FC<SourceStatsTableProps> = ({ sources }) => {
  const siteConfig: Record<string, { icon: string; color: string }> = {
    openai: { icon: '🤖', color: 'text-green-600' },
    anthropic: { icon: '🔮', color: 'text-purple-600' },
    cursor: { icon: '✨', color: 'text-blue-600' },
  };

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
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200">
        <h3 className="text-lg font-semibold text-gray-900">📋 ソース別詳細統計</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                ソース
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                記事数
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                評価済み
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                平均スコア
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                最新記事
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {sources.map((source) => {
              const config = siteConfig[source.site] || { icon: '📰', color: 'text-gray-600' };
              return (
                <tr key={source.site} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <span className="text-2xl mr-2">{config.icon}</span>
                      <span className={`text-sm font-medium ${config.color}`}>
                        {source.site.toUpperCase()}
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm font-semibold text-gray-900">
                      {source.article_count.toLocaleString()}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm text-gray-900">
                      {source.evaluated_count.toLocaleString()}
                      <span className="text-xs text-gray-500 ml-1">
                        ({((source.evaluated_count / source.article_count) * 100).toFixed(0)}%)
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {source.avg_score !== null ? (
                      <div className="flex items-center">
                        <div className="text-sm font-medium text-gray-900">
                          {source.avg_score.toFixed(1)}
                        </div>
                        <div className="ml-2 w-16 bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{ width: `${source.avg_score}%` }}
                          />
                        </div>
                      </div>
                    ) : (
                      <span className="text-sm text-gray-400">N/A</span>
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {formatDate(source.latest_article_date)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};

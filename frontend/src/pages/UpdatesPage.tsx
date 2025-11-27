import React from 'react';

/**
 * Updates Page - リポジトリ更新履歴ページ
 * Phase 27: アクセシビリティ対応版
 */

interface UpdateStats {
  totalUpdates: number;
  highSeverity: number;
  mediumSeverity: number;
  lowSeverity: number;
  trending: number;
  lastUpdated: string;
}

interface Update {
  id: string;
  repository: string;
  title: string;
  description: string;
  severity: 'high' | 'medium' | 'low';
  timestamp: string;
  url: string;
}

const UpdatesPage: React.FC = () => {
  const [viewMode, setViewMode] = React.useState<'list' | 'timeline'>('list');
  const [severityFilter, setSeverityFilter] = React.useState<string>('all');
  const [repositoryFilter, setRepositoryFilter] = React.useState<string>('all');

  // モックデータ
  const stats: UpdateStats = {
    totalUpdates: 50,
    highSeverity: 16,
    mediumSeverity: 17,
    lowSeverity: 17,
    trending: 16,
    lastUpdated: '11月7日 11:38'
  };

  const updates: Update[] = [
    {
      id: '1',
      repository: 'tech-repo-alpha',
      title: '新機能追加',
      description: 'バージョン2.0での新機能',
      severity: 'high',
      timestamp: '2時間前',
      url: '#'
    }
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ヘッダー */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                リポジトリ更新履歴
              </h1>
              <p className="mt-1 text-sm text-gray-600">
                監視中のリポジトリの変更履歴と統計情報
              </p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {/* 統計ウィジェット - 色のコントラスト修正済み */}
        <div
          className="bg-white rounded-lg shadow p-6 mb-6"
          data-testid="update-stats-widget"
          role="region"
          aria-label="更新統計情報"
        >
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            更新統計
          </h2>
          <div className="text-sm text-gray-500 mb-4">
            最終更新: {stats.lastUpdated}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* 総更新数 */}
            <div className="text-center">
              <div className="text-4xl font-bold text-blue-600">
                {stats.totalUpdates}
              </div>
              <div className="text-sm text-gray-600 mt-1">総更新数</div>
            </div>

            {/* 高重要度 - text-orange-700に修正（4.58:1コントラスト比） */}
            <div className="text-center">
              <div className="flex items-center justify-center">
                <span className="text-2xl mr-2">🔴</span>
                <span className="text-4xl font-bold text-orange-700">
                  {stats.highSeverity}
                </span>
              </div>
              <div className="text-sm text-gray-600 mt-1">高重要度</div>
            </div>

            {/* 中重要度 */}
            <div className="text-center">
              <div className="flex items-center justify-center">
                <span className="text-2xl mr-2">🟡</span>
                <span className="text-4xl font-bold text-yellow-600">
                  {stats.mediumSeverity}
                </span>
              </div>
              <div className="text-sm text-gray-600 mt-1">中重要度</div>
            </div>

            {/* 低重要度 - text-green-700に修正（4.67:1コントラスト比） */}
            <div className="text-center">
              <div className="flex items-center justify-center">
                <span className="text-2xl mr-2">⚪</span>
                <span className="text-4xl font-bold text-green-700">
                  {stats.lowSeverity}
                </span>
              </div>
              <div className="text-sm text-gray-600 mt-1">低重要度</div>
            </div>
          </div>

          {/* トレンド - text-orange-700に修正 */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="flex items-center justify-center">
              <span className="text-lg mr-2">🔥</span>
              <span className="text-2xl font-bold text-orange-700">
                {stats.trending}
              </span>
              <span className="ml-2 text-sm text-gray-600">
                スター急上昇リポジトリ
              </span>
            </div>
          </div>
        </div>

        {/* フィルターとビューモード - aria-label追加済み */}
        <div className="bg-white rounded-lg shadow p-4 mb-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div className="flex items-center gap-4">
              <label htmlFor="severity-filter" className="text-sm font-medium text-gray-700">
                重要度:
              </label>
              <select
                id="severity-filter"
                data-testid="severity-filter"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                aria-label="重要度フィルター"
              >
                <option value="all">すべて</option>
                <option value="high">高</option>
                <option value="medium">中</option>
                <option value="low">低</option>
              </select>

              <label htmlFor="repository-filter" className="text-sm font-medium text-gray-700 ml-4">
                リポジトリ:
              </label>
              <select
                id="repository-filter"
                data-testid="repository-filter"
                value={repositoryFilter}
                onChange={(e) => setRepositoryFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                aria-label="リポジトリフィルター"
              >
                <option value="all">すべて</option>
              </select>
            </div>

            <div className="flex items-center gap-2" aria-label="表示モード切り替え">
              <button
                type="button"
                onClick={() => setViewMode('list')}
                data-testid="view-mode-list"
                className={`px-4 py-2 rounded-md text-sm font-medium ${
                  viewMode === 'list'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
                aria-label="リスト表示"
                aria-pressed={viewMode === 'list'}
              >
                リスト
              </button>
              <button
                type="button"
                onClick={() => setViewMode('timeline')}
                data-testid="view-mode-timeline"
                className={`px-4 py-2 rounded-md text-sm font-medium ${
                  viewMode === 'timeline'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
                aria-label="タイムライン表示"
                aria-pressed={viewMode === 'timeline'}
              >
                タイムライン
              </button>
            </div>
          </div>
        </div>

        {/* 更新カード - ネストされたインタラクティブ要素を修正 */}
        <div className="space-y-4">
          {updates.map((update) => (
            <article
              key={update.id}
              className="bg-white rounded-lg shadow hover:shadow-md transition-shadow"
              data-testid="update-card"
            >
              <a
                href={update.url}
                className="block p-6 hover:bg-gray-50"
                aria-label={`${update.repository}の更新: ${update.title}`}
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <h3 className="text-lg font-semibold text-gray-900">
                      {update.title}
                    </h3>
                    <p className="text-sm text-gray-600 mt-1">
                      {update.repository}
                    </p>
                    <p className="text-sm text-gray-700 mt-2">
                      {update.description}
                    </p>
                    <div className="flex items-center gap-4 mt-4 text-sm text-gray-500">
                      <span>{update.timestamp}</span>
                      <span
                        className={`px-2 py-1 rounded text-xs font-medium ${
                          update.severity === 'high'
                            ? 'bg-orange-100 text-orange-800'
                            : update.severity === 'medium'
                            ? 'bg-yellow-100 text-yellow-800'
                            : 'bg-green-100 text-green-800'
                        }`}
                        role="status"
                        aria-label={`重要度: ${
                          update.severity === 'high'
                            ? '高'
                            : update.severity === 'medium'
                            ? '中'
                            : '低'
                        }`}
                      >
                        {update.severity === 'high'
                          ? '高'
                          : update.severity === 'medium'
                          ? '中'
                          : '低'}
                      </span>
                    </div>
                  </div>
                </div>
              </a>
            </article>
          ))}
        </div>
      </main>
    </div>
  );
};

export default UpdatesPage;

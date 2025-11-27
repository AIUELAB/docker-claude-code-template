import React from 'react';

/**
 * Contributions Page - GitHub貢献管理ページ
 * Phase 27: アクセシビリティ対応版
 */

interface ContributionStats {
  totalContributions: number;
  issues: number;
  pullRequests: number;
  open: number;
  closed: number;
  merged: number;
  mergeRate: number;
  successRate: number;
}

interface Repository {
  name: string;
  contributions: number;
}

const ContributionsPage: React.FC = () => {
  const [viewMode, setViewMode] = React.useState<'list' | 'timeline'>('list');
  const [typeFilter, setTypeFilter] = React.useState<string>('all');
  const [statusFilter, setStatusFilter] = React.useState<string>('all');

  // モックデータ
  const stats: ContributionStats = {
    totalContributions: 60,
    issues: 20,
    pullRequests: 40,
    open: 34,
    closed: 16,
    merged: 10,
    mergeRate: 25.0,
    successRate: 43.3
  };

  const repositories: Repository[] = [
    { name: 'example/awesome-lib', contributions: 12 },
    { name: 'example/ml-framework', contributions: 12 },
    { name: 'example/web-toolkit', contributions: 12 }
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* ヘッダー */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                GitHub貢献管理
              </h1>
              <p className="mt-1 text-sm text-gray-600">
                Issue・Pull Requestの履歴と統計情報
              </p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {/* 貢献統計ウィジェット - 色のコントラスト修正済み */}
        <div
          className="bg-white rounded-lg shadow p-6 mb-6"
          data-testid="contribution-stats-widget"
          role="region"
          aria-label="貢献統計情報"
        >
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            貢献統計
          </h2>
          <div className="text-sm text-gray-500 mb-4">
            最終更新: 11月7日 11:38
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* 総貢献数 */}
            <div className="text-center">
              <div className="text-4xl font-bold text-purple-600">
                {stats.totalContributions}
              </div>
              <div className="text-sm text-gray-600 mt-1">総貢献数</div>
            </div>

            {/* Issue数 - text-orange-700に修正（4.58:1コントラスト比） */}
            <div className="text-center">
              <div className="flex items-center justify-center">
                <span className="text-2xl mr-2">🐛</span>
                <span className="text-4xl font-bold text-orange-700">
                  {stats.issues}
                </span>
              </div>
              <div className="text-sm text-gray-600 mt-1">Issue</div>
            </div>

            {/* Pull Request数 */}
            <div className="text-center">
              <div className="flex items-center justify-center">
                <span className="text-2xl mr-2">📬</span>
                <span className="text-4xl font-bold text-blue-600">
                  {stats.pullRequests}
                </span>
              </div>
              <div className="text-sm text-gray-600 mt-1">Pull Request</div>
            </div>
          </div>

          {/* ステータス分布 */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* オープン - text-green-700に修正（4.67:1コントラスト比） */}
              <div className="flex items-center justify-center">
                <span className="text-lg mr-2">✅</span>
                <span className="text-2xl font-bold text-green-700">
                  {stats.open}
                </span>
                <span className="ml-2 text-sm text-gray-600">オープン</span>
              </div>

              {/* クローズ */}
              <div className="flex items-center justify-center">
                <span className="text-lg mr-2">🔒</span>
                <span className="text-2xl font-bold text-gray-600">
                  {stats.closed}
                </span>
                <span className="ml-2 text-sm text-gray-600">クローズ</span>
              </div>

              {/* マージ済み */}
              <div className="flex items-center justify-center">
                <span className="text-lg mr-2">🎉</span>
                <span className="text-2xl font-bold text-purple-600">
                  {stats.merged}
                </span>
                <span className="ml-2 text-sm text-gray-600">マージ済み</span>
              </div>
            </div>
          </div>

          {/* マージ率と成功率 */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* マージ率 */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">
                    マージ率
                  </span>
                  <span className="text-sm font-bold text-purple-600">
                    {stats.mergeRate}%
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-purple-600 h-2 rounded-full"
                    style={{ width: `${stats.mergeRate}%` }}
                    role="progressbar"
                    aria-valuenow={stats.mergeRate}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-label={`マージ率 ${stats.mergeRate}%`}
                  />
                </div>
              </div>

              {/* 成功率 - text-green-700に修正 */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-700">
                    成功率
                  </span>
                  <span className="text-sm font-bold text-green-700">
                    {stats.successRate}%
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-green-600 h-2 rounded-full"
                    style={{ width: `${stats.successRate}%` }}
                    role="progressbar"
                    aria-valuenow={stats.successRate}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-label={`成功率 ${stats.successRate}%`}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* リポジトリ別貢献 */}
          <div className="mt-6 pt-6 border-t border-gray-200">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              📦 リポジトリ別
            </h3>
            <ul className="space-y-2" role="list">
              {repositories.map((repo) => (
                <li
                  key={repo.name}
                  className="flex items-center justify-between"
                >
                  <span className="text-sm text-gray-700">{repo.name}</span>
                  <span className="text-sm font-medium text-gray-900">
                    {repo.contributions}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* フィルターとビューモード - aria-label追加済み */}
        <div className="bg-white rounded-lg shadow p-4 mb-6">
          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div className="flex items-center gap-4">
              <label htmlFor="type-filter" className="text-sm font-medium text-gray-700">
                タイプ:
              </label>
              <select
                id="type-filter"
                data-testid="type-filter"
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                aria-label="タイプフィルター"
              >
                <option value="all">すべて</option>
                <option value="issue">Issue</option>
                <option value="pr">Pull Request</option>
              </select>

              <label htmlFor="status-filter" className="text-sm font-medium text-gray-700 ml-4">
                ステータス:
              </label>
              <select
                id="status-filter"
                data-testid="status-filter"
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                aria-label="ステータスフィルター"
              >
                <option value="all">すべて</option>
                <option value="open">オープン</option>
                <option value="closed">クローズ</option>
                <option value="merged">マージ済み</option>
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

        {/* 貢献一覧メッセージ */}
        <div className="bg-white rounded-lg shadow p-6 text-center text-gray-500">
          <p>60件の貢献履歴</p>
        </div>
      </main>
    </div>
  );
};

export default ContributionsPage;

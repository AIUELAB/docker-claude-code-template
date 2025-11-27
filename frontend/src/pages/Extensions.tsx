import React, { useState, useEffect } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useProjectMatrix, useAdoptionHistory, useRescanMatrix } from '../hooks/useExtensions';
import { useAutoRefresh } from '../hooks/useAutoRefresh';
import { TranslatedTitle } from '../components/common/TranslatedTitle';

export const Extensions: React.FC = () => {
  // URLパラメータからの初期値読み込み
  const getInitialFilters = () => {
    const params = new URLSearchParams(window.location.search);
    return {
      siteFilter: params.get('site') || '',
      minScoreFilter: params.get('min_score') || '',
      sortBy: params.get('sort_by') || 'timestamp',
      sortOrder: params.get('order') || 'desc',
      matrixSortBy: params.get('matrix_sort_by') || 'project_name',
      matrixSortOrder: params.get('matrix_order') || 'asc',
      page: parseInt(params.get('page') || '1', 10),
      perPage: parseInt(params.get('per_page') || '10', 10),
    };
  };

  const initialFilters = getInitialFilters();

  // Adoption history filter state
  const [siteFilter, setSiteFilter] = useState<string>(initialFilters.siteFilter);
  const [minScoreFilter, setMinScoreFilter] = useState<string>(initialFilters.minScoreFilter);
  const [sortBy, setSortBy] = useState<string>(initialFilters.sortBy);
  const [sortOrder, setSortOrder] = useState<string>(initialFilters.sortOrder);
  const [currentPage, setCurrentPage] = useState<number>(initialFilters.page);
  const [itemsPerPage, setItemsPerPage] = useState<number>(initialFilters.perPage);

  // Project matrix sort state
  const [matrixSortBy, setMatrixSortBy] = useState<string>(initialFilters.matrixSortBy);
  const [matrixSortOrder, setMatrixSortOrder] = useState<string>(initialFilters.matrixSortOrder);

  // 表示モード切り替え（テーブル/タイル）
  const [viewMode, setViewMode] = useState<'table' | 'grid'>(() => {
    const saved = localStorage.getItem('extensionsViewMode');
    return (saved as 'table' | 'grid') || 'grid'; // デフォルトはタイル表示
  });

  // LocalStorageに表示モードを保存
  useEffect(() => {
    localStorage.setItem('extensionsViewMode', viewMode);
  }, [viewMode]);

  // URL更新関数
  const updateURL = () => {
    const params = new URLSearchParams();

    // Adoption history filters
    if (siteFilter) params.set('site', siteFilter);
    if (minScoreFilter) params.set('min_score', minScoreFilter);
    if (sortBy !== 'timestamp') params.set('sort_by', sortBy);
    if (sortOrder !== 'desc') params.set('order', sortOrder);
    if (currentPage !== 1) params.set('page', String(currentPage));
    if (itemsPerPage !== 10) params.set('per_page', String(itemsPerPage));

    // Project matrix filters
    if (matrixSortBy !== 'project_name') params.set('matrix_sort_by', matrixSortBy);
    if (matrixSortOrder !== 'asc') params.set('matrix_order', matrixSortOrder);

    const queryString = params.toString();
    const newURL = queryString ? `?${queryString}` : window.location.pathname;
    window.history.replaceState({}, '', newURL);
  };

  // フィルター変更時にURL更新
  useEffect(() => {
    updateURL();
  }, [siteFilter, minScoreFilter, sortBy, sortOrder, currentPage, itemsPerPage, matrixSortBy, matrixSortOrder]);

  // React Query client and rescan functionality
  const queryClient = useQueryClient();
  const { rescan } = useRescanMatrix();
  const [isRescanning, setIsRescanning] = useState(false);
  const [rescanInfo, setRescanInfo] = useState<{ completedAt?: string; duration?: number } | null>(null);

  const handleRescan = async () => {
    try {
      setIsRescanning(true);
      const result = await rescan();

      // キャッシュを無効化して最新データを表示
      queryClient.setQueryData(['extensions', 'matrix', { sortBy: matrixSortBy, order: matrixSortOrder }], {
        projects: result.projects,
        total: result.total,
      });

      setRescanInfo({
        completedAt: result.scan_completed_at,
        duration: result.scan_duration_seconds,
      });

      // 3秒後にスキャン情報を非表示
      setTimeout(() => setRescanInfo(null), 3000);
    } catch (error) {
      console.error('Rescan failed:', error);
      alert('再スキャンに失敗しました。');
    } finally {
      setIsRescanning(false);
    }
  };

  // 自動更新機能のState
  const [autoRefreshEnabled, setAutoRefreshEnabled] = useState(() => {
    const saved = localStorage.getItem('autoRefreshEnabled');
    return saved ? JSON.parse(saved) : false;
  });
  const [autoRefreshInterval, setAutoRefreshInterval] = useState(() => {
    const saved = localStorage.getItem('autoRefreshInterval');
    return saved ? parseInt(saved, 10) : 60000; // デフォルト60秒
  });
  const [newDataAvailable, setNewDataAvailable] = useState(false);

  // 自動更新フック
  const { isChecking, lastCheckTime } = useAutoRefresh({
    enabled: autoRefreshEnabled,
    interval: autoRefreshInterval,
    onRefresh: () => {
      setNewDataAvailable(true);
      // 3秒後に新データ通知を非表示
      setTimeout(() => setNewDataAvailable(false), 3000);
    },
  });

  // LocalStorageに設定を保存
  useEffect(() => {
    localStorage.setItem('autoRefreshEnabled', JSON.stringify(autoRefreshEnabled));
  }, [autoRefreshEnabled]);

  useEffect(() => {
    localStorage.setItem('autoRefreshInterval', String(autoRefreshInterval));
  }, [autoRefreshInterval]);

  const { data: matrixData, isLoading: matrixLoading, error: matrixError } = useProjectMatrix({
    sortBy: matrixSortBy,
    order: matrixSortOrder,
  });
  const { data: historyData, isLoading: historyLoading, error: historyError } = useAdoptionHistory({
    site: siteFilter || undefined,
    minScore: minScoreFilter ? parseFloat(minScoreFilter) : undefined,
    sortBy,
    order: sortOrder,
    page: currentPage,
    perPage: itemsPerPage,
  });

  const projects = matrixData?.projects || [];
  const history = historyData?.history || [];

  const handleClearFilters = () => {
    setSiteFilter('');
    setMinScoreFilter('');
    setSortBy('timestamp');
    setSortOrder('desc');
    setCurrentPage(1);
  };

  // フィルター変更時にページをリセット
  useEffect(() => {
    setCurrentPage(1);
  }, [siteFilter, minScoreFilter, sortBy, sortOrder, itemsPerPage]);

  // ローディング状態（v2）
  if (matrixLoading || historyLoading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div
          className="flex items-center justify-center h-64 rounded-xl p-8"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="text-center">
            <svg
              className="animate-spin h-12 w-12 mx-auto mb-4 text-white"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              ></path>
            </svg>
            <p className="text-white text-lg font-medium">拡張機能を読み込み中...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* ヘッダー（v2） */}
      <div
        className="mb-6 rounded-xl p-6 transition-all duration-300"
        style={{
          background: 'rgba(255, 255, 255, 0.15)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        }}
      >
        <h1 className="text-3xl font-bold text-white mb-2">🔧 拡張機能管理</h1>
        <p className="text-white/80">
          導入済み拡張機能とプロジェクト別のMCPサーバー検出状況
        </p>
      </div>

      {/* 採用履歴セクション */}
      <div className="mb-8">
        <div
          className="mb-4 rounded-xl p-4"
          style={{
            background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.15) 0%, rgba(251, 207, 232, 0.15) 100%)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <h2 className="text-2xl font-bold text-white">📜 採用履歴</h2>
        </div>

        {/* エラー状態（v2） */}
        {historyError && (
          <div
            className="rounded-xl p-4 mb-4"
            style={{
              background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.2) 0%, rgba(220, 38, 38, 0.2) 100%)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
            }}
          >
            <div className="flex items-center">
              <svg className="h-6 w-6 text-red-300 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p className="text-sm text-white">エラー: {(historyError as Error).message}</p>
            </div>
          </div>
        )}

        {/* フィルター・ソートコントロール（v2） */}
        <div
          className="rounded-xl p-4 mb-4"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            {/* サイトフィルター */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                サイト
              </label>
              <select
                value={siteFilter}
                onChange={(e) => setSiteFilter(e.target.value)}
                className="w-full rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400 placeholder-white/60"
                style={{ backdropFilter: 'blur(10px)' }}
              >
                <option value="" className="bg-gray-800">すべて</option>
                <option value="openai" className="bg-gray-800">OpenAI</option>
                <option value="anthropic" className="bg-gray-800">Anthropic</option>
              </select>
            </div>

            {/* スコアフィルター */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                最小スコア
              </label>
              <input
                type="number"
                value={minScoreFilter}
                onChange={(e) => setMinScoreFilter(e.target.value)}
                placeholder="0-100"
                min="0"
                max="100"
                className="w-full rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400 placeholder-white/60"
                style={{ backdropFilter: 'blur(10px)' }}
              />
            </div>

            {/* ソート項目 */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                ソート項目
              </label>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="w-full rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400"
                style={{ backdropFilter: 'blur(10px)' }}
              >
                <option value="timestamp" className="bg-gray-800">タイムスタンプ</option>
                <option value="score" className="bg-gray-800">スコア</option>
                <option value="site" className="bg-gray-800">サイト</option>
              </select>
            </div>

            {/* ソート順序 */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                順序
              </label>
              <select
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value)}
                className="w-full rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400"
                style={{ backdropFilter: 'blur(10px)' }}
              >
                <option value="desc" className="bg-gray-800">降順</option>
                <option value="asc" className="bg-gray-800">昇順</option>
              </select>
            </div>

            {/* クリアボタン */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                &nbsp;
              </label>
              <button
                onClick={handleClearFilters}
                className="w-full px-4 py-2 rounded-md text-white transition-all duration-200 hover:scale-105"
                style={{
                  background: 'rgba(255, 255, 255, 0.2)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                クリア
              </button>
            </div>

            {/* 表示モード切り替え */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                表示モード
              </label>
              <div className="flex space-x-2">
                <button
                  onClick={() => setViewMode('table')}
                  className={`flex-1 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-pink-400 transition-all duration-200 hover:scale-105 ${
                    viewMode === 'table'
                      ? 'text-white shadow-md'
                      : 'text-white/90'
                  }`}
                  style={{
                    background: viewMode === 'table'
                      ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  📋 テーブル
                </button>
                <button
                  onClick={() => setViewMode('grid')}
                  className={`flex-1 px-4 py-2 rounded-md focus:outline-none focus:ring-2 focus:ring-pink-400 transition-all duration-200 hover:scale-105 ${
                    viewMode === 'grid'
                      ? 'text-white shadow-md'
                      : 'text-white/90'
                  }`}
                  style={{
                    background: viewMode === 'grid'
                      ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  🎴 タイル
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* 採用履歴表示エリア */}
        {history.length === 0 ? (
          // 空状態（v2）
          <div
            className="rounded-xl p-8 text-center"
            style={{
              background: 'rgba(255, 255, 255, 0.1)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.2)',
            }}
          >
            <div className="text-6xl mb-4">📦</div>
            <h3 className="text-2xl font-bold text-white mb-2">採用履歴がありません</h3>
            <p className="text-white/90">フィルターを変更するか、新しい拡張機能を採用してください</p>
          </div>
        ) : viewMode === 'table' ? (
          // テーブル表示（v2）
          <div
            className="rounded-xl overflow-hidden"
            style={{
              background: 'rgba(255, 255, 255, 0.1)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-white/20">
                <thead style={{ background: 'rgba(255, 255, 255, 0.1)' }}>
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      タイムスタンプ
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      タイトル
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      サイト
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      スコア
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      GitHub Issue
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      ステータス
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/10">
                  {history.map((item, index) => (
                    <tr key={index} className="hover:bg-white/5 transition-colors duration-200">
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-white/90">
                        {item.timestamp ? new Date(item.timestamp).toLocaleString('ja-JP') : '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-white">
                        <a href={item.url} target="_blank" rel="noopener noreferrer" className="text-pink-300 hover:text-pink-200 transition-colors duration-200">
                          <TranslatedTitle
                            originalText={item.title}
                            className="inline"
                          />
                        </a>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm">
                        <span
                          className="px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full text-white"
                          style={{
                            background: item.site === 'openai'
                              ? 'linear-gradient(135deg, rgba(59, 130, 246, 0.4) 0%, rgba(147, 197, 253, 0.4) 100%)'
                              : item.site === 'anthropic'
                              ? 'linear-gradient(135deg, rgba(139, 92, 246, 0.4) 0%, rgba(196, 181, 253, 0.4) 100%)'
                              : 'linear-gradient(135deg, rgba(107, 114, 128, 0.4) 0%, rgba(156, 163, 175, 0.4) 100%)',
                            border: '1px solid rgba(255, 255, 255, 0.3)',
                          }}
                        >
                          {item.site}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-white font-medium">
                        {item.score.toFixed(1)}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-pink-300">
                        {item.github_issue ? (
                          <a href={item.github_issue} target="_blank" rel="noopener noreferrer" className="hover:text-pink-200 transition-colors duration-200">
                            Issue #{item.github_issue.split('/').pop()}
                          </a>
                        ) : '-'}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className="px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full text-white"
                          style={{
                            background: item.status === 'adopted'
                              ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)'
                              : 'linear-gradient(135deg, rgba(239, 68, 68, 0.4) 0%, rgba(220, 38, 38, 0.4) 100%)',
                            border: '1px solid rgba(255, 255, 255, 0.3)',
                          }}
                        >
                          {item.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          // グリッド/タイル表示（v2 - ピンクグラデーション）
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {history.map((item, index) => (
              <div
                key={index}
                className="rounded-xl transition-all duration-300 hover:scale-[1.02] hover:shadow-2xl group relative overflow-hidden"
                style={{
                  background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.15) 0%, rgba(251, 207, 232, 0.15) 100%)',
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

                {/* カードヘッダー（サイトバッジ） */}
                <div
                  className="h-2"
                  style={{
                    background: item.site === 'openai'
                      ? 'linear-gradient(to right, rgba(59, 130, 246, 0.6), rgba(147, 197, 253, 0.6))'
                      : item.site === 'anthropic'
                      ? 'linear-gradient(to right, rgba(139, 92, 246, 0.6), rgba(196, 181, 253, 0.6))'
                      : 'linear-gradient(to right, rgba(107, 114, 128, 0.6), rgba(156, 163, 175, 0.6))',
                  }}
                />

                {/* カード本体 */}
                <div className="p-6 relative z-10">
                  {/* タイトル */}
                  <h3 className="text-lg font-bold text-white mb-3 hover:text-pink-200 transition-colors duration-200 whitespace-normal break-words">
                    <a href={item.url} target="_blank" rel="noopener noreferrer">
                      <TranslatedTitle
                        originalText={item.title}
                        className="inline"
                      />
                    </a>
                  </h3>

                  {/* メタ情報 */}
                  <div className="space-y-2 mb-4">
                    {/* タイムスタンプ */}
                    <div className="flex items-center text-sm text-white/90">
                      <span className="mr-2">🕒</span>
                      {item.timestamp ? new Date(item.timestamp).toLocaleString('ja-JP') : '-'}
                    </div>

                    {/* サイト名 */}
                    <div className="flex items-center">
                      <span className="mr-2">🌐</span>
                      <span
                        className="px-3 py-1 text-xs font-semibold rounded-full text-white"
                        style={{
                          background: item.site === 'openai'
                            ? 'linear-gradient(135deg, rgba(59, 130, 246, 0.4) 0%, rgba(147, 197, 253, 0.4) 100%)'
                            : item.site === 'anthropic'
                            ? 'linear-gradient(135deg, rgba(139, 92, 246, 0.4) 0%, rgba(196, 181, 253, 0.4) 100%)'
                            : 'linear-gradient(135deg, rgba(107, 114, 128, 0.4) 0%, rgba(156, 163, 175, 0.4) 100%)',
                          border: '1px solid rgba(255, 255, 255, 0.3)',
                        }}
                      >
                        {item.site}
                      </span>
                    </div>

                    {/* スコア */}
                    <div className="flex items-center text-sm">
                      <span className="mr-2">⭐</span>
                      <span className="font-bold text-white">{item.score.toFixed(1)}</span>
                      <span className="text-white/90 ml-1">/ 100</span>
                    </div>

                    {/* GitHub Issue */}
                    {item.github_issue && (
                      <div className="flex items-center text-sm">
                        <span className="mr-2">🔗</span>
                        <a
                          href={item.github_issue}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-pink-300 hover:text-pink-200 transition-colors duration-200"
                        >
                          Issue #{item.github_issue.split('/').pop()}
                        </a>
                      </div>
                    )}
                  </div>

                  {/* ステータスバッジ */}
                  <div className="pt-4 border-t border-white/20">
                    <span
                      className="px-4 py-2 inline-flex items-center text-xs font-bold rounded-full text-white"
                      style={{
                        background: item.status === 'adopted'
                          ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)'
                          : 'linear-gradient(135deg, rgba(239, 68, 68, 0.4) 0%, rgba(220, 38, 38, 0.4) 100%)',
                        border: '1px solid rgba(255, 255, 255, 0.3)',
                      }}
                    >
                      {item.status === 'adopted' ? '✅ 採用済み' : '❌ 却下済み'}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* ページネーションコントロール（v2） */}
        {historyData && historyData.total > 0 && (
          <div
            className="rounded-xl p-4 mt-4"
            style={{
              background: 'rgba(255, 255, 255, 0.15)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            <div className="flex items-center justify-between">
              {/* 左側: 表示件数選択 */}
              <div className="flex items-center space-x-2">
                <label className="text-sm text-white">表示件数:</label>
                <select
                  value={itemsPerPage}
                  onChange={(e) => setItemsPerPage(Number(e.target.value))}
                  className="rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400"
                  style={{ backdropFilter: 'blur(10px)' }}
                >
                  <option value="10" className="bg-gray-800">10件</option>
                  <option value="20" className="bg-gray-800">20件</option>
                  <option value="50" className="bg-gray-800">50件</option>
                </select>
                <span className="text-sm text-white/90">
                  全{historyData.total}件中 {(currentPage - 1) * itemsPerPage + 1}-
                  {Math.min(currentPage * itemsPerPage, historyData.total)}件を表示
                </span>
              </div>

              {/* 右側: ページ移動ボタン */}
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setCurrentPage(1)}
                  disabled={!historyData.has_previous}
                  className={`px-3 py-1 rounded-md transition-all duration-200 ${
                    historyData.has_previous
                      ? 'text-white hover:scale-105'
                      : 'text-white/40 cursor-not-allowed'
                  }`}
                  style={{
                    background: historyData.has_previous
                      ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  最初
                </button>
                <button
                  onClick={() => setCurrentPage((prev) => Math.max(1, prev - 1))}
                  disabled={!historyData.has_previous}
                  className={`px-3 py-1 rounded-md transition-all duration-200 ${
                    historyData.has_previous
                      ? 'text-white hover:scale-105'
                      : 'text-white/40 cursor-not-allowed'
                  }`}
                  style={{
                    background: historyData.has_previous
                      ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  前へ
                </button>
                <span className="text-sm text-white">
                  {currentPage} / {historyData.total_pages}
                </span>
                <button
                  onClick={() => setCurrentPage((prev) => Math.min(historyData.total_pages, prev + 1))}
                  disabled={!historyData.has_next}
                  className={`px-3 py-1 rounded-md transition-all duration-200 ${
                    historyData.has_next
                      ? 'text-white hover:scale-105'
                      : 'text-white/40 cursor-not-allowed'
                  }`}
                  style={{
                    background: historyData.has_next
                      ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  次へ
                </button>
                <button
                  onClick={() => setCurrentPage(historyData.total_pages)}
                  disabled={!historyData.has_next}
                  className={`px-3 py-1 rounded-md transition-all duration-200 ${
                    historyData.has_next
                      ? 'text-white hover:scale-105'
                      : 'text-white/40 cursor-not-allowed'
                  }`}
                  style={{
                    background: historyData.has_next
                      ? 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  最後
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* プロジェクトマトリクスセクション */}
      <div>
        <div
          className="flex items-center justify-between mb-4 rounded-xl p-4"
          style={{
            background: 'linear-gradient(135deg, rgba(236, 72, 153, 0.15) 0%, rgba(251, 207, 232, 0.15) 100%)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <h2 className="text-2xl font-bold text-white">📊 プロジェクト別拡張機能マトリクス</h2>
          <button
            onClick={handleRescan}
            disabled={isRescanning}
            className={`px-4 py-2 rounded-md font-medium transition-all duration-200 ${
              isRescanning
                ? 'cursor-not-allowed text-white/80'
                : 'hover:scale-105 text-white'
            }`}
            style={{
              background: isRescanning
                ? 'rgba(255, 255, 255, 0.1)'
                : 'linear-gradient(135deg, rgba(236, 72, 153, 0.4) 0%, rgba(251, 207, 232, 0.4) 100%)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            {isRescanning ? (
              <span className="flex items-center">
                <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                スキャン中...
              </span>
            ) : (
              '🔄 再スキャン'
            )}
          </button>
        </div>

        {/* スキャン完了通知（v2） */}
        {rescanInfo && (
          <div
            className="rounded-xl p-4 mb-4"
            style={{
              background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.2) 0%, rgba(52, 211, 153, 0.2) 100%)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(16, 185, 129, 0.4)',
            }}
          >
            <p className="text-sm text-white">
              ✅ スキャン完了（{rescanInfo.duration}秒） - {new Date(rescanInfo.completedAt!).toLocaleString('ja-JP')}
            </p>
          </div>
        )}

        {/* マトリクスエラー状態（v2） */}
        {matrixError && (
          <div
            className="rounded-xl p-4 mb-4"
            style={{
              background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.2) 0%, rgba(220, 38, 38, 0.2) 100%)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
            }}
          >
            <p className="text-sm text-white">エラー: {(matrixError as Error).message}</p>
          </div>
        )}

        {/* プロジェクトマトリクス ソートコントロール（v2） */}
        <div
          className="rounded-xl p-4 mb-4"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          }}
        >
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* ソート項目 */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                ソート項目
              </label>
              <select
                value={matrixSortBy}
                onChange={(e) => setMatrixSortBy(e.target.value)}
                className="w-full rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400"
                style={{ backdropFilter: 'blur(10px)' }}
              >
                <option value="project_name" className="bg-gray-800">プロジェクト名</option>
                <option value="mcp_count" className="bg-gray-800">MCP数</option>
                <option value="stack" className="bg-gray-800">スタック数</option>
              </select>
            </div>

            {/* ソート順序 */}
            <div>
              <label className="block text-sm font-medium text-white mb-1">
                順序
              </label>
              <select
                value={matrixSortOrder}
                onChange={(e) => setMatrixSortOrder(e.target.value)}
                className="w-full rounded-md bg-white/20 border-white/30 text-white shadow-sm focus:border-pink-400 focus:ring-pink-400"
                style={{ backdropFilter: 'blur(10px)' }}
              >
                <option value="asc" className="bg-gray-800">昇順</option>
                <option value="desc" className="bg-gray-800">降順</option>
              </select>
            </div>

            {/* 情報表示 */}
            <div className="flex items-end">
              <div className="text-sm text-white/90">
                {projects.length}個のプロジェクトを表示中
              </div>
            </div>
          </div>
        </div>

        {/* プロジェクトマトリクステーブル（v2） */}
        <div
          className="rounded-xl overflow-hidden"
          style={{
            background: 'rgba(255, 255, 255, 0.1)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          }}
        >
          {projects.length === 0 ? (
            // プロジェクト空状態（v2）
            <div className="p-8 text-center">
              <div className="text-6xl mb-4">📂</div>
              <h3 className="text-2xl font-bold text-white mb-2">プロジェクトが見つかりません</h3>
              <p className="text-white/90">再スキャンを実行してプロジェクトを検出してください</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-white/20">
                <thead style={{ background: 'rgba(255, 255, 255, 0.1)' }}>
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      プロジェクト
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      スタック
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      MCPサーバー
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      MCPクライアント
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      設定ファイル
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-white uppercase tracking-wider">
                      ステータス
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/10">
                  {projects.map((project, index) => (
                    <tr key={index} className="hover:bg-white/5 transition-colors duration-200">
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-white">
                        {project.projectName}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-white/90">
                        {project.stack.join(', ') || '-'}
                      </td>
                      <td className="px-6 py-4 text-sm text-white/90">
                        {project.mcpServersDetected.length > 0 ? (
                          <ul className="list-disc list-inside">
                            {project.mcpServersDetected.slice(0, 3).map((server, idx) => (
                              <li key={idx} className="whitespace-normal break-words">
                                {server.name} <span className="text-xs text-white/80">({server.type})</span>
                              </li>
                            ))}
                            {project.mcpServersDetected.length > 3 && (
                              <li className="text-xs text-white/80">+{project.mcpServersDetected.length - 3} more</li>
                            )}
                          </ul>
                        ) : (
                          <span className="text-white/40">-</span>
                        )}
                      </td>
                      <td className="px-6 py-4 text-sm text-white/90">
                        {project.mcpClientsUsed.length > 0 ? (
                          <ul className="list-disc list-inside">
                            {project.mcpClientsUsed.map((client, idx) => (
                              <li key={idx} className="whitespace-normal break-words">
                                {client.name} <span className="text-xs text-white/80">({client.type})</span>
                              </li>
                            ))}
                          </ul>
                        ) : (
                          <span className="text-white/40">-</span>
                        )}
                      </td>
                      <td className="px-6 py-4 text-sm text-white/90">
                        {project.configFiles.length > 0 ? (
                          <ul className="list-disc list-inside">
                            {project.configFiles.map((file, idx) => (
                              <li key={idx} className="text-xs whitespace-normal break-words">{file}</li>
                            ))}
                          </ul>
                        ) : (
                          <span className="text-white/40">-</span>
                        )}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className="px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full text-white"
                          style={{
                            background: project.status === 'detected'
                              ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)'
                              : 'linear-gradient(135deg, rgba(251, 191, 36, 0.4) 0%, rgba(252, 211, 77, 0.4) 100%)',
                            border: '1px solid rgba(255, 255, 255, 0.3)',
                          }}
                        >
                          {project.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

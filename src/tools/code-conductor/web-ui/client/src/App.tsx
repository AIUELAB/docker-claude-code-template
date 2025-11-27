/**
 * Code Conductor Web UI - Main Application
 *
 * メインアプリケーションコンポーネント
 * レイアウト構造とログ一覧を統合
 */

import { LogList } from "./components/LogList";
import { useSSE } from "./hooks/useSSE";
import { useStats } from "./hooks/useStats";
import { formatPercentage } from "./lib/utils";

/**
 * ヘッダーコンポーネント
 */
function Header() {
  return (
    <header className="bg-white border-b border-gray-200 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              Code Conductor
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              AIレビューシステム ダッシュボード
            </p>
          </div>
          <ConnectionStatus />
        </div>
      </div>
    </header>
  );
}

/**
 * SSE接続状態表示コンポーネント
 */
function ConnectionStatus() {
  const { isConnected } = useSSE();

  return (
    <div className="flex items-center gap-2">
      <div
        className={`w-2 h-2 rounded-full ${
          isConnected ? "bg-green-500" : "bg-gray-300"
        }`}
      />
      <span className="text-sm text-gray-600">
        {isConnected ? "接続中" : "切断"}
      </span>
    </div>
  );
}

/**
 * 統計サマリーコンポーネント
 */
function StatsSummary() {
  const { data: stats, isLoading } = useStats();

  if (isLoading || !stats) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 animate-pulse">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="bg-white p-4 rounded-lg border">
            <div className="h-4 bg-gray-200 rounded w-1/2 mb-2"></div>
            <div className="h-8 bg-gray-200 rounded w-3/4"></div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      {/* 総ファイル数 */}
      <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
        <p className="text-sm text-gray-600 mb-1">総ファイル数</p>
        <p className="text-2xl font-bold text-gray-900">{stats.totalFiles}</p>
      </div>

      {/* 成功率 */}
      <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
        <p className="text-sm text-gray-600 mb-1">成功率</p>
        <p className="text-2xl font-bold text-green-600">
          {formatPercentage(stats.successRate)}
        </p>
      </div>

      {/* エラー数 */}
      <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
        <p className="text-sm text-gray-600 mb-1">エラー数</p>
        <p className="text-2xl font-bold text-red-600">{stats.errorCount}</p>
      </div>

      {/* 平均実行時間 */}
      <div className="bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
        <p className="text-sm text-gray-600 mb-1">平均実行時間</p>
        <p className="text-2xl font-bold text-blue-600">
          {stats.avgExecutionTime ? `${stats.avgExecutionTime.toFixed(2)}s` : "-"}
        </p>
      </div>
    </div>
  );
}

/**
 * メインコンテンツコンポーネント
 */
function MainContent() {
  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="space-y-6">
        {/* 統計サマリー */}
        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            統計サマリー
          </h2>
          <StatsSummary />
        </section>

        {/* ログ一覧 */}
        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            レビュー履歴
          </h2>
          <LogList />
        </section>
      </div>
    </main>
  );
}

/**
 * フッターコンポーネント
 */
function Footer() {
  return (
    <footer className="bg-white border-t border-gray-200 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <p className="text-center text-sm text-gray-500">
          Code Conductor Web UI - AIによる並列コードレビューシステム
        </p>
      </div>
    </footer>
  );
}

/**
 * メインアプリケーション
 */
function App() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Header />
      <MainContent />
      <Footer />
    </div>
  );
}

export default App;

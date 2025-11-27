import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Link } from 'react-router-dom';
import { TranslationProvider } from './contexts/TranslationContext';
import { SkipLink } from './components/common/SkipLink';
import { KeyboardShortcutsHelp } from './components/common/KeyboardShortcutsHelp';
import { AccessibilityStatus } from './components/common/AccessibilityStatus';
import { PerformanceDashboard } from './components/common/PerformanceDashboard';
import { useKeyboardShortcuts, createGlobalShortcuts } from './hooks/useKeyboardShortcuts';
import { useHighContrastMode, getHighContrastGlobalStyles } from './hooks/useHighContrastMode';

// React.lazy()で遅延ロード - Phase 3: パフォーマンス最適化
const Dashboard = lazy(() => import('./pages/Dashboard').then(m => ({ default: m.Dashboard })));
const ArticleList = lazy(() => import('./pages/ArticleList').then(m => ({ default: m.ArticleList })));
const DiscoveriesList = lazy(() => import('./pages/DiscoveriesList').then(m => ({ default: m.DiscoveriesList })));
const PRList = lazy(() => import('./pages/PRList').then(m => ({ default: m.PRList })));
const Extensions = lazy(() => import('./pages/Extensions').then(m => ({ default: m.Extensions })));
const Contributions = lazy(() => import('./pages/Contributions').then(m => ({ default: m.Contributions })));
const Updates = lazy(() => import('./pages/Updates').then(m => ({ default: m.Updates })));
const Repositories = lazy(() => import('./pages/Repositories'));
const Tips = lazy(() => import('./pages/Tips').then(m => ({ default: m.Tips })));
const Favorites = lazy(() => import('./pages/Favorites'));

/**
 * Tech Auto-Adopter Dashboard v2
 *
 * Phase 32: UI改善（Glassmorphism + グラデーション）
 * Phase 3: パフォーマンス最適化
 * - React.lazy()で遅延ロード（初期バンドルサイズ削減）
 * - Suspenseフォールバック（ローディング体験向上）
 * - グラデーション背景適用
 * - Glassmorphismサイドバー
 * - アニメーション強化
 * - TranslationProvider統合
 * - React Router統合
 *
 * Phase 4: アクセシビリティ改善
 * - WCAG AA準拠（4.5:1コントラスト）
 * - ARIA属性強化
 * - キーボードナビゲーション
 * - スクリーンリーダー最適化
 * - フォーカス管理
 *
 * Phase 5: 高度なアクセシビリティ機能
 * - キーボードショートカット（/, ?, Esc）
 * - ライブリージョン拡張
 * - 高コントラストモード
 *
 * Phase 6: パフォーマンス最適化とモニタリング
 * - Core Web Vitals計測
 * - パフォーマンスダッシュボード
 * - メモリ使用量モニタリング
 */
function App() {
  const [isSidebarOpen, setIsSidebarOpen] = React.useState(true);
  const [isHelpOpen, setIsHelpOpen] = React.useState(false);
  const mainContentRef = React.useRef<HTMLElement>(null);
  const searchInputRef = React.useRef<HTMLInputElement>(null);

  // Phase 5: 高コントラストモード検出
  const { isHighContrast, contrastMode } = useHighContrastMode();

  // Phase 5: キーボードショートカットハンドラー
  const handleSearchFocus = React.useCallback(() => {
    // 検索入力フィールドを探してフォーカス
    const searchInput = document.querySelector<HTMLInputElement>('input[type="text"], input[type="search"]');
    if (searchInput) {
      searchInput.focus();
    }
  }, []);

  const handleHelpToggle = React.useCallback(() => {
    setIsHelpOpen((prev) => !prev);
  }, []);

  const handleEscape = React.useCallback(() => {
    // ヘルプモーダルが開いている場合は閉じる
    if (isHelpOpen) {
      setIsHelpOpen(false);
    }
    // その他のモーダル/ドロワーがあればここで閉じる処理を追加
  }, [isHelpOpen]);

  // Phase 5: グローバルキーボードショートカット設定
  const shortcuts = React.useMemo(
    () => createGlobalShortcuts({
      onSearchFocus: handleSearchFocus,
      onHelpToggle: handleHelpToggle,
      onEscape: handleEscape,
    }),
    [handleSearchFocus, handleHelpToggle, handleEscape]
  );

  // Phase 5: キーボードショートカット有効化
  useKeyboardShortcuts({ shortcuts });

  // ルート変更時にメインコンテンツにフォーカスを移動（アクセシビリティ向上）
  React.useEffect(() => {
    const handleRouteChange = () => {
      if (mainContentRef.current) {
        mainContentRef.current.focus();
      }
    };

    // React Routerのロケーション変更を監視
    window.addEventListener('popstate', handleRouteChange);
    return () => window.removeEventListener('popstate', handleRouteChange);
  }, []);

  return (
    <TranslationProvider>
      {/* Phase 5: 高コントラストモード用グローバルスタイル */}
      <style dangerouslySetInnerHTML={{ __html: getHighContrastGlobalStyles() }} />

      <Router>
        <SkipLink />
        <div
          className="flex h-screen relative overflow-hidden"
          style={{
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
          }}
        >
        {/* サイドバー - Glassmorphism */}
        <aside
          role="navigation"
          aria-label="メインナビゲーション"
          className={`${
            isSidebarOpen ? 'w-64' : 'w-20'
          } transition-all duration-300 ease-in-out flex flex-col relative`}
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            borderRight: '1px solid rgba(255, 255, 255, 0.25)',
            boxShadow: '0 12px 40px 0 rgba(31, 38, 135, 0.45)',
          }}
        >
          {/* ロゴ */}
          <div className="p-4 border-b border-white/20">
            <div className="flex items-center justify-between">
              {isSidebarOpen && (
                <h1 className="text-xl font-bold text-white">
                  Tech Auto-Adopter
                </h1>
              )}
              <button
                onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                className="p-2 rounded-lg hover:bg-white/20 transition-all duration-200"
                aria-label={isSidebarOpen ? 'サイドバーを閉じる' : 'サイドバーを開く'}
              >
                <svg
                  className="w-5 h-5 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  {isSidebarOpen ? (
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M11 19l-7-7 7-7m8 14l-7-7 7-7"
                    />
                  ) : (
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M13 5l7 7-7 7M5 5l7 7-7 7"
                    />
                  )}
                </svg>
              </button>
            </div>
          </div>

          {/* ナビゲーションメニュー */}
          <nav
            className="flex-1 p-4 space-y-2 overflow-y-auto"
            aria-label="主要ページナビゲーション"
          >
            <NavLink
              to="/dashboard"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"
                />
              }
              label="ダッシュボード"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/articles"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M19 20H5a2 2 0 01-2-2V6a2 2 0 012-2h10a2 2 0 012 2v1m2 13a2 2 0 01-2-2V7m2 13a2 2 0 002-2V9a2 2 0 00-2-2h-2m-4-3H9M7 16h6M7 8h6v4H7V8z"
                />
              }
              label="記事"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/discoveries"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                />
              }
              label="発見"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/pull-requests"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"
                />
              }
              label="プルリクエスト"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/extensions"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M11 4a2 2 0 114 0v1a1 1 0 001 1h3a1 1 0 011 1v3a1 1 0 01-1 1h-1a2 2 0 100 4h1a1 1 0 011 1v3a1 1 0 01-1 1h-3a1 1 0 01-1-1v-1a2 2 0 10-4 0v1a1 1 0 01-1 1H7a1 1 0 01-1-1v-3a1 1 0 00-1-1H4a2 2 0 110-4h1a1 1 0 001-1V7a1 1 0 011-1h3a1 1 0 001-1V4z"
                />
              }
              label="拡張機能"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/contributions"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
                />
              }
              label="貢献管理"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/updates"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4"
                />
              }
              label="更新履歴"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/repositories"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
                />
              }
              label="リポジトリ"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/tips"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                />
              }
              label="実践Tips"
              isCollapsed={!isSidebarOpen}
            />
            <NavLink
              to="/favorites"
              icon={
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z"
                />
              }
              label="お気に入り"
              isCollapsed={!isSidebarOpen}
            />
          </nav>

          {/* フッター */}
          <div className="p-4 border-t border-white/20">
            {isSidebarOpen && (
              <div className="text-xs text-white/80 text-center">
                v2.0 ✨
              </div>
            )}
          </div>
        </aside>

        {/* メインコンテンツエリア - Glassmorphism */}
        <main
          id="main-content"
          ref={mainContentRef}
          role="main"
          aria-label="メインコンテンツ"
          tabIndex={-1}
          className="flex-1 overflow-y-auto m-4 rounded-2xl focus:outline-none"
          style={{
            background: 'rgba(255, 255, 255, 0.1)',
            backdropFilter: 'blur(16px)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <Suspense fallback={<PageLoadingFallback />}>
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/articles" element={<ArticleList />} />
              <Route path="/discoveries" element={<DiscoveriesList />} />
              <Route path="/pull-requests" element={<PRList />} />
              <Route path="/extensions" element={<Extensions />} />
              <Route path="/contributions" element={<Contributions />} />
              <Route path="/updates" element={<Updates />} />
              <Route path="/repositories" element={<Repositories />} />
              <Route path="/tips" element={<Tips />} />
              <Route path="/favorites" element={<Favorites />} />
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Suspense>
        </main>

        {/* Phase 5: キーボードショートカットヘルプモーダル */}
        <KeyboardShortcutsHelp
          isOpen={isHelpOpen}
          onClose={() => setIsHelpOpen(false)}
        />

        {/* Phase 5: アクセシビリティステータス表示 */}
        <AccessibilityStatus />

        {/* Phase 6: パフォーマンスダッシュボード（開発モードのみ） */}
        <PerformanceDashboard />
        </div>
      </Router>
    </TranslationProvider>
  );
}

// ページローディングフォールバック - Phase 3: パフォーマンス最適化 + Phase 4: アクセシビリティ
const PageLoadingFallback: React.FC = () => {
  return (
    <div
      className="flex items-center justify-center h-full p-8"
      role="status"
      aria-live="polite"
      aria-label="ページを読み込み中"
    >
      <div
        className="rounded-xl p-12 max-w-md w-full"
        style={{
          background: 'rgba(255, 255, 255, 0.15)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        }}
      >
        <div className="text-center">
          {/* スピナー */}
          <svg
            className="animate-spin h-16 w-16 mx-auto mb-6 text-white"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            ></circle>
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            ></path>
          </svg>

          {/* ローディングテキスト */}
          <p className="text-white text-xl font-medium mb-2">
            ページを読み込み中...
          </p>
          <p className="text-white/90 text-sm">
            しばらくお待ちください
          </p>

          {/* プログレスバー */}
          <div
            className="mt-6 h-1 rounded-full overflow-hidden"
            style={{
              background: 'rgba(255, 255, 255, 0.2)',
            }}
          >
            <div
              className="h-full animate-pulse"
              style={{
                background: 'linear-gradient(90deg, rgba(255,255,255,0.4) 0%, rgba(255,255,255,0.8) 50%, rgba(255,255,255,0.4) 100%)',
                width: '60%',
              }}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

// ナビゲーションリンクコンポーネント - v2 Glassmorphism
interface NavLinkProps {
  to: string;
  icon: React.ReactNode;
  label: string;
  isCollapsed: boolean;
}

const NavLink: React.FC<NavLinkProps> = ({ to, icon, label, isCollapsed }) => {
  const [isFocused, setIsFocused] = React.useState(false);

  return (
    <Link
      to={to}
      className="flex items-center space-x-3 px-4 py-3 text-white/90 hover:bg-white/20 focus:bg-white/30 rounded-lg transition-all duration-200 group relative overflow-hidden"
      style={{
        backdropFilter: 'blur(10px)',
        outline: isFocused ? '2px solid rgba(255, 255, 255, 0.8)' : undefined,
        outlineOffset: isFocused ? '2px' : undefined,
        boxShadow: isFocused ? '0 0 0 3px rgba(255, 255, 255, 0.5)' : undefined,
      }}
      onFocus={() => setIsFocused(true)}
      onBlur={() => setIsFocused(false)}
      aria-label={label}
      aria-current={window.location.pathname === to ? 'page' : undefined}
    >
      {/* ホバー時のグロー効果 */}
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 group-focus:opacity-100 transition-opacity duration-300"
        style={{
          background: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%)',
        }}
        aria-hidden="true"
      />

      <svg
        className="w-5 h-5 flex-shrink-0 group-hover:text-white group-focus:text-white relative z-10"
        fill="none"
        stroke="currentColor"
        viewBox="0 0 24 24"
        aria-hidden="true"
      >
        {icon}
      </svg>
      {!isCollapsed && (
        <span className="font-medium whitespace-normal break-words group-hover:text-white group-focus:text-white relative z-10">
          {label}
        </span>
      )}
    </Link>
  );
};

export default App;

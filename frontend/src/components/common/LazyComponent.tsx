/**
 * 遅延ロード対応コンポーネントラッパー
 *
 * React.Suspenseと組み合わせて使用し、コンポーネントの遅延ロードを実現
 */

import React, { Suspense, ComponentType } from 'react';

interface LazyComponentProps {
  /** 遅延ロードするコンポーネント */
  component: React.LazyExoticComponent<ComponentType<any>>;
  /** ローディング中に表示するコンポーネント */
  fallback?: React.ReactNode;
  /** コンポーネントに渡すprops */
  [key: string]: any;
}

/**
 * デフォルトのローディングスピナー
 */
const DefaultFallback: React.FC = () => (
  <div className="flex items-center justify-center h-64">
    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
  </div>
);

/**
 * 遅延ロードコンポーネントラッパー
 *
 * @example
 * ```tsx
 * const LazyArticleList = lazy(() => import('./pages/ArticleList'));
 *
 * <LazyComponent component={LazyArticleList} />
 * ```
 */
export const LazyComponent: React.FC<LazyComponentProps> = ({
  component: Component,
  fallback = <DefaultFallback />,
  ...props
}) => {
  return (
    <Suspense fallback={fallback}>
      <Component {...props} />
    </Suspense>
  );
};

/**
 * エラーバウンダリー付き遅延ロードコンポーネント
 */
interface ErrorBoundaryState {
  hasError: boolean;
  error?: Error;
}

class ErrorBoundary extends React.Component<
  { children: React.ReactNode; fallback?: (error: Error) => React.ReactNode },
  ErrorBoundaryState
> {
  constructor(props: any) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error('LazyComponent Error:', error, errorInfo);
  }

  render() {
    if (this.state.hasError && this.state.error) {
      if (this.props.fallback) {
        return this.props.fallback(this.state.error);
      }

      return (
        <div className="flex flex-col items-center justify-center h-64 bg-red-50 border border-red-200 rounded-lg p-6 m-4">
          <svg
            className="w-12 h-12 text-red-500 mb-4"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
          <h3 className="text-lg font-semibold text-red-800 mb-2">
            コンポーネントの読み込みに失敗しました
          </h3>
          <p className="text-sm text-red-600 mb-4">{this.state.error.message}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
          >
            ページを再読み込み
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

/**
 * エラーバウンダリー付き遅延ロードコンポーネント
 */
export const SafeLazyComponent: React.FC<LazyComponentProps> = ({
  component: Component,
  fallback = <DefaultFallback />,
  ...props
}) => {
  return (
    <ErrorBoundary>
      <Suspense fallback={fallback}>
        <Component {...props} />
      </Suspense>
    </ErrorBoundary>
  );
};

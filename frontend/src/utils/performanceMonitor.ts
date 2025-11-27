/**
 * フロントエンドパフォーマンスモニタリングユーティリティ
 *
 * Web Performance APIを使用してパフォーマンスメトリクスを収集
 */

export interface PerformanceMetrics {
  // ナビゲーションタイミング
  pageLoadTime: number;
  domContentLoadedTime: number;
  domInteractiveTime: number;

  // リソースタイミング
  resourceLoadTimes: ResourceTiming[];
  totalResourceSize: number;

  // React Query統計
  cacheHitRate?: number;
  apiCallCount?: number;

  // コンポーネントレンダリング
  renderTimes: Map<string, number[]>;

  // メモリ使用量（Chrome/Edge のみ）
  memoryUsage?: {
    usedJSHeapSize: number;
    totalJSHeapSize: number;
    jsHeapSizeLimit: number;
  };
}

export interface ResourceTiming {
  name: string;
  type: string;
  duration: number;
  size: number;
}

/**
 * パフォーマンスモニタークラス
 */
export class PerformanceMonitor {
  private metrics: Partial<PerformanceMetrics> = {
    renderTimes: new Map(),
  };

  /**
   * ナビゲーションタイミングを収集
   */
  collectNavigationTiming(): void {
    if (!performance || !performance.timing) return;

    const timing = performance.timing;
    const navigationStart = timing.navigationStart;

    this.metrics.pageLoadTime = timing.loadEventEnd - navigationStart;
    this.metrics.domContentLoadedTime =
      timing.domContentLoadedEventEnd - navigationStart;
    this.metrics.domInteractiveTime = timing.domInteractive - navigationStart;
  }

  /**
   * リソースタイミングを収集
   */
  collectResourceTiming(): void {
    if (!performance || !performance.getEntriesByType) return;

    const resources = performance.getEntriesByType(
      'resource'
    ) as PerformanceResourceTiming[];

    this.metrics.resourceLoadTimes = resources.map((resource) => ({
      name: resource.name,
      type: resource.initiatorType,
      duration: resource.duration,
      size: resource.transferSize || 0,
    }));

    this.metrics.totalResourceSize = this.metrics.resourceLoadTimes.reduce(
      (total, resource) => total + resource.size,
      0
    );
  }

  /**
   * メモリ使用量を収集（Chrome/Edge のみ）
   */
  collectMemoryUsage(): void {
    // @ts-ignore - performance.memory は Chrome/Edge のみ
    if (performance.memory) {
      // @ts-ignore
      const memory = performance.memory;
      this.metrics.memoryUsage = {
        usedJSHeapSize: memory.usedJSHeapSize,
        totalJSHeapSize: memory.totalJSHeapSize,
        jsHeapSizeLimit: memory.jsHeapSizeLimit,
      };
    }
  }

  /**
   * コンポーネントレンダリング時間を記録
   */
  recordRenderTime(componentName: string, duration: number): void {
    if (!this.metrics.renderTimes) {
      this.metrics.renderTimes = new Map();
    }

    const times = this.metrics.renderTimes.get(componentName) || [];
    times.push(duration);
    this.metrics.renderTimes.set(componentName, times);
  }

  /**
   * すべてのメトリクスを収集
   */
  collectAllMetrics(): PerformanceMetrics {
    this.collectNavigationTiming();
    this.collectResourceTiming();
    this.collectMemoryUsage();

    return this.metrics as PerformanceMetrics;
  }

  /**
   * メトリクスをコンソールに出力
   */
  logMetrics(): void {
    const metrics = this.collectAllMetrics();

    console.group('📊 Performance Metrics');

    console.group('⏱️ Navigation Timing');
    console.log(`Page Load Time: ${metrics.pageLoadTime}ms`);
    console.log(
      `DOM Content Loaded: ${metrics.domContentLoadedTime}ms`
    );
    console.log(`DOM Interactive: ${metrics.domInteractiveTime}ms`);
    console.groupEnd();

    console.group('📦 Resource Loading');
    console.log(`Total Resources: ${metrics.resourceLoadTimes?.length || 0}`);
    console.log(
      `Total Size: ${((metrics.totalResourceSize || 0) / 1024).toFixed(2)} KB`
    );

    // リソースタイプ別の統計
    const resourcesByType = new Map<string, number>();
    metrics.resourceLoadTimes?.forEach((resource) => {
      const count = resourcesByType.get(resource.type) || 0;
      resourcesByType.set(resource.type, count + 1);
    });

    console.log('Resources by type:');
    resourcesByType.forEach((count, type) => {
      console.log(`  ${type}: ${count}`);
    });
    console.groupEnd();

    if (metrics.memoryUsage) {
      console.group('💾 Memory Usage');
      console.log(
        `Used: ${(metrics.memoryUsage.usedJSHeapSize / 1024 / 1024).toFixed(2)} MB`
      );
      console.log(
        `Total: ${(metrics.memoryUsage.totalJSHeapSize / 1024 / 1024).toFixed(2)} MB`
      );
      console.log(
        `Limit: ${(metrics.memoryUsage.jsHeapSizeLimit / 1024 / 1024).toFixed(2)} MB`
      );
      console.groupEnd();
    }

    if (metrics.renderTimes && metrics.renderTimes.size > 0) {
      console.group('🎨 Component Render Times');
      metrics.renderTimes.forEach((times, component) => {
        const avg = times.reduce((a, b) => a + b, 0) / times.length;
        console.log(`${component}: ${avg.toFixed(2)}ms (avg)`);
      });
      console.groupEnd();
    }

    console.groupEnd();
  }

  /**
   * メトリクスをJSON形式で取得
   */
  getMetricsJSON(): string {
    const metrics = this.collectAllMetrics();

    // Mapをオブジェクトに変換
    const renderTimesObj: Record<string, number[]> = {};
    metrics.renderTimes?.forEach((times, component) => {
      renderTimesObj[component] = times;
    });

    return JSON.stringify(
      {
        ...metrics,
        renderTimes: renderTimesObj,
      },
      null,
      2
    );
  }

  /**
   * Performance Observerを使用したリアルタイム監視
   */
  startObserving(): void {
    if (!window.PerformanceObserver) return;

    // Largest Contentful Paint (LCP) の監視
    try {
      const lcpObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const lastEntry = entries[entries.length - 1];
        console.log('🎯 LCP:', lastEntry.startTime.toFixed(2), 'ms');
      });
      lcpObserver.observe({ entryTypes: ['largest-contentful-paint'] });
    } catch (e) {
      // LCP非対応ブラウザではスキップ
    }

    // First Input Delay (FID) の監視
    try {
      const fidObserver = new PerformanceObserver((list) => {
        const entries = list.getEntries();
        entries.forEach((entry) => {
          // @ts-ignore
          console.log('⚡ FID:', entry.processingStart - entry.startTime, 'ms');
        });
      });
      fidObserver.observe({ entryTypes: ['first-input'] });
    } catch (e) {
      // FID非対応ブラウザではスキップ
    }
  }

  /**
   * Core Web Vitals を測定
   */
  measureCoreWebVitals(): void {
    // Web Vitals ライブラリを使用する場合は、
    // npm install web-vitals を実行してインポート
    console.log('💡 Core Web Vitals測定には web-vitals ライブラリの使用を推奨');
  }
}

/**
 * グローバルなパフォーマンスモニターインスタンス
 */
export const performanceMonitor = new PerformanceMonitor();

/**
 * コンポーネントレンダリング時間を計測するReact Hook
 */
export function useRenderTime(componentName: string): void {
  const startTime = performance.now();

  // クリーンアップ時に時間を記録
  React.useEffect(() => {
    return () => {
      const endTime = performance.now();
      const duration = endTime - startTime;
      performanceMonitor.recordRenderTime(componentName, duration);
    };
  }, [componentName, startTime]);
}

// React のインポート（型チェック用）
import * as React from 'react';

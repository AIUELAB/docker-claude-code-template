import { useEffect, useState } from 'react';

/**
 * パフォーマンスモニタリングフック
 * Phase 6: パフォーマンス最適化とモニタリング
 *
 * Core Web Vitals計測:
 * - LCP (Largest Contentful Paint): 最大コンテンツの描画時間
 * - FID (First Input Delay): 初回入力遅延
 * - CLS (Cumulative Layout Shift): 累積レイアウトシフト
 * - FCP (First Contentful Paint): 初回コンテンツの描画時間
 * - TTFB (Time to First Byte): 最初のバイト受信時間
 */

export interface PerformanceMetrics {
  // Core Web Vitals
  lcp: number | null; // Largest Contentful Paint
  fid: number | null; // First Input Delay
  cls: number | null; // Cumulative Layout Shift

  // その他のメトリクス
  fcp: number | null; // First Contentful Paint
  ttfb: number | null; // Time to First Byte

  // メモリ使用量
  memoryUsage: {
    usedJSHeapSize: number;
    totalJSHeapSize: number;
    jsHeapSizeLimit: number;
  } | null;

  // ページロード時間
  loadTime: number | null;
  domContentLoadedTime: number | null;
}

export interface PerformanceThresholds {
  lcp: { good: number; needsImprovement: number };
  fid: { good: number; needsImprovement: number };
  cls: { good: number; needsImprovement: number };
}

// Google推奨のCore Web Vitalsしきい値
const DEFAULT_THRESHOLDS: PerformanceThresholds = {
  lcp: { good: 2500, needsImprovement: 4000 }, // ms
  fid: { good: 100, needsImprovement: 300 },   // ms
  cls: { good: 0.1, needsImprovement: 0.25 },  // score
};

export const usePerformanceMonitoring = () => {
  const [metrics, setMetrics] = useState<PerformanceMetrics>({
    lcp: null,
    fid: null,
    cls: null,
    fcp: null,
    ttfb: null,
    memoryUsage: null,
    loadTime: null,
    domContentLoadedTime: null,
  });

  useEffect(() => {
    // Performance APIが利用可能か確認
    if (typeof window === 'undefined' || !window.performance) {
      return;
    }

    // 1. Navigation Timing (ページロード時間)
    const updateNavigationTiming = () => {
      const navigation = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
      if (navigation) {
        setMetrics((prev) => ({
          ...prev,
          loadTime: navigation.loadEventEnd - navigation.fetchStart,
          domContentLoadedTime: navigation.domContentLoadedEventEnd - navigation.fetchStart,
          ttfb: navigation.responseStart - navigation.requestStart,
        }));
      }
    };

    // 2. Paint Timing (FCP)
    const updatePaintTiming = () => {
      const paintEntries = performance.getEntriesByType('paint');
      const fcp = paintEntries.find((entry) => entry.name === 'first-contentful-paint');
      if (fcp) {
        setMetrics((prev) => ({
          ...prev,
          fcp: fcp.startTime,
        }));
      }
    };

    // 3. LCP (Largest Contentful Paint)
    const observeLCP = () => {
      if ('PerformanceObserver' in window) {
        try {
          const lcpObserver = new PerformanceObserver((list) => {
            const entries = list.getEntries();
            const lastEntry = entries[entries.length - 1] as any;
            if (lastEntry && lastEntry.renderTime) {
              setMetrics((prev) => ({
                ...prev,
                lcp: lastEntry.renderTime || lastEntry.loadTime,
              }));
            }
          });
          lcpObserver.observe({ type: 'largest-contentful-paint', buffered: true });

          return () => lcpObserver.disconnect();
        } catch (e) {
          console.warn('LCP observation not supported:', e);
        }
      }
    };

    // 4. FID (First Input Delay)
    const observeFID = () => {
      if ('PerformanceObserver' in window) {
        try {
          const fidObserver = new PerformanceObserver((list) => {
            const entries = list.getEntries();
            entries.forEach((entry: any) => {
              if (entry.name === 'first-input') {
                setMetrics((prev) => ({
                  ...prev,
                  fid: entry.processingStart - entry.startTime,
                }));
              }
            });
          });
          fidObserver.observe({ type: 'first-input', buffered: true });

          return () => fidObserver.disconnect();
        } catch (e) {
          console.warn('FID observation not supported:', e);
        }
      }
    };

    // 5. CLS (Cumulative Layout Shift)
    const observeCLS = () => {
      if ('PerformanceObserver' in window) {
        try {
          let clsValue = 0;
          const clsObserver = new PerformanceObserver((list) => {
            const entries = list.getEntries();
            entries.forEach((entry: any) => {
              if (!entry.hadRecentInput) {
                clsValue += entry.value;
                setMetrics((prev) => ({
                  ...prev,
                  cls: clsValue,
                }));
              }
            });
          });
          clsObserver.observe({ type: 'layout-shift', buffered: true });

          return () => clsObserver.disconnect();
        } catch (e) {
          console.warn('CLS observation not supported:', e);
        }
      }
    };

    // 6. メモリ使用量
    const updateMemoryUsage = () => {
      if ('memory' in performance) {
        const memory = (performance as any).memory;
        setMetrics((prev) => ({
          ...prev,
          memoryUsage: {
            usedJSHeapSize: memory.usedJSHeapSize,
            totalJSHeapSize: memory.totalJSHeapSize,
            jsHeapSizeLimit: memory.jsHeapSizeLimit,
          },
        }));
      }
    };

    // 初期計測
    if (document.readyState === 'complete') {
      updateNavigationTiming();
      updatePaintTiming();
      updateMemoryUsage();
    } else {
      window.addEventListener('load', () => {
        updateNavigationTiming();
        updatePaintTiming();
        updateMemoryUsage();
      });
    }

    // オブザーバー開始
    const lcpCleanup = observeLCP();
    const fidCleanup = observeFID();
    const clsCleanup = observeCLS();

    // メモリ使用量を定期的に更新（10秒ごと）
    const memoryInterval = setInterval(updateMemoryUsage, 10000);

    return () => {
      lcpCleanup?.();
      fidCleanup?.();
      clsCleanup?.();
      clearInterval(memoryInterval);
    };
  }, []);

  /**
   * メトリクスの評価（Good / Needs Improvement / Poor）
   */
  const evaluateMetric = (
    value: number | null,
    thresholds: { good: number; needsImprovement: number }
  ): 'good' | 'needs-improvement' | 'poor' | 'unknown' => {
    if (value === null) return 'unknown';
    if (value <= thresholds.good) return 'good';
    if (value <= thresholds.needsImprovement) return 'needs-improvement';
    return 'poor';
  };

  /**
   * 全体的なパフォーマンススコア（0-100）
   */
  const getPerformanceScore = (): number => {
    const scores: number[] = [];

    // LCP評価
    if (metrics.lcp !== null) {
      if (metrics.lcp <= DEFAULT_THRESHOLDS.lcp.good) scores.push(100);
      else if (metrics.lcp <= DEFAULT_THRESHOLDS.lcp.needsImprovement) scores.push(50);
      else scores.push(0);
    }

    // FID評価
    if (metrics.fid !== null) {
      if (metrics.fid <= DEFAULT_THRESHOLDS.fid.good) scores.push(100);
      else if (metrics.fid <= DEFAULT_THRESHOLDS.fid.needsImprovement) scores.push(50);
      else scores.push(0);
    }

    // CLS評価
    if (metrics.cls !== null) {
      if (metrics.cls <= DEFAULT_THRESHOLDS.cls.good) scores.push(100);
      else if (metrics.cls <= DEFAULT_THRESHOLDS.cls.needsImprovement) scores.push(50);
      else scores.push(0);
    }

    return scores.length > 0
      ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length)
      : 0;
  };

  return {
    metrics,
    thresholds: DEFAULT_THRESHOLDS,
    evaluateMetric,
    getPerformanceScore,

    /**
     * メトリクスの評価結果
     */
    evaluation: {
      lcp: evaluateMetric(metrics.lcp, DEFAULT_THRESHOLDS.lcp),
      fid: evaluateMetric(metrics.fid, DEFAULT_THRESHOLDS.fid),
      cls: evaluateMetric(metrics.cls, DEFAULT_THRESHOLDS.cls),
    },
  };
};

/**
 * パフォーマンスメトリクスをフォーマット
 */
export const formatMetric = (value: number | null, unit: 'ms' | 'score' | 'bytes'): string => {
  if (value === null) return 'N/A';

  switch (unit) {
    case 'ms':
      return `${Math.round(value)}ms`;
    case 'score':
      return value.toFixed(3);
    case 'bytes':
      const mb = value / (1024 * 1024);
      return `${mb.toFixed(2)}MB`;
    default:
      return String(value);
  }
};

/**
 * メモリ使用率を計算
 */
export const calculateMemoryUsage = (memory: PerformanceMetrics['memoryUsage']): number => {
  if (!memory) return 0;
  return (memory.usedJSHeapSize / memory.jsHeapSizeLimit) * 100;
};

/**
 * VirtualListEnhanced - react-window & TanStack Virtual統合版
 * Phase 20A.1: パフォーマンス最適化
 */

import React, { useRef, useState, useEffect } from 'react';
import { FixedSizeList, ListChildComponentProps } from 'react-window';
import { useVirtualizer, VirtualItem } from '@tanstack/react-virtual';

// ========================================
// react-window 実装
// ========================================

interface ReactWindowListProps<T> {
  items: T[];
  itemHeight: number;
  height: number;
  width?: string | number;
  renderItem: (item: T, index: number) => React.ReactNode;
  overscanCount?: number;
}

export function ReactWindowList<T>({
  items,
  itemHeight,
  height,
  width = '100%',
  renderItem,
  overscanCount = 5,
}: ReactWindowListProps<T>) {
  const Row = ({ index, style }: ListChildComponentProps) => (
    <div style={style}>{renderItem(items[index], index)}</div>
  );

  return (
    <FixedSizeList
      height={height}
      itemCount={items.length}
      itemSize={itemHeight}
      width={width}
      overscanCount={overscanCount}
    >
      {Row}
    </FixedSizeList>
  );
}

// ========================================
// TanStack Virtual 実装
// ========================================

interface TanStackVirtualListProps<T> {
  items: T[];
  estimateSize: number;
  height: number;
  renderItem: (item: T, virtualItem: VirtualItem) => React.ReactNode;
  overscan?: number;
}

export function TanStackVirtualList<T>({
  items,
  estimateSize,
  height,
  renderItem,
  overscan = 5,
}: TanStackVirtualListProps<T>) {
  const parentRef = useRef<HTMLDivElement>(null);

  const rowVirtualizer = useVirtualizer({
    count: items.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => estimateSize,
    overscan,
  });

  const virtualItems = rowVirtualizer.getVirtualItems();
  const totalSize = rowVirtualizer.getTotalSize();

  return (
    <div
      ref={parentRef}
      style={{
        height: `${height}px`,
        overflow: 'auto',
      }}
    >
      <div
        style={{
          height: `${totalSize}px`,
          width: '100%',
          position: 'relative',
        }}
      >
        {virtualItems.map((virtualItem) => (
          <div
            key={virtualItem.key}
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: `${virtualItem.size}px`,
              transform: `translateY(${virtualItem.start}px)`,
            }}
          >
            {renderItem(items[virtualItem.index], virtualItem)}
          </div>
        ))}
      </div>
    </div>
  );
}

// ========================================
// パフォーマンス計測
// ========================================

export interface VirtualListMetrics {
  totalItems: number;
  renderedItems: number;
  memorySavings: number;
  fps: number;
}

export function useVirtualListMetrics(
  totalItems: number,
  renderedItems: number
): VirtualListMetrics {
  const [fps, setFps] = useState(60);

  useEffect(() => {
    let frameCount = 0;
    let lastTime = performance.now();

    const measureFPS = () => {
      frameCount++;
      const currentTime = performance.now();

      if (currentTime >= lastTime + 1000) {
        setFps(Math.round((frameCount * 1000) / (currentTime - lastTime)));
        frameCount = 0;
        lastTime = currentTime;
      }

      requestAnimationFrame(measureFPS);
    };

    const rafId = requestAnimationFrame(measureFPS);
    return () => cancelAnimationFrame(rafId);
  }, []);

  const memorySavings =
    totalItems > 0
      ? Math.round(((totalItems - renderedItems) / totalItems) * 100)
      : 0;

  return {
    totalItems,
    renderedItems,
    memorySavings,
    fps,
  };
}

interface PerformanceMonitorProps {
  metrics: VirtualListMetrics;
  show?: boolean;
}

export function PerformanceMonitor({ metrics, show = false }: PerformanceMonitorProps) {
  if (!show) return null;

  return (
    <div className="fixed bottom-4 right-4 bg-black bg-opacity-75 text-white p-4 rounded-lg text-sm font-mono z-50">
      <div className="font-bold mb-2">Performance Metrics</div>
      <div>Total Items: {metrics.totalItems}</div>
      <div>Rendered: {metrics.renderedItems}</div>
      <div className="text-green-400">Memory Saved: {metrics.memorySavings}%</div>
      <div className={metrics.fps < 30 ? 'text-red-400' : 'text-green-400'}>
        FPS: {metrics.fps}
      </div>
    </div>
  );
}

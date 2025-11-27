/**
 * 仮想スクロールリストコンポーネント (Phase 20A.1)
 *
 * 大量のアイテムを効率的にレンダリングするための仮想スクロール実装
 * - react-window: 固定高さの高速レンダリング
 * - TanStack Virtual: 可変高さ対応
 * - カスタム実装: 軽量な基本実装
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { FixedSizeList, VariableSizeList, ListChildComponentProps } from 'react-window';
import { useVirtualizer, VirtualItem } from '@tanstack/react-virtual';

interface VirtualListProps<T> {
  /** 表示するアイテムの配列 */
  items: T[];
  /** アイテムの高さ（ピクセル） */
  itemHeight: number;
  /** コンテナの高さ（ピクセル） */
  containerHeight: number;
  /** アイテムをレンダリングする関数 */
  renderItem: (item: T, index: number) => React.ReactNode;
  /** オーバースキャン（画面外に事前レンダリングするアイテム数） */
  overscan?: number;
  /** リストのクラス名 */
  className?: string;
}

/**
 * 仮想スクロールリスト
 *
 * 画面に表示される部分のみをレンダリングすることで、
 * 大量のアイテムでも高速な描画を実現
 *
 * @example
 * ```tsx
 * <VirtualList
 *   items={articles}
 *   itemHeight={100}
 *   containerHeight={600}
 *   renderItem={(article, index) => (
 *     <ArticleCard key={article.id} article={article} />
 *   )}
 * />
 * ```
 */
export function VirtualList<T>({
  items,
  itemHeight,
  containerHeight,
  renderItem,
  overscan = 3,
  className = '',
}: VirtualListProps<T>) {
  const [scrollTop, setScrollTop] = useState(0);
  const containerRef = useRef<HTMLDivElement>(null);

  // スクロールイベントハンドラ
  const handleScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    setScrollTop(e.currentTarget.scrollTop);
  }, []);

  // 表示範囲の計算
  const startIndex = Math.max(
    0,
    Math.floor(scrollTop / itemHeight) - overscan
  );
  const endIndex = Math.min(
    items.length - 1,
    Math.ceil((scrollTop + containerHeight) / itemHeight) + overscan
  );

  // 表示するアイテムのみ抽出
  const visibleItems = items.slice(startIndex, endIndex + 1);

  // 全体の高さ
  const totalHeight = items.length * itemHeight;

  // 上部のオフセット
  const offsetY = startIndex * itemHeight;

  return (
    <div
      ref={containerRef}
      className={`overflow-auto ${className}`}
      style={{ height: containerHeight }}
      onScroll={handleScroll}
    >
      <div style={{ height: totalHeight, position: 'relative' }}>
        <div style={{ transform: `translateY(${offsetY}px)` }}>
          {visibleItems.map((item, index) => (
            <div
              key={startIndex + index}
              style={{ height: itemHeight }}
            >
              {renderItem(item, startIndex + index)}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/**
 * 可変高さ対応仮想スクロールリスト
 *
 * アイテムの高さが異なる場合に使用
 */
interface DynamicVirtualListProps<T> {
  items: T[];
  estimatedItemHeight: number;
  containerHeight: number;
  renderItem: (item: T, index: number) => React.ReactNode;
  overscan?: number;
  className?: string;
}

export function DynamicVirtualList<T>({
  items,
  estimatedItemHeight,
  containerHeight,
  renderItem,
  overscan = 3,
  className = '',
}: DynamicVirtualListProps<T>) {
  const [scrollTop, setScrollTop] = useState(0);
  const [itemHeights, setItemHeights] = useState<number[]>(
    new Array(items.length).fill(estimatedItemHeight)
  );
  const containerRef = useRef<HTMLDivElement>(null);
  const itemRefs = useRef<(HTMLDivElement | null)[]>([]);

  // アイテムの実際の高さを測定
  useEffect(() => {
    const heights = itemRefs.current.map(
      (ref) => ref?.getBoundingClientRect().height || estimatedItemHeight
    );
    setItemHeights(heights);
  }, [items, estimatedItemHeight]);

  // 累積高さの計算
  const cumulativeHeights = itemHeights.reduce<number[]>(
    (acc, height) => [...acc, (acc[acc.length - 1] || 0) + height],
    [0]
  );

  // 表示範囲の計算
  const startIndex = Math.max(
    0,
    cumulativeHeights.findIndex((h) => h > scrollTop) - 1 - overscan
  );
  const endIndex = Math.min(
    items.length - 1,
    cumulativeHeights.findIndex((h) => h > scrollTop + containerHeight) + overscan
  );

  const visibleItems = items.slice(startIndex, endIndex + 1);
  const totalHeight = cumulativeHeights[cumulativeHeights.length - 1];
  const offsetY = cumulativeHeights[startIndex] || 0;

  const handleScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    setScrollTop(e.currentTarget.scrollTop);
  }, []);

  return (
    <div
      ref={containerRef}
      className={`overflow-auto ${className}`}
      style={{ height: containerHeight }}
      onScroll={handleScroll}
    >
      <div style={{ height: totalHeight, position: 'relative' }}>
        <div style={{ transform: `translateY(${offsetY}px)` }}>
          {visibleItems.map((item, index) => {
            const actualIndex = startIndex + index;
            return (
              <div
                key={actualIndex}
                ref={(el) => {
                  itemRefs.current[actualIndex] = el;
                }}
              >
                {renderItem(item, actualIndex)}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

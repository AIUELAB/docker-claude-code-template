/**
 * LazyImage - 遅延読み込み画像コンポーネント
 * Phase 20A.4: 画像最適化とLazy Loading
 *
 * Phase 6: パフォーマンス最適化
 * - React.memo適用
 * - useCallbackでハンドラー最適化
 * - useMemoでIntersectionObserverオプション最適化
 * - エラーハンドリング改善
 */

import React, { useState, useEffect, useMemo, useCallback } from 'react';

interface LazyImageProps {
  src: string;
  alt: string;
  placeholder?: string;
  fallback?: string; // エラー時のフォールバック画像
  className?: string;
  width?: number | string;
  height?: number | string;
  rootMargin?: string; // IntersectionObserverのrootMargin
  threshold?: number; // IntersectionObserverのthreshold
  onLoad?: () => void;
  onError?: () => void;
}

// デフォルトプレースホルダー（SVG）
const DEFAULT_PLACEHOLDER = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"%3E%3Crect fill="%23e5e7eb" width="100" height="100"/%3E%3C/svg%3E';

// デフォルトフォールバック（エラー時）
const DEFAULT_FALLBACK = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"%3E%3Crect fill="%23f3f4f6" width="100" height="100"/%3E%3Ctext x="50" y="50" text-anchor="middle" fill="%239ca3af" font-size="12"%3EError%3C/text%3E%3C/svg%3E';

export const LazyImage = React.memo(({
  src,
  alt,
  placeholder = DEFAULT_PLACEHOLDER,
  fallback = DEFAULT_FALLBACK,
  className = '',
  width,
  height,
  rootMargin = '50px',
  threshold = 0.01,
  onLoad,
  onError,
}: LazyImageProps) => {
  const [imageSrc, setImageSrc] = useState(placeholder);
  const [imageRef, setImageRef] = useState<HTMLImageElement | null>(null);
  const [isLoaded, setIsLoaded] = useState(false);
  const [hasError, setHasError] = useState(false);

  // IntersectionObserverのオプションをメモ化
  const observerOptions = useMemo(
    () => ({
      rootMargin,
      threshold,
    }),
    [rootMargin, threshold]
  );

  // 画像読み込み完了ハンドラー（メモ化）
  const handleLoad = useCallback(() => {
    setIsLoaded(true);
    onLoad?.();
  }, [onLoad]);

  // 画像読み込みエラーハンドラー（メモ化）
  const handleError = useCallback(() => {
    setHasError(true);
    setImageSrc(fallback);
    onError?.();
  }, [fallback, onError]);

  // IntersectionObserver設定
  useEffect(() => {
    if (!imageRef || !src || hasError) return;

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            setImageSrc(src);
            observer.disconnect();
          }
        });
      },
      observerOptions
    );

    observer.observe(imageRef);

    return () => {
      observer.disconnect();
    };
  }, [imageRef, src, hasError, observerOptions]);

  return (
    <img
      ref={setImageRef}
      src={imageSrc}
      alt={alt}
      width={width}
      height={height}
      className={`${className} transition-opacity duration-300 ${isLoaded && !hasError ? 'opacity-100' : 'opacity-50'}`}
      onLoad={handleLoad}
      onError={handleError}
      loading="lazy"
      decoding="async"
    />
  );
});

LazyImage.displayName = 'LazyImage';

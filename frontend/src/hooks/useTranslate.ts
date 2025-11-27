/**
 * useTranslate - 翻訳Hook
 * Phase 20B.1: 自動翻訳機能
 *
 * Anthropic Claude APIを使用したテキスト翻訳
 * React Query統合でキャッシング対応
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import axios from 'axios';

// ========================================
// 型定義
// ========================================

interface TranslateRequest {
  text: string;
  source_lang?: string;
  target_lang?: string;
}

interface TranslateResponse {
  original: string;
  translated: string;
  cached: boolean;
  fallback: boolean;
}

interface BatchTranslateRequest {
  texts: string[];
  source_lang?: string;
  target_lang?: string;
}

interface BatchTranslateResponse {
  results: TranslateResponse[];
}

// ========================================
// API呼び出し関数
// ========================================

/**
 * 単一テキスト翻訳
 */
async function translateText(
  text: string,
  sourceLang: string = 'en',
  targetLang: string = 'ja'
): Promise<TranslateResponse> {
  const response = await axios.post<TranslateResponse>('/api/translate/text', {
    text,
    source_lang: sourceLang,
    target_lang: targetLang,
  });
  return response.data;
}

/**
 * バッチ翻訳（最大20件）
 */
async function translateBatch(
  texts: string[],
  sourceLang: string = 'en',
  targetLang: string = 'ja'
): Promise<BatchTranslateResponse> {
  const response = await axios.post<BatchTranslateResponse>('/api/translate/batch', {
    texts,
    source_lang: sourceLang,
    target_lang: targetLang,
  });
  return response.data;
}

// ========================================
// カスタムHook
// ========================================

/**
 * useTranslateText - 単一テキスト翻訳Hook
 *
 * @example
 * ```tsx
 * const { translatedText, isLoading, error } = useTranslateText(
 *   "Mock GitHub Trending Library 9"
 * );
 * ```
 */
export function useTranslateText(
  text: string | undefined,
  options: {
    enabled?: boolean;
    sourceLang?: string;
    targetLang?: string;
  } = {}
) {
  const {
    enabled = true,
    sourceLang = 'en',
    targetLang = 'ja',
  } = options;

  const query = useQuery({
    queryKey: ['translate', text, sourceLang, targetLang],
    queryFn: () => translateText(text!, sourceLang, targetLang),
    enabled: enabled && !!text && text.length > 0,
    staleTime: 24 * 60 * 60 * 1000, // 24時間（翻訳は変わらない）
    gcTime: 7 * 24 * 60 * 60 * 1000, // 7日間キャッシュ保持
    retry: 2,
  });

  return {
    translatedText: query.data?.translated,
    originalText: query.data?.original,
    isCached: query.data?.cached,
    isFallback: query.data?.fallback,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
  };
}

/**
 * useTranslateBatch - バッチ翻訳Hook
 *
 * @example
 * ```tsx
 * const { mutate, data, isLoading } = useTranslateBatch();
 * mutate({ texts: ["text1", "text2"] });
 * ```
 */
export function useTranslateBatch() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (params: {
      texts: string[];
      sourceLang?: string;
      targetLang?: string;
    }) => translateBatch(params.texts, params.sourceLang, params.targetLang),
    onSuccess: (data, variables) => {
      // 各翻訳結果を個別にキャッシュ
      data.results.forEach((result, index) => {
        const text = variables.texts[index];
        queryClient.setQueryData(
          ['translate', text, variables.sourceLang || 'en', variables.targetLang || 'ja'],
          result
        );
      });
    },
  });
}

/**
 * useTranslateMultiple - 複数テキストの個別翻訳Hook
 *
 * 各テキストを個別に管理しながら、一括取得
 */
export function useTranslateMultiple(
  texts: string[],
  options: {
    enabled?: boolean;
    sourceLang?: string;
    targetLang?: string;
  } = {}
) {
  const {
    enabled = true,
    sourceLang = 'en',
    targetLang = 'ja',
  } = options;

  const queries = texts.map((text) =>
    useQuery({
      queryKey: ['translate', text, sourceLang, targetLang],
      queryFn: () => translateText(text, sourceLang, targetLang),
      enabled: enabled && text.length > 0,
      staleTime: 24 * 60 * 60 * 1000,
      gcTime: 7 * 24 * 60 * 60 * 1000,
      retry: 2,
    })
  );

  return {
    translations: queries.map((q) => q.data?.translated),
    isLoading: queries.some((q) => q.isLoading),
    isError: queries.some((q) => q.isError),
    allLoaded: queries.every((q) => !q.isLoading && !q.isError),
  };
}

/**
 * useTranslateToggle - 翻訳切り替えHook
 *
 * 原文⇄翻訳の切り替え管理
 */
export function useTranslateToggle(originalText: string, translatedText?: string) {
  const [showTranslation, setShowTranslation] = React.useState(true);

  const displayText = showTranslation && translatedText
    ? translatedText
    : originalText;

  const toggle = () => setShowTranslation(!showTranslation);

  return {
    displayText,
    showTranslation,
    toggle,
    hasTranslation: !!translatedText,
  };
}

// React import for useState
import React from 'react';

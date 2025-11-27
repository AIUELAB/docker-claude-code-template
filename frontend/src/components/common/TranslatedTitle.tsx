/**
 * TranslatedTitle - 自動翻訳タイトルコンポーネント
 * Phase 20B.4: 自動翻訳機能統合
 */

import React, { useState, useEffect } from 'react';
import { useTranslateText } from '../../hooks/useTranslate';
import { useTranslationContext } from '../../contexts/TranslationContext';

interface TranslatedTitleProps {
  originalText: string;
  translatedText?: string | null;  // ✅ バックエンドからの翻訳済みテキスト（title_ja）
  className?: string;
}

/**
 * 自動翻訳付きタイトルコンポーネント
 *
 * 機能:
 * - バックエンド翻訳（title_ja）を優先的に使用
 * - title_jaがない場合のみクライアントサイド翻訳（フォールバック）
 * - 翻訳済み⇄原文の切り替えボタン
 * - ローディング・エラー状態表示
 */
export function TranslatedTitle({ originalText, translatedText, className = '' }: TranslatedTitleProps) {
  const { settings } = useTranslationContext();
  const [showTranslation, setShowTranslation] = useState(settings.autoTranslate);

  // ✅ バックエンド翻訳がない場合のみクライアントサイド翻訳を有効化
  const shouldTranslateOnClient = !translatedText && settings.autoTranslate;

  const {
    translatedText: clientTranslation,
    isLoading,
    isError,
  } = useTranslateText(originalText, {
    enabled: shouldTranslateOnClient,
    sourceLang: 'en',
    targetLang: settings.targetLanguage,
  });

  // 自動翻訳設定変更時に表示を切り替え
  useEffect(() => {
    setShowTranslation(settings.autoTranslate);
  }, [settings.autoTranslate]);

  // ✅ 優先順位: バックエンド翻訳（title_ja）> クライアント翻訳 > 原文
  const finalTranslation = translatedText || clientTranslation;
  const displayText = showTranslation && finalTranslation ? finalTranslation : originalText;

  const toggleTranslation = () => {
    setShowTranslation(!showTranslation);
  };

  return (
    <div className="flex items-center gap-2">
      <span className={className}>
        {isLoading ? (
          <span className="text-gray-400 animate-pulse">{originalText}</span>
        ) : (
          displayText
        )}
      </span>

      {/* 翻訳ボタン - バックエンド翻訳またはクライアント翻訳がある場合に表示 */}
      {settings.autoTranslate && finalTranslation && !isError && (
        <button
          onClick={toggleTranslation}
          className="px-2 py-1 text-xs font-medium text-gray-600 bg-gray-100 hover:bg-gray-200 rounded transition-colors flex items-center gap-1"
          title={showTranslation ? '原文を表示' : '翻訳を表示'}
        >
          {showTranslation ? (
            <>
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <span>原文</span>
            </>
          ) : (
            <>
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129" />
              </svg>
              <span>翻訳</span>
            </>
          )}
        </button>
      )}

      {/* エラー表示 */}
      {isError && settings.autoTranslate && (
        <span className="text-xs text-red-500" title="翻訳に失敗しました">
          ⚠️
        </span>
      )}
    </div>
  );
}

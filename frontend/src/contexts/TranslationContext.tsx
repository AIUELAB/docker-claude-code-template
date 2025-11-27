/**
 * TranslationContext - 翻訳設定のグローバル管理
 * Phase 20B.2: 自動翻訳機能
 *
 * LocalStorageと連携した翻訳設定の永続化
 */

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

// ========================================
// 型定義
// ========================================

type TargetLanguage = 'ja' | 'en' | 'zh' | 'ko';

interface TranslationSettings {
  autoTranslate: boolean;
  targetLanguage: TargetLanguage;
  showOriginal: boolean;
}

interface TranslationContextType {
  settings: TranslationSettings;
  setAutoTranslate: (enabled: boolean) => void;
  setTargetLanguage: (lang: TargetLanguage) => void;
  setShowOriginal: (show: boolean) => void;
  toggleAutoTranslate: () => void;
  resetSettings: () => void;
}

// ========================================
// デフォルト設定
// ========================================

const DEFAULT_SETTINGS: TranslationSettings = {
  autoTranslate: true, // デフォルトで自動翻訳ON
  targetLanguage: 'ja', // デフォルトは日本語
  showOriginal: false, // 翻訳済みを表示
};

const STORAGE_KEY = 'tech-auto-adopter-translation-settings';

// ========================================
// Context作成
// ========================================

const TranslationContext = createContext<TranslationContextType | undefined>(undefined);

// ========================================
// Provider Component
// ========================================

interface TranslationProviderProps {
  children: ReactNode;
}

export function TranslationProvider({ children }: TranslationProviderProps) {
  const [settings, setSettings] = useState<TranslationSettings>(() => {
    // LocalStorageから設定を読み込み
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        return { ...DEFAULT_SETTINGS, ...JSON.parse(stored) };
      }
    } catch (error) {
      console.error('Failed to load translation settings:', error);
    }
    return DEFAULT_SETTINGS;
  });

  // 設定変更時にLocalStorageに保存
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch (error) {
      console.error('Failed to save translation settings:', error);
    }
  }, [settings]);

  // 設定更新関数
  const setAutoTranslate = (enabled: boolean) => {
    setSettings((prev) => ({ ...prev, autoTranslate: enabled }));
  };

  const setTargetLanguage = (lang: TargetLanguage) => {
    setSettings((prev) => ({ ...prev, targetLanguage: lang }));
  };

  const setShowOriginal = (show: boolean) => {
    setSettings((prev) => ({ ...prev, showOriginal: show }));
  };

  const toggleAutoTranslate = () => {
    setSettings((prev) => ({ ...prev, autoTranslate: !prev.autoTranslate }));
  };

  const resetSettings = () => {
    setSettings(DEFAULT_SETTINGS);
  };

  const value: TranslationContextType = {
    settings,
    setAutoTranslate,
    setTargetLanguage,
    setShowOriginal,
    toggleAutoTranslate,
    resetSettings,
  };

  return (
    <TranslationContext.Provider value={value}>
      {children}
    </TranslationContext.Provider>
  );
}

// ========================================
// Custom Hook
// ========================================

/**
 * useTranslationContext - 翻訳設定にアクセス
 *
 * @example
 * ```tsx
 * const { settings, setAutoTranslate } = useTranslationContext();
 *
 * if (settings.autoTranslate) {
 *   // 自動翻訳実行
 * }
 * ```
 */
export function useTranslationContext() {
  const context = useContext(TranslationContext);
  if (context === undefined) {
    throw new Error('useTranslationContext must be used within TranslationProvider');
  }
  return context;
}

// ========================================
// ユーティリティ関数
// ========================================

/**
 * 言語コードから言語名を取得
 */
export function getLanguageName(lang: TargetLanguage): string {
  const names: Record<TargetLanguage, string> = {
    ja: '日本語',
    en: 'English',
    zh: '中文',
    ko: '한국어',
  };
  return names[lang];
}

/**
 * ブラウザの言語設定から推奨言語を取得
 */
export function getPreferredLanguage(): TargetLanguage {
  const browserLang = navigator.language.toLowerCase();

  if (browserLang.startsWith('ja')) return 'ja';
  if (browserLang.startsWith('zh')) return 'zh';
  if (browserLang.startsWith('ko')) return 'ko';
  return 'en';
}

/**
 * 翻訳設定をエクスポート（デバッグ用）
 */
export function exportSettings(): string {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    return stored || JSON.stringify(DEFAULT_SETTINGS);
  } catch (error) {
    return JSON.stringify(DEFAULT_SETTINGS);
  }
}

/**
 * 翻訳設定をインポート（デバッグ用）
 */
export function importSettings(settingsJson: string): boolean {
  try {
    const settings = JSON.parse(settingsJson);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    window.location.reload(); // 設定を反映するためリロード
    return true;
  } catch (error) {
    console.error('Failed to import settings:', error);
    return false;
  }
}

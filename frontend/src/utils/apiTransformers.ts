/**
 * API Response Transformers
 *
 * バックエンドAPIのレスポンスを型安全なフロントエンド型に変換するユーティリティ
 *
 * 目的:
 * 1. API応答の翻訳状態を検証
 * 2. 未翻訳データの早期検出
 * 3. 型安全性の保証（DiscoveryResponse → DiscoveryStrict）
 */

import type {
  DiscoveryResponse,
  DiscoveryStrict,
  PaginatedResponse,
} from '../types/api';
import {
  validateDiscovery,
  validateTranslationCoverage,
  partitionByTranslation,
  isJapaneseText,
} from './validators';

/**
 * 変換オプション
 */
export interface TransformOptions {
  /**
   * 未翻訳データを許容するか
   * - true: 警告を出すが変換を続行
   * - false: 例外を投げる（デフォルト）
   */
  allowUntranslated?: boolean;

  /**
   * 翻訳カバレッジの最小許容率（0-100）
   * この値未満の場合は警告を出す
   * デフォルト: 95
   */
  minCoveragePercent?: number;

  /**
   * 検証エラーをコンソールに出力するか
   * デフォルト: true
   */
  logErrors?: boolean;

  /**
   * 警告をコンソールに出力するか
   * デフォルト: true
   */
  logWarnings?: boolean;
}

const DEFAULT_OPTIONS: Required<TransformOptions> = {
  allowUntranslated: false,
  minCoveragePercent: 95,
  logErrors: true,
  logWarnings: true,
};

/**
 * 変換結果
 */
export interface TransformResult<T> {
  /**
   * 変換成功したデータ
   */
  data: T;

  /**
   * 翻訳カバレッジ率（0-100）
   */
  coverage: number;

  /**
   * 変換時に発生したエラー
   */
  errors: string[];

  /**
   * 変換時に発生した警告
   */
  warnings: string[];

  /**
   * すべて翻訳済みの場合true
   */
  fullyTranslated: boolean;
}

/**
 * 単一のDiscoveryを厳格型に変換
 *
 * @param raw - API レスポンス
 * @param options - 変換オプション
 * @returns 変換結果
 *
 * @example
 * ```typescript
 * const result = transformDiscovery(apiResponse);
 *
 * if (result.fullyTranslated) {
 *   // result.data は DiscoveryStrict 型が保証されている
 *   renderDiscovery(result.data);
 * } else {
 *   console.warn('翻訳が不完全:', result.errors);
 * }
 * ```
 */
export function transformDiscovery(
  raw: DiscoveryResponse,
  options: TransformOptions = {}
): TransformResult<DiscoveryStrict | DiscoveryResponse> {
  const opts = { ...DEFAULT_OPTIONS, ...options };
  const errors: string[] = [];
  const warnings: string[] = [];

  try {
    // 翻訳検証
    const validated = validateDiscovery(raw);

    return {
      data: validated,
      coverage: 100,
      errors: [],
      warnings: [],
      fullyTranslated: true,
    };
  } catch (e) {
    const errorMessage = (e as Error).message;
    errors.push(errorMessage);

    if (opts.logErrors) {
      console.error(`❌ [Translation Error]`, errorMessage);
    }

    // 未翻訳を許容しない場合は例外を再スロー
    if (!opts.allowUntranslated) {
      throw e;
    }

    // 未翻訳を許容する場合は警告として返す
    if (opts.logWarnings) {
      console.warn(`⚠️ [Translation Warning] 未翻訳データを許容モードで処理:`, raw.id);
    }

    // カバレッジ計算
    let coverage = 0;
    if (isJapaneseText(raw.title_ja)) coverage += 50;
    if (isJapaneseText(raw.description_ja)) coverage += 50;

    return {
      data: raw,
      coverage,
      errors,
      warnings: [`未翻訳データ: カバレッジ ${coverage}%`],
      fullyTranslated: false,
    };
  }
}

/**
 * Discovery配列を厳格型に変換
 *
 * @param rawList - API レスポンスの配列
 * @param options - 変換オプション
 * @returns 変換結果
 *
 * @example
 * ```typescript
 * const result = transformDiscoveries(apiResponse);
 *
 * console.log(`翻訳カバレッジ: ${result.coverage}%`);
 * console.log(`完全翻訳: ${result.data.length}件`);
 *
 * if (result.coverage < 95) {
 *   console.warn('翻訳カバレッジが低下:', result.warnings);
 * }
 * ```
 */
export function transformDiscoveries(
  rawList: DiscoveryResponse[],
  options: TransformOptions = {}
): TransformResult<DiscoveryStrict[]> {
  const opts = { ...DEFAULT_OPTIONS, ...options };

  // 翻訳カバレッジ検証
  const validation = validateTranslationCoverage(rawList);

  // エラー・警告のログ出力
  if (opts.logErrors && validation.errors.length > 0) {
    console.error(`❌ [Translation Errors] ${validation.errors.length}件の翻訳エラー:`);
    validation.errors.forEach(err => console.error(`  ${err}`));
  }

  if (opts.logWarnings && validation.warnings.length > 0) {
    console.warn(`⚠️ [Translation Warnings]`);
    validation.warnings.forEach(warn => console.warn(`  ${warn}`));
  }

  // 翻訳済み/未翻訳に分割
  const { translated, untranslated } = partitionByTranslation(rawList);

  // カバレッジ計算
  const coverage = (translated.length / rawList.length) * 100;

  // カバレッジ閾値チェック
  if (coverage < opts.minCoveragePercent) {
    const warning = `⚠️ 翻訳カバレッジが閾値以下: ${coverage.toFixed(1)}% < ${opts.minCoveragePercent}%`;
    validation.warnings.push(warning);
    if (opts.logWarnings) {
      console.warn(warning);
    }
  }

  // 未翻訳を許容しない場合は例外
  if (!opts.allowUntranslated && untranslated.length > 0) {
    throw new Error(
      `翻訳が不完全です: ${untranslated.length}/${rawList.length}件が未翻訳\n` +
      `未翻訳ID: ${untranslated.slice(0, 5).map(d => d.id).join(', ')}${untranslated.length > 5 ? '...' : ''}`
    );
  }

  return {
    data: translated,
    coverage,
    errors: validation.errors,
    warnings: validation.warnings,
    fullyTranslated: validation.valid,
  };
}

/**
 * ページネーション付きAPIレスポンスを厳格型に変換
 *
 * @param rawResponse - API レスポンス（ページネーション付き）
 * @param options - 変換オプション
 * @returns 変換結果（ページネーション情報を保持）
 *
 * @example
 * ```typescript
 * const apiResponse = await fetchDiscoveriesAPI({ page: 1, limit: 20 });
 * const result = transformPaginatedDiscoveries(apiResponse);
 *
 * console.log(`ページ: ${result.data.page}/${result.data.total_pages}`);
 * console.log(`翻訳済み: ${result.data.items.length}件`);
 * console.log(`カバレッジ: ${result.coverage}%`);
 * ```
 */
export function transformPaginatedDiscoveries(
  rawResponse: PaginatedResponse<DiscoveryResponse>,
  options: TransformOptions = {}
): TransformResult<PaginatedResponse<DiscoveryStrict>> {
  // items配列を変換
  const itemsResult = transformDiscoveries(rawResponse.items, options);

  return {
    data: {
      ...rawResponse,
      items: itemsResult.data,
    },
    coverage: itemsResult.coverage,
    errors: itemsResult.errors,
    warnings: itemsResult.warnings,
    fullyTranslated: itemsResult.fullyTranslated,
  };
}

/**
 * APIレスポンスを安全に変換（例外をキャッチしてフォールバック）
 *
 * @param rawList - API レスポンスの配列
 * @param fallback - 変換失敗時のフォールバック値
 * @returns 変換成功時はDiscoveryStrict[]、失敗時はfallback
 *
 * @example
 * ```typescript
 * // 変換失敗時は空配列を返す
 * const discoveries = safeTransformDiscoveries(apiResponse, []);
 * renderDiscoveryList(discoveries);
 * ```
 */
export function safeTransformDiscoveries(
  rawList: DiscoveryResponse[],
  fallback: DiscoveryStrict[] = []
): DiscoveryStrict[] {
  try {
    const result = transformDiscoveries(rawList, { allowUntranslated: false });
    return result.data;
  } catch (e) {
    console.error('変換失敗、フォールバックを使用:', e);
    return fallback;
  }
}

/**
 * 開発モード用: 翻訳カバレッジレポートを表示
 *
 * @param rawList - API レスポンスの配列
 *
 * @example
 * ```typescript
 * // 開発環境でのみ実行
 * if (import.meta.env.DEV) {
 *   reportTranslationCoverage(apiResponse);
 * }
 * ```
 */
export function reportTranslationCoverage(rawList: DiscoveryResponse[]): void {
  console.group('📊 Translation Coverage Report');

  const validation = validateTranslationCoverage(rawList);
  const { translated, untranslated } = partitionByTranslation(rawList);

  const coverage = (translated.length / rawList.length) * 100;

  console.log(`総件数: ${rawList.length}件`);
  console.log(`✅ 翻訳済み: ${translated.length}件`);
  console.log(`❌ 未翻訳: ${untranslated.length}件`);
  console.log(`📈 カバレッジ: ${coverage.toFixed(2)}%`);

  if (validation.errors.length > 0) {
    console.group(`❌ エラー (${validation.errors.length}件)`);
    validation.errors.slice(0, 10).forEach(err => console.error(err));
    if (validation.errors.length > 10) {
      console.log(`... 他 ${validation.errors.length - 10}件`);
    }
    console.groupEnd();
  }

  if (validation.warnings.length > 0) {
    console.group(`⚠️ 警告 (${validation.warnings.length}件)`);
    validation.warnings.forEach(warn => console.warn(warn));
    console.groupEnd();
  }

  // 未翻訳データのサンプル表示
  if (untranslated.length > 0) {
    console.group(`🔍 未翻訳サンプル (最大5件)`);
    untranslated.slice(0, 5).forEach(d => {
      console.log({
        id: d.id,
        title: d.title,
        title_ja: d.title_ja || '❌ なし',
        description_ja: d.description_ja ? '✅ あり' : '❌ なし',
      });
    });
    console.groupEnd();
  }

  console.groupEnd();
}

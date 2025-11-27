/**
 * Translation Validation Utilities
 *
 * Type-Level Enforcementを実現するためのバリデーション関数群
 * コンパイル時に翻訳漏れを検出する仕組みを提供します。
 */

import type {
  DiscoveryResponse,
  DiscoveryStrict,
  JapaneseText,
  TranslationValidationResult,
} from '../types/api';

/**
 * 日本語文字が含まれているかチェックする正規表現
 *
 * 対象:
 * - ひらがな: ぁ-ん
 * - カタカナ: ァ-ヶ
 * - 長音符: ー
 * - 漢字: 一-龯（常用漢字を含む広範囲）
 */
const JAPANESE_PATTERN = /[ぁ-んァ-ヶー一-龯]/;

/**
 * 文字列が日本語テキストであることを検証し、JapaneseText型を返す
 *
 * @param text - 検証する文字列（null/undefined可）
 * @param fieldName - フィールド名（エラーメッセージ用）
 * @returns 日本語テキストとして検証された文字列
 * @throws {Error} テキストがnull/undefinedまたは日本語が含まれていない場合
 *
 * @example
 * ```typescript
 * // ✅ 成功
 * const title = validateJapanese("Claude 3.5 がリリース", "title");
 * // title は JapaneseText 型
 *
 * // ❌ エラー
 * validateJapanese(null, "title");
 * // Error: title: 日本語テキストが必須です
 *
 * validateJapanese("Claude 3.5 Sonnet", "title");
 * // Error: title: 日本語文字が含まれていません: "Claude 3.5 Sonnet"
 * ```
 */
export function validateJapanese(
  text: string | null | undefined,
  fieldName: string = 'text'
): JapaneseText {
  // null/undefinedチェック
  if (!text || text.trim() === '') {
    throw new Error(`${fieldName}: 日本語テキストが必須です`);
  }

  // 日本語文字が含まれているかチェック
  if (!JAPANESE_PATTERN.test(text)) {
    throw new Error(
      `${fieldName}: 日本語文字が含まれていません: "${text.substring(0, 50)}${text.length > 50 ? '...' : ''}"`
    );
  }

  // 型アサーション: 検証済みなのでJapaneseTextとして返す
  return text as JapaneseText;
}

/**
 * 文字列が日本語テキストであるかチェック（例外を投げない）
 *
 * @param text - チェックする文字列
 * @returns 日本語テキストの場合true
 *
 * @example
 * ```typescript
 * if (isJapaneseText("Claude がリリース")) {
 *   // 日本語テキストとして処理
 * }
 * ```
 */
export function isJapaneseText(text: string | null | undefined): text is string {
  return !!text && JAPANESE_PATTERN.test(text);
}

/**
 * DiscoveryResponseを厳格なDiscoveryStrict型に変換
 *
 * title_jaとdescription_jaが必須で日本語であることを検証します。
 * 検証に失敗した場合は例外を投げます。
 *
 * @param raw - API から取得した Discovery データ
 * @returns 翻訳済みが保証された Discovery データ
 * @throws {Error} title_ja または description_ja が欠落または非日本語の場合
 *
 * @example
 * ```typescript
 * // ✅ 成功
 * const discovery: DiscoveryStrict = validateDiscovery({
 *   id: "123",
 *   title: "Claude 3.5 Sonnet",
 *   title_ja: "Claude 3.5 Sonnet がリリース",
 *   description: "New model release",
 *   description_ja: "新しいモデルのリリース",
 *   // ... その他のフィールド
 * });
 *
 * // ❌ エラー
 * validateDiscovery({
 *   id: "123",
 *   title: "Claude 3.5 Sonnet",
 *   title_ja: null,  // Error: title_ja: 日本語テキストが必須です
 *   // ...
 * });
 * ```
 */
export function validateDiscovery(raw: DiscoveryResponse): DiscoveryStrict {
  const errors: string[] = [];

  // title_ja検証
  try {
    validateJapanese(raw.title_ja, 'title_ja');
  } catch (e) {
    errors.push((e as Error).message);
  }

  // description_ja検証
  try {
    validateJapanese(raw.description_ja, 'description_ja');
  } catch (e) {
    errors.push((e as Error).message);
  }

  // エラーがあれば集約して投げる
  if (errors.length > 0) {
    throw new Error(
      `Discovery [${raw.id}] の翻訳が不完全です:\n${errors.map(e => `  - ${e}`).join('\n')}`
    );
  }

  // description_summary_ja は null 許容（オプショナル）
  // ただし値がある場合は日本語であることを検証
  if (raw.description_summary_ja && !isJapaneseText(raw.description_summary_ja)) {
    throw new Error(
      `Discovery [${raw.id}] の description_summary_ja が日本語ではありません`
    );
  }

  // 型アサーション: 検証済みなので DiscoveryStrict として返す
  return raw as DiscoveryStrict;
}

/**
 * Discovery配列の翻訳カバレッジを検証
 *
 * 全体の翻訳状況を分析し、以下を返します:
 * - valid: すべて翻訳済みの場合true
 * - errors: 翻訳が欠落しているDiscoveryのIDリスト
 * - warnings: 翻訳の品質に関する警告
 *
 * @param discoveries - 検証する Discovery 配列
 * @returns 翻訳検証結果
 *
 * @example
 * ```typescript
 * const result = validateTranslationCoverage(discoveries);
 *
 * if (!result.valid) {
 *   console.error(`翻訳が欠落: ${result.errors.length}件`);
 *   console.log(result.errors);
 * }
 *
 * if (result.warnings.length > 0) {
 *   console.warn('警告:', result.warnings);
 * }
 * ```
 */
export function validateTranslationCoverage(
  discoveries: DiscoveryResponse[]
): TranslationValidationResult {
  const errors: string[] = [];
  const warnings: string[] = [];

  let missingTitleCount = 0;
  let missingDescriptionCount = 0;
  let missingBothCount = 0;

  for (const discovery of discoveries) {
    const hasTitleJa = isJapaneseText(discovery.title_ja);
    const hasDescriptionJa = isJapaneseText(discovery.description_ja);

    // 翻訳欠落のカウント
    if (!hasTitleJa && !hasDescriptionJa) {
      missingBothCount++;
      errors.push(`[${discovery.id}] タイトルと説明の両方が未翻訳: ${discovery.title}`);
    } else if (!hasTitleJa) {
      missingTitleCount++;
      errors.push(`[${discovery.id}] タイトルが未翻訳: ${discovery.title}`);
    } else if (!hasDescriptionJa) {
      missingDescriptionCount++;
      warnings.push(`[${discovery.id}] 説明が未翻訳（タイトルのみ翻訳済み）`);
    }

    // description_summary_ja の品質チェック（警告のみ）
    if (discovery.description_summary_ja && !isJapaneseText(discovery.description_summary_ja)) {
      warnings.push(`[${discovery.id}] 要約が日本語ではありません`);
    }
  }

  // サマリー警告
  if (missingBothCount > 0) {
    warnings.push(`⚠️ タイトル・説明ともに未翻訳: ${missingBothCount}件`);
  }
  if (missingTitleCount > 0) {
    warnings.push(`⚠️ タイトルのみ未翻訳: ${missingTitleCount}件`);
  }
  if (missingDescriptionCount > 0) {
    warnings.push(`ℹ️ 説明のみ未翻訳: ${missingDescriptionCount}件`);
  }

  const totalMissing = missingTitleCount + missingDescriptionCount + missingBothCount;
  const translationRate = ((discoveries.length - totalMissing) / discoveries.length) * 100;

  if (translationRate < 100) {
    warnings.push(
      `翻訳カバレッジ: ${translationRate.toFixed(1)}% (${discoveries.length - totalMissing}/${discoveries.length})`
    );
  }

  return {
    valid: errors.length === 0,
    errors,
    warnings,
  };
}

/**
 * Discovery配列から翻訳済みのもののみをフィルタリング
 *
 * @param discoveries - Discovery 配列
 * @returns 翻訳済み Discovery のみの配列（DiscoveryStrict型）
 *
 * @example
 * ```typescript
 * const allDiscoveries = await fetchDiscoveries();
 * const translatedOnly = filterTranslated(allDiscoveries);
 *
 * // translatedOnly は DiscoveryStrict[] 型
 * // すべての要素で title_ja と description_ja が保証されている
 * ```
 */
export function filterTranslated(
  discoveries: DiscoveryResponse[]
): DiscoveryStrict[] {
  return discoveries
    .filter(d => isJapaneseText(d.title_ja) && isJapaneseText(d.description_ja))
    .map(d => d as DiscoveryStrict);
}

/**
 * Discovery配列を翻訳済みと未翻訳に分割
 *
 * @param discoveries - Discovery 配列
 * @returns { translated: 翻訳済み配列, untranslated: 未翻訳配列 }
 *
 * @example
 * ```typescript
 * const { translated, untranslated } = partitionByTranslation(discoveries);
 *
 * console.log(`翻訳済み: ${translated.length}件`);
 * console.log(`未翻訳: ${untranslated.length}件`);
 *
 * // 翻訳済みのみ表示
 * displayDiscoveries(translated);
 *
 * // 未翻訳を警告
 * if (untranslated.length > 0) {
 *   console.warn('未翻訳の記事があります:', untranslated.map(d => d.id));
 * }
 * ```
 */
export function partitionByTranslation(discoveries: DiscoveryResponse[]): {
  translated: DiscoveryStrict[];
  untranslated: DiscoveryResponse[];
} {
  const translated: DiscoveryStrict[] = [];
  const untranslated: DiscoveryResponse[] = [];

  for (const discovery of discoveries) {
    try {
      const validated = validateDiscovery(discovery);
      translated.push(validated);
    } catch {
      untranslated.push(discovery);
    }
  }

  return { translated, untranslated };
}

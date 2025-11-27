/**
 * API Response Types
 * Tech Auto-Adopter バックエンドAPIのレスポンス型定義
 */

// ==================== Enumerations ====================

export enum TechSourceType {
  ZENN = 'zenn',
  QIITA = 'qiita',
  GITHUB = 'github',
  GITHUB_MCP = 'github_mcp',
  GITHUB_ANTHROPIC = 'github_anthropic',
  REDDIT = 'reddit',
  REDDIT_CLAUDE = 'reddit_claude',
  REDDIT_ANTHROPIC = 'reddit_anthropic',
  HACKERNEWS = 'hackernews',
  ANTHROPIC = 'anthropic',
  OPENAI = 'openai',
  OPENAI_OFFICIAL = 'openai_official',
  CURSOR = 'cursor',
  GOOGLE_AI_OFFICIAL = 'google_ai_official',
  AZURE_AI_FOUNDRY = 'azure_ai_foundry',
  AWS_ML = 'aws_ml',
  HF_PAPERS = 'hf_papers',
  MICROSOFT_RESEARCH = 'microsoft_research',
  YOUTUBE = 'youtube',
  OTHER = 'other',
}

export enum TechCategoryType {
  PYTHON = 'python',
  TYPESCRIPT = 'typescript',
  MCP = 'mcp',
  MCP_SERVER = 'mcp_server',
  TOOL = 'tool',
  BEST_PRACTICE = 'best_practice',
  TUTORIAL = 'tutorial',
  DEV_TOOL = 'dev_tool',
  DEV_ARTICLE = 'dev_article',
  NPM_PACKAGE = 'npm_package',
  LIBRARY = 'library',
  FRAMEWORK = 'framework',
  OTHER = 'other',
}

export enum AdoptionStatus {
  DISCOVERED = 'discovered',
  EVALUATING = 'evaluating',
  EVALUATED = 'evaluated',
  TESTING = 'testing',
  APPROVED = 'approved',
  REJECTED = 'rejected',
}

export enum PRStatus {
  PENDING = 'pending',
  APPROVED = 'approved',
  MERGED = 'merged',
  FAILED = 'failed',
}

// ==================== Discovery ====================

export interface DiscoveryResponse {
  id: string;
  title: string;
  url: string;
  source: TechSourceType | string;
  category: TechCategoryType | string | null;
  description: string | null;
  package_name: string | null;
  package_version?: string | null;
  github_url: string | null;
  github_stars: number | null;
  documentation_url: string | null;
  discovered_at: string;
  evaluated_at: string | null;
  popularity_score: number;
  quality_score: number;
  security_score: number;
  compatibility_score: number;
  total_score: number;
  status: AdoptionStatus | string;
  // 翻訳キャッシュ（Phase 1: コスト削減）
  title_ja: string | null;
  description_ja: string | null;
  description_summary_ja: string | null;  // Phase 3: 日本語要約（200文字前後）
  translated_at: string | null;
}

// ==================== Candidate ====================

export interface CandidateResponse {
  id: string;
  discovery: DiscoveryResponse;
  all_tests_passed: boolean;
  test_summary: Record<string, unknown> | null;
  adoption_recommended: boolean;
  confidence_score: number;
  recommendation_reason: string | null;
  tested_at: string | null;
}

// ==================== Pull Request ====================

export interface PullRequestResponse {
  id: string;
  candidate: CandidateResponse;
  pr_number: number | null;
  pr_url: string | null;
  pr_title: string;
  pr_body: string | null;
  pr_status: PRStatus | string;
  branch_name: string;
  merged: boolean;
  error_message: string | null;
  created_at: string | null;
  merged_at: string | null;
}

// ==================== Stats ====================

export interface StatsResponse {
  total_discoveries: number;
  discoveries_today: number;
  discoveries_this_week: number;
  total_evaluations: number;
  high_score_count: number;
  average_score: number;
  total_tests: number;
  tests_passed: number;
  tests_failed: number;
  test_pass_rate: number;
  total_prs: number;
  prs_created: number;
  prs_merged: number;
  prs_pending: number;
  total_adoptions: number;
  successful_adoptions: number;
  failed_adoptions: number;
  recent_discoveries: Array<{
    id: string;
    title: string;
    score: number;
    discovered_at: string;
  }>;
  score_distribution: Record<string, number>;
}

// ==================== Pagination ====================

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  has_next?: boolean;
  has_prev?: boolean;
  total_pages?: number;
}

// ==================== Article ====================

export interface Article {
  canonical_url: string;
  site: string;
  lang: string;
  title: string;
  summary: string | null;
  published_at: string | null;
  reading_time: number | null;
  popularity_score: number;
  quality_score: number;
  security_score: number;
  compatibility_score: number;
  total_score: number;
  should_adopt: boolean;
  is_adopted: boolean;
}

// ==================== Type-Level Enforcement ====================

/**
 * Brand Type: 日本語テキストであることを型レベルで保証
 *
 * この型は、文字列が日本語（ひらがな・カタカナ・漢字を含む）であることを
 * 型システムレベルで強制します。
 *
 * @example
 * ```typescript
 * // ❌ これはエラー（通常の string は JapaneseText に代入できない）
 * const title: JapaneseText = "Claude 3.5 Sonnet";
 *
 * // ✅ これは OK（validateJapanese 関数を使用）
 * const title: JapaneseText = validateJapanese("Claude 3.5 Sonnet がリリース");
 * ```
 */
export type JapaneseText = string & { readonly __brand: 'japanese' };

/**
 * 翻訳済みDiscoveryインターフェース（厳格版）
 *
 * title_ja と description_ja が必須で、かつ日本語であることを保証します。
 * これにより、コンパイル時に翻訳漏れを検出できます。
 *
 * @example
 * ```typescript
 * // ❌ これはコンパイルエラー
 * const discovery: DiscoveryStrict = {
 *   ...rawData,
 *   title_ja: null  // Error: Type 'null' is not assignable to type 'JapaneseText'
 * };
 *
 * // ✅ これは OK
 * const discovery: DiscoveryStrict = validateDiscovery(rawData);
 * ```
 */
export interface DiscoveryStrict extends Omit<DiscoveryResponse, 'title_ja' | 'description_ja' | 'description_summary_ja'> {
  title_ja: JapaneseText;  // 必須＆日本語
  description_ja: JapaneseText;  // 必須＆日本語
  description_summary_ja: JapaneseText | null;  // オプショナル（Phase 3）
}

/**
 * 翻訳検証結果
 */
export interface TranslationValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

// ==================== Tips ====================

/**
 * Tipカテゴリ
 */
export enum TipCategory {
  SETTING = 'setting',
  PROMPT = 'prompt',
  SHORTCUT = 'shortcut',
  WORKFLOW = 'workflow',
  COMMAND = 'command',
  CONFIG = 'config',
}

/**
 * Tipタイプ
 */
export enum TipType {
  QUICK_WIN = 'quick_win',
  OPTIMIZATION = 'optimization',
  TROUBLESHOOTING = 'troubleshooting',
  BEST_PRACTICE = 'best_practice',
}

/**
 * Tip抽出方法
 */
export enum TipExtractedBy {
  PATTERN = 'pattern',
  AI = 'ai',
  HYBRID = 'hybrid',
}

/**
 * Tipレスポンス
 */
export interface TipResponse {
  id: string;
  content: string;
  content_ja: string | null;
  category: TipCategory | string;
  tip_type: TipType | string;
  practicality_score: number;
  reproducibility_score: number;
  extracted_by: TipExtractedBy | string;
  source_url: string | null;
  source_title: string | null;
  created_at: string;
  updated_at: string;
}

/**
 * ページネーション付きTipsレスポンス
 */
export interface PaginatedTipResponse {
  items: TipResponse[];
  total: number;
  skip: number;
  limit: number;
}

/**
 * Tips統計レスポンス
 */
export interface TipStatsResponse {
  total_tips: number;
  by_category: Record<string, number>;
  by_type: Record<string, number>;
  by_extraction: Record<string, number>;
  avg_practicality_score: number;
  avg_reproducibility_score: number;
  high_quality_count: number;
}

// ==================== Favorites (Phase 8.1) ====================

/**
 * お気に入りアイテムタイプ
 */
export enum FavoriteItemType {
  DISCOVERY = 'discovery',
  TIP = 'tip',
  REPOSITORY = 'repository',
  EXTENSION = 'extension',
}

/**
 * お気に入りレスポンス
 */
export interface FavoriteResponse {
  id: string;
  user_id: string;
  item_type: FavoriteItemType | string;
  item_id: string;
  note: string | null;
  tags: string | null;
  created_at: string;
  updated_at: string;
}

/**
 * ページネーション付きお気に入りレスポンス
 */
export interface PaginatedFavoriteResponse {
  items: FavoriteResponse[];
  total: number;
  skip: number;
  limit: number;
}

/**
 * お気に入り作成リクエスト
 */
export interface CreateFavoriteRequest {
  user_id: string;
  item_type: FavoriteItemType | string;
  item_id: string;
  note?: string | null;
  tags?: string | null;
}

/**
 * お気に入り更新リクエスト
 */
export interface UpdateFavoriteRequest {
  note?: string | null;
  tags?: string | null;
}

/**
 * お気に入り状態チェックレスポンス
 */
export interface FavoriteStatusResponse {
  is_favorited: boolean;
  favorite_id: string | null;
  created_at: string | null;
}

# Type-Safe Translation 使用ガイド

**作成日**: 2025-11-15
**対象**: フロントエンド開発者
**目的**: 型安全な翻訳システムの使用方法を示す

---

## 📋 目次

1. [概要](#概要)
2. [基本的な使い方](#基本的な使い方)
3. [カスタムフックの実装例](#カスタムフックの実装例)
4. [コンポーネントの実装例](#コンポーネントの実装例)
5. [エラーハンドリング](#エラーハンドリング)
6. [開発時のデバッグ](#開発時のデバッグ)
7. [ベストプラクティス](#ベストプラクティス)

---

## 概要

このシステムは、**TypeScriptの型システム**を使って翻訳漏れをコンパイル時に検出します。

### 主要な型

```typescript
// Brand Type: 日本語であることを型レベルで保証
type JapaneseText = string & { readonly __brand: 'japanese' };

// 厳格インターフェース: 翻訳必須
interface DiscoveryStrict {
  id: string;
  title: string;
  title_ja: JapaneseText;           // ✅ 必須＆日本語
  description: string | null;
  description_ja: JapaneseText;     // ✅ 必須＆日本語
  description_summary_ja: JapaneseText | null;  // オプショナル
  // ... その他のフィールド
}
```

### なぜ型安全が重要か

```typescript
// ❌ 従来の方法 - コンパイル時にエラーを検出できない
const discoveries: DiscoveryResponse[] = await fetchAPI();
const title = discoveries[0].title_ja;  // nullかもしれない！
renderTitle(title);  // ランタイムエラーの危険

// ✅ 型安全な方法 - コンパイル時に保証
const result = transformDiscoveries(await fetchAPI());
const title = result.data[0].title_ja;  // JapaneseText型が保証されている
renderTitle(title);  // 安全！
```

---

## 基本的な使い方

### Step 1: APIからデータを取得

```typescript
import { transformDiscoveries } from '@/utils/apiTransformers';
import type { DiscoveryResponse, DiscoveryStrict } from '@/types/api';

async function fetchDiscoveries(): Promise<DiscoveryStrict[]> {
  // 1. API から生データを取得
  const response = await fetch('/api/discoveries?limit=20');
  const rawData: DiscoveryResponse[] = await response.json();

  // 2. 型安全な変換
  const result = transformDiscoveries(rawData, {
    allowUntranslated: false,  // 未翻訳を許容しない
    minCoveragePercent: 95,    // 最小カバレッジ
    logErrors: true,           // エラーログ出力
  });

  // 3. 翻訳済みデータのみ返す
  return result.data;  // DiscoveryStrict[] 型
}
```

### Step 2: コンポーネントで使用

```typescript
function DiscoveryCard({ discovery }: { discovery: DiscoveryStrict }) {
  return (
    <div className="discovery-card">
      {/* ✅ title_ja は JapaneseText 型が保証されている */}
      <h2>{discovery.title_ja}</h2>

      {/* ✅ description_ja も JapaneseText 型が保証されている */}
      <p>{discovery.description_ja}</p>

      {/* ✅ 型安全なので null チェック不要 */}
      <span>{discovery.source}</span>
    </div>
  );
}
```

---

## カスタムフックの実装例

### useDiscoveries フック

```typescript
// frontend/src/hooks/useDiscoveries.ts

import { useState, useEffect } from 'react';
import { transformPaginatedDiscoveries } from '@/utils/apiTransformers';
import type { DiscoveryStrict, PaginatedResponse, DiscoveryResponse } from '@/types/api';

interface UseDiscoveriesParams {
  page?: number;
  limit?: number;
  source?: string;
  category?: string;
}

interface UseDiscoveriesResult {
  /** 翻訳済みDiscoveryリスト */
  discoveries: DiscoveryStrict[];
  /** 翻訳カバレッジ（0-100） */
  coverage: number;
  /** ローディング状態 */
  loading: boolean;
  /** エラーメッセージ */
  error: string | null;
  /** ページネーション情報 */
  pagination: {
    page: number;
    totalPages: number;
    hasNext: boolean;
    hasPrev: boolean;
  };
}

export function useDiscoveries(params: UseDiscoveriesParams = {}): UseDiscoveriesResult {
  const [discoveries, setDiscoveries] = useState<DiscoveryStrict[]>([]);
  const [coverage, setCoverage] = useState<number>(100);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pagination, setPagination] = useState({
    page: 1,
    totalPages: 1,
    hasNext: false,
    hasPrev: false,
  });

  useEffect(() => {
    async function fetchData() {
      setLoading(true);
      setError(null);

      try {
        // クエリパラメータ構築
        const queryParams = new URLSearchParams({
          page: (params.page || 1).toString(),
          limit: (params.limit || 20).toString(),
          ...(params.source && { source: params.source }),
          ...(params.category && { category: params.category }),
        });

        // API リクエスト
        const response = await fetch(`/api/discoveries?${queryParams}`);

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const rawData: PaginatedResponse<DiscoveryResponse> = await response.json();

        // 型安全な変換
        const result = transformPaginatedDiscoveries(rawData, {
          allowUntranslated: false,
          minCoveragePercent: 95,
          logErrors: import.meta.env.DEV,  // 開発環境のみログ出力
          logWarnings: import.meta.env.DEV,
        });

        // State 更新
        setDiscoveries(result.data.items);
        setCoverage(result.coverage);
        setPagination({
          page: result.data.page,
          totalPages: result.data.total_pages || 1,
          hasNext: result.data.has_next || false,
          hasPrev: result.data.has_prev || false,
        });

        // カバレッジ警告
        if (result.coverage < 95) {
          console.warn('⚠️ 翻訳カバレッジが低下:', {
            coverage: result.coverage,
            errors: result.errors.length,
            warnings: result.warnings.length,
          });
        }

      } catch (e) {
        const errorMessage = (e as Error).message;
        setError(errorMessage);
        console.error('❌ Discovery取得エラー:', e);

        // エラー時は空配列
        setDiscoveries([]);
        setCoverage(0);

      } finally {
        setLoading(false);
      }
    }

    fetchData();
  }, [params.page, params.limit, params.source, params.category]);

  return {
    discoveries,
    coverage,
    loading,
    error,
    pagination,
  };
}
```

---

## コンポーネントの実装例

### DiscoveriesList コンポーネント

```typescript
// frontend/src/pages/DiscoveriesList.tsx

import React from 'react';
import { useDiscoveries } from '@/hooks/useDiscoveries';
import { Alert } from '@/components/ui/Alert';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { DiscoveryCard } from '@/components/DiscoveryCard';
import { Pagination } from '@/components/ui/Pagination';

export function DiscoveriesList() {
  const [currentPage, setCurrentPage] = React.useState(1);
  const [sourceFilter, setSourceFilter] = React.useState<string>('');

  const { discoveries, coverage, loading, error, pagination } = useDiscoveries({
    page: currentPage,
    limit: 20,
    source: sourceFilter || undefined,
  });

  if (loading) {
    return (
      <div className="flex justify-center items-center h-screen">
        <LoadingSpinner size="large" />
      </div>
    );
  }

  if (error) {
    return (
      <Alert variant="error">
        <strong>エラーが発生しました</strong>
        <p>{error}</p>
      </Alert>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* ヘッダー */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold mb-2">技術発見リスト</h1>

        {/* 翻訳カバレッジ警告 */}
        {coverage < 100 && (
          <Alert variant="warning">
            ⚠️ 翻訳カバレッジ: {coverage.toFixed(1)}%
            {coverage < 95 && (
              <span className="ml-2 text-sm">
                （一部の記事が未翻訳です）
              </span>
            )}
          </Alert>
        )}
      </div>

      {/* フィルター */}
      <div className="mb-6">
        <select
          value={sourceFilter}
          onChange={(e) => {
            setSourceFilter(e.target.value);
            setCurrentPage(1);  // ページをリセット
          }}
          className="px-4 py-2 border rounded"
        >
          <option value="">すべてのソース</option>
          <option value="anthropic">Anthropic</option>
          <option value="cursor">Cursor</option>
          <option value="openai">OpenAI</option>
        </select>
      </div>

      {/* Discoveryリスト */}
      <div className="space-y-4">
        {discoveries.length === 0 ? (
          <Alert variant="info">
            該当する記事が見つかりませんでした。
          </Alert>
        ) : (
          discoveries.map((discovery) => (
            <DiscoveryCard
              key={discovery.id}
              discovery={discovery}
            />
          ))
        )}
      </div>

      {/* ページネーション */}
      {discoveries.length > 0 && (
        <div className="mt-8">
          <Pagination
            currentPage={pagination.page}
            totalPages={pagination.totalPages}
            hasNext={pagination.hasNext}
            hasPrev={pagination.hasPrev}
            onPageChange={setCurrentPage}
          />
        </div>
      )}
    </div>
  );
}
```

### DiscoveryCard コンポーネント

```typescript
// frontend/src/components/DiscoveryCard.tsx

import React from 'react';
import type { DiscoveryStrict } from '@/types/api';
import { Badge } from '@/components/ui/Badge';
import { ExternalLinkIcon } from '@/components/icons';

interface DiscoveryCardProps {
  discovery: DiscoveryStrict;
}

export function DiscoveryCard({ discovery }: DiscoveryCardProps) {
  return (
    <article className="bg-white rounded-lg shadow-md p-6 hover:shadow-lg transition-shadow">
      {/* ヘッダー */}
      <div className="flex items-start justify-between mb-3">
        <h2 className="text-xl font-bold text-gray-900">
          {/* ✅ title_ja は JapaneseText 型が保証されている */}
          {discovery.title_ja}
        </h2>

        {/* スコアバッジ */}
        <Badge variant={getScoreVariant(discovery.total_score)}>
          {discovery.total_score.toFixed(0)}点
        </Badge>
      </div>

      {/* 説明 */}
      <p className="text-gray-700 mb-4 line-clamp-3">
        {/* ✅ description_ja も JapaneseText 型が保証されている */}
        {discovery.description_ja}
      </p>

      {/* メタデータ */}
      <div className="flex items-center gap-3 text-sm text-gray-600">
        <Badge variant="outline">{discovery.source}</Badge>

        {discovery.category && (
          <Badge variant="outline">{discovery.category}</Badge>
        )}

        {discovery.github_stars !== null && (
          <span className="flex items-center gap-1">
            ⭐ {discovery.github_stars.toLocaleString()}
          </span>
        )}

        <time dateTime={discovery.discovered_at}>
          {new Date(discovery.discovered_at).toLocaleDateString('ja-JP')}
        </time>
      </div>

      {/* アクション */}
      <div className="mt-4 flex gap-2">
        <a
          href={discovery.url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-800"
        >
          詳細を見る
          <ExternalLinkIcon className="w-4 h-4" />
        </a>

        {discovery.github_url && (
          <a
            href={discovery.github_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-gray-600 hover:text-gray-800"
          >
            GitHub
            <ExternalLinkIcon className="w-4 h-4" />
          </a>
        )}
      </div>
    </article>
  );
}

// ヘルパー関数
function getScoreVariant(score: number): 'success' | 'warning' | 'error' {
  if (score >= 80) return 'success';
  if (score >= 60) return 'warning';
  return 'error';
}
```

---

## エラーハンドリング

### パターン1: 未翻訳を許容しない（推奨）

```typescript
try {
  const result = transformDiscoveries(rawData, {
    allowUntranslated: false,  // 例外を投げる
  });

  // すべて翻訳済みが保証されている
  renderDiscoveries(result.data);

} catch (e) {
  console.error('翻訳が不完全:', e);

  // エラー表示
  showErrorMessage('一部の記事が翻訳されていません。管理者に連絡してください。');
}
```

### パターン2: 未翻訳を許容する（開発時のみ）

```typescript
const result = transformDiscoveries(rawData, {
  allowUntranslated: true,  // 警告のみ
  minCoveragePercent: 80,   // 80%未満で警告
});

// 翻訳済みのみ表示
if (result.coverage < 100) {
  console.warn(`翻訳カバレッジ: ${result.coverage}%`);
  console.warn('未翻訳記事:', result.errors);
}

// 翻訳済みデータのみ使用
renderDiscoveries(result.data);
```

### パターン3: 安全な変換（フォールバック）

```typescript
import { safeTransformDiscoveries } from '@/utils/apiTransformers';

// 変換失敗時は空配列を返す
const discoveries = safeTransformDiscoveries(rawData, []);

if (discoveries.length === 0) {
  showMessage('表示できる記事がありません。');
} else {
  renderDiscoveries(discoveries);
}
```

---

## 開発時のデバッグ

### 翻訳カバレッジレポート

```typescript
import { reportTranslationCoverage } from '@/utils/apiTransformers';

// 開発環境でのみ実行
if (import.meta.env.DEV) {
  const rawData = await fetchAPI();
  reportTranslationCoverage(rawData);

  // コンソールに詳細レポートが表示される:
  // 📊 Translation Coverage Report
  // 総件数: 100件
  // ✅ 翻訳済み: 95件
  // ❌ 未翻訳: 5件
  // 📈 カバレッジ: 95.00%
  // ...
}
```

### 個別の検証

```typescript
import { validateDiscovery } from '@/utils/validators';

const rawDiscovery: DiscoveryResponse = await fetchSingleDiscovery(id);

try {
  const validated = validateDiscovery(rawDiscovery);
  console.log('✅ 翻訳済み:', validated.title_ja);

} catch (e) {
  console.error('❌ 翻訳不完全:', (e as Error).message);
  // Discovery [abc123] の翻訳が不完全です:
  //   - title_ja: 日本語テキストが必須です
}
```

---

## ベストプラクティス

### ✅ DO（推奨）

```typescript
// ✅ 変換関数を使う
const result = transformDiscoveries(rawData);
const title = result.data[0].title_ja;  // 型安全

// ✅ カスタムフックを使う
const { discoveries } = useDiscoveries({ page: 1 });
discoveries.forEach(d => console.log(d.title_ja));  // 型安全

// ✅ エラーハンドリング
try {
  const result = transformDiscoveries(rawData, { allowUntranslated: false });
  // ...
} catch (e) {
  showErrorMessage('翻訳エラー');
}

// ✅ 開発時のデバッグ
if (import.meta.env.DEV) {
  reportTranslationCoverage(rawData);
}
```

### ❌ DON'T（非推奨）

```typescript
// ❌ 生データを直接使う
const title = rawData[0].title_ja;  // null かもしれない！

// ❌ 型アサーションで強制する
const title = rawData[0].title_ja as JapaneseText;  // 危険！

// ❌ フォールバックを多用する
const title = rawData[0].title_ja || rawData[0].title;  // 英語が表示される可能性

// ❌ nullチェックを忘れる
if (!rawData[0].title_ja) {
  // 本来はここでエラーを投げるべき
  console.log(rawData[0].title);  // サイレントに英語表示（問題の根本原因）
}
```

---

## まとめ

### 型安全な翻訳システムの利点

1. **コンパイル時エラー検出**
   - 未翻訳データを使おうとするとコンパイルエラー
   - ランタイムエラーを事前に防ぐ

2. **開発者体験の向上**
   - IDE の自動補完が正確に動作
   - リファクタリングが安全

3. **品質保証**
   - 翻訳カバレッジの可視化
   - 問題の早期発見

4. **保守性の向上**
   - 型定義が仕様書として機能
   - コードレビューが容易

### 次のステップ

- [ ] 既存コンポーネントを型安全APIに移行
- [ ] カスタムフック（useDiscoveries）の実装
- [ ] E2Eテストの追加
- [ ] 翻訳カバレッジの監視ダッシュボード構築

---

**更新日**: 2025-11-15
**バージョン**: 1.0.0

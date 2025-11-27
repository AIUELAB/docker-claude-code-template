# Phase 10 実装計画: パフォーマンス最適化

**作成日**: 2025年11月3日
**フェーズ**: Phase 10 - Performance Optimization
**ステータス**: 📋 計画中

## 🎯 目的

Tech Auto-Adopter Dashboardのパフォーマンスを大幅に改善し、ユーザー体験を向上させます。

### 目標指標

| 項目 | 現状（推定） | 目標 | 改善率 |
|------|-------------|------|--------|
| 記事一覧の初回読み込み | 1.5-2秒 | 0.5秒以下 | 70%↓ |
| PR一覧の初回読み込み | 1-1.5秒 | 0.3秒以下 | 75%↓ |
| フィルタ適用レスポンス | 0.5秒 | 0.1秒以下 | 80%↓ |
| API平均レスポンス時間 | 200-500ms | 50-100ms | 75%↓ |
| データベースクエリ時間 | 100-300ms | 20-50ms | 80%↓ |

## 📋 実装項目

### Phase 10.1: APIレスポンス時間の改善

#### 1. データベースクエリ最適化

**実装内容**:
- SQLクエリの分析とインデックス追加
- N+1クエリ問題の解決
- クエリ結果のキャッシュ

**対象テーブル**:
- `articles`: `canonical_url`, `site`, `published_at` にインデックス
- `article_evaluations`: `article_url`, `total_score` にインデックス
- `article_prs`: `pr_number`, `status`, `created_at` にインデックス

**SQLインデックス**:
```sql
-- articles テーブル
CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(canonical_url);
CREATE INDEX IF NOT EXISTS idx_articles_site ON articles(site);
CREATE INDEX IF NOT EXISTS idx_articles_published ON articles(published_at DESC);

-- article_evaluations テーブル
CREATE INDEX IF NOT EXISTS idx_evaluations_url ON article_evaluations(article_url);
CREATE INDEX IF NOT EXISTS idx_evaluations_score ON article_evaluations(total_score DESC);

-- article_prs テーブル
CREATE INDEX IF NOT EXISTS idx_prs_number ON article_prs(pr_number);
CREATE INDEX IF NOT EXISTS idx_prs_status ON article_prs(status);
CREATE INDEX IF NOT EXISTS idx_prs_created ON article_prs(created_at DESC);
```

**期待効果**: クエリ時間 80% 削減

#### 2. バックエンドキャッシュ実装

**実装内容**:
- FastAPIの`@lru_cache`デコレータ使用
- Redis統合（オプション）
- キャッシュ戦略の定義

**キャッシュ対象**:
| エンドポイント | キャッシュ時間 | 戦略 |
|---------------|--------------|------|
| `/api/articles` | 5分 | LRU（100件） |
| `/api/github/stats` | 10分 | LRU（10件） |
| `/api/github/prs` | 3分 | LRU（50件） |

**実装例**:
```python
from functools import lru_cache
from datetime import datetime, timedelta

# キャッシュ管理クラス
class APICache:
    def __init__(self, ttl_seconds: int = 300):
        self.cache = {}
        self.ttl = ttl_seconds

    def get(self, key: str):
        if key in self.cache:
            data, timestamp = self.cache[key]
            if datetime.now() - timestamp < timedelta(seconds=self.ttl):
                return data
        return None

    def set(self, key: str, value):
        self.cache[key] = (value, datetime.now())

# エンドポイントでの使用
article_cache = APICache(ttl_seconds=300)

@router.get("/articles")
async def get_articles(...):
    cache_key = f"articles_{site}_{status}_{limit}"
    cached = article_cache.get(cache_key)
    if cached:
        return cached

    # データベースクエリ
    result = await fetch_articles(...)
    article_cache.set(cache_key, result)
    return result
```

**期待効果**: APIレスポンス時間 60% 削減

#### 3. 並列クエリ実行

**実装内容**:
- `asyncio.gather()`で複数クエリを並列実行
- 統計情報とリストデータを同時取得

**実装例**:
```python
import asyncio

@router.get("/articles")
async def get_articles_with_stats(...):
    # 並列実行
    articles_task = fetch_articles(...)
    stats_task = fetch_article_stats()

    articles, stats = await asyncio.gather(
        articles_task,
        stats_task
    )

    return {"articles": articles, "stats": stats}
```

**期待効果**: 複数データ取得時間 50% 削減

### Phase 10.2: フロントエンドキャッシュ戦略

#### 1. React Queryの導入

**実装内容**:
- `@tanstack/react-query`のインストール
- データフェッチングの一元管理
- 自動キャッシュ・再検証

**実装例**:
```typescript
import { useQuery, QueryClient, QueryClientProvider } from '@tanstack/react-query';

// QueryClient設定
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5分
      cacheTime: 10 * 60 * 1000, // 10分
      refetchOnWindowFocus: false,
    },
  },
});

// カスタムフック
function useArticles(filters: ArticleFilters) {
  return useQuery({
    queryKey: ['articles', filters],
    queryFn: () => fetchArticles(filters),
    staleTime: 5 * 60 * 1000,
  });
}

// コンポーネントでの使用
function ArticleList() {
  const { data, isLoading, error } = useArticles({ site: 'openai', status: 'published' });

  if (isLoading) return <Spinner />;
  if (error) return <Error message={error.message} />;

  return <ArticleGrid articles={data} />;
}
```

**期待効果**:
- 重複リクエスト 90% 削減
- 初回以降の読み込み時間 95% 削減

#### 2. Service Worker導入（オプション）

**実装内容**:
- APIレスポンスのオフラインキャッシュ
- バックグラウンド同期

**実装例**:
```typescript
// service-worker.ts
self.addEventListener('fetch', (event) => {
  if (event.request.url.includes('/api/')) {
    event.respondWith(
      caches.match(event.request).then((response) => {
        return response || fetch(event.request).then((fetchResponse) => {
          return caches.open('api-cache').then((cache) => {
            cache.put(event.request, fetchResponse.clone());
            return fetchResponse;
          });
        });
      })
    );
  }
});
```

**期待効果**: オフライン対応、初回以降の読み込み時間 98% 削減

### Phase 10.3: Lazy Loading実装

#### 1. コンポーネントLazy Loading

**実装内容**:
- `React.lazy()`と`Suspense`の活用
- ルートベースのコード分割

**実装例**:
```typescript
import { lazy, Suspense } from 'react';

// Lazy load components
const ArticleList = lazy(() => import('./pages/ArticleList'));
const PRList = lazy(() => import('./pages/PRList'));
const PRDetailModal = lazy(() => import('./components/common/PRDetailModal'));

function App() {
  return (
    <Suspense fallback={<div>読み込み中...</div>}>
      {currentView === 'articles' && <ArticleList />}
      {currentView === 'prs' && <PRList />}
    </Suspense>
  );
}
```

**期待効果**: 初回バンドルサイズ 40% 削減

#### 2. 仮想スクロール（Virtual Scrolling）

**実装内容**:
- `react-window`または`react-virtualized`の導入
- 大量データの効率的なレンダリング

**実装例**:
```typescript
import { FixedSizeList } from 'react-window';

function ArticleList({ articles }: { articles: Article[] }) {
  const Row = ({ index, style }: { index: number; style: React.CSSProperties }) => (
    <div style={style}>
      <ArticleCard article={articles[index]} />
    </div>
  );

  return (
    <FixedSizeList
      height={800}
      itemCount={articles.length}
      itemSize={200}
      width="100%"
    >
      {Row}
    </FixedSizeList>
  );
}
```

**期待効果**:
- 1000件表示時のレンダリング時間 90% 削減
- メモリ使用量 80% 削減

#### 3. 画像Lazy Loading

**実装内容**:
- `loading="lazy"`属性の追加
- Intersection Observerの活用

**実装例**:
```typescript
function ArticleImage({ src, alt }: { src: string; alt: string }) {
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      className="object-cover w-full h-48"
    />
  );
}
```

**期待効果**: 初回ページ読み込み時間 30% 削減

### Phase 10.4: データベースインデックス最適化

#### 1. 既存インデックスの分析

**実施内容**:
```sql
-- インデックス使用状況の確認
EXPLAIN QUERY PLAN SELECT * FROM articles WHERE site = 'openai' ORDER BY published_at DESC LIMIT 20;

-- インデックスサイズの確認
SELECT name, tbl_name FROM sqlite_master WHERE type = 'index';
```

#### 2. 複合インデックスの追加

**実装内容**:
```sql
-- よく使われるフィルタ条件の組み合わせ
CREATE INDEX IF NOT EXISTS idx_articles_site_published
ON articles(site, published_at DESC);

CREATE INDEX IF NOT EXISTS idx_articles_site_status
ON articles(site, status);

-- JOIN最適化
CREATE INDEX IF NOT EXISTS idx_evaluations_url_score
ON article_evaluations(article_url, total_score DESC);
```

**期待効果**: 複雑なクエリの実行時間 70% 削減

### Phase 10.5: パフォーマンスベンチマーク

#### 1. ベンチマークツールの作成

**実装内容**:
```python
# scripts/benchmark_api.py
import asyncio
import time
from statistics import mean, median

async def benchmark_endpoint(url: str, iterations: int = 100):
    times = []
    for _ in range(iterations):
        start = time.time()
        response = await fetch(url)
        end = time.time()
        times.append((end - start) * 1000)  # ms

    return {
        "url": url,
        "iterations": iterations,
        "mean": mean(times),
        "median": median(times),
        "min": min(times),
        "max": max(times),
    }

# 実行
endpoints = [
    "/api/articles?limit=20",
    "/api/github/prs?limit=20",
    "/api/github/stats",
]

for endpoint in endpoints:
    result = await benchmark_endpoint(f"http://localhost:8002{endpoint}")
    print(f"{endpoint}: {result['mean']:.2f}ms (median: {result['median']:.2f}ms)")
```

#### 2. Lighthouseスコア計測

**実施内容**:
- Google Lighthouse CI統合
- Performance, Accessibility, Best Practices, SEO スコア計測

**目標スコア**:
| カテゴリ | 現状（推定） | 目標 |
|---------|-------------|------|
| Performance | 60-70 | 90+ |
| Accessibility | 80-85 | 95+ |
| Best Practices | 85-90 | 95+ |
| SEO | 75-80 | 90+ |

## 🛠️ 技術スタック

### バックエンド
- **FastAPI**: `@lru_cache`, `asyncio.gather()`
- **SQLite**: インデックス最適化
- **Redis**（オプション）: 分散キャッシュ

### フロントエンド
- **React Query**: データフェッチング・キャッシュ
- **react-window**: 仮想スクロール
- **Service Worker**: オフライン対応

### 計測ツール
- **Python**: カスタムベンチマークスクリプト
- **Lighthouse CI**: フロントエンドパフォーマンス計測

## 📊 実装スケジュール

| タスク | 期間 | 優先度 |
|--------|------|--------|
| Phase 10.1: APIレスポンス改善 | 1日 | 🔴 高 |
| Phase 10.2: フロントエンドキャッシュ | 1日 | 🔴 高 |
| Phase 10.3: Lazy Loading | 0.5日 | 🟡 中 |
| Phase 10.4: DBインデックス | 0.5日 | 🔴 高 |
| Phase 10.5: ベンチマーク | 0.5日 | 🟡 中 |

**合計**: 3.5日

## 🎯 成功指標

### パフォーマンス指標

✅ **APIレスポンス**: 平均 50-100ms以下
✅ **初回読み込み**: 0.5秒以下
✅ **フィルタ適用**: 0.1秒以下
✅ **Lighthouseスコア**: Performance 90+

### ユーザー体験指標

✅ **First Contentful Paint (FCP)**: 1秒以下
✅ **Largest Contentful Paint (LCP)**: 2.5秒以下
✅ **Time to Interactive (TTI)**: 3秒以下
✅ **Cumulative Layout Shift (CLS)**: 0.1以下

## 🚀 次のステップ

Phase 10完了後の選択肢：

1. **Phase 11**: テスト・品質向上（単体テスト、E2Eテスト）
2. **Phase 12**: 機能拡張（通知連携、カスタマイズ）
3. **Phase 13**: デプロイ・運用（Docker化、CI/CD）

---

**Phase 10で劇的なパフォーマンス改善を実現します！** 🚀

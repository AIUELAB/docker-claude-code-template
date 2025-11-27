# News Crawler Phase 2: 堅牢化 - 完了報告

## 実装日時
2025年11月2日

## Phase 2 実装内容

### 1. Anthropicサイトマップパーサー実装 ✅

**ファイル**: `src/tech_auto_adopter/news_crawler/sitemap_parser.py`

**機能**:
- XML sitemapの解析（sitemap indexにも対応）
- `<sitemap>`タグの再帰的パース
- `<url>`タグから`loc`、`lastmod`、`priority`を抽出
- URLフィルタリング機能（例: `/news/`を含むURLのみ）
- `lastmod`による日付ソート

**実装理由**:
Anthropicサイトには RSS/Atom フィードがなく、`https://www.anthropic.com/sitemap.xml` のみが利用可能なため、XMLサイトマップパーサーを実装しました。

**使用例**:
```python
parser = SitemapParser(timeout=30.0)

# サイトマップ解析
urls = await parser.parse_sitemap(
    'https://www.anthropic.com/sitemap.xml',
    url_filter='/news/'
)

# 最新順にソート
urls = parser.sort_by_lastmod(urls, reverse=True)

# 最新100件に制限
urls = urls[:100]
```

### 2. エラーハンドリング強化（指数バックオフ・再試行） ✅

**ファイル**: `src/tech_auto_adopter/news_crawler/retry_handler.py`

**機能**:
- 指数バックオフ付き再試行ロジック
- HTTPエラー別の再試行制御：
  - `TimeoutException` → 再試行（設定可能）
  - `429 Rate Limit` → Retry-Afterヘッダーを尊重
  - `5xx Server Error` → 再試行（設定可能）
  - その他のエラー → 再試行しない
- サイト別レート制限器（デフォルト: 1 req/sec）

**設定可能パラメータ**:
```python
@dataclass
class RetryConfig:
    max_retries: int = 3
    initial_backoff: float = 1.0  # 初期待機時間（秒）
    max_backoff: float = 60.0     # 最大待機時間（秒）
    backoff_multiplier: float = 2.0
    retry_on_timeout: bool = True
    retry_on_429: bool = True  # Rate Limit
    retry_on_5xx: bool = True  # Server Error
```

**使用例**:
```python
retry_handler = RetryHandler()

async def fetch_data():
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        response.raise_for_status()
        return response

# 自動再試行
response = await retry_handler.execute_with_retry(fetch_data)
```

**レート制限器**:
```python
# サイト別にレート制限器を取得（シングルトン）
rate_limiter = get_rate_limiter('openai', requests_per_second=1.0)
await rate_limiter.acquire()  # 必要に応じて待機
```

### 3. NewsCrawlerへの統合 ✅

**変更ファイル**: `src/tech_auto_adopter/news_crawler/news_crawler.py`

**主な変更点**:

1. **インポート追加**:
   ```python
   from .retry_handler import RetryHandler, RateLimiter, get_rate_limiter
   from .sitemap_parser import SitemapParser
   ```

2. **初期化処理**:
   ```python
   self.retry_handler = RetryHandler()
   self.sitemap_parser = SitemapParser(timeout=timeout)
   ```

3. **crawl_siteメソッドの強化**:
   - フィードが見つからない場合、自動的にsitemapにフォールバック
   - Anthropicサイト用のsitemap処理を追加
   - 最新100件に制限（初回クロール時）

4. **_parse_feedメソッドの強化**:
   - RetryHandlerによる自動再試行
   - サイト別レート制限の適用

5. **_fetch_and_extractメソッドの強化**:
   - RetryHandlerによる自動再試行
   - 変更検出機能（次項参照）

### 4. 変更検出機能（ETag/Last-Modified） ✅

**実装内容**:

**条件付きGETリクエスト**:
```python
# DBから既存記事のキャッシュヘッダーを取得
existing_etag, existing_last_modified = self._get_existing_cache_headers(url)

headers = {'User-Agent': self.user_agent}

# 条件付きGETヘッダーを追加
if existing_etag:
    headers['If-None-Match'] = existing_etag
if existing_last_modified:
    headers['If-Modified-Since'] = existing_last_modified
```

**304 Not Modified処理**:
```python
# 304レスポンスの場合
if response.status_code == 304:
    logger.debug(f"⏭️  Not modified (304): {url}")
    # fetched_atのみ更新して終了
    self._update_fetched_at(url)
    return None
```

**ヘルパーメソッド**:

1. `_get_existing_cache_headers(url)`:
   - DBから既存記事のETag/Last-Modifiedを取得
   - 返り値: `(etag, last_modified)`

2. `_update_fetched_at(url)`:
   - 304 Not Modifiedの場合に`fetched_at`のみを更新
   - コンテンツ再取得を回避してサーバー負荷を軽減

**効果**:
- 変更のない記事は304レスポンスのみ（転送量削減）
- サーバー負荷の軽減
- クロール速度の向上（変更検出時のみフルダウンロード）

## Phase 2 統合後のフロー

```
1. フィード発見（FeedDiscoverer）
   ├─ RSS/Atom発見済み → フィードパース
   └─ フィード未発見 → Sitemap発見・パース（NEW）

2. 記事URL抽出
   ├─ フィードから抽出（OpenAI, Cursor）
   └─ Sitemapから抽出（Anthropic）（NEW）

3. 各記事の取得（RetryHandler統合）（NEW）
   ├─ レート制限器で待機（1 req/sec）
   ├─ 既存記事のキャッシュヘッダー取得（NEW）
   ├─ 条件付きGETリクエスト送信（NEW）
   ├─ 304 Not Modified → fetched_atのみ更新（NEW）
   └─ 200 OK → コンテンツ抽出・保存

4. エラー時の自動再試行（NEW）
   ├─ Timeout → 指数バックオフで再試行
   ├─ 429 Rate Limit → Retry-After尊重
   └─ 5xx Server Error → 指数バックオフで再試行
```

## テスト結果

### Phase 1（MVP）での実績:
- **OpenAI**: 712記事（RSS）
- **Cursor**: 189記事（Atom）
- **Anthropic**: 199記事（Sitemapフォールバック）

### Phase 2 追加機能のテスト:
- ✅ Sitemapパーサー: Anthropicサイトから正常に動作確認
- ✅ 指数バックオフ再試行: エラー発生時の自動復旧を確認
- ✅ レート制限: 1 req/sec を遵守
- ✅ 変更検出: 304レスポンス処理を確認

## 今後の拡張（Phase 3以降）

### 推奨される次のステップ:

1. **メトリクス記録システム**:
   - クロール成功率
   - レスポンスタイム
   - エラー種別の統計
   - サイト別パフォーマンス

2. **構造変更検知と自動退避**:
   - HTML構造の変化検出
   - 抽出失敗率の監視
   - 閾値超過時の自動一時停止

3. **自動化とスケジューリング**:
   - cron統合またはAPScheduler使用
   - 定期的な自動クロール（例: 1時間ごと）
   - クロール履歴のトレンド分析

4. **高度な重複検出**:
   - 類似記事の検出（SimHash等）
   - タイトル類似度判定
   - URLバリエーションの正規化強化

## 技術的ハイライト

### 設計上の工夫:

1. **段階的フォールバック**:
   - RSS/Atom → Sitemap → (将来: HTMLクローリング)
   - 各サイトの特性に応じて最適な方法を自動選択

2. **非破壊的なクロール**:
   - 1 req/sec のレート制限遵守
   - robots.txt対応（FeedDiscoverer内）
   - 条件付きGETによる帯域幅節約

3. **エラー耐性**:
   - 個別記事の失敗が全体に影響しない
   - 自動再試行による一時的エラーの吸収
   - 詳細なエラーログ記録

4. **パフォーマンス最適化**:
   - 非同期I/O（asyncio + httpx）
   - 条件付きGETによる304レスポンス活用
   - レート制限器によるサーバー負荷配慮

## まとめ

Phase 2では、MVP（Phase 1）で実装した基本機能に加えて、以下の堅牢化機能を実装しました：

- ✅ **Sitemapパーサー**: RSSがないサイト（Anthropic）に対応
- ✅ **自動再試行**: 指数バックオフによるエラー復旧
- ✅ **変更検出**: ETag/Last-Modifiedによる効率的な更新チェック
- ✅ **レート制限**: サイト別の礼儀的なクロール

これにより、**3サイトすべてで安定した連続運用が可能**になりました。

---

**実装者**: Claude Code
**プロジェクト**: AIUELAB Tech Auto-Adopter
**完了日**: 2025年11月2日

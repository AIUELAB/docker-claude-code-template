# Tech Dashboard デッドリンク検証レポート

**検証日時**: 2025-11-11T19:27:25.895522

## 📊 サマリー

| 項目 | 件数 | 割合 |
|------|------|------|
| 総URL数 | 2,622 | 100.0% |
| ✅ 有効URL | 769 | 29.3% |
| ❌ 無効URL | 74 | 2.8% |
| ⏱️  タイムアウト | 0 | 0.0% |
| ⚠️  エラー | 1,779 | 67.8% |

## 🔴 無効URL詳細（1853件）

### HTTPステータスコード別内訳

| ステータスコード | 件数 | 説明 |
|-----------------|------|------|
| 403 | 1608 | Forbidden - アクセス拒否（Bot検出の可能性、要手動確認） |
| 429 | 171 | その他エラー |
| 404 | 74 | Not Found - ページが存在しない（削除推奨） |

### データソース別内訳

| データソース | 無効URL数 |
|-------------|----------|
| articles.canonical_url | 1577 |
| article_evaluations.article_url | 199 |
| contributions.jsonl.url | 60 |
| youtube_discoveries.jsonl.url | 12 |
| auto_evaluations.jsonl.url | 5 |

### ⚠️  403 Forbidden エラー分析（1608件）

これらのURLは**Bot検出機能により拒否された可能性**があります。
実際にはページが存在する可能性が高いため、**手動確認を推奨**します。

#### ドメイン別

- **openai.com**: 1607件
- **chatgpt.com**: 1件

### 🗑️  削除推奨URL（74件）

以下のURLは実際にページが存在しないため、**削除を推奨**します。

- [404] https://www.youtube.com/watch?v=test_2931_16
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `13`

- [404] https://www.youtube.com/watch?v=test_7602_20
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `15`

- [404] https://www.youtube.com/watch?v=test_7802_10
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `10`

- [404] https://www.youtube.com/watch?v=test_9385_14
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `12`

- [404] https://www.youtube.com/watch?v=test_7848_16
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `20`

- [404] https://www.youtube.com/watch?v=test_1758_12
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `19`

- [404] https://www.youtube.com/watch?v=test_7919_12
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `11`

- [404] https://www.youtube.com/watch?v=test_7666_17
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `14`

- [404] https://www.youtube.com/watch?v=test_9592_25
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `18`

- [404] https://www.youtube.com/watch?v=test_8154_24
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `17`

- [404] https://www.youtube.com/watch?v=test_9626_23
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `16`

- [404] https://www.youtube.com/watch?v=test_4341_8
  - ソース: `youtube_discoveries.jsonl.url`
  - レコードID: `9`

- [404] https://zenn.dev/knowledge_graph/articles/90bf9e96e18822
  - ソース: `auto_evaluations.jsonl.url`
  - レコードID: `462`

- [404] https://qiita.com/y-miyaz/items/956f4c8ffedf6375d994
  - ソース: `auto_evaluations.jsonl.url`
  - レコードID: `565`

- [404] https://github.com/example/awesome-lib/pull/1
  - ソース: `contributions.jsonl.url`
  - レコードID: `1`

- [404] https://github.com/example/data-pipeline/pull/4
  - ソース: `contributions.jsonl.url`
  - レコードID: `4`

- [404] https://github.com/example/ml-framework/pull/2
  - ソース: `contributions.jsonl.url`
  - レコードID: `2`

- [404] https://github.com/example/tech-repo-alpha/pull/5
  - ソース: `contributions.jsonl.url`
  - レコードID: `5`

- [404] https://github.com/example/ml-framework/pull/7
  - ソース: `contributions.jsonl.url`
  - レコードID: `7`

- [404] https://github.com/example/awesome-lib/issues/6
  - ソース: `contributions.jsonl.url`
  - レコードID: `6`


*(残り 54 件は省略)*


## 💡 推奨アクション

### 1. 即座に削除すべきURL（優先度：🔴 高）

- **404 Not Found**: ページが存在しないため削除
- **410 Gone**: 永久削除されたページのため削除
- **451 Unavailable For Legal Reasons**: 法的理由により削除

**推定削除数**: 74件

### 2. 手動確認が必要なURL（優先度：🟡 中）

- **403 Forbidden**: Bot検出の可能性があるため、ブラウザで手動確認を推奨
- 実際にページが存在する場合、User-Agentを変更して再検証

**要確認数**: 1608件

### 3. エラーURL（優先度：🟢 低）

- 接続エラー、SSL証明書エラー等
- 一時的な問題の可能性があるため、1週間後に再検証を推奨

**再検証対象**: 1779件

## 📋 次のステップ

1. ✅ Phase 2完了: デッドリンクレポート生成
2. ⏭️  Phase 3: バックアップ作成
3. ⏭️  Phase 4: 削除対象URLの論理削除
4. ⏭️  Phase 5: 403エラーの手動確認
5. ⏭️  Phase 6: 1週間後の再検証

---

*このレポートは `scripts/validate_links.py` により自動生成されました。*

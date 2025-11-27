# Tech Dashboard デッドリンク削除サマリー

**実行日時**: 2025-11-11T19:35:39.379352
**モード**: ✅ EXECUTE（実行済み）

## 📊 削除サマリー

| 項目 | 件数 |
|------|------|
| 総削除URL数 | 80 |
| SQLite更新 | 0 |
| JSONL更新 | 80 |

## 🗄️ SQLiteデータベース

### articles テーブル

- 削除対象なし

### article_evaluations テーブル

- 削除対象なし

## 📄 JSONLファイル

### youtube_discoveries.jsonl

- **削除件数**: 12件

### auto_evaluations.jsonl

- **削除件数**: 8件

### contributions.jsonl

- **削除件数**: 60件

## 💾 バックアップ情報

バックアップディレクトリ: `.tech_cache/backups/pre_cleanup_20251111/`

### 復元方法

**SQLiteデータベース**:
```bash
cp .tech_cache/backups/pre_cleanup_20251111/news_articles.db .tech_cache/news_articles.db
```

**JSONLファイル**:
```bash
cp .tech_cache/backups/pre_cleanup_20251111/*.jsonl .tech_cache/
```

## 📋 次のステップ

1. ✅ Phase 4完了: 論理削除実行
2. ⏭️  Phase 5: 1週間運用後、物理削除を検討
3. ⏭️  Phase 6: Tech Dashboard再起動・検証

---

*このレポートは `scripts/delete_dead_links.py` により自動生成されました。*

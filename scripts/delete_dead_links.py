#!/usr/bin/env python3
"""
デッドリンク削除スクリプト - Tech Dashboard Phase 4

404エラーのURLを論理削除します。

機能:
- SQLite: is_validカラム追加 + 無効URLマーク
- JSONL: 無効URLを除外した新ファイル生成
- 削除サマリーレポート生成

使用例:
    python scripts/delete_dead_links.py --report claudedocs/dead_links_report.json --dry-run
    python scripts/delete_dead_links.py --report claudedocs/dead_links_report.json --execute
"""

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.table import Table

console = Console()


def load_invalid_urls(report_path: Path):
    """無効URLをレポートから読み込み

    Args:
        report_path: レポートJSONパス

    Returns:
        {source: [url_list]} の辞書
    """
    with open(report_path, 'r', encoding='utf-8') as f:
        report = json.load(f)

    # 404エラーのみ抽出（403は除外）
    invalid_urls_by_source = {}

    for item in report['invalid_urls']:
        if item['http_code'] == 404:  # 404のみ削除対象
            source = item['source']
            url = item['url']
            record_id = item['record_id']

            if source not in invalid_urls_by_source:
                invalid_urls_by_source[source] = []

            invalid_urls_by_source[source].append({
                'url': url,
                'record_id': record_id
            })

    return invalid_urls_by_source


def add_is_valid_column(db_path: Path, dry_run: bool = True):
    """SQLiteデータベースにis_validカラムを追加

    Args:
        db_path: データベースパス
        dry_run: Trueの場合は実行せずに表示のみ

    Returns:
        実行したSQL文のリスト
    """
    sqls = []

    if not db_path.exists():
        console.print(f"[red]❌ Database not found: {db_path}[/red]")
        return sqls

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # articlesテーブル
    try:
        cursor.execute("ALTER TABLE articles ADD COLUMN is_valid BOOLEAN DEFAULT 1")
        sql = "ALTER TABLE articles ADD COLUMN is_valid BOOLEAN DEFAULT 1"
        sqls.append(sql)
        if not dry_run:
            conn.commit()
            console.print(f"[green]✅ articles.is_valid カラム追加[/green]")
    except sqlite3.OperationalError as e:
        if "duplicate column" in str(e).lower():
            console.print("[yellow]⚠️  articles.is_valid カラムは既に存在[/yellow]")
        else:
            console.print(f"[red]❌ Error: {e}[/red]")

    # article_evaluationsテーブル
    try:
        cursor.execute("ALTER TABLE article_evaluations ADD COLUMN is_valid BOOLEAN DEFAULT 1")
        sql = "ALTER TABLE article_evaluations ADD COLUMN is_valid BOOLEAN DEFAULT 1"
        sqls.append(sql)
        if not dry_run:
            conn.commit()
            console.print(f"[green]✅ article_evaluations.is_valid カラム追加[/green]")
    except sqlite3.OperationalError as e:
        if "duplicate column" in str(e).lower():
            console.print("[yellow]⚠️  article_evaluations.is_valid カラムは既に存在[/yellow]")
        else:
            console.print(f"[red]❌ Error: {e}[/red]")

    conn.close()
    return sqls


def mark_invalid_urls_in_db(db_path: Path, invalid_urls_by_source: dict, dry_run: bool = True):
    """SQLiteデータベース内の無効URLをマーク

    Args:
        db_path: データベースパス
        invalid_urls_by_source: {source: [url_list]} の辞書
        dry_run: Trueの場合は実行せずに表示のみ

    Returns:
        更新したレコード数
    """
    if not db_path.exists():
        return 0

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    updated_count = 0

    # articlesテーブル
    if 'articles.canonical_url' in invalid_urls_by_source:
        urls = [item['url'] for item in invalid_urls_by_source['articles.canonical_url']]
        placeholders = ','.join(['?' for _ in urls])
        sql = f"UPDATE articles SET is_valid = 0 WHERE canonical_url IN ({placeholders})"

        if dry_run:
            console.print(f"[cyan]🔍 DRY-RUN: {sql}[/cyan]")
            console.print(f"[cyan]   対象URL数: {len(urls)}[/cyan]")
        else:
            cursor.execute(sql, urls)
            updated_count += cursor.rowcount
            conn.commit()
            console.print(f"[green]✅ articles: {cursor.rowcount}件を無効化[/green]")

    # article_evaluationsテーブル
    if 'article_evaluations.article_url' in invalid_urls_by_source:
        urls = [item['url'] for item in invalid_urls_by_source['article_evaluations.article_url']]
        placeholders = ','.join(['?' for _ in urls])
        sql = f"UPDATE article_evaluations SET is_valid = 0 WHERE article_url IN ({placeholders})"

        if dry_run:
            console.print(f"[cyan]🔍 DRY-RUN: {sql}[/cyan]")
            console.print(f"[cyan]   対象URL数: {len(urls)}[/cyan]")
        else:
            cursor.execute(sql, urls)
            updated_count += cursor.rowcount
            conn.commit()
            console.print(f"[green]✅ article_evaluations: {cursor.rowcount}件を無効化[/green]")

    conn.close()
    return updated_count


def filter_jsonl_files(invalid_urls_by_source: dict, dry_run: bool = True):
    """JSONLファイルから無効URLを除外

    Args:
        invalid_urls_by_source: {source: [url_list]} の辞書
        dry_run: Trueの場合は実行せずに表示のみ

    Returns:
        {filename: removed_count} の辞書
    """
    cache_dir = Path('.tech_cache')
    removed_counts = {}

    # ファイル名とURLフィールドのマッピング
    jsonl_files = {
        'youtube_discoveries.jsonl': 'url',
        'github_discoveries_evaluations.jsonl': 'url',
        'auto_evaluations.jsonl': 'url',
        'contributions.jsonl': 'url',
        'youtube_evaluations.jsonl': 'url',
    }

    for filename, url_field in jsonl_files.items():
        source_key = f"{filename}.{url_field}"

        if source_key not in invalid_urls_by_source:
            console.print(f"[green]✅ {filename}: 削除対象なし[/green]")
            continue

        file_path = cache_dir / filename

        if not file_path.exists():
            console.print(f"[yellow]⚠️  {filename}: ファイルなし[/yellow]")
            continue

        # 無効URL一覧
        invalid_urls = {item['url'] for item in invalid_urls_by_source[source_key]}

        # フィルタリング
        valid_lines = []
        removed_count = 0

        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue

                try:
                    data = json.loads(line)
                    url = data.get(url_field)

                    if url in invalid_urls:
                        removed_count += 1
                    else:
                        valid_lines.append(line)
                except json.JSONDecodeError:
                    valid_lines.append(line)  # JSONエラーの行は保持

        if dry_run:
            console.print(f"[cyan]🔍 DRY-RUN: {filename}[/cyan]")
            console.print(f"[cyan]   削除対象: {removed_count}件[/cyan]")
            console.print(f"[cyan]   残存: {len(valid_lines)}件[/cyan]")
        else:
            # 新ファイル書き込み
            temp_path = cache_dir / f"{filename}.tmp"
            with open(temp_path, 'w', encoding='utf-8') as f:
                f.writelines(valid_lines)

            # 元ファイルと置換
            temp_path.rename(file_path)

            console.print(f"[green]✅ {filename}: {removed_count}件削除、{len(valid_lines)}件残存[/green]")

        removed_counts[filename] = removed_count

    return removed_counts


def generate_deletion_summary(
    invalid_urls_by_source: dict,
    db_updated_count: int,
    jsonl_removed_counts: dict,
    dry_run: bool = True
):
    """削除サマリーレポート生成

    Args:
        invalid_urls_by_source: {source: [url_list]} の辞書
        db_updated_count: SQLite更新件数
        jsonl_removed_counts: {filename: removed_count} の辞書
        dry_run: Trueの場合はドライランモード
    """
    summary_path = Path('claudedocs/deletion_summary.md')

    total_deleted = db_updated_count + sum(jsonl_removed_counts.values())

    content = f"""# Tech Dashboard デッドリンク削除サマリー

**実行日時**: {datetime.now().isoformat()}
**モード**: {'🔍 DRY-RUN（実行なし）' if dry_run else '✅ EXECUTE（実行済み）'}

## 📊 削除サマリー

| 項目 | 件数 |
|------|------|
| 総削除URL数 | {total_deleted} |
| SQLite更新 | {db_updated_count} |
| JSONL更新 | {sum(jsonl_removed_counts.values())} |

## 🗄️ SQLiteデータベース

### articles テーブル

"""

    if 'articles.canonical_url' in invalid_urls_by_source:
        count = len(invalid_urls_by_source['articles.canonical_url'])
        content += f"- **無効化件数**: {count}件\n"
        content += "- **操作**: `is_valid = 0` にマーク\n\n"

        content += "#### 削除URL一覧（最初の10件）\n\n"
        for i, item in enumerate(invalid_urls_by_source['articles.canonical_url'][:10], 1):
            content += f"{i}. {item['url']}\n"
            content += f"   - レコードID: `{item['record_id']}`\n\n"
    else:
        content += "- 削除対象なし\n\n"

    content += "### article_evaluations テーブル\n\n"

    if 'article_evaluations.article_url' in invalid_urls_by_source:
        count = len(invalid_urls_by_source['article_evaluations.article_url'])
        content += f"- **無効化件数**: {count}件\n"
        content += "- **操作**: `is_valid = 0` にマーク\n\n"
    else:
        content += "- 削除対象なし\n\n"

    content += "## 📄 JSONLファイル\n\n"

    for filename, removed_count in jsonl_removed_counts.items():
        content += f"### {filename}\n\n"
        content += f"- **削除件数**: {removed_count}件\n\n"

    content += """## 💾 バックアップ情報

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
"""

    with open(summary_path, 'w', encoding='utf-8') as f:
        f.write(content)

    console.print(f"\n[bold green]✅ 削除サマリー生成: {summary_path}[/bold green]")


def main():
    """メイン処理"""
    parser = argparse.ArgumentParser(description='Tech Dashboard デッドリンク削除ツール')
    parser.add_argument(
        '--report',
        type=Path,
        default=Path('claudedocs/dead_links_report.json'),
        help='検証レポートJSONパス'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='ドライランモード（実行せずに表示のみ）'
    )
    parser.add_argument(
        '--execute',
        action='store_true',
        help='実行モード（実際に削除を実行）'
    )

    args = parser.parse_args()

    if not args.dry_run and not args.execute:
        console.print("[bold red]❌ エラー: --dry-run または --execute を指定してください[/bold red]")
        return

    dry_run = args.dry_run

    console.print(f"\n[bold cyan]{'🔍 DRY-RUN モード' if dry_run else '✅ EXECUTE モード'}[/bold cyan]\n")

    # 無効URL読み込み
    console.print("[bold cyan]📊 無効URLを読み込み中...[/bold cyan]")
    invalid_urls_by_source = load_invalid_urls(args.report)

    total_invalid_urls = sum(len(urls) for urls in invalid_urls_by_source.values())
    console.print(f"[green]✅ 削除対象: {total_invalid_urls}件[/green]\n")

    # データソース別集計表示
    table = Table(title="データソース別削除対象")
    table.add_column("データソース", style="cyan")
    table.add_column("件数", justify="right", style="green")

    for source, urls in invalid_urls_by_source.items():
        table.add_row(source, str(len(urls)))

    console.print(table)
    console.print()

    # SQLite処理
    console.print("[bold cyan]🗄️  SQLiteデータベース処理...[/bold cyan]\n")
    db_path = Path('.tech_cache/news_articles.db')

    # is_validカラム追加
    add_is_valid_column(db_path, dry_run)

    # 無効URLマーク
    db_updated_count = mark_invalid_urls_in_db(db_path, invalid_urls_by_source, dry_run)

    console.print()

    # JSONL処理
    console.print("[bold cyan]📄 JSONLファイル処理...[/bold cyan]\n")
    jsonl_removed_counts = filter_jsonl_files(invalid_urls_by_source, dry_run)

    console.print()

    # 削除サマリー生成
    generate_deletion_summary(invalid_urls_by_source, db_updated_count, jsonl_removed_counts, dry_run)

    console.print(f"\n[bold green]{'🔍 ドライラン完了！実際の削除は行われていません' if dry_run else '✅ 削除完了！'}[/bold green]\n")


if __name__ == '__main__':
    main()

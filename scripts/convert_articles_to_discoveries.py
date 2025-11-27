#!/usr/bin/env python3
"""
ニュース記事をDiscoveriesテーブルに変換するスクリプト

既存の1,928件のニュース記事をDiscoveriesフォーマットに変換し、
tech_auto_adopter.dbに登録する。
"""

import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path


def generate_discovery_id(url: str) -> str:
    """URLからDiscovery IDを生成"""
    return hashlib.sha256(url.encode()).hexdigest()[:36]


def calculate_score(site: str, published_at: str | None) -> dict:
    """
    記事のスコアを計算

    Args:
        site: サイト名（openai, anthropic, cursor）
        published_at: 公開日時

    Returns:
        スコア辞書
    """
    # 基本スコア（サイト別）
    base_scores = {
        "openai": 65.0,
        "anthropic": 70.0,
        "cursor": 68.0,
    }

    base_score = base_scores.get(site, 60.0)

    # 新しさボーナス（最近の記事ほど高スコア）
    recency_bonus = 0.0
    if published_at:
        try:
            pub_date = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
            days_old = (datetime.now() - pub_date.replace(tzinfo=None)).days
            if days_old < 7:
                recency_bonus = 5.0
            elif days_old < 30:
                recency_bonus = 3.0
            elif days_old < 90:
                recency_bonus = 1.0
        except (ValueError, AttributeError):
            pass

    total_score = base_score + recency_bonus

    return {
        "popularity_score": base_score * 0.8,
        "quality_score": base_score * 1.0,
        "security_score": 75.0,  # ニュースソースは信頼性高い
        "compatibility_score": 70.0,
        "total_score": min(total_score, 100.0),
    }


def convert_articles_to_discoveries():
    """記事をDiscoveriesに変換"""

    # データベースパス
    source_db = Path(".tech_cache/news_articles.db")
    target_db = Path("tech_auto_adopter.db")

    if not source_db.exists():
        print(f"❌ ソースデータベースが見つかりません: {source_db}")
        return

    if not target_db.exists():
        print(f"❌ ターゲットデータベースが見つかりません: {target_db}")
        return

    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("📰 ニュース記事 → Discoveries 変換開始")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()

    # ソースデータベースから記事を取得
    source_conn = sqlite3.connect(source_db)
    source_conn.row_factory = sqlite3.Row
    source_cursor = source_conn.cursor()

    # ターゲットデータベースに接続
    target_conn = sqlite3.connect(target_db)
    target_cursor = target_conn.cursor()

    try:
        # 記事を取得
        source_cursor.execute("""
            SELECT
                id,
                canonical_url,
                url,
                site,
                title,
                author,
                tags,
                published_at,
                summary,
                content_text
            FROM articles
            ORDER BY published_at DESC
        """)

        articles = source_cursor.fetchall()
        print(f"📊 取得した記事数: {len(articles)}件")
        print()

        # 変換と挿入
        inserted = 0
        skipped = 0
        errors = 0

        for article in articles:
            try:
                # Discovery ID生成
                discovery_id = generate_discovery_id(article["canonical_url"] or article["url"])

                # 既存チェック
                target_cursor.execute(
                    "SELECT id FROM discoveries WHERE id = ?",
                    (discovery_id,)
                )
                if target_cursor.fetchone():
                    skipped += 1
                    if skipped <= 3:
                        print(f"⏭️  Skip (exists): {article['title'][:50]}...")
                    continue

                # スコア計算
                scores = calculate_score(article["site"], article["published_at"])

                # カテゴリ判定
                category = "dev_article"  # デフォルト
                tags = article["tags"] or ""
                if "mcp" in tags.lower() or "mcp" in (article["title"] or "").lower():
                    category = "mcp"
                elif "python" in tags.lower():
                    category = "python"
                elif "typescript" in tags.lower():
                    category = "typescript"

                # ソース名マッピング
                source_map = {
                    "openai": "openai_official",
                    "anthropic": "anthropic",
                    "cursor": "cursor",
                }
                source = source_map.get(article["site"], article["site"])

                # ステータス判定
                status = "evaluated"  # 既存記事はすべて評価済みとする

                # Discoveryとして挿入
                target_cursor.execute("""
                    INSERT INTO discoveries (
                        id,
                        title,
                        url,
                        source,
                        category,
                        package_name,
                        description,
                        total_score,
                        popularity_score,
                        quality_score,
                        security_score,
                        compatibility_score,
                        github_stars,
                        github_url,
                        documentation_url,
                        status,
                        discovered_at,
                        evaluated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    discovery_id,
                    article["title"] or "Untitled",
                    article["canonical_url"] or article["url"],
                    source,
                    category,
                    None,  # package_name
                    (article["summary"] or article["content_text"] or "")[:500],
                    scores["total_score"],
                    scores["popularity_score"],
                    scores["quality_score"],
                    scores["security_score"],
                    scores["compatibility_score"],
                    0,  # github_stars
                    None,  # github_url
                    article["canonical_url"] or article["url"],  # documentation_url
                    status,
                    article["published_at"] or datetime.now().isoformat(),
                    datetime.now().isoformat(),
                ))

                inserted += 1
                if inserted <= 5:
                    print(f"✅ Insert: {article['title'][:50]}... (score: {scores['total_score']:.1f})")
                elif inserted % 100 == 0:
                    print(f"   ... {inserted}件処理済み")

            except Exception as e:
                errors += 1
                if errors <= 3:
                    print(f"❌ Error: {article['title'][:50]}... - {e}")

        # コミット
        target_conn.commit()

        print()
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("✅ 変換完了")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print()
        print(f"📊 サマリー:")
        print(f"   総記事数: {len(articles)}件")
        print(f"   新規登録: {inserted}件")
        print(f"   スキップ: {skipped}件")
        print(f"   エラー: {errors}件")
        print()

        # 結果確認
        target_cursor.execute("SELECT COUNT(*) FROM discoveries")
        total_discoveries = target_cursor.fetchone()[0]

        target_cursor.execute("SELECT COUNT(*) FROM discoveries WHERE source IN ('openai_official', 'anthropic', 'cursor')")
        news_discoveries = target_cursor.fetchone()[0]

        print(f"📈 Discoveries総数: {total_discoveries}件")
        print(f"   ニュース記事: {news_discoveries}件")
        print(f"   YouTube動画: {total_discoveries - news_discoveries}件")
        print()

    finally:
        source_conn.close()
        target_conn.close()


if __name__ == "__main__":
    convert_articles_to_discoveries()

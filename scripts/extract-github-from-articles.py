#!/usr/bin/env python3
"""
記事一括GitHub URL抽出スクリプト
Reddit/Qiita/Zenn記事からGitHubリポジトリURLを一括抽出
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Dict, Set
from collections import defaultdict

# プロジェクトルートをパスに追加
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.tech_auto_adopter.data_enrichment.article_github_extractor import ArticleGitHubExtractor

# データパス
TECH_CACHE = PROJECT_ROOT / ".tech_cache"
EVALUATIONS_JSONL = TECH_CACHE / "auto_evaluations.jsonl"
OUTPUT_FILE = TECH_CACHE / "article_github_extraction_results.json"


async def main():
    """メイン処理"""
    print("=" * 80)
    print("記事一括GitHub URL抽出")
    print("=" * 80)

    # 評価データ読み込み
    evaluations = []
    with open(EVALUATIONS_JSONL, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                evaluations.append(data)
            except json.JSONDecodeError:
                pass

    print(f"\n総評価数: {len(evaluations)}件")

    # URLカテゴリ分類
    article_urls = {
        'reddit': [],
        'qiita': [],
        'zenn': []
    }

    for eval_data in evaluations:
        url = eval_data.get('url', '')

        if 'reddit.com' in url:
            article_urls['reddit'].append({'url': url, 'title': eval_data.get('title', '')})
        elif 'qiita.com' in url:
            article_urls['qiita'].append({'url': url, 'title': eval_data.get('title', '')})
        elif 'zenn.dev' in url:
            article_urls['zenn'].append({'url': url, 'title': eval_data.get('title', '')})

    print(f"\n対象記事数:")
    print(f"  Reddit: {len(article_urls['reddit'])}件")
    print(f"  Qiita: {len(article_urls['qiita'])}件")
    print(f"  Zenn: {len(article_urls['zenn'])}件")
    print(f"  合計: {len(article_urls['reddit']) + len(article_urls['qiita']) + len(article_urls['zenn'])}件")

    # 抽出実行
    extractor = ArticleGitHubExtractor()

    results = {
        'reddit': {},
        'qiita': {},
        'zenn': {},
        'statistics': {
            'total_articles': 0,
            'articles_with_github': 0,
            'total_github_urls': 0,
            'unique_github_repos': set()
        }
    }

    print("\n" + "=" * 80)
    print("GitHub URL抽出中...")
    print("=" * 80)

    # Reddit記事処理
    print(f"\n📝 Reddit記事処理中... ({len(article_urls['reddit'])}件)")
    for i, article in enumerate(article_urls['reddit'], 1):
        url = article['url']
        title = article['title']

        github_urls = await extractor.extract_from_url(url)

        if github_urls:
            results['reddit'][url] = {
                'title': title,
                'github_urls': list(github_urls),
                'count': len(github_urls)
            }
            results['statistics']['articles_with_github'] += 1
            results['statistics']['total_github_urls'] += len(github_urls)
            results['statistics']['unique_github_repos'].update(github_urls)

            print(f"  [{i}/{len(article_urls['reddit'])}] ✅ {title[:50]}... ({len(github_urls)}件)")
        else:
            print(f"  [{i}/{len(article_urls['reddit'])}] 📭 {title[:50]}...")

        results['statistics']['total_articles'] += 1

        # 進捗表示（10件ごと）
        if i % 10 == 0:
            print(f"    → 進捗: {i}/{len(article_urls['reddit'])} ({i/len(article_urls['reddit'])*100:.1f}%)")

    # Qiita記事処理
    print(f"\n📝 Qiita記事処理中... ({len(article_urls['qiita'])}件)")
    for i, article in enumerate(article_urls['qiita'], 1):
        url = article['url']
        title = article['title']

        github_urls = await extractor.extract_from_url(url)

        if github_urls:
            results['qiita'][url] = {
                'title': title,
                'github_urls': list(github_urls),
                'count': len(github_urls)
            }
            results['statistics']['articles_with_github'] += 1
            results['statistics']['total_github_urls'] += len(github_urls)
            results['statistics']['unique_github_repos'].update(github_urls)

            print(f"  [{i}/{len(article_urls['qiita'])}] ✅ {title[:50]}... ({len(github_urls)}件)")
        else:
            print(f"  [{i}/{len(article_urls['qiita'])}] 📭 {title[:50]}...")

        results['statistics']['total_articles'] += 1

    # Zenn記事処理
    print(f"\n📝 Zenn記事処理中... ({len(article_urls['zenn'])}件)")
    for i, article in enumerate(article_urls['zenn'], 1):
        url = article['url']
        title = article['title']

        github_urls = await extractor.extract_from_url(url)

        if github_urls:
            results['zenn'][url] = {
                'title': title,
                'github_urls': list(github_urls),
                'count': len(github_urls)
            }
            results['statistics']['articles_with_github'] += 1
            results['statistics']['total_github_urls'] += len(github_urls)
            results['statistics']['unique_github_repos'].update(github_urls)

            print(f"  [{i}/{len(article_urls['zenn'])}] ✅ {title[:50]}... ({len(github_urls)}件)")
        else:
            print(f"  [{i}/{len(article_urls['zenn'])}] 📭 {title[:50]}...")

        results['statistics']['total_articles'] += 1

        # 進捗表示（10件ごと）
        if i % 10 == 0:
            print(f"    → 進捗: {i}/{len(article_urls['zenn'])} ({i/len(article_urls['zenn'])*100:.1f}%)")

    await extractor.close()

    # 統計情報変換（setをlistに）
    results['statistics']['unique_github_repos'] = list(results['statistics']['unique_github_repos'])
    results['statistics']['unique_repo_count'] = len(results['statistics']['unique_github_repos'])

    # 結果保存
    print(f"\n💾 結果を保存中: {OUTPUT_FILE}")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # 統計レポート
    print("\n" + "=" * 80)
    print("📊 抽出結果統計")
    print("=" * 80)

    total_articles = results['statistics']['total_articles']
    articles_with_github = results['statistics']['articles_with_github']
    total_github_urls = results['statistics']['total_github_urls']
    unique_repos = results['statistics']['unique_repo_count']

    print(f"\n総記事数: {total_articles}件")
    print(f"GitHubリンクあり: {articles_with_github}件 ({articles_with_github/total_articles*100:.1f}%)")
    print(f"GitHubリンクなし: {total_articles - articles_with_github}件 ({(total_articles - articles_with_github)/total_articles*100:.1f}%)")
    print(f"\n総GitHub URL数: {total_github_urls}件")
    print(f"ユニークリポジトリ数: {unique_repos}件")
    print(f"平均（GitHubありの記事あたり): {total_github_urls/articles_with_github if articles_with_github > 0 else 0:.1f}件")

    print("\n【カテゴリ別】")
    print(f"  Reddit: {len(results['reddit'])}件の記事からGitHub URL抽出")
    print(f"  Qiita: {len(results['qiita'])}件の記事からGitHub URL抽出")
    print(f"  Zenn: {len(results['zenn'])}件の記事からGitHub URL抽出")

    # サンプル表示
    if articles_with_github > 0:
        print("\n【サンプル: 最初の3件】")
        count = 0
        for category in ['reddit', 'qiita', 'zenn']:
            for url, data in results[category].items():
                if count >= 3:
                    break
                print(f"\n{count+1}. {data['title'][:60]}...")
                print(f"   URL: {url}")
                print(f"   GitHub URLs ({data['count']}件):")
                for github_url in data['github_urls'][:3]:
                    print(f"     - {github_url}")
                count += 1
            if count >= 3:
                break

    print("\n" + "=" * 80)
    print("✅ 抽出完了")
    print("=" * 80)
    print(f"\n結果ファイル: {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())

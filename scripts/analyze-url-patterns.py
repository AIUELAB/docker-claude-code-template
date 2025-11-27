#!/usr/bin/env python3
"""
URLパターン分析スクリプト
評価データのURLを分析してGitHubリポジトリURLの割合を確認
"""

import json
import re
from pathlib import Path
from collections import defaultdict
from typing import Dict, List

PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"
EVALUATIONS_JSONL = TECH_CACHE / "auto_evaluations.jsonl"


def categorize_url(url: str) -> str:
    """URLをカテゴリ分類"""

    # GitHub リポジトリ
    if re.match(r'https?://github\.com/[^/]+/[^/]+/?$', url):
        return "github_repo"

    # GitHub Commit
    if '/commit/' in url:
        return "github_commit"

    # GitHub Issues/PR
    if '/issues/' in url or '/pull/' in url:
        return "github_issue_pr"

    # GitHub Discussions
    if '/discussions/' in url:
        return "github_discussions"

    # GitHub その他
    if 'github.com' in url:
        return "github_other"

    # Reddit
    if 'reddit.com' in url:
        return "reddit"

    # Qiita
    if 'qiita.com' in url:
        return "qiita"

    # Zenn
    if 'zenn.dev' in url:
        return "zenn"

    # YouTube
    if 'youtube.com' in url or 'youtu.be' in url:
        return "youtube"

    # その他
    return "other"


def extract_repo_url_from_commit(url: str) -> str:
    """
    Commit URLからリポジトリURLを抽出
    例: https://github.com/owner/repo/commit/hash -> https://github.com/owner/repo
    """
    match = re.match(r'(https?://github\.com/[^/]+/[^/]+)/', url)
    if match:
        return match.group(1)
    return ""


def main():
    print("=" * 80)
    print("URLパターン分析")
    print("=" * 80)

    # データ読み込み
    evaluations = []
    with open(EVALUATIONS_JSONL, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                if 'url' in data:
                    evaluations.append(data)
            except json.JSONDecodeError:
                pass

    print(f"\n総評価数: {len(evaluations)}件")

    # URLカテゴリ分類
    categories = defaultdict(int)
    category_examples = defaultdict(list)

    for eval_data in evaluations:
        url = eval_data.get('url', '')
        category = categorize_url(url)
        categories[category] += 1

        # 各カテゴリの例を3件まで保存
        if len(category_examples[category]) < 3:
            category_examples[category].append(url)

    # 結果表示
    print("\n" + "=" * 80)
    print("URLカテゴリ分布")
    print("=" * 80)

    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        percentage = count / len(evaluations) * 100
        print(f"\n{category}: {count}件 ({percentage:.1f}%)")
        print("  例:")
        for i, url in enumerate(category_examples[category][:3], 1):
            print(f"    {i}. {url}")

    # リポジトリURL抽出可能な数を計算
    print("\n" + "=" * 80)
    print("GitHubリポジトリURL取得可能数")
    print("=" * 80)

    repo_urls = set()

    for eval_data in evaluations:
        url = eval_data.get('url', '')
        category = categorize_url(url)

        if category == "github_repo":
            # 直接リポジトリURL
            repo_urls.add(url)
        elif category == "github_commit":
            # CommitURLからリポジトリURLを抽出
            repo_url = extract_repo_url_from_commit(url)
            if repo_url:
                repo_urls.add(repo_url)
        elif category == "github_issue_pr":
            # IssueやPRからリポジトリURLを抽出
            match = re.match(r'(https?://github\.com/[^/]+/[^/]+)/', url)
            if match:
                repo_urls.add(match.group(1))

    print(f"\nGitHubリポジトリURL取得可能: {len(repo_urls)}件 ({len(repo_urls)/len(evaluations)*100:.1f}%)")
    print(f"GitHubリポジトリURL取得不可: {len(evaluations) - len(repo_urls)}件 ({(len(evaluations) - len(repo_urls))/len(evaluations)*100:.1f}%)")

    # 改善案
    print("\n" + "=" * 80)
    print("改善案")
    print("=" * 80)

    print("\n1. **Commit/Issue/PR URLからリポジトリURLを抽出**")
    print(f"   - 対象: {categories['github_commit'] + categories['github_issue_pr']}件")
    print(f"   - 効果: リポジトリURL取得可能数が大幅に増加")

    print("\n2. **Reddit/Qiita/Zenn記事からGitHubリンクを抽出**")
    print(f"   - 対象: {categories['reddit'] + categories['qiita'] + categories['zenn']}件")
    print(f"   - 効果: 記事中のGitHubリンクからスター数を取得可能")

    print("\n3. **YouTube動画説明からGitHubリンクを抽出**")
    print(f"   - 対象: {categories['youtube']}件")
    print(f"   - 効果: 動画で紹介されているプロジェクトのスター数を取得")

    print("\n" + "=" * 80)
    print("✅ 分析完了")
    print("=" * 80)


if __name__ == "__main__":
    main()

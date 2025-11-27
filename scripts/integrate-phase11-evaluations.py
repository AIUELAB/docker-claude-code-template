#!/usr/bin/env python3
"""
Phase 11: GitHub発見評価データを既存データと統合

Phase 11で作成した280件の評価データを
既存の評価データと統合し、重複を除去します。
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set
from collections import defaultdict
from urllib.parse import urlparse

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# 入力ファイル
GITHUB_EVALUATIONS = TECH_CACHE / "github_discoveries_evaluations.jsonl"
EXISTING_EVALUATIONS = TECH_CACHE / "auto_evaluations.jsonl"

# 出力ファイル
OUTPUT_FILE = TECH_CACHE / "auto_evaluations_phase11.jsonl"
INTEGRATION_STATS = TECH_CACHE / "phase11_integration_stats.json"


def normalize_github_url(url: str) -> str:
    """
    GitHub URLを正規化

    Args:
        url: GitHub URL

    Returns:
        正規化されたURL（小文字、末尾スラッシュ除去）
    """
    if not url:
        return ""

    # URLをパース
    parsed = urlparse(url.lower())

    # GitHubドメインでない場合はそのまま返す
    if "github.com" not in parsed.netloc:
        return url.lower().rstrip('/')

    # パスを取得（/owner/repo形式）
    path = parsed.path.rstrip('/')

    # /tree/main や /blob/main などのサブパスを除去
    parts = path.split('/')
    if len(parts) >= 3:
        # /owner/repo まで取得
        path = f"/{parts[1]}/{parts[2]}"

    return f"https://github.com{path}"


def extract_github_url(evaluation: Dict) -> str:
    """
    評価データからGitHub URLを抽出

    Args:
        evaluation: 評価データ

    Returns:
        正規化されたGitHub URL（存在しない場合は空文字）
    """
    # 直接URLフィールド
    if "github_url" in evaluation and evaluation["github_url"]:
        return normalize_github_url(evaluation["github_url"])

    # urlフィールドがGitHubの場合
    url = evaluation.get("url", "")
    if url and "github.com" in url.lower():
        return normalize_github_url(url)

    # github_reposフィールド（Phase 9の記事抽出）
    github_repos = evaluation.get("github_repos", [])
    if github_repos and len(github_repos) > 0:
        return normalize_github_url(github_repos[0])

    return ""


def merge_evaluations(existing: Dict, new: Dict) -> Dict:
    """
    既存の評価データと新規データをマージ

    Args:
        existing: 既存の評価データ
        new: 新規の評価データ

    Returns:
        マージされた評価データ
    """
    # 基本は新規データを採用（より詳細なGitHub情報）
    merged = new.copy()

    # 既存データの重要フィールドを保持
    if "likes_count" in existing:
        merged["likes_count"] = existing["likes_count"]

    if "source" in existing:
        # ソースを統合
        existing_source = existing.get("source", "")
        new_source = new.get("source", "")
        if existing_source and new_source and existing_source != new_source:
            merged["source"] = f"{existing_source}, {new_source}"
        elif existing_source and not new_source:
            merged["source"] = existing_source

    # 発見日時は早い方を採用
    if "discovered_at" in existing:
        try:
            existing_date = datetime.fromisoformat(existing["discovered_at"])
            new_date = datetime.fromisoformat(new["discovered_at"])
            if existing_date < new_date:
                merged["discovered_at"] = existing["discovered_at"]
        except:
            pass

    # マージフラグ
    merged["merged_from_existing"] = True
    merged["original_url"] = existing.get("url")

    return merged


def main():
    """メイン処理"""
    print("=" * 80)
    print("Phase 11: GitHub発見評価データと既存データの統合")
    print("=" * 80)

    # 1. Phase 11の評価データを読み込み
    print(f"\n📂 Phase 11評価データを読み込み中: {GITHUB_EVALUATIONS}")

    if not GITHUB_EVALUATIONS.exists():
        print(f"\n❌ エラー: {GITHUB_EVALUATIONS} が見つかりません")
        return

    github_evaluations = []
    with open(GITHUB_EVALUATIONS, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                github_evaluations.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    print(f"  ✅ {len(github_evaluations)}件の評価データを読み込み")

    # 2. 既存の評価データを読み込み
    print(f"\n📂 既存評価データを読み込み中: {EXISTING_EVALUATIONS}")

    existing_evaluations = []
    if EXISTING_EVALUATIONS.exists():
        with open(EXISTING_EVALUATIONS, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    existing_evaluations.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    print(f"  ✅ {len(existing_evaluations)}件の既存データを読み込み")

    # 3. 重複チェック用のマッピング作成
    print("\n🔍 重複チェック中...")

    # GitHub URLベースのマッピング
    existing_github_urls: Dict[str, Dict] = {}
    existing_regular_urls: Dict[str, Dict] = {}

    for evaluation in existing_evaluations:
        github_url = extract_github_url(evaluation)
        if github_url:
            existing_github_urls[github_url] = evaluation
        else:
            # GitHub URLがない場合は通常URLで管理
            url = normalize_github_url(evaluation.get("url", ""))
            if url:
                existing_regular_urls[url] = evaluation

    print(f"  既存データ:")
    print(f"    GitHub URL: {len(existing_github_urls)}件")
    print(f"    その他URL: {len(existing_regular_urls)}件")

    # 4. 統合処理
    print("\n📊 評価データを統合中...")

    integrated_evaluations = []
    stats = {
        "new_additions": 0,
        "duplicates_merged": 0,
        "duplicates_skipped": 0
    }

    # GitHub発見データを処理
    for github_eval in github_evaluations:
        github_url = extract_github_url(github_eval)

        if github_url in existing_github_urls:
            # 重複：既存データとマージ
            existing = existing_github_urls[github_url]
            merged = merge_evaluations(existing, github_eval)
            integrated_evaluations.append(merged)
            stats["duplicates_merged"] += 1

            # マージ済みとしてマーク
            existing_github_urls[github_url] = None
        else:
            # 新規追加
            integrated_evaluations.append(github_eval)
            stats["new_additions"] += 1

    print(f"  新規追加: {stats['new_additions']}件")
    print(f"  重複マージ: {stats['duplicates_merged']}件")

    # 5. 既存データの残りを追加
    print("\n📋 既存データの残りを追加中...")

    for github_url, evaluation in existing_github_urls.items():
        if evaluation is not None:
            integrated_evaluations.append(evaluation)

    for url, evaluation in existing_regular_urls.items():
        integrated_evaluations.append(evaluation)

    total_existing_added = sum(1 for e in existing_github_urls.values() if e is not None) + len(existing_regular_urls)
    print(f"  既存データ保持: {total_existing_added}件")

    # 6. 統合データを保存
    print(f"\n💾 統合データを保存中: {OUTPUT_FILE}")

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        for evaluation in integrated_evaluations:
            f.write(json.dumps(evaluation, ensure_ascii=False) + "\n")

    print(f"  ✅ {len(integrated_evaluations)}件を保存完了")

    # 7. 統計情報
    integration_summary = {
        "phase": "Phase 11 Integration",
        "timestamp": datetime.now().isoformat(),
        "input_files": {
            "github_discoveries": str(GITHUB_EVALUATIONS),
            "existing_evaluations": str(EXISTING_EVALUATIONS)
        },
        "output_file": str(OUTPUT_FILE),
        "statistics": {
            "github_discoveries": len(github_evaluations),
            "existing_evaluations": len(existing_evaluations),
            "integrated_total": len(integrated_evaluations),
            "new_additions": stats["new_additions"],
            "duplicates_merged": stats["duplicates_merged"],
            "existing_retained": total_existing_added
        },
        "quality_stats": {
            "high_quality_github": sum(1 for e in github_evaluations if e.get("is_high_quality", False)),
            "high_quality_total": sum(1 for e in integrated_evaluations if e.get("is_high_quality", False)),
            "average_score_github": round(sum(e.get("total_score", 0) for e in github_evaluations) / len(github_evaluations), 2) if github_evaluations else 0,
            "average_score_total": round(sum(e.get("total_score", 0) for e in integrated_evaluations if "total_score" in e) / len([e for e in integrated_evaluations if "total_score" in e]), 2) if integrated_evaluations else 0
        }
    }

    # 統計を保存
    print(f"\n💾 統計情報を保存中: {INTEGRATION_STATS}")

    with open(INTEGRATION_STATS, 'w', encoding='utf-8') as f:
        json.dump(integration_summary, f, indent=2, ensure_ascii=False)

    # 8. レポート表示
    print("\n" + "=" * 80)
    print("📊 Phase 11 統合結果")
    print("=" * 80)

    print(f"\n【入力データ】")
    print(f"  GitHub発見データ: {len(github_evaluations)}件")
    print(f"  既存評価データ: {len(existing_evaluations)}件")

    print(f"\n【統合結果】")
    print(f"  総データ数: {len(integrated_evaluations)}件")
    print(f"  新規追加: {stats['new_additions']}件")
    print(f"  重複マージ: {stats['duplicates_merged']}件")
    print(f"  既存データ保持: {total_existing_added}件")

    print(f"\n【品質統計】")
    print(f"  GitHub発見データ高品質: {integration_summary['quality_stats']['high_quality_github']}件")
    print(f"  統合後高品質: {integration_summary['quality_stats']['high_quality_total']}件")
    print(f"  GitHub発見平均スコア: {integration_summary['quality_stats']['average_score_github']:.2f}/60")
    print(f"  統合後平均スコア: {integration_summary['quality_stats']['average_score_total']:.2f}/60")

    print(f"\n【改善効果】")
    if existing_evaluations:
        improvement = len(integrated_evaluations) - len(existing_evaluations)
        improvement_rate = (improvement / len(existing_evaluations)) * 100
        print(f"  データ数増加: +{improvement}件 (+{improvement_rate:.1f}%)")

    print("\n" + "=" * 80)
    print("✅ Phase 11 - GitHub発見データ統合完了")
    print("=" * 80)
    print(f"\n出力ファイル:")
    print(f"  統合データ: {OUTPUT_FILE}")
    print(f"  統計情報: {INTEGRATION_STATS}")
    print(f"\n次のステップ: 統合データの再評価")


if __name__ == "__main__":
    main()

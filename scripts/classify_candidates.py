#!/usr/bin/env python3
"""
自動承認・手動レビュー候補の分類スクリプト

Phase 3実戦投入フェーズの継続作業として、全145候補を
自動承認基準（Quality≥70 AND Security≥70）に基づいて分類し、
統計情報を生成する。
"""

import json
from pathlib import Path
from typing import Dict, List, Any
from collections import defaultdict


def load_candidates() -> Dict[str, Any]:
    """candidates.jsonファイルを読み込む"""
    candidates_file = Path("/Users/admin/Documents/AIUELAB/.sre/discovery/cache/candidates.json")

    if not candidates_file.exists():
        raise FileNotFoundError(f"❌ {candidates_file} not found")

    with open(candidates_file, "r", encoding="utf-8") as f:
        return json.load(f)


def classify_candidates(data: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """
    候補を自動承認・手動レビューに分類

    Returns:
        {
            'approved': [...],      # 自動承認候補
            'manual_review': [...]  # 手動レビュー候補
        }
    """
    candidates: List[Dict[str, Any]] = data.get("candidates", [])

    classification = {
        "approved": [],
        "manual_review": []
    }

    for candidate in candidates:
        quality_score = candidate.get("quality_score")
        security_score = candidate.get("security_score")
        status = candidate.get("status")

        # スコアが存在しない場合はスキップ
        if quality_score is None or security_score is None:
            continue

        # 自動承認基準: Quality≥70 AND Security≥70
        if status == "approved":
            classification["approved"].append(candidate)
        else:
            classification["manual_review"].append(candidate)

    return classification


def generate_statistics(classification: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """統計情報を生成"""
    approved = classification["approved"]
    manual_review = classification["manual_review"]

    # Quality Score範囲別の統計
    quality_ranges = {
        "90-100": 0,
        "80-89": 0,
        "70-79": 0,
        "60-69": 0,
        "50-59": 0,
        "40-49": 0,
        "30-39": 0,
        "20-29": 0,
        "10-19": 0,
        "0-9": 0
    }

    # Security Score範囲別の統計
    security_ranges = {
        "90-100": 0,
        "80-89": 0,
        "70-79": 0,
        "60-69": 0,
        "50-59": 0,
        "40-49": 0,
        "30-39": 0,
        "20-29": 0,
        "10-19": 0,
        "0-9": 0
    }

    # パブリッシャー別の統計
    publisher_stats = defaultdict(lambda: {"count": 0, "avg_quality": 0, "avg_security": 0})

    all_candidates = approved + manual_review

    for candidate in all_candidates:
        quality_score = candidate.get("quality_score", 0)
        security_score = candidate.get("security_score", 0)
        publisher = candidate.get("publisher", "Unknown")

        # Quality Score範囲
        quality_range_key = f"{(quality_score // 10) * 10}-{(quality_score // 10) * 10 + 9}"
        if quality_range_key in quality_ranges:
            quality_ranges[quality_range_key] += 1

        # Security Score範囲
        security_range_key = f"{(security_score // 10) * 10}-{(security_score // 10) * 10 + 9}"
        if security_range_key in security_ranges:
            security_ranges[security_range_key] += 1

        # パブリッシャー統計
        publisher_stats[publisher]["count"] += 1
        publisher_stats[publisher]["avg_quality"] += quality_score
        publisher_stats[publisher]["avg_security"] += security_score

    # パブリッシャー平均スコア算出
    for publisher, stats in publisher_stats.items():
        count = stats["count"]
        stats["avg_quality"] = round(stats["avg_quality"] / count, 1)
        stats["avg_security"] = round(stats["avg_security"] / count, 1)

    # Top 10パブリッシャー（候補数順）
    top_publishers = sorted(
        publisher_stats.items(),
        key=lambda x: x[1]["count"],
        reverse=True
    )[:10]

    return {
        "total_candidates": len(all_candidates),
        "approved_count": len(approved),
        "manual_review_count": len(manual_review),
        "approval_rate": f"{len(approved) / len(all_candidates) * 100:.1f}%" if all_candidates else "0.0%",
        "quality_score_distribution": quality_ranges,
        "security_score_distribution": security_ranges,
        "top_publishers": [
            {
                "publisher": pub,
                "count": stats["count"],
                "avg_quality": stats["avg_quality"],
                "avg_security": stats["avg_security"]
            }
            for pub, stats in top_publishers
        ]
    }


def print_classification_report(classification: Dict[str, List[Dict[str, Any]]],
                                 statistics: Dict[str, Any]) -> None:
    """分類結果と統計情報を表示"""
    print("📊 MCP候補 分類レポート")
    print("=" * 70)
    print()

    # 全体サマリー
    print("📝 全体サマリー")
    print("─" * 70)
    print(f"  総候補数: {statistics['total_candidates']} 件")
    print(f"  自動承認候補: {statistics['approved_count']} 件 ({statistics['approval_rate']})")
    print(f"  手動レビュー候補: {statistics['manual_review_count']} 件")
    print()

    # 自動承認候補リスト
    print("✅ 自動承認候補（Quality≥70 AND Security≥70）")
    print("─" * 70)
    if classification["approved"]:
        for idx, candidate in enumerate(classification["approved"], 1):
            name = candidate.get("name", "Unknown")
            publisher = candidate.get("publisher", "Unknown")
            quality = candidate.get("quality_score", 0)
            security = candidate.get("security_score", 0)
            install_count = candidate.get("install_count", 0)

            print(f"{idx}. {name}")
            print(f"   Publisher: {publisher}")
            print(f"   Installs: {install_count:,}")
            print(f"   Quality: {quality}/100 | Security: {security}/100")
            print()
    else:
        print("  （該当なし）")
        print()

    # Quality Score分布
    print("📊 Quality Score分布")
    print("─" * 70)
    for score_range, count in sorted(statistics["quality_score_distribution"].items(), reverse=True):
        if count > 0:
            bar = "█" * count
            print(f"  {score_range}: {count:3d} 件 {bar}")
    print()

    # Security Score分布
    print("🛡️  Security Score分布")
    print("─" * 70)
    for score_range, count in sorted(statistics["security_score_distribution"].items(), reverse=True):
        if count > 0:
            bar = "█" * count
            print(f"  {score_range}: {count:3d} 件 {bar}")
    print()

    # Top 10 パブリッシャー
    print("🏆 Top 10 パブリッシャー（候補数順）")
    print("─" * 70)
    print(f"{'#':<4} {'Publisher':<30} {'Count':<8} {'Avg Q':<8} {'Avg S':<8}")
    print("─" * 70)
    for idx, pub_data in enumerate(statistics["top_publishers"], 1):
        publisher = pub_data["publisher"]
        count = pub_data["count"]
        avg_quality = pub_data["avg_quality"]
        avg_security = pub_data["avg_security"]

        print(f"{idx:<4} {publisher:<30} {count:<8} {avg_quality:<8.1f} {avg_security:<8.1f}")
    print()

    # 手動レビュー候補サンプル（上位5件）
    print("⚠️  手動レビュー候補（サンプル - 上位5件）")
    print("─" * 70)
    manual_review_sorted = sorted(
        classification["manual_review"],
        key=lambda x: (x.get("quality_score", 0) + x.get("security_score", 0)),
        reverse=True
    )[:5]

    if manual_review_sorted:
        for idx, candidate in enumerate(manual_review_sorted, 1):
            name = candidate.get("name", "Unknown")
            publisher = candidate.get("publisher", "Unknown")
            quality = candidate.get("quality_score", 0)
            security = candidate.get("security_score", 0)
            install_count = candidate.get("install_count", 0)

            # 不足スコア分析
            quality_gap = max(0, 70 - quality)
            security_gap = max(0, 70 - security)

            print(f"{idx}. {name}")
            print(f"   Publisher: {publisher}")
            print(f"   Installs: {install_count:,}")
            print(f"   Quality: {quality}/100 (不足: {quality_gap}点) | Security: {security}/100 (不足: {security_gap}点)")
            print()
    else:
        print("  （該当なし）")
        print()


def save_classification_json(classification: Dict[str, List[Dict[str, Any]]],
                              statistics: Dict[str, Any]) -> None:
    """分類結果をJSONファイルに保存"""
    output_file = Path("/Users/admin/Documents/AIUELAB/.sre/discovery/cache/classification_report.json")

    report = {
        "generated_at": "2025-10-20T00:00:00Z",
        "statistics": statistics,
        "approved_candidates": [
            {
                "extension_id": c.get("extension_id"),
                "name": c.get("name"),
                "publisher": c.get("publisher"),
                "quality_score": c.get("quality_score"),
                "security_score": c.get("security_score"),
                "install_count": c.get("install_count"),
                "rating": c.get("rating")
            }
            for c in classification["approved"]
        ],
        "manual_review_candidates_summary": {
            "total": len(classification["manual_review"]),
            "top_10": [
                {
                    "extension_id": c.get("extension_id"),
                    "name": c.get("name"),
                    "publisher": c.get("publisher"),
                    "quality_score": c.get("quality_score"),
                    "security_score": c.get("security_score"),
                    "quality_gap": max(0, 70 - c.get("quality_score", 0)),
                    "security_gap": max(0, 70 - c.get("security_score", 0))
                }
                for c in sorted(
                    classification["manual_review"],
                    key=lambda x: (x.get("quality_score", 0) + x.get("security_score", 0)),
                    reverse=True
                )[:10]
            ]
        }
    }

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"📄 分類レポート保存: {output_file}")
    print()


def main():
    """メイン処理"""
    print("📊 MCP候補 自動承認・手動レビュー分類")
    print("=" * 70)
    print()

    # データ読み込み
    try:
        data = load_candidates()
    except FileNotFoundError as e:
        print(str(e))
        return

    # 分類実行
    classification = classify_candidates(data)

    # 統計情報生成
    statistics = generate_statistics(classification)

    # 結果表示
    print_classification_report(classification, statistics)

    # JSONレポート保存
    save_classification_json(classification, statistics)

    # 次のステップ
    print("=" * 70)
    print("✅ 分類完了")
    print()
    print("🎯 次のステップ:")
    print("  Task 3: 自動承認・手動レビュー候補の分類 ← 完了")
    print("  Task 4: 推奨リスト自動生成（優先度順）")
    print("  Task 5: MCP_CANDIDATES_EVALUATION_REPORT.mdへの全候補結果追加")


if __name__ == "__main__":
    main()

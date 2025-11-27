#!/usr/bin/env python3
"""
残り29候補（6-34）の品質・セキュリティスコア算出スクリプト

Phase 3実戦投入フェーズの継続作業として、Top 5以外の
MCP候補に対してメタデータベーススコアリングを適用する。
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


def calculate_quality_score(candidate: Dict[str, Any]) -> int:
    """
    品質スコア算出（0-100点）

    Formula:
    1. Install Popularity Score (40点): min(40, install_count / 5000)
    2. User Rating Score (30点):
       - Base Score: (rating / 5.0) * 20
       - Credibility Bonus: min(10, rating_count / 2)
    3. Publisher Trust Score (20点):
       - Microsoft公式: 20点
       - GitHub/Anthropic等信頼ベンダー: 18点
       - Upstash/Vercel等既知ベンダー: 15点
       - 一般パブリッシャー: 10点
    4. Description Quality Score (10点): min(10, len(description) / 50)
    """
    score = 0

    # 1. Install Popularity Score (40点)
    install_count = candidate.get("install_count", 0)
    score += min(40, install_count / 5000)

    # 2. User Rating Score (30点)
    rating = candidate.get("rating", 0.0)
    rating_count = candidate.get("rating_count", 0)

    # Base Score (20点)
    score += (rating / 5.0) * 20

    # Credibility Bonus (10点)
    score += min(10, rating_count / 2)

    # 3. Publisher Trust Score (20点)
    publisher = candidate.get("publisher", "").lower()
    if "microsoft" in publisher or publisher.startswith("ms-"):
        score += 20
    elif any(vendor in publisher for vendor in ["github", "anthropic"]):
        score += 18
    elif any(vendor in publisher for vendor in ["upstash", "vercel", "altimate"]):
        score += 15
    else:
        score += 10

    # 4. Description Quality Score (10点)
    description = candidate.get("description", "")
    score += min(10, len(description) / 50)

    return int(round(score))


def calculate_security_score(candidate: Dict[str, Any]) -> int:
    """
    セキュリティスコア算出（0-100点）

    Publisher信頼度ベースのティア分け:
    - Microsoft公式 → 95点
    - Install 30k+ & Rating 4.5+ → 85点
    - Install 20k+ & Rating 4.0+ → 75点
    - それ以外 → 65点
    """
    publisher = candidate.get("publisher", "").lower()
    install_count = candidate.get("install_count", 0)
    rating = candidate.get("rating", 0.0)

    # Microsoft公式
    if "microsoft" in publisher or publisher.startswith("ms-"):
        return 95

    # Install 30k+ & Rating 4.5+
    if install_count >= 30000 and rating >= 4.5:
        return 85

    # Install 20k+ & Rating 4.0+
    if install_count >= 20000 and rating >= 4.0:
        return 75

    # それ以外
    return 65


def get_approval_status(quality_score: int, security_score: int) -> str:
    """
    自動承認・手動レビュー判定

    Auto-approval criteria:
    Quality Score ≥ 70 AND Security Score ≥ 70 → "approved"
    それ以外 → "evaluating" (manual review required)
    """
    if quality_score >= 70 and security_score >= 70:
        return "approved"
    return "evaluating"


def main():
    """メイン処理"""
    # JSONファイル読み込み
    candidates_file = Path("/Users/admin/Documents/AIUELAB/.sre/discovery/cache/candidates.json")

    if not candidates_file.exists():
        print(f"❌ Error: {candidates_file} not found")
        return

    print("📊 残り29候補（6-34）の品質・セキュリティスコア算出")
    print("=" * 70)
    print()

    # JSON読み込み
    with open(candidates_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    candidates: List[Dict[str, Any]] = data.get("candidates", [])
    total_candidates = len(candidates)

    print(f"📝 総候補数: {total_candidates}")
    print()

    # スコア算出対象（quality_scoreがnullの候補）
    scored_count = 0
    approved_count = 0
    manual_review_count = 0

    for idx, candidate in enumerate(candidates):
        # 既にスコアリング済みの場合はスキップ（Top 5）
        if candidate.get("quality_score") is not None:
            continue

        # スコア算出
        quality_score = calculate_quality_score(candidate)
        security_score = calculate_security_score(candidate)
        status = get_approval_status(quality_score, security_score)

        # JSON更新
        candidate["quality_score"] = quality_score
        candidate["security_score"] = security_score
        candidate["status"] = status

        # 統計
        scored_count += 1
        if status == "approved":
            approved_count += 1
        else:
            manual_review_count += 1

        # 進捗表示
        extension_name = candidate.get("name", "Unknown")
        publisher = candidate.get("publisher", "Unknown")
        install_count = candidate.get("install_count", 0)
        rating = candidate.get("rating", 0.0)

        approval_icon = "✅ APPROVED" if status == "approved" else "⚠️  MANUAL REVIEW"

        print(f"候補 {idx + 1}/{total_candidates}: {extension_name}")
        print(f"  Publisher: {publisher}")
        print(f"  Installs: {install_count:,} | Rating: {rating:.2f}")
        print(f"  Quality: {quality_score}/100 | Security: {security_score}/100")
        print(f"  Status: {approval_icon}")
        print()

    # JSON書き戻し
    with open(candidates_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("=" * 70)
    print("✅ スコア算出完了")
    print()
    print("📊 結果サマリー")
    print(f"  スコア算出済み: {scored_count} 候補")
    print(f"  自動承認 (Quality≥70 AND Security≥70): {approved_count} 候補")
    print(f"  手動レビュー必要: {manual_review_count} 候補")
    print()
    print(f"📝 更新ファイル: {candidates_file}")
    print()
    print("🎯 次のステップ:")
    print("  Task 2: 全候補のcandidates.jsonへのスコア反映 ← 完了")
    print("  Task 3: 自動承認・手動レビュー候補の分類")
    print("  Task 4: 推奨リスト自動生成（優先度順）")
    print("  Task 5: MCP_CANDIDATES_EVALUATION_REPORT.mdへの全候補結果追加")


if __name__ == "__main__":
    main()

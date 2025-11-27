#!/usr/bin/env python3
"""
推奨リスト自動生成スクリプト

Phase 3実戦投入フェーズの継続作業として、全145候補から
自動承認候補と手動レビュー候補を優先度順にソートし、
Markdown形式の推奨リストを生成する。
"""

import json
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


def load_candidates() -> Dict[str, Any]:
    """candidates.jsonファイルを読み込む"""
    candidates_file = Path("/Users/admin/Documents/AIUELAB/.sre/discovery/cache/candidates.json")

    if not candidates_file.exists():
        raise FileNotFoundError(f"❌ {candidates_file} not found")

    with open(candidates_file, "r", encoding="utf-8") as f:
        return json.load(f)


def load_classification_report() -> Dict[str, Any]:
    """classification_report.jsonファイルを読み込む"""
    report_file = Path("/Users/admin/Documents/AIUELAB/.sre/discovery/cache/classification_report.json")

    if not report_file.exists():
        raise FileNotFoundError(f"❌ {report_file} not found")

    with open(report_file, "r", encoding="utf-8") as f:
        return json.load(f)


def categorize_by_priority(candidates: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    手動レビュー候補を優先度でカテゴリ分け

    優先度ティア:
    - HIGH: Combined Score ≥ 130 (Quality + Security)
    - MEDIUM: Combined Score 100-129
    - LOW: Combined Score < 100
    """
    tiers = {
        "HIGH": [],
        "MEDIUM": [],
        "LOW": []
    }

    for candidate in candidates:
        quality = candidate.get("quality_score", 0)
        security = candidate.get("security_score", 0)
        combined = quality + security

        if combined >= 130:
            tiers["HIGH"].append(candidate)
        elif combined >= 100:
            tiers["MEDIUM"].append(candidate)
        else:
            tiers["LOW"].append(candidate)

    # 各ティア内でCombined Scoreの降順にソート
    for tier in tiers.values():
        tier.sort(key=lambda x: (x.get("quality_score", 0) + x.get("security_score", 0)), reverse=True)

    return tiers


def calculate_gap_analysis(candidate: Dict[str, Any]) -> Dict[str, int]:
    """自動承認基準までのギャップ分析"""
    quality = candidate.get("quality_score", 0)
    security = candidate.get("security_score", 0)

    quality_gap = max(0, 70 - quality)
    security_gap = max(0, 70 - security)

    return {
        "quality_gap": quality_gap,
        "security_gap": security_gap,
        "total_gap": quality_gap + security_gap
    }


def generate_markdown_report(
    approved_candidates: List[Dict[str, Any]],
    manual_review_tiers: Dict[str, List[Dict[str, Any]]],
    statistics: Dict[str, Any]
) -> str:
    """Markdown形式の推奨リストを生成"""

    lines = []

    # ヘッダー
    lines.append("# MCP候補 推奨リスト（優先度順）")
    lines.append("")
    lines.append(f"**生成日時**: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}")
    lines.append(f"**総候補数**: {statistics['total_candidates']} 件")
    lines.append("")

    # サマリー
    lines.append("## 📊 評価サマリー")
    lines.append("")
    lines.append("| カテゴリ | 件数 | 比率 |")
    lines.append("|----------|------|------|")
    lines.append(f"| ✅ 自動承認候補 | {statistics['approved_count']} 件 | {statistics['approval_rate']} |")
    lines.append(f"| ⚠️  手動レビュー候補 | {statistics['manual_review_count']} 件 | {100 - float(statistics['approval_rate'].rstrip('%')):.1f}% |")
    lines.append(f"| 　- HIGH優先度 | {len(manual_review_tiers['HIGH'])} 件 | {len(manual_review_tiers['HIGH']) / statistics['total_candidates'] * 100:.1f}% |")
    lines.append(f"| 　- MEDIUM優先度 | {len(manual_review_tiers['MEDIUM'])} 件 | {len(manual_review_tiers['MEDIUM']) / statistics['total_candidates'] * 100:.1f}% |")
    lines.append(f"| 　- LOW優先度 | {len(manual_review_tiers['LOW'])} 件 | {len(manual_review_tiers['LOW']) / statistics['total_candidates'] * 100:.1f}% |")
    lines.append("")

    # 自動承認候補
    lines.append("---")
    lines.append("")
    lines.append("## ✅ 自動承認候補（即座に利用可能）")
    lines.append("")

    if approved_candidates:
        lines.append(f"**総数**: {len(approved_candidates)} 件")
        lines.append("")
        lines.append("### 推奨候補")
        lines.append("")

        for idx, candidate in enumerate(approved_candidates, 1):
            name = candidate.get("name", "Unknown")
            publisher = candidate.get("publisher", "Unknown")
            quality = candidate.get("quality_score", 0)
            security = candidate.get("security_score", 0)
            install_count = candidate.get("install_count", 0)
            rating = candidate.get("rating", 0.0)
            marketplace_url = f"https://marketplace.visualstudio.com/items?itemName={candidate.get('extension_id', '')}"

            lines.append(f"### {idx}. {name}")
            lines.append("")
            lines.append(f"**Publisher**: {publisher}")
            lines.append(f"**Installs**: {install_count:,}")
            lines.append(f"**Rating**: {rating:.2f}/5.0")
            lines.append(f"**Quality Score**: {quality}/100 ✅")
            lines.append(f"**Security Score**: {security}/100 ✅")
            lines.append(f"**Marketplace**: {marketplace_url}")
            lines.append("")
            lines.append("**推奨理由**:")
            lines.append("- 自動承認基準（Quality≥70 AND Security≥70）を満たす")

            if quality >= 80:
                lines.append("- 高品質スコア（80点以上）")
            if security >= 90:
                lines.append("- Microsoft公式または高信頼パブリッシャー")
            if install_count >= 100000:
                lines.append("- 大規模ユーザーベース（10万インストール以上）")

            lines.append("")
            lines.append("---")
            lines.append("")
    else:
        lines.append("（該当候補なし）")
        lines.append("")

    # 手動レビュー候補 - HIGH優先度
    lines.append("## ⚠️  手動レビュー候補 - HIGH優先度")
    lines.append("")
    lines.append("**Combined Score ≥ 130（自動承認に最も近い候補）**")
    lines.append("")

    if manual_review_tiers["HIGH"]:
        lines.append(f"**総数**: {len(manual_review_tiers['HIGH'])} 件")
        lines.append("")

        for idx, candidate in enumerate(manual_review_tiers["HIGH"][:10], 1):  # 上位10件のみ
            name = candidate.get("name", "Unknown")
            publisher = candidate.get("publisher", "Unknown")
            quality = candidate.get("quality_score", 0)
            security = candidate.get("security_score", 0)
            combined = quality + security
            install_count = candidate.get("install_count", 0)
            rating = candidate.get("rating", 0.0)
            marketplace_url = f"https://marketplace.visualstudio.com/items?itemName={candidate.get('extension_id', '')}"

            gap = calculate_gap_analysis(candidate)

            lines.append(f"### {idx}. {name}")
            lines.append("")
            lines.append(f"**Publisher**: {publisher}")
            lines.append(f"**Installs**: {install_count:,}")
            lines.append(f"**Rating**: {rating:.2f}/5.0")
            lines.append(f"**Quality Score**: {quality}/100 {'✅' if quality >= 70 else f'⚠️  (不足: {gap['quality_gap']}点)'}")
            lines.append(f"**Security Score**: {security}/100 {'✅' if security >= 70 else f'⚠️  (不足: {gap['security_gap']}点)'}")
            lines.append(f"**Combined Score**: {combined}/200")
            lines.append(f"**Marketplace**: {marketplace_url}")
            lines.append("")
            lines.append("**自動承認までの必要改善**:")

            if gap['quality_gap'] > 0:
                lines.append(f"- Quality Score: +{gap['quality_gap']}点 必要")
                # 改善提案
                if install_count < 20000:
                    lines.append("  - インストール数の増加（現在: {install_count:,}）")
                if rating < 4.5:
                    lines.append(f"  - ユーザー評価の向上（現在: {rating:.2f}/5.0）")

            if gap['security_gap'] > 0:
                lines.append(f"- Security Score: +{gap['security_gap']}点 必要")
                lines.append("  - Publisher信頼度の向上")
                lines.append("  - インストール数とレーティングの向上")

            if gap['total_gap'] == 0:
                lines.append("- ❌ データ不整合：Combined Scoreは高いがstatusが\"evaluating\"")

            lines.append("")
            lines.append("---")
            lines.append("")
    else:
        lines.append("（該当候補なし）")
        lines.append("")

    # 手動レビュー候補 - MEDIUM優先度
    lines.append("## ⚠️  手動レビュー候補 - MEDIUM優先度")
    lines.append("")
    lines.append("**Combined Score 100-129（将来的な候補）**")
    lines.append("")

    if manual_review_tiers["MEDIUM"]:
        lines.append(f"**総数**: {len(manual_review_tiers['MEDIUM'])} 件")
        lines.append("")
        lines.append("上位5件のみ表示（全リストはcandidates.json参照）:")
        lines.append("")

        for idx, candidate in enumerate(manual_review_tiers["MEDIUM"][:5], 1):
            name = candidate.get("name", "Unknown")
            publisher = candidate.get("publisher", "Unknown")
            quality = candidate.get("quality_score", 0)
            security = candidate.get("security_score", 0)
            combined = quality + security

            gap = calculate_gap_analysis(candidate)

            lines.append(f"- **{name}** ({publisher})")
            lines.append(f"  - Quality: {quality}/100, Security: {security}/100, Combined: {combined}/200")
            lines.append(f"  - 不足: Quality +{gap['quality_gap']}点, Security +{gap['security_gap']}点")
            lines.append("")
    else:
        lines.append("（該当候補なし）")
        lines.append("")

    # 手動レビュー候補 - LOW優先度
    lines.append("---")
    lines.append("")
    lines.append("## ⚠️  手動レビュー候補 - LOW優先度")
    lines.append("")
    lines.append("**Combined Score < 100（低優先度）**")
    lines.append("")
    lines.append(f"**総数**: {len(manual_review_tiers['LOW'])} 件")
    lines.append("")
    lines.append("これらの候補は大幅な改善が必要です。詳細はcandidates.json参照。")
    lines.append("")

    # フッター
    lines.append("---")
    lines.append("")
    lines.append("## 📝 注記")
    lines.append("")
    lines.append("### 自動承認基準")
    lines.append("")
    lines.append("- **Quality Score** ≥ 70 **AND** **Security Score** ≥ 70")
    lines.append("")
    lines.append("### スコア算出方法")
    lines.append("")
    lines.append("**Quality Score (0-100点)**:")
    lines.append("1. Install Popularity Score (40点): `min(40, install_count / 5000)`")
    lines.append("2. User Rating Score (30点):")
    lines.append("   - Base Score: `(rating / 5.0) * 20`")
    lines.append("   - Credibility Bonus: `min(10, rating_count / 2)`")
    lines.append("3. Publisher Trust Score (20点):")
    lines.append("   - Microsoft公式: 20点")
    lines.append("   - GitHub/Anthropic等信頼ベンダー: 18点")
    lines.append("   - Upstash/Vercel/Altimate: 15点")
    lines.append("   - 一般パブリッシャー: 10点")
    lines.append("4. Description Quality Score (10点): `min(10, len(description) / 50)`")
    lines.append("")
    lines.append("**Security Score (0-100点)**:")
    lines.append("- Microsoft公式 → 95点")
    lines.append("- Install 30k+ & Rating 4.5+ → 85点")
    lines.append("- Install 20k+ & Rating 4.0+ → 75点")
    lines.append("- それ以外 → 65点")
    lines.append("")
    lines.append("### 推奨事項")
    lines.append("")
    lines.append("1. **自動承認候補**から優先的に検討してください")
    lines.append("2. **HIGH優先度候補**は改善の余地が小さく、将来的に自動承認に昇格する可能性があります")
    lines.append("3. **MEDIUM/LOW優先度候補**は大幅な改善が必要であり、長期的な監視対象として考慮してください")
    lines.append("")

    return "\n".join(lines)


def main():
    """メイン処理"""
    print("📊 MCP候補 推奨リスト自動生成")
    print("=" * 70)
    print()

    # データ読み込み
    try:
        data = load_candidates()
        classification_report = load_classification_report()
    except FileNotFoundError as e:
        print(str(e))
        return

    candidates: List[Dict[str, Any]] = data.get("candidates", [])
    statistics = classification_report.get("statistics", {})

    # 自動承認候補と手動レビュー候補を分類
    approved_candidates = [c for c in candidates if c.get("status") == "approved"]
    manual_review_candidates = [c for c in candidates if c.get("status") == "evaluating"]

    # 手動レビュー候補を優先度でカテゴリ分け
    manual_review_tiers = categorize_by_priority(manual_review_candidates)

    print(f"📝 総候補数: {len(candidates)}")
    print(f"  ✅ 自動承認候補: {len(approved_candidates)} 件")
    print(f"  ⚠️  手動レビュー候補: {len(manual_review_candidates)} 件")
    print(f"     - HIGH優先度: {len(manual_review_tiers['HIGH'])} 件")
    print(f"     - MEDIUM優先度: {len(manual_review_tiers['MEDIUM'])} 件")
    print(f"     - LOW優先度: {len(manual_review_tiers['LOW'])} 件")
    print()

    # Markdown形式の推奨リスト生成
    markdown_content = generate_markdown_report(approved_candidates, manual_review_tiers, statistics)

    # 保存
    output_file = Path("/Users/admin/Documents/AIUELAB/.sre/discovery/cache/recommendations.md")
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    print("=" * 70)
    print("✅ 推奨リスト生成完了")
    print()
    print(f"📄 保存ファイル: {output_file}")
    print()
    print("🎯 次のステップ:")
    print("  Task 4: 推奨リスト自動生成（優先度順） ← 完了")
    print("  Task 5: MCP_CANDIDATES_EVALUATION_REPORT.mdへの全候補結果追加")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
PDCA Guardian Report Generator
CI/CD用レポート生成スクリプト
"""

import argparse
import json
from datetime import datetime
from pathlib import Path


def generate_markdown_report(
    pdca_report: dict,
    ml_predictions: dict | None = None,
    auto_fix_report: dict | None = None
) -> str:
    """Markdownレポートを生成"""

    report = f"""# PDCA Guardian CI/CDレポート

生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📊 分析結果サマリー

| 項目 | 値 | ステータス |
|-----|-----|----------|
| 総違反数 | {pdca_report.get('total_violations', 0)} | {_get_status_emoji(pdca_report.get('total_violations', 0), 5, 10)} |
| リスクスコア | {pdca_report.get('risk_score', 0):.2f} | {_get_status_emoji(pdca_report.get('risk_score', 0) * 100, 50, 70)} |
| カバレッジ | {pdca_report.get('coverage', 0):.1f}% | {_get_status_emoji(pdca_report.get('coverage', 0), 60, 80, reverse=True)} |
| 分析ファイル数 | {pdca_report.get('files_analyzed', 0)} | - |
"""

    # 違反詳細
    if pdca_report.get('violations'):
        report += "\n## 🚨 違反詳細\n\n"

        violations_by_type = {}
        for violation in pdca_report['violations']:
            vtype = violation.get('type', 'unknown')
            if vtype not in violations_by_type:
                violations_by_type[vtype] = []
            violations_by_type[vtype].append(violation)

        for vtype, violations in violations_by_type.items():
            report += f"\n### {vtype} ({len(violations)}件)\n\n"
            for v in violations[:3]:  # 各タイプで最大3件表示
                report += f"- **{v.get('file', 'unknown')}:{v.get('line', '?')}** - {v.get('message', '')}\n"

            if len(violations) > 3:
                report += f"  _...他{len(violations) - 3}件_\n"

    # ML予測結果
    if ml_predictions:
        report += "\n## 🤖 機械学習による予測\n\n"

        high_risk_files = ml_predictions.get('high_risk_files', [])
        if high_risk_files:
            report += "### ⚠️ 高リスクファイル\n\n"
            report += "以下のファイルは将来的に違反が発生する可能性が高いです：\n\n"

            for file_info in high_risk_files[:5]:
                risk_level = file_info.get('risk_level', 'UNKNOWN')
                confidence = file_info.get('confidence', 0) * 100
                report += f"- **{file_info.get('file', 'unknown')}**\n"
                report += f"  - リスクレベル: {_get_risk_badge(risk_level)}\n"
                report += f"  - 信頼度: {confidence:.1f}%\n"
                report += f"  - 予測違反タイプ: {', '.join(file_info.get('predicted_violations', []))}\n"

    # 自動修正レポート
    if auto_fix_report:
        report += "\n## 🔧 自動修正\n\n"

        fixes_available = auto_fix_report.get('fixes_available', 0)
        fixes_applied = auto_fix_report.get('fixes_applied', 0)

        report += f"- 修正可能な違反: {fixes_available}件\n"
        report += f"- 適用された修正: {fixes_applied}件\n\n"

        if auto_fix_report.get('fixes'):
            report += "### 修正内容\n\n"
            for fix in auto_fix_report['fixes'][:5]:
                report += f"- **{fix.get('file', 'unknown')}:{fix.get('line', '?')}**\n"
                report += f"  - 違反タイプ: {fix.get('violation_type', 'unknown')}\n"
                report += f"  - 修正内容: {fix.get('description', '')}\n"

    # 推奨事項
    report += "\n## 💡 推奨事項\n\n"
    recommendations = _generate_recommendations(pdca_report, ml_predictions, auto_fix_report)
    for rec in recommendations:
        report += f"- {rec}\n"

    # フッター
    report += "\n---\n\n"
    report += "📖 [PDCAガーディアン詳細ドキュメント](./docs/pdca_guardian.md) | "
    report += "🔧 [設定ファイル](./pdca_config.json) | "
    report += "📊 [ダッシュボード](http://localhost:5000)\n"

    return report


def _get_status_emoji(value: float, warning_threshold: float, error_threshold: float, reverse: bool = False) -> str:
    """値に基づいてステータス絵文字を返す"""
    if reverse:
        if value >= error_threshold:
            return "✅"
        elif value >= warning_threshold:
            return "⚠️"
        else:
            return "❌"
    elif value <= warning_threshold:
        return "✅"
    elif value <= error_threshold:
        return "⚠️"
    else:
        return "❌"


def _get_risk_badge(risk_level: str) -> str:
    """リスクレベルのバッジを返す"""
    badges = {
        "LOW": "🟢 LOW",
        "MEDIUM": "🟡 MEDIUM",
        "HIGH": "🟠 HIGH",
        "CRITICAL": "🔴 CRITICAL"
    }
    return badges.get(risk_level, "⚪ UNKNOWN")


def _generate_recommendations(
    pdca_report: dict,
    ml_predictions: dict | None = None,
    auto_fix_report: dict | None = None
) -> list[str]:
    """分析結果に基づく推奨事項を生成"""
    recommendations = []

    # 違反数に基づく推奨
    total_violations = pdca_report.get('total_violations', 0)
    if total_violations > 20:
        recommendations.append("❗ 違反数が多いため、コードレビューを強化することを推奨します")
    elif total_violations > 10:
        recommendations.append("⚠️ 違反が検出されています。自動修正の適用を検討してください")

    # リスクスコアに基づく推奨
    risk_score = pdca_report.get('risk_score', 0)
    if risk_score > 0.8:
        recommendations.append("🚨 リスクスコアが高いため、即座の対処が必要です")
    elif risk_score > 0.6:
        recommendations.append("⚠️ リスクスコアが上昇しています。予防的措置を検討してください")

    # ML予測に基づく推奨
    if ml_predictions:
        high_risk_count = len(ml_predictions.get('high_risk_files', []))
        if high_risk_count > 5:
            recommendations.append(f"📊 {high_risk_count}個のファイルが高リスクと予測されています。リファクタリングを検討してください")

    # 自動修正に基づく推奨
    if auto_fix_report:
        fixes_available = auto_fix_report.get('fixes_available', 0)
        if fixes_available > 0:
            recommendations.append(f"🔧 {fixes_available}件の違反が自動修正可能です。PRで自動修正を有効にしてください")

    # カバレッジに基づく推奨
    coverage = pdca_report.get('coverage', 0)
    if coverage < 60:
        recommendations.append("📈 コードカバレッジが低いです。テストを追加してください")

    if not recommendations:
        recommendations.append("✅ 現在の状態は良好です。継続的な監視を続けてください")

    return recommendations


def main() -> None:
    parser = argparse.ArgumentParser(description="PDCA Guardian Report Generator")
    parser.add_argument("--pdca-report", required=True, help="PDCA分析レポートファイル")
    parser.add_argument("--ml-predictions", help="ML予測結果ファイル")
    parser.add_argument("--auto-fix-report", help="自動修正レポートファイル")
    parser.add_argument("--output", default="pdca_ci_report.md", help="出力ファイル名")

    args = parser.parse_args()

    # レポートファイルを読み込み
    with open(args.pdca_report, encoding='utf-8') as f:
        pdca_report = json.load(f)

    ml_predictions = None
    if args.ml_predictions and Path(args.ml_predictions).exists():
        with open(args.ml_predictions, encoding='utf-8') as f:
            ml_predictions = json.load(f)

    auto_fix_report = None
    if args.auto_fix_report and Path(args.auto_fix_report).exists():
        with open(args.auto_fix_report, encoding='utf-8') as f:
            auto_fix_report = json.load(f)

    # レポート生成
    report = generate_markdown_report(pdca_report, ml_predictions, auto_fix_report)

    # ファイルに保存
    with open(args.output, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"レポートを{args.output}に生成しました")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Export Manager for UnifiedFailureDatabase

Provides export functionality in multiple formats:
- CSV: For spreadsheet analysis
- JSON: For data interchange
- Markdown: For documentation
- HTML: For reports
"""

import csv
import json
import logging
from datetime import datetime
from io import StringIO
from pathlib import Path

from .failure_database import (
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
)

logger = logging.getLogger(__name__)


class ExportManager:
    """
    エクスポートマネージャー

    失敗データを様々な形式でエクスポート
    """

    def __init__(self, database: UnifiedFailureDatabase) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
        """
        self.database = database
        logger.info("ExportManager initialized")

    def export_to_csv(
        self,
        failures: list[UnifiedFailureEntry],
        include_context: bool = False,
    ) -> str:
        """
        CSV形式でエクスポート

        Args:
            failures: エクスポートする失敗リスト
            include_context: コンテキストを含めるか

        Returns:
            str: CSV文字列
        """
        output = StringIO()

        # ヘッダー
        fieldnames = [
            "id",
            "timestamp",
            "source",
            "failure_type",
            "description",
            "severity",
            "resolution_status",
            "resolved_at",
            "tags",
        ]

        if include_context:
            fieldnames.append("context")

        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()

        # データ行
        for failure in failures:
            row = {
                "id": failure.id,
                "timestamp": failure.timestamp,
                "source": failure.source.value,
                "failure_type": failure.failure_type,
                "description": failure.description,
                "severity": failure.severity.value,
                "resolution_status": failure.resolution_status.value,
                "resolved_at": failure.resolved_at or "",
                "tags": ",".join(failure.tags),
            }

            if include_context:
                row["context"] = json.dumps(failure.context)

            writer.writerow(row)

        csv_content = output.getvalue()
        output.close()

        logger.info(f"Exported {len(failures)} failures to CSV")
        return csv_content

    def export_to_json(
        self,
        failures: list[UnifiedFailureEntry],
        pretty: bool = True,
    ) -> str:
        """
        JSON形式でエクスポート

        Args:
            failures: エクスポートする失敗リスト
            pretty: インデント付きで整形するか

        Returns:
            str: JSON文字列
        """
        data = {
            "export_timestamp": datetime.now().isoformat(),
            "total_count": len(failures),
            "failures": [failure.to_dict() for failure in failures],
        }

        json_content = json.dumps(
            data,
            indent=2 if pretty else None,
            ensure_ascii=False,
        )

        logger.info(f"Exported {len(failures)} failures to JSON")
        return json_content

    def export_to_markdown(
        self,
        failures: list[UnifiedFailureEntry],
        title: str = "Failure Report",
        include_statistics: bool = True,
    ) -> str:
        """
        Markdown形式でエクスポート

        Args:
            failures: エクスポートする失敗リスト
            title: レポートタイトル
            include_statistics: 統計を含めるか

        Returns:
            str: Markdown文字列
        """
        lines = []

        # タイトル
        lines.append(f"# {title}\n")
        lines.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        lines.append(f"**Total Failures**: {len(failures)}\n")

        # 統計
        if include_statistics and failures:
            lines.append("## Statistics\n")

            # ソース別
            by_source = {}
            for f in failures:
                by_source[f.source.value] = by_source.get(f.source.value, 0) + 1

            lines.append("### By Source System\n")
            for source, count in sorted(by_source.items()):
                lines.append(f"- **{source}**: {count}\n")

            # 重要度別
            by_severity = {}
            for f in failures:
                by_severity[f.severity.value] = by_severity.get(f.severity.value, 0) + 1

            lines.append("\n### By Severity\n")
            for severity, count in sorted(by_severity.items()):
                lines.append(f"- **{severity}**: {count}\n")

            # 解決状態別
            by_status = {}
            for f in failures:
                by_status[f.resolution_status.value] = (
                    by_status.get(f.resolution_status.value, 0) + 1
                )

            lines.append("\n### By Resolution Status\n")
            for status, count in sorted(by_status.items()):
                lines.append(f"- **{status}**: {count}\n")

        # 失敗リスト
        lines.append("\n## Failures\n")

        for i, failure in enumerate(failures, 1):
            lines.append(f"### {i}. {failure.failure_type}\n")
            lines.append(f"**ID**: `{failure.id}`  \n")
            lines.append(f"**Source**: {failure.source.value}  \n")
            lines.append(f"**Severity**: {failure.severity.value}  \n")
            lines.append(f"**Status**: {failure.resolution_status.value}  \n")
            lines.append(f"**Timestamp**: {failure.timestamp}  \n")

            if failure.tags:
                lines.append(f"**Tags**: {', '.join(failure.tags)}  \n")

            lines.append(f"\n**Description**:\n{failure.description}\n")

            if failure.resolved_at:
                lines.append(f"\n**Resolved At**: {failure.resolved_at}  \n")
                if hasattr(failure, "resolution_details") and failure.resolution_details:
                    lines.append(f"**Resolution Details**: {failure.resolution_details}\n")

            lines.append("\n---\n")

        markdown_content = "\n".join(lines)

        logger.info(f"Exported {len(failures)} failures to Markdown")
        return markdown_content

    def export_to_html(
        self,
        failures: list[UnifiedFailureEntry],
        title: str = "Failure Report",
    ) -> str:
        """
        HTML形式でエクスポート

        Args:
            failures: エクスポートする失敗リスト
            title: レポートタイトル

        Returns:
            str: HTML文字列
        """
        lines = []

        # HTML header
        lines.append("<!DOCTYPE html>")
        lines.append("<html lang='en'>")
        lines.append("<head>")
        lines.append("  <meta charset='UTF-8'>")
        lines.append(f"  <title>{title}</title>")
        lines.append("  <style>")
        lines.append("    body { font-family: Arial, sans-serif; margin: 20px; }")
        lines.append("    h1 { color: #333; }")
        lines.append(
            "    .failure { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }"
        )
        lines.append(
            "    .failure-header { background: #f5f5f5; padding: 10px; margin: -15px -15px 10px -15px; border-radius: 5px 5px 0 0; }"
        )
        lines.append(
            "    .badge { padding: 3px 8px; border-radius: 3px; font-size: 0.9em; color: white; }"
        )
        lines.append("    .badge-critical { background: #ef4444; }")
        lines.append("    .badge-high { background: #f97316; }")
        lines.append("    .badge-medium { background: #eab308; }")
        lines.append("    .badge-low { background: #22c55e; }")
        lines.append("    .badge-info { background: #3b82f6; }")
        lines.append("    .meta { color: #666; font-size: 0.9em; }")
        lines.append("    .tags { margin-top: 10px; }")
        lines.append(
            "    .tag { background: #e5e7eb; padding: 2px 8px; border-radius: 3px; font-size: 0.85em; }"
        )
        lines.append("  </style>")
        lines.append("</head>")
        lines.append("<body>")

        # Title
        lines.append(f"  <h1>{title}</h1>")
        lines.append(
            f"  <p class='meta'>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>"
        )
        lines.append(f"  <p class='meta'>Total Failures: {len(failures)}</p>")

        # Failures
        for failure in failures:
            lines.append("  <div class='failure'>")
            lines.append("    <div class='failure-header'>")
            lines.append(f"      <strong>{failure.failure_type}</strong>")
            lines.append(
                f"      <span class='badge badge-{failure.severity.value}'>{failure.severity.value.upper()}</span>"
            )
            lines.append("    </div>")

            lines.append(f"    <p><strong>ID:</strong> <code>{failure.id}</code></p>")
            lines.append(f"    <p><strong>Source:</strong> {failure.source.value}</p>")
            lines.append(f"    <p><strong>Status:</strong> {failure.resolution_status.value}</p>")
            lines.append(f"    <p><strong>Timestamp:</strong> {failure.timestamp}</p>")
            lines.append(f"    <p><strong>Description:</strong> {failure.description}</p>")

            if failure.tags:
                lines.append("    <div class='tags'>")
                lines.append("      <strong>Tags:</strong> ")
                for tag in failure.tags:
                    lines.append(f"      <span class='tag'>{tag}</span> ")
                lines.append("    </div>")

            if failure.resolved_at:
                lines.append(f"    <p><strong>Resolved At:</strong> {failure.resolved_at}</p>")

            lines.append("  </div>")

        # HTML footer
        lines.append("</body>")
        lines.append("</html>")

        html_content = "\n".join(lines)

        logger.info(f"Exported {len(failures)} failures to HTML")
        return html_content

    def export_statistics(self, format: str = "json") -> str:
        """
        統計情報をエクスポート

        Args:
            format: エクスポート形式 ("json" or "markdown")

        Returns:
            str: エクスポートされた統計
        """
        stats = self.database.get_statistics()

        if format == "json":
            return json.dumps(stats, indent=2, ensure_ascii=False)
        elif format == "markdown":
            lines = []
            lines.append("# Failure Statistics\n")
            lines.append(f"**Total Failures**: {stats['total_failures']}\n")

            lines.append("\n## By Source System\n")
            for source, count in stats["by_source"].items():
                lines.append(f"- **{source}**: {count}\n")

            lines.append("\n## By Severity\n")
            for severity, count in stats["by_severity"].items():
                lines.append(f"- **{severity}**: {count}\n")

            lines.append("\n## By Resolution Status\n")
            for status, count in stats["by_status"].items():
                lines.append(f"- **{status}**: {count}\n")

            lines.append("\n## Top Failure Types\n")
            for failure_type, count in stats.get("top_failure_types", {}).items():
                lines.append(f"- **{failure_type}**: {count}\n")

            return "\n".join(lines)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def save_export(
        self,
        content: str,
        filename: str,
        output_dir: Path | None = None,
    ) -> str:
        """
        エクスポートをファイルに保存

        Args:
            content: エクスポート内容
            filename: ファイル名
            output_dir: 出力ディレクトリ（デフォルトは現在のディレクトリ）

        Returns:
            str: 保存されたファイルパス
        """
        if output_dir is None:
            output_dir = Path.cwd() / "exports"

        output_dir.mkdir(parents=True, exist_ok=True)

        filepath = output_dir / filename
        filepath.write_text(content, encoding="utf-8")

        logger.info(f"Export saved to {filepath}")
        return str(filepath)

    def create_report(
        self,
        title: str = "Failure Analysis Report",
        days: int = 7,
        format: str = "html",
    ) -> str:
        """
        レポートを作成

        Args:
            title: レポートタイトル
            days: 過去何日分のデータを含めるか
            format: 出力形式 ("html", "markdown", "json", "csv")

        Returns:
            str: レポート内容
        """
        from datetime import timedelta

        # データ取得
        start_time = datetime.now() - timedelta(days=days)
        failures = self.database.query_failures(start_time=start_time)

        # 形式に応じてエクスポート
        if format == "html":
            return self.export_to_html(failures, title)
        elif format == "markdown":
            return self.export_to_markdown(failures, title)
        elif format == "json":
            return self.export_to_json(failures)
        elif format == "csv":
            return self.export_to_csv(failures, include_context=True)
        else:
            raise ValueError(f"Unsupported format: {format}")

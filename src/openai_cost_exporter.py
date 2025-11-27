"""
OpenAI APIコスト履歴エクスポート機能

CSV/JSON形式でのデータエクスポートをサポート
"""

import csv
import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from .openai_cost_tracker import OpenAICostTracker, get_cost_tracker

ExportFormat = Literal["csv", "json", "json_pretty"]


@dataclass
class ExportOptions:
    """エクスポートオプション"""

    format: ExportFormat = "csv"
    start_date: str | None = None  # ISO 8601形式 (YYYY-MM-DD)
    end_date: str | None = None
    model_filter: str | None = None
    include_metadata: bool = True
    output_path: Path | None = None


class OpenAICostExporter:
    """
    OpenAI APIコスト履歴エクスポーター

    CSV/JSON形式でのデータエクスポート機能を提供
    """

    def __init__(self, tracker: OpenAICostTracker | None = None) -> None:
        """
        初期化

        Args:
            tracker: コストトラッカー（未指定の場合はデフォルト）
        """
        self.tracker = tracker or get_cost_tracker()

    def export(self, output_path: Path, options: ExportOptions | None = None) -> dict[str, Any]:
        """
        データエクスポート実行

        Args:
            output_path: 出力ファイルパス
            options: エクスポートオプション

        Returns:
            エクスポート結果（レコード数、ファイルパス等）
        """
        options = options or ExportOptions()

        # データ取得
        data = self._fetch_data(options)

        # フォーマットに応じてエクスポート
        if options.format == "csv":
            return self._export_csv(data, output_path, options)
        elif options.format in ["json", "json_pretty"]:
            return self._export_json(data, output_path, options)
        else:
            raise ValueError(f"Unsupported format: {options.format}")

    def _fetch_data(self, options: ExportOptions) -> list[dict[str, Any]]:
        """
        データベースからデータ取得

        Args:
            options: エクスポートオプション

        Returns:
            データレコードのリスト
        """
        # SQLクエリ構築
        query = "SELECT * FROM usage WHERE 1=1"
        params: list[Any] = []

        # 日付フィルター
        if options.start_date:
            query += " AND timestamp >= ?"
            params.append(options.start_date)

        if options.end_date:
            # 終了日の翌日00:00:00まで含める
            end_datetime = datetime.fromisoformat(options.end_date) + timedelta(days=1)
            query += " AND timestamp < ?"
            params.append(end_datetime.isoformat())

        # モデルフィルター
        if options.model_filter:
            query += " AND model = ?"
            params.append(options.model_filter)

        query += " ORDER BY timestamp ASC"

        # データ取得
        with sqlite3.connect(str(self.tracker.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

        # 辞書形式に変換
        data = []
        for row in rows:
            record = dict(row)

            # メタデータをパース
            if record.get("metadata"):
                try:
                    record["metadata"] = json.loads(record["metadata"])
                except json.JSONDecodeError:
                    pass

            data.append(record)

        return data

    def _export_csv(
        self, data: list[dict[str, Any]], output_path: Path, options: ExportOptions
    ) -> dict[str, Any]:
        """
        CSV形式でエクスポート

        Args:
            data: データレコード
            output_path: 出力ファイルパス
            options: エクスポートオプション

        Returns:
            エクスポート結果
        """
        if not data:
            return {
                "success": True,
                "records": 0,
                "file_path": str(output_path),
                "format": "csv",
                "message": "No data to export",
            }

        # CSVヘッダー（メタデータ除外版）
        fieldnames = [
            "timestamp",
            "model",
            "input_tokens",
            "output_tokens",
            "total_tokens",
            "input_cost_usd",
            "output_cost_usd",
            "total_cost_usd",
            "total_cost_jpy",
            "request_id",
            "purpose",
            "project_id",
        ]

        # ファイル書き込み
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()

            for record in data:
                # メタデータをJSON文字列に変換（含める場合）
                if options.include_metadata and "metadata" in record:
                    record["metadata"] = json.dumps(record["metadata"])

                writer.writerow(record)

        return {
            "success": True,
            "records": len(data),
            "file_path": str(output_path),
            "format": "csv",
            "size_bytes": output_path.stat().st_size,
        }

    def _export_json(
        self, data: list[dict[str, Any]], output_path: Path, options: ExportOptions
    ) -> dict[str, Any]:
        """
        JSON形式でエクスポート

        Args:
            data: データレコード
            output_path: 出力ファイルパス
            options: エクスポートオプション

        Returns:
            エクスポート結果
        """
        # メタデータを含めない場合は削除
        if not options.include_metadata:
            data = [{k: v for k, v in record.items() if k != "metadata"} for record in data]

        # ファイル書き込み
        output_path.parent.mkdir(parents=True, exist_ok=True)

        export_data = {
            "exported_at": datetime.now().isoformat(),
            "total_records": len(data),
            "filters": {
                "start_date": options.start_date,
                "end_date": options.end_date,
                "model": options.model_filter,
            },
            "data": data,
        }

        with open(output_path, "w", encoding="utf-8") as f:
            if options.format == "json_pretty":
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            else:
                json.dump(export_data, f, ensure_ascii=False)

        return {
            "success": True,
            "records": len(data),
            "file_path": str(output_path),
            "format": options.format,
            "size_bytes": output_path.stat().st_size,
        }

    def export_summary(self, output_path: Path, days: int = 30) -> dict[str, Any]:
        """
        コストサマリーをエクスポート

        Args:
            output_path: 出力ファイルパス
            days: 集計期間（日数）

        Returns:
            エクスポート結果
        """
        # 期間を計算
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        # サマリー取得
        summary = self.tracker.get_summary(
            start_date=start_date.isoformat(), end_date=end_date.isoformat()
        )

        # サマリーデータ構築
        summary_data = {
            "period": {"start": start_date.isoformat(), "end": end_date.isoformat(), "days": days},
            "summary": {
                "total_requests": summary.total_requests,
                "total_tokens": summary.total_tokens,
                "total_cost_usd": summary.total_cost_usd,
                "total_cost_jpy": summary.total_cost_jpy,
                "average_cost_per_request_usd": (
                    summary.total_cost_usd / summary.total_requests
                    if summary.total_requests > 0
                    else 0
                ),
            },
            "by_model": summary.by_model,
            "exported_at": datetime.now().isoformat(),
        }

        # JSON形式で保存
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False)

        return {
            "success": True,
            "file_path": str(output_path),
            "period_days": days,
            "total_cost_usd": summary.total_cost_usd,
        }


def export_to_csv(
    output_path: str,
    start_date: str | None = None,
    end_date: str | None = None,
    model_filter: str | None = None,
) -> dict[str, Any]:
    """
    CSV形式でエクスポート（簡易インターフェース）

    Args:
        output_path: 出力ファイルパス
        start_date: 開始日（YYYY-MM-DD）
        end_date: 終了日（YYYY-MM-DD）
        model_filter: モデルフィルター

    Returns:
        エクスポート結果
    """
    exporter = OpenAICostExporter()
    options = ExportOptions(
        format="csv", start_date=start_date, end_date=end_date, model_filter=model_filter
    )
    return exporter.export(Path(output_path), options)


def export_to_json(
    output_path: str,
    pretty: bool = True,
    start_date: str | None = None,
    end_date: str | None = None,
    model_filter: str | None = None,
) -> dict[str, Any]:
    """
    JSON形式でエクスポート（簡易インターフェース）

    Args:
        output_path: 出力ファイルパス
        pretty: Pretty Print有効化
        start_date: 開始日（YYYY-MM-DD）
        end_date: 終了日（YYYY-MM-DD）
        model_filter: モデルフィルター

    Returns:
        エクスポート結果
    """
    exporter = OpenAICostExporter()
    options = ExportOptions(
        format="json_pretty" if pretty else "json",
        start_date=start_date,
        end_date=end_date,
        model_filter=model_filter,
    )
    return exporter.export(Path(output_path), options)

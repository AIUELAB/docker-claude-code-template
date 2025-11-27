#!/usr/bin/env python3
"""
OpenAI Cost Exporterのテスト

CSV/JSONエクスポート機能をテスト
"""

import csv
import json
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.openai_cost_exporter import ExportOptions, OpenAICostExporter
from src.openai_cost_tracker import OpenAICostTracker, OpenAIModel


@pytest.fixture
def temp_tracker():
    """テスト用の一時トラッカー"""
    import sqlite3

    with tempfile.TemporaryDirectory() as tmpdir:
        tracker = OpenAICostTracker(
            project_root=Path(tmpdir),
            project_id="test-project"
        )

        # テストデータを直接DB挿入
        base_time = datetime.now()

        test_records = [
            # 3日前のデータ
            {
                "timestamp": (base_time - timedelta(days=3)).isoformat(),
                "model": "gpt-4o",
                "input_tokens": 1000,
                "output_tokens": 500,
                "total_tokens": 1500,
                "input_cost_usd": 0.01,
                "output_cost_usd": 0.015,
                "total_cost_usd": 0.025,
                "request_id": "req_001",
                "purpose": "古いリクエスト",
                "project_id": "test-project"
            },
            # 1日前のデータ
            {
                "timestamp": (base_time - timedelta(days=1)).isoformat(),
                "model": "gpt-4o-mini",
                "input_tokens": 500,
                "output_tokens": 300,
                "total_tokens": 800,
                "input_cost_usd": 0.0005,
                "output_cost_usd": 0.0003,
                "total_cost_usd": 0.0008,
                "request_id": "req_002",
                "purpose": "最近のリクエスト",
                "project_id": "test-project"
            },
            # 今日のデータ
            {
                "timestamp": base_time.isoformat(),
                "model": "gpt-5-pro",
                "input_tokens": 2000,
                "output_tokens": 1500,
                "total_tokens": 3500,
                "input_cost_usd": 0.12,
                "output_cost_usd": 0.12,
                "total_cost_usd": 0.24,
                "request_id": "req_003",
                "purpose": "今日のリクエスト",
                "project_id": "test-project"
            }
        ]

        with sqlite3.connect(str(tracker.db_path)) as conn:
            for record in test_records:
                conn.execute("""
                    INSERT INTO usage (
                        timestamp, model, input_tokens, output_tokens, total_tokens,
                        input_cost_usd, output_cost_usd, total_cost_usd,
                        request_id, purpose, project_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    record["timestamp"], record["model"], record["input_tokens"],
                    record["output_tokens"], record["total_tokens"],
                    record["input_cost_usd"], record["output_cost_usd"],
                    record["total_cost_usd"], record["request_id"],
                    record["purpose"], record["project_id"]
                ))
            conn.commit()

        yield tracker


def test_csv_export_basic(temp_tracker):
    """基本的なCSVエクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(format="csv")
        result = exporter.export(output_path, options)

        assert result["success"] is True
        assert result["records"] == 3
        assert output_path.exists()

        # CSVの内容確認
        with open(output_path, encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 3
        assert "timestamp" in rows[0]
        assert "model" in rows[0]
        assert "total_cost_usd" in rows[0]

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_json_export_basic(temp_tracker):
    """基本的なJSONエクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(format="json")
        result = exporter.export(output_path, options)

        assert result["success"] is True
        assert result["records"] == 3
        assert output_path.exists()

        # JSONの内容確認
        with open(output_path, encoding='utf-8') as f:
            data = json.load(f)

        assert "exported_at" in data
        assert "data" in data
        assert len(data["data"]) == 3
        assert data["total_records"] == 3

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_with_date_filter(temp_tracker):
    """日付フィルタありエクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        # 過去2日間のデータのみエクスポート
        start_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")

        options = ExportOptions(
            format="json",
            start_date=start_date
        )
        result = exporter.export(output_path, options)

        assert result["success"] is True
        assert result["records"] == 2  # 1日前と今日のみ

        with open(output_path, encoding='utf-8') as f:
            data = json.load(f)

        assert len(data["data"]) == 2

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_with_model_filter(temp_tracker):
    """モデルフィルタありエクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(
            format="json",
            model_filter="gpt-4o"
        )
        result = exporter.export(output_path, options)

        assert result["success"] is True
        assert result["records"] == 1  # gpt-4oのみ

        with open(output_path, encoding='utf-8') as f:
            data = json.load(f)

        assert len(data["data"]) == 1
        assert data["data"][0]["model"] == "gpt-4o"

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_no_metadata(temp_tracker):
    """メタデータなしエクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(
            format="json",
            include_metadata=False
        )
        result = exporter.export(output_path, options)

        assert result["success"] is True

        with open(output_path, encoding='utf-8') as f:
            data = json.load(f)

        # メタデータカラムがないことを確認
        assert "data" in data
        for record in data["data"]:
            assert "metadata" not in record

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_json_pretty(temp_tracker):
    """Pretty JSONエクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(format="json_pretty")
        result = exporter.export(output_path, options)

        assert result["success"] is True

        # ファイル内容を確認（インデントされているか）
        with open(output_path, encoding='utf-8') as f:
            content = f.read()

        # Pretty printならインデントあり
        assert "  " in content or "\n" in content

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_with_date_range(temp_tracker):
    """日付範囲指定エクスポートのテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        # 2日前から1日前まで
        start_date = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
        end_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        options = ExportOptions(
            format="json",
            start_date=start_date,
            end_date=end_date
        )
        result = exporter.export(output_path, options)

        assert result["success"] is True
        # end_dateを含むので1日前のデータが取得できる
        assert result["records"] >= 1

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_empty_result(temp_tracker):
    """データがない期間のエクスポートテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        # 未来の日付
        start_date = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d")

        options = ExportOptions(
            format="json",
            start_date=start_date
        )
        result = exporter.export(output_path, options)

        assert result["success"] is True
        assert result["records"] == 0

        with open(output_path, encoding='utf-8') as f:
            data = json.load(f)

        assert len(data["data"]) == 0

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_csv_fieldnames(temp_tracker):
    """CSV列名のテスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(format="csv")
        exporter.export(output_path, options)

        with open(output_path, encoding='utf-8') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames

        # 必須フィールドの確認
        required_fields = [
            "timestamp", "model", "input_tokens", "output_tokens",
            "total_tokens", "input_cost_usd", "output_cost_usd",
            "total_cost_usd", "total_cost_jpy", "request_id",
            "purpose", "project_id"
        ]

        for field in required_fields:
            assert field in fieldnames, f"Missing field: {field}"

    finally:
        if output_path.exists():
            os.unlink(output_path)


def test_export_cost_calculations(temp_tracker):
    """コスト計算の正確性テスト"""
    exporter = OpenAICostExporter(temp_tracker)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        output_path = Path(f.name)

    try:
        options = ExportOptions(format="json")
        result = exporter.export(output_path, options)

        with open(output_path, encoding='utf-8') as f:
            data = json.load(f)

        # 各レコードのコスト計算確認
        for record in data["data"]:
            assert record["total_tokens"] == record["input_tokens"] + record["output_tokens"]
            # 浮動小数点の誤差を考慮
            assert abs(record["total_cost_usd"] - (record["input_cost_usd"] + record["output_cost_usd"])) < 0.0001

    finally:
        if output_path.exists():
            os.unlink(output_path)

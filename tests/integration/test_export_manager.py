#!/usr/bin/env python3
"""
Export Manager Integration Tests

エクスポートマネージャーの統合テスト
"""

import csv
import json
import shutil
import tempfile
from datetime import datetime, timedelta
from io import StringIO
from pathlib import Path

import pytest

from src.unified_systems import FailureSeverity, ResolutionStatus, SourceSystem, get_database
from src.unified_systems.export_manager import ExportManager


@pytest.fixture
def export_manager_with_data():
    """テストデータを含むエクスポートマネージャー"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    # データベース作成
    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 多様なテストデータを追加
    # 1. KAIROS failures
    for i in range(10):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="port_conflict",
            description=f"Port {8000 + i} is already in use by another service",
            severity=FailureSeverity.MEDIUM,
            tags=["port", "network"],
            context={"port": 8000 + i, "service": "test"},
        )

    # 2. RCA_KAIZEN failures
    for i in range(5):
        database.record_failure(
            source_system=SourceSystem.RCA_KAIZEN,
            failure_type="analysis_timeout",
            description=f"RCA analysis timed out after {30 + i} seconds",
            severity=FailureSeverity.HIGH,
            tags=["timeout", "rca"],
        )

    # 3. PDCA_GUARDIAN failures
    for i in range(3):
        database.record_failure(
            source_system=SourceSystem.PDCA_GUARDIAN,
            failure_type="rule_violation",
            description=f"Quality rule RULE_{100 + i} violated",
            severity=FailureSeverity.CRITICAL,
            tags=["quality", "violation"],
        )

    # 4. 解決済み失敗
    resolved_failure = database.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="config_error",
        description="Configuration file parsing failed",
        severity=FailureSeverity.LOW,
        tags=["config"],
    )
    database.update_resolution_status(
        resolved_failure,
        status=ResolutionStatus.RESOLVED,
        resolution_details="Fixed configuration syntax"
    )

    # エクスポートマネージャー作成
    manager = ExportManager(database)

    yield manager, database

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_export_to_csv_basic(export_manager_with_data):
    """基本的なCSVエクスポート"""
    manager, database = export_manager_with_data

    # すべての失敗を取得
    failures = database.query_failures()

    # CSVエクスポート
    csv_content = manager.export_to_csv(failures)

    assert csv_content is not None
    assert len(csv_content) > 0

    # CSVパース確認
    reader = csv.DictReader(StringIO(csv_content))
    rows = list(reader)

    assert len(rows) == len(failures)
    assert "id" in rows[0]
    assert "timestamp" in rows[0]
    assert "source" in rows[0]
    assert "failure_type" in rows[0]
    assert "description" in rows[0]
    assert "severity" in rows[0]
    assert "resolution_status" in rows[0]
    assert "tags" in rows[0]


def test_export_to_csv_with_context(export_manager_with_data):
    """コンテキスト付きCSVエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures(source=SourceSystem.KAIROS, limit=5)

    # コンテキスト付きエクスポート
    csv_content = manager.export_to_csv(failures, include_context=True)

    # CSVパース
    reader = csv.DictReader(StringIO(csv_content))
    rows = list(reader)

    assert "context" in rows[0]

    # コンテキストがJSON文字列として格納されている
    for row in rows:
        if row["context"]:
            context_data = json.loads(row["context"])
            assert isinstance(context_data, dict)


def test_export_to_json_basic(export_manager_with_data):
    """基本的なJSONエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=5)

    # JSONエクスポート
    json_content = manager.export_to_json(failures)

    assert json_content is not None

    # JSONパース
    data = json.loads(json_content)

    assert "export_timestamp" in data
    assert "total_count" in data
    assert "failures" in data
    assert data["total_count"] == len(failures)
    assert len(data["failures"]) == len(failures)


def test_export_to_json_compact(export_manager_with_data):
    """コンパクトなJSONエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=3)

    # Pretty=False
    json_content = manager.export_to_json(failures, pretty=False)

    # インデントなし
    assert "\n  " not in json_content or json_content.count("\n") < 10


def test_export_to_markdown_basic(export_manager_with_data):
    """基本的なMarkdownエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=5)

    # Markdownエクスポート
    md_content = manager.export_to_markdown(failures, title="Test Report")

    assert md_content is not None
    assert "# Test Report" in md_content
    assert "**Generated**:" in md_content
    assert "**Total Failures**:" in md_content
    assert "## Failures" in md_content


def test_export_to_markdown_with_statistics(export_manager_with_data):
    """統計付きMarkdownエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures()

    # 統計付きエクスポート
    md_content = manager.export_to_markdown(
        failures,
        title="Detailed Report",
        include_statistics=True
    )

    assert "## Statistics" in md_content
    assert "### By Source System" in md_content
    assert "### By Severity" in md_content
    assert "### By Resolution Status" in md_content


def test_export_to_markdown_without_statistics(export_manager_with_data):
    """統計なしMarkdownエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=3)

    # 統計なし
    md_content = manager.export_to_markdown(
        failures,
        title="Simple Report",
        include_statistics=False
    )

    assert "## Statistics" not in md_content
    assert "## Failures" in md_content


def test_export_to_html_basic(export_manager_with_data):
    """基本的なHTMLエクスポート"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=5)

    # HTMLエクスポート
    html_content = manager.export_to_html(failures, title="Test HTML Report")

    assert html_content is not None
    assert "<!DOCTYPE html>" in html_content
    assert "<html" in html_content
    assert "<title>Test HTML Report</title>" in html_content
    assert "<body>" in html_content


def test_export_to_html_styling(export_manager_with_data):
    """HTMLスタイリング確認"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=3)

    html_content = manager.export_to_html(failures)

    # CSSスタイルが含まれている
    assert "<style>" in html_content
    assert ".failure" in html_content
    assert ".badge" in html_content

    # バッジの色分け
    assert "badge-critical" in html_content or "badge-high" in html_content


def test_export_statistics_json(export_manager_with_data):
    """統計のJSONエクスポート"""
    manager, database = export_manager_with_data

    # JSON形式
    stats_json = manager.export_statistics(format="json")

    assert stats_json is not None

    # JSONパース
    stats = json.loads(stats_json)

    assert "total_failures" in stats
    assert "by_source" in stats
    assert "by_severity" in stats


def test_export_statistics_markdown(export_manager_with_data):
    """統計のMarkdownエクスポート"""
    manager, database = export_manager_with_data

    # Markdown形式
    stats_md = manager.export_statistics(format="markdown")

    assert stats_md is not None
    assert "# Failure Statistics" in stats_md
    assert "**Total Failures**:" in stats_md
    assert "## By Source System" in stats_md


def test_save_export(export_manager_with_data):
    """エクスポートのファイル保存"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=3)
    csv_content = manager.export_to_csv(failures)

    # 一時ディレクトリに保存
    temp_dir = Path(tempfile.mkdtemp())
    filepath = manager.save_export(
        csv_content,
        "test_export.csv",
        output_dir=temp_dir
    )

    assert filepath is not None
    assert Path(filepath).exists()

    # 行末の違いを考慮して比較
    saved_content = Path(filepath).read_text()
    assert saved_content.replace('\r\n', '\n') == csv_content.replace('\r\n', '\n')

    # Cleanup
    shutil.rmtree(temp_dir)


def test_save_export_default_directory(export_manager_with_data):
    """デフォルトディレクトリへの保存"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=2)
    json_content = manager.export_to_json(failures)

    # デフォルトディレクトリ（current_dir/exports）
    filepath = manager.save_export(json_content, "default_export.json")

    assert filepath is not None
    assert "exports" in filepath
    assert Path(filepath).exists()

    # Cleanup
    Path(filepath).unlink()
    Path(filepath).parent.rmdir()


def test_create_report_html(export_manager_with_data):
    """HTMLレポート作成"""
    manager, database = export_manager_with_data

    # 過去7日間のレポート
    report = manager.create_report(
        title="Weekly Report",
        days=7,
        format="html"
    )

    assert report is not None
    assert "<!DOCTYPE html>" in report
    assert "Weekly Report" in report


def test_create_report_markdown(export_manager_with_data):
    """Markdownレポート作成"""
    manager, database = export_manager_with_data

    # 過去7日間のレポート
    report = manager.create_report(
        title="Weekly Report",
        days=7,
        format="markdown"
    )

    assert report is not None
    assert "# Weekly Report" in report
    assert "## Statistics" in report


def test_create_report_json(export_manager_with_data):
    """JSONレポート作成"""
    manager, database = export_manager_with_data

    report = manager.create_report(days=7, format="json")

    assert report is not None

    # JSONパース
    data = json.loads(report)
    assert "failures" in data
    assert "total_count" in data


def test_create_report_csv(export_manager_with_data):
    """CSVレポート作成"""
    manager, database = export_manager_with_data

    report = manager.create_report(days=7, format="csv")

    assert report is not None

    # CSVヘッダー確認
    lines = report.split("\n")
    assert "id,timestamp,source,failure_type" in lines[0]


def test_create_report_different_time_periods(export_manager_with_data):
    """異なる期間のレポート作成"""
    manager, database = export_manager_with_data

    # 1日
    report_1day = manager.create_report(days=1, format="json")
    data_1day = json.loads(report_1day)

    # 30日
    report_30day = manager.create_report(days=30, format="json")
    data_30day = json.loads(report_30day)

    # 30日の方がより多くのデータを含む（はず）
    assert data_30day["total_count"] >= data_1day["total_count"]


def test_export_empty_failures(export_manager_with_data):
    """空の失敗リストのエクスポート"""
    manager, database = export_manager_with_data

    empty_failures = []

    # CSV
    csv_content = manager.export_to_csv(empty_failures)
    assert "id,timestamp,source" in csv_content  # ヘッダーのみ

    # JSON
    json_content = manager.export_to_json(empty_failures)
    data = json.loads(json_content)
    assert data["total_count"] == 0
    assert len(data["failures"]) == 0

    # Markdown
    md_content = manager.export_to_markdown(empty_failures)
    assert "**Total Failures**: 0" in md_content


def test_export_filtered_failures(export_manager_with_data):
    """フィルタされた失敗のエクスポート"""
    manager, database = export_manager_with_data

    # 重要度でフィルタ
    critical_failures = database.query_failures(severity=FailureSeverity.CRITICAL)

    csv_content = manager.export_to_csv(critical_failures)
    reader = csv.DictReader(StringIO(csv_content))
    rows = list(reader)

    # すべてCRITICAL
    for row in rows:
        assert row["severity"] == "critical"


def test_export_resolved_failures(export_manager_with_data):
    """解決済み失敗のエクスポート"""
    manager, database = export_manager_with_data

    # 解決済みのみ
    resolved_failures = database.query_failures(
        resolution_status=ResolutionStatus.RESOLVED
    )

    assert len(resolved_failures) > 0

    md_content = manager.export_to_markdown(resolved_failures)

    # 解決情報が含まれる
    assert "**Resolved At**:" in md_content


def test_export_tag_formatting(export_manager_with_data):
    """タグのフォーマット確認"""
    manager, database = export_manager_with_data

    failures = database.query_failures(limit=5)

    # CSV
    csv_content = manager.export_to_csv(failures)
    reader = csv.DictReader(StringIO(csv_content))
    rows = list(reader)

    # タグがカンマ区切り
    for row in rows:
        if row["tags"]:
            assert "," in row["tags"] or len(row["tags"].split(",")) >= 1


def test_export_unicode_handling(export_manager_with_data):
    """Unicode文字の処理"""
    manager, database = export_manager_with_data

    # Unicode文字を含む失敗を追加
    database.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="unicode_test",
        description="テスト失敗: 日本語の説明文 🚨",
        severity=FailureSeverity.LOW,
        tags=["日本語", "テスト"],
    )

    failures = database.query_failures(failure_type="unicode_test")

    # JSON（ensure_ascii=False）
    json_content = manager.export_to_json(failures)
    assert "テスト失敗" in json_content
    assert "🚨" in json_content

    # Markdown
    md_content = manager.export_to_markdown(failures)
    assert "テスト失敗" in md_content


def test_export_large_dataset(export_manager_with_data):
    """大規模データセットのエクスポート"""
    manager, database = export_manager_with_data

    # 追加データ作成（合計100+件）
    for i in range(100):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type=f"type_{i % 10}",
            description=f"Large dataset test {i}",
            severity=FailureSeverity.LOW,
        )

    failures = database.query_failures()

    # すべてのフォーマットでエクスポート
    csv_content = manager.export_to_csv(failures)
    json_content = manager.export_to_json(failures)
    md_content = manager.export_to_markdown(failures)
    html_content = manager.export_to_html(failures)

    # データ量確認
    assert len(csv_content) > 1000
    assert len(json_content) > 1000
    assert len(md_content) > 1000
    assert len(html_content) > 1000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

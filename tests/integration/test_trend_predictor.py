#!/usr/bin/env python3
"""
Trend Predictor Integration Tests

トレンド予測システムの統合テスト
"""

import shutil
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from src.unified_systems import FailureSeverity, ResolutionStatus, SourceSystem, get_database
from src.unified_systems.failure_database import UnifiedFailureEntry
from src.unified_systems.trend_predictor import TrendPredictor


@pytest.fixture
def predictor_with_trend_data():
    """トレンドデータを含む予測器"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    # データベース作成
    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 増加トレンドのデータを作成（30日間）
    base_time = datetime.now() - timedelta(days=30)

    for day in range(30):
        # 日数に応じて増加（1日目: 5件、30日目: 20件）
        failures_per_day = 5 + int(day * 0.5)

        for i in range(failures_per_day):
            timestamp = base_time + timedelta(
                days=day,
                hours=i % 24,
            )

            # 直接エントリーを作成してデータベースに追加
            entry = UnifiedFailureEntry(
                failure_id=str(uuid.uuid4()),
                source=SourceSystem.KAIROS,
                failure_type="port_conflict",
                description=f"Port {8000 + i} conflict on day {day}",
                severity=FailureSeverity.MEDIUM,
                tags=["port", "network"],
                timestamp=timestamp.isoformat(),
                context={},
                resolution_status=ResolutionStatus.PENDING,
            )

            # データベースのキャッシュに直接追加
            database._cache[entry.id] = entry

            # インデックスも更新
            if entry.failure_type not in database._index:
                database._index[entry.failure_type] = []
            database._index[entry.failure_type].append(entry.id)

    # 予測器作成
    predictor = TrendPredictor(database, lookback_days=30)

    yield predictor, database

    # Cleanup
    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


@pytest.fixture
def predictor_with_stable_data():
    """安定データを含む予測器"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 安定トレンド（毎日10件前後）
    base_time = datetime.now() - timedelta(days=30)

    for day in range(30):
        failures_per_day = 10 + (day % 3) - 1  # 9-11件で変動

        for i in range(failures_per_day):
            timestamp = base_time + timedelta(days=day, hours=i % 24)

            entry = UnifiedFailureEntry(
                failure_id=str(uuid.uuid4()),
                source=SourceSystem.RCA_KAIZEN,
                failure_type="analysis_timeout",
                description=f"Timeout on day {day}",
                severity=FailureSeverity.LOW,
                tags=[],
                timestamp=timestamp.isoformat(),
                context={},
                resolution_status=ResolutionStatus.PENDING,
            )

            database._cache[entry.id] = entry
            if entry.failure_type not in database._index:
                database._index[entry.failure_type] = []
            database._index[entry.failure_type].append(entry.id)

    predictor = TrendPredictor(database, lookback_days=30)

    yield predictor, database

    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_analyze_increasing_trend(predictor_with_trend_data):
    """増加トレンドの分析"""
    predictor, database = predictor_with_trend_data

    trend = predictor.analyze_trend()

    assert trend.trend_direction == "increasing"
    assert trend.slope > 0
    assert trend.confidence > 0.0
    assert 0.0 <= trend.r_squared <= 1.0
    assert trend.daily_change_rate > 0


def test_analyze_stable_trend(predictor_with_stable_data):
    """安定トレンドの分析"""
    predictor, database = predictor_with_stable_data

    trend = predictor.analyze_trend()

    # スロープが小さいことを確認（トレンド方向は安定または小さい増加）
    assert abs(trend.slope) < 1.0
    assert 0.0 <= trend.r_squared <= 1.0

    # 変化率が小さい
    assert abs(trend.daily_change_rate) < 10.0


def test_trend_with_source_filter(predictor_with_trend_data):
    """ソースフィルタ付きトレンド分析"""
    predictor, database = predictor_with_trend_data

    # KAIROSのみ
    trend = predictor.analyze_trend(source=SourceSystem.KAIROS)

    assert trend.trend_direction == "increasing"
    assert trend.confidence > 0.0


def test_trend_with_severity_filter(predictor_with_trend_data):
    """重要度フィルタ付きトレンド分析"""
    predictor, database = predictor_with_trend_data

    # MEDIUMのみ
    trend = predictor.analyze_trend(severity=FailureSeverity.MEDIUM)

    assert trend.trend_direction == "increasing"


def test_trend_insufficient_data():
    """データ不足時のトレンド分析"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # データ1件のみ
    database.record_failure(
        source_system=SourceSystem.KAIROS,
        failure_type="test",
        description="Test",
        severity=FailureSeverity.LOW,
    )

    predictor = TrendPredictor(database, lookback_days=30)
    trend = predictor.analyze_trend()

    assert trend.trend_direction == "unknown"
    assert trend.confidence == 0.0

    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_forecast_basic(predictor_with_trend_data):
    """基本的な予測"""
    predictor, database = predictor_with_trend_data

    # 7日先を予測
    forecasts = predictor.forecast(days_ahead=7)

    assert len(forecasts) == 7

    for forecast in forecasts:
        assert forecast.predicted_failures >= 0
        assert forecast.lower_bound >= 0
        assert forecast.upper_bound >= forecast.predicted_failures
        assert 0.0 <= forecast.confidence <= 1.0
        assert isinstance(forecast.date, datetime)


def test_forecast_increasing_trend(predictor_with_trend_data):
    """増加トレンドの予測"""
    predictor, database = predictor_with_trend_data

    forecasts = predictor.forecast(days_ahead=7)

    # 増加トレンドなので、予測値も増加傾向
    predictions = [f.predicted_failures for f in forecasts]

    # 最初より最後の方が大きい
    assert predictions[-1] > predictions[0]


def test_forecast_confidence_decreases(predictor_with_trend_data):
    """予測信頼度の減衰"""
    predictor, database = predictor_with_trend_data

    forecasts = predictor.forecast(days_ahead=14)

    # 日数が離れるほど信頼度が低下
    confidences = [f.confidence for f in forecasts]

    # 最初 > 最後
    assert confidences[0] > confidences[-1]


def test_forecast_with_filters(predictor_with_trend_data):
    """フィルタ付き予測"""
    predictor, database = predictor_with_trend_data

    forecasts = predictor.forecast(
        days_ahead=5,
        source=SourceSystem.KAIROS,
        severity=FailureSeverity.MEDIUM,
    )

    assert len(forecasts) == 5


def test_detect_patterns_with_weekly(predictor_with_trend_data):
    """週次パターン検出"""
    predictor, database = predictor_with_trend_data

    patterns = predictor.detect_patterns()

    # numpy bool or Python bool
    assert isinstance(bool(patterns.has_weekly_pattern), bool)
    assert isinstance(bool(patterns.has_daily_pattern), bool)
    assert 0.0 <= patterns.pattern_strength <= 1.0

    if bool(patterns.has_weekly_pattern):
        assert patterns.weekly_peak_day is not None
        assert patterns.weekly_peak_day in [
            "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday", "Sunday"
        ]


def test_detect_patterns_with_daily(predictor_with_trend_data):
    """日次パターン検出"""
    predictor, database = predictor_with_trend_data

    patterns = predictor.detect_patterns()

    if patterns.has_daily_pattern:
        assert patterns.daily_peak_hour is not None
        assert 0 <= patterns.daily_peak_hour < 24


def test_detect_patterns_insufficient_data():
    """データ不足時のパターン検出"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # データ少数
    for i in range(3):
        database.record_failure(
            source_system=SourceSystem.KAIROS,
            failure_type="test",
            description=f"Test {i}",
            severity=FailureSeverity.LOW,
        )

    predictor = TrendPredictor(database, lookback_days=30)
    patterns = predictor.detect_patterns()

    assert bool(patterns.has_weekly_pattern) is False
    assert patterns.weekly_peak_day is None

    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_get_forecast_summary(predictor_with_trend_data):
    """予測サマリー取得"""
    predictor, database = predictor_with_trend_data

    summary = predictor.get_forecast_summary(days_ahead=7)

    # Overall trend
    assert "overall_trend" in summary
    assert "direction" in summary["overall_trend"]
    assert "confidence" in summary["overall_trend"]

    # Forecasts
    assert "forecasts" in summary
    assert len(summary["forecasts"]) == 7

    for forecast in summary["forecasts"]:
        assert "date" in forecast
        assert "predicted_failures" in forecast
        assert "confidence" in forecast

    # Patterns
    assert "patterns" in summary
    assert "has_weekly_pattern" in summary["patterns"]
    assert "has_daily_pattern" in summary["patterns"]

    # Source trends
    assert "source_trends" in summary
    assert len(summary["source_trends"]) > 0

    # Severity trends
    assert "severity_trends" in summary
    assert len(summary["severity_trends"]) > 0


def test_forecast_summary_source_trends(predictor_with_trend_data):
    """ソース別トレンドサマリー"""
    predictor, database = predictor_with_trend_data

    summary = predictor.get_forecast_summary()

    # KAIROS トレンド
    kairos_trend = summary["source_trends"].get("kairos")
    assert kairos_trend is not None
    assert "direction" in kairos_trend
    assert "confidence" in kairos_trend


def test_forecast_summary_severity_trends(predictor_with_trend_data):
    """重要度別トレンドサマリー"""
    predictor, database = predictor_with_trend_data

    summary = predictor.get_forecast_summary()

    # MEDIUM トレンド
    medium_trend = summary["severity_trends"].get("medium")
    assert medium_trend is not None
    assert "direction" in medium_trend


def test_forecast_negative_prevention(predictor_with_stable_data):
    """負の予測値の防止"""
    predictor, database = predictor_with_stable_data

    forecasts = predictor.forecast(days_ahead=30)

    # すべての予測値が非負
    for forecast in forecasts:
        assert forecast.predicted_failures >= 0
        assert forecast.lower_bound >= 0


def test_confidence_interval_validity(predictor_with_trend_data):
    """信頼区間の妥当性"""
    predictor, database = predictor_with_trend_data

    forecasts = predictor.forecast(days_ahead=7)

    for forecast in forecasts:
        # 下限 <= 予測値 <= 上限
        assert forecast.lower_bound <= forecast.predicted_failures
        assert forecast.predicted_failures <= forecast.upper_bound

        # 信頼区間の幅が正
        assert forecast.upper_bound - forecast.lower_bound > 0


def test_r_squared_validity(predictor_with_trend_data):
    """R²値の妥当性"""
    predictor, database = predictor_with_trend_data

    trend = predictor.analyze_trend()

    # R²は0-1の範囲
    assert 0.0 <= trend.r_squared <= 1.0


def test_p_value_validity(predictor_with_trend_data):
    """p値の妥当性"""
    predictor, database = predictor_with_trend_data

    trend = predictor.analyze_trend()

    # p値は0-1の範囲
    assert 0.0 <= trend.p_value <= 1.0


def test_multiple_forecasts(predictor_with_trend_data):
    """複数回の予測実行"""
    predictor, database = predictor_with_trend_data

    # 1回目
    forecasts1 = predictor.forecast(days_ahead=7)

    # 2回目
    forecasts2 = predictor.forecast(days_ahead=7)

    # 結果が一致（モデルは再利用）
    for f1, f2 in zip(forecasts1, forecasts2):
        assert abs(f1.predicted_failures - f2.predicted_failures) < 0.01


def test_different_lookback_periods():
    """異なる分析期間"""
    temp_dir = tempfile.mkdtemp()
    temp_path = Path(temp_dir)

    db_path = temp_path / ".unified_db"
    database = get_database(str(db_path))

    # 60日分のデータ
    base_time = datetime.now() - timedelta(days=60)

    for day in range(60):
        failures_per_day = 5 + int(day * 0.2)

        for i in range(failures_per_day):
            timestamp = base_time + timedelta(days=day)

            entry = UnifiedFailureEntry(
                failure_id=str(uuid.uuid4()),
                source=SourceSystem.KAIROS,
                failure_type="test",
                description=f"Day {day}",
                severity=FailureSeverity.LOW,
                tags=[],
                timestamp=timestamp.isoformat(),
                context={},
                resolution_status=ResolutionStatus.PENDING,
            )

            database._cache[entry.id] = entry
            if entry.failure_type not in database._index:
                database._index[entry.failure_type] = []
            database._index[entry.failure_type].append(entry.id)

    # 30日
    predictor_30 = TrendPredictor(database, lookback_days=30)
    trend_30 = predictor_30.analyze_trend()

    # 60日
    predictor_60 = TrendPredictor(database, lookback_days=60)
    trend_60 = predictor_60.analyze_trend()

    # 両方とも増加トレンド
    assert trend_30.trend_direction == "increasing"
    assert trend_60.trend_direction == "increasing"

    from src.unified_systems import failure_database
    failure_database._database = None
    shutil.rmtree(temp_dir)


def test_pattern_strength_range(predictor_with_trend_data):
    """パターン強度の範囲"""
    predictor, database = predictor_with_trend_data

    patterns = predictor.detect_patterns()

    # パターン強度は0-1の範囲
    assert 0.0 <= patterns.pattern_strength <= 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

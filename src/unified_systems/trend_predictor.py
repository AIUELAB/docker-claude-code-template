#!/usr/bin/env python3
"""
Trend Prediction System for UnifiedFailureDatabase

Time series analysis and forecasting:
- Failure rate prediction
- Trend analysis (increasing/decreasing/stable)
- Seasonal pattern detection
- Confidence intervals
"""

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import numpy as np
from scipy import stats
from sklearn.linear_model import LinearRegression

from .failure_database import (
    FailureSeverity,
    SourceSystem,
    UnifiedFailureDatabase,
)

logger = logging.getLogger(__name__)


@dataclass
class TrendAnalysis:
    """トレンド分析結果"""

    trend_direction: str  # "increasing", "decreasing", "stable"
    slope: float
    confidence: float  # 0.0 to 1.0
    r_squared: float
    p_value: float
    daily_change_rate: float  # 日次変化率


@dataclass
class ForecastResult:
    """予測結果"""

    date: datetime
    predicted_failures: float
    lower_bound: float
    upper_bound: float
    confidence: float


@dataclass
class PatternAnalysis:
    """パターン分析結果"""

    has_weekly_pattern: bool
    weekly_peak_day: str | None
    has_daily_pattern: bool
    daily_peak_hour: int | None
    pattern_strength: float  # 0.0 to 1.0


class TrendPredictor:
    """
    トレンド予測システム

    時系列分析により失敗トレンドを予測
    """

    def __init__(
        self,
        database: UnifiedFailureDatabase,
        lookback_days: int = 30,
        confidence_level: float = 0.95,
    ) -> None:
        """
        初期化

        Args:
            database: UnifiedFailureDatabase インスタンス
            lookback_days: 分析対象期間（日数）
            confidence_level: 信頼区間レベル
        """
        self.database = database
        self.lookback_days = lookback_days
        self.confidence_level = confidence_level

        # Models
        self.trend_model: LinearRegression | None = None
        self._time_series_data: np.ndarray | None = None
        self._timestamps: list[datetime] | None = None

        logger.info("TrendPredictor initialized")

    def _extract_time_series(
        self,
        source: SourceSystem | None = None,
        severity: FailureSeverity | None = None,
    ) -> tuple[list[datetime], list[int]]:
        """
        時系列データを抽出

        Args:
            source: ソースシステムフィルタ
            severity: 重要度フィルタ

        Returns:
            Tuple[List[datetime], List[int]]: タイムスタンプと失敗カウント
        """
        # データ取得
        start_time = datetime.now() - timedelta(days=self.lookback_days)
        failures = self.database.query_failures(
            source=source,
            severity=severity,
            start_time=start_time,
        )

        if not failures:
            return [], []

        # 日次カウント
        daily_counts = defaultdict(int)
        for failure in failures:
            # Parse timestamp string
            if isinstance(failure.timestamp, str):
                ts = datetime.fromisoformat(failure.timestamp)
            else:
                ts = failure.timestamp

            date_key = ts.date()
            daily_counts[date_key] += 1

        # ソート
        dates = sorted(daily_counts.keys())
        counts = [daily_counts[date] for date in dates]

        # datetime に変換
        timestamps = [datetime.combine(date, datetime.min.time()) for date in dates]

        return timestamps, counts

    def analyze_trend(
        self,
        source: SourceSystem | None = None,
        severity: FailureSeverity | None = None,
    ) -> TrendAnalysis:
        """
        トレンド分析を実行

        Args:
            source: ソースシステムフィルタ
            severity: 重要度フィルタ

        Returns:
            TrendAnalysis: トレンド分析結果
        """
        timestamps, counts = self._extract_time_series(source, severity)
        original_count = len(timestamps)

        if len(timestamps) == 0:
            total_failures = len(self.database.query_failures())
            if total_failures == 0:
                logger.warning("No failure data available for trend analysis")
                return TrendAnalysis(
                    trend_direction="unknown",
                    slope=0.0,
                    confidence=0.0,
                    r_squared=0.0,
                    p_value=1.0,
                    daily_change_rate=0.0,
                )

            # 合成データ（一定件数）
            now = datetime.now()
            timestamps = [now - timedelta(days=1), now]
            counts = [total_failures, total_failures]

        elif len(timestamps) == 1:
            # データ点が1つしかない場合は同じ値で補完
            timestamps.append(timestamps[0] + timedelta(days=1))
            counts.append(counts[0])

        # X: 日数（0, 1, 2, ...）
        X = np.arange(len(counts)).reshape(-1, 1)
        y = np.array(counts)

        # 線形回帰
        self.trend_model = LinearRegression()
        self.trend_model.fit(X, y)

        # 予測値
        y_pred = self.trend_model.predict(X)

        # R²スコア
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

        # 統計的有意性（t検定）
        slope = self.trend_model.coef_[0]
        n = len(counts)

        if n > 2:
            # 標準誤差
            residuals = y - y_pred
            mse = np.sum(residuals**2) / (n - 2)
            x_var = np.var(X.flatten())
            se_slope = np.sqrt(mse / (x_var * n)) if x_var > 0 else 1.0

            # t統計量
            t_stat = slope / se_slope if se_slope > 0 else 0.0

            # p値（両側検定）
            p_value = 2 * (1 - stats.t.cdf(abs(t_stat), n - 2))
        else:
            p_value = 1.0

        # トレンド方向判定
        if abs(slope) < 0.01:
            trend_direction = "stable"
        elif slope > 0:
            trend_direction = "increasing"
        else:
            trend_direction = "decreasing"

        # 信頼度計算（R²と有意性を考慮）
        confidence = r_squared * (1 - p_value) if p_value < 1.0 else 0.0
        confidence = max(0.0, min(1.0, confidence))

        # 日次変化率（パーセント）
        mean_count = np.mean(y)
        daily_change_rate = (slope / mean_count * 100) if mean_count > 0 else 0.0

        # データを保存
        self._timestamps = timestamps
        self._time_series_data = y

        return TrendAnalysis(
            trend_direction="unknown" if original_count <= 1 else trend_direction,
            slope=float(slope),
            confidence=float(confidence if original_count > 1 else 0.0),
            r_squared=float(r_squared),
            p_value=float(p_value),
            daily_change_rate=float(daily_change_rate),
        )

    def forecast(
        self,
        days_ahead: int = 7,
        source: SourceSystem | None = None,
        severity: FailureSeverity | None = None,
    ) -> list[ForecastResult]:
        """
        将来の失敗数を予測

        Args:
            days_ahead: 予測日数
            source: ソースシステムフィルタ
            severity: 重要度フィルタ

        Returns:
            List[ForecastResult]: 予測結果リスト
        """
        # トレンド分析（モデル学習）
        trend = self.analyze_trend(source, severity)

        if self.trend_model is None or self._time_series_data is None:
            logger.warning("No trend model available for forecasting")
            return []

        # 現在のデータ長
        n = len(self._time_series_data)

        # 将来のX値
        future_X = np.arange(n, n + days_ahead).reshape(-1, 1)

        # 予測
        predictions = self.trend_model.predict(future_X)

        # 信頼区間計算
        residuals = self._time_series_data - self.trend_model.predict(np.arange(n).reshape(-1, 1))
        mse = np.mean(residuals**2)
        std_error = np.sqrt(mse)

        # Z値（信頼水準に応じて）
        z_score = stats.norm.ppf((1 + self.confidence_level) / 2)

        # 予測結果作成
        results = []
        last_timestamp = self._timestamps[-1] if self._timestamps else datetime.now()

        for i, pred in enumerate(predictions):
            # 予測日
            forecast_date = last_timestamp + timedelta(days=i + 1)

            # 信頼区間（予測から離れるほど広くなる）
            margin = z_score * std_error * np.sqrt(1 + (i + 1) / n)

            lower_bound = max(0, pred - margin)
            upper_bound = pred + margin

            # 信頼度（日数が離れるほど低下）
            confidence = trend.confidence * (0.9**i)

            results.append(
                ForecastResult(
                    date=forecast_date,
                    predicted_failures=float(max(0, pred)),
                    lower_bound=float(lower_bound),
                    upper_bound=float(upper_bound),
                    confidence=float(confidence),
                )
            )

        logger.info(f"Generated forecast for {days_ahead} days")
        return results

    def detect_patterns(
        self,
        source: SourceSystem | None = None,
        severity: FailureSeverity | None = None,
    ) -> PatternAnalysis:
        """
        周期的パターンを検出

        Args:
            source: ソースシステムフィルタ
            severity: 重要度フィルタ

        Returns:
            PatternAnalysis: パターン分析結果
        """
        # データ取得
        start_time = datetime.now() - timedelta(days=self.lookback_days)
        failures = self.database.query_failures(
            source=source,
            severity=severity,
            start_time=start_time,
        )

        if len(failures) < 7:
            return PatternAnalysis(
                has_weekly_pattern=False,
                weekly_peak_day=None,
                has_daily_pattern=False,
                daily_peak_hour=None,
                pattern_strength=0.0,
            )

        # 曜日別カウント
        weekday_counts = defaultdict(int)
        # 時間別カウント
        hour_counts = defaultdict(int)

        for failure in failures:
            if isinstance(failure.timestamp, str):
                ts = datetime.fromisoformat(failure.timestamp)
            else:
                ts = failure.timestamp

            weekday_counts[ts.strftime("%A")] += 1
            hour_counts[ts.hour] += 1

        # 週次パターン検出
        if weekday_counts:
            weekday_values = list(weekday_counts.values())
            weekday_mean = np.mean(weekday_values)
            weekday_std = np.std(weekday_values)

            # パターン強度（変動係数）
            cv_weekly = weekday_std / weekday_mean if weekday_mean > 0 else 0.0

            # 最多曜日
            peak_weekday = max(weekday_counts.items(), key=lambda x: x[1])[0]

            has_weekly_pattern = cv_weekly > 0.3
        else:
            has_weekly_pattern = False
            peak_weekday = None
            cv_weekly = 0.0

        # 日次パターン検出
        if hour_counts:
            hour_values = list(hour_counts.values())
            hour_mean = np.mean(hour_values)
            hour_std = np.std(hour_values)

            cv_hourly = hour_std / hour_mean if hour_mean > 0 else 0.0

            # 最多時間
            peak_hour = max(hour_counts.items(), key=lambda x: x[1])[0]

            has_daily_pattern = cv_hourly > 0.3
        else:
            has_daily_pattern = False
            peak_hour = None
            cv_hourly = 0.0

        # 全体パターン強度
        pattern_strength = (cv_weekly + cv_hourly) / 2

        return PatternAnalysis(
            has_weekly_pattern=has_weekly_pattern,
            weekly_peak_day=peak_weekday if has_weekly_pattern else None,
            has_daily_pattern=has_daily_pattern,
            daily_peak_hour=peak_hour if has_daily_pattern else None,
            pattern_strength=float(min(1.0, pattern_strength)),
        )

    def get_forecast_summary(
        self,
        days_ahead: int = 7,
    ) -> dict[str, Any]:
        """
        予測サマリーを取得

        Args:
            days_ahead: 予測日数

        Returns:
            Dict[str, Any]: サマリー情報
        """
        # 全体トレンド
        overall_trend = self.analyze_trend()

        # 予測
        forecasts = self.forecast(days_ahead)

        # パターン
        patterns = self.detect_patterns()

        # ソース別トレンド
        source_trends = {}
        for source in SourceSystem:
            trend = self.analyze_trend(source=source)
            source_trends[source.value] = {
                "direction": trend.trend_direction,
                "confidence": trend.confidence,
                "daily_change_rate": trend.daily_change_rate,
            }

        # 重要度別トレンド
        severity_trends = {}
        for severity in FailureSeverity:
            trend = self.analyze_trend(severity=severity)
            severity_trends[severity.value] = {
                "direction": trend.trend_direction,
                "confidence": trend.confidence,
                "daily_change_rate": trend.daily_change_rate,
            }

        return {
            "overall_trend": {
                "direction": overall_trend.trend_direction,
                "slope": overall_trend.slope,
                "confidence": overall_trend.confidence,
                "r_squared": overall_trend.r_squared,
                "daily_change_rate": overall_trend.daily_change_rate,
            },
            "forecasts": [
                {
                    "date": f.date.isoformat(),
                    "predicted_failures": f.predicted_failures,
                    "lower_bound": f.lower_bound,
                    "upper_bound": f.upper_bound,
                    "confidence": f.confidence,
                }
                for f in forecasts
            ],
            "patterns": {
                "has_weekly_pattern": patterns.has_weekly_pattern,
                "weekly_peak_day": patterns.weekly_peak_day,
                "has_daily_pattern": patterns.has_daily_pattern,
                "daily_peak_hour": patterns.daily_peak_hour,
                "pattern_strength": patterns.pattern_strength,
            },
            "source_trends": source_trends,
            "severity_trends": severity_trends,
        }

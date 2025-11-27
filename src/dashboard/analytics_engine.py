#!/usr/bin/env python3
"""
分析エンジンモジュール - Analytics Engine Module
アラートトレンド分析、レポート生成、異常パターン検出
"""

import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    """
    高度な分析エンジン

    機能:
    - アラートトレンド分析
    - 週次/月次レポート生成
    - 異常パターン検出
    - 推奨事項の生成
    - Phase 15: Webhook配信時系列分析・比較分析
    """

    def __init__(self, cache_dir: Path, delivery_logger=None):
        self.cache_dir = cache_dir
        self.reports_dir = cache_dir / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.delivery_logger = delivery_logger  # Phase 15: 配信ロガー統合

    def analyze_alert_trends(
        self,
        alerts: List[Dict],
        period_hours: int = 24,
        interval_minutes: int = 60
    ) -> Dict:
        """
        アラートトレンドを分析

        Args:
            alerts: アラートリスト
            period_hours: 分析期間（時間）
            interval_minutes: 集計間隔（分）

        Returns:
            トレンド分析結果
        """
        try:
            if not alerts:
                return {
                    "success": False,
                    "message": "No alerts to analyze"
                }

            # 時間範囲でフィルタ
            cutoff_time = datetime.now() - timedelta(hours=period_hours)
            filtered_alerts = [
                a for a in alerts
                if datetime.fromisoformat(a.get("timestamp", "")) >= cutoff_time
            ]

            if not filtered_alerts:
                return {
                    "success": False,
                    "message": f"No alerts in the last {period_hours} hours"
                }

            # 時間軸を作成
            time_slots = []
            labels = []
            current_time = cutoff_time

            while current_time <= datetime.now():
                time_slots.append(current_time)
                labels.append(current_time.strftime("%H:%M"))
                current_time += timedelta(minutes=interval_minutes)

            # 時間スロットごとにアラートを集計
            total_counts = [0] * len(time_slots)
            severity_counts = {
                "critical": [0] * len(time_slots),
                "warning": [0] * len(time_slots),
                "info": [0] * len(time_slots)
            }
            type_counts = defaultdict(lambda: [0] * len(time_slots))

            for alert in filtered_alerts:
                alert_time = datetime.fromisoformat(alert.get("timestamp", ""))
                severity = alert.get("severity", "info")
                alert_type = alert.get("type", "unknown")

                # どの時間スロットに属するか
                for i, slot_time in enumerate(time_slots[:-1]):
                    next_slot_time = time_slots[i + 1] if i + 1 < len(time_slots) else datetime.now()
                    if slot_time <= alert_time < next_slot_time:
                        total_counts[i] += 1
                        if severity in severity_counts:
                            severity_counts[severity][i] += 1
                        type_counts[alert_type][i] += 1
                        break

            # ピーク時間帯を検出
            max_count = max(total_counts)
            peak_indices = [i for i, count in enumerate(total_counts) if count == max_count]
            peak_times = [labels[i] for i in peak_indices]

            # トレンド方向を計算（線形回帰の傾き）
            if len(total_counts) > 1:
                x = np.arange(len(total_counts))
                y = np.array(total_counts)
                slope = np.polyfit(x, y, 1)[0]

                if slope > 0.1:
                    trend_direction = "increasing"
                elif slope < -0.1:
                    trend_direction = "decreasing"
                else:
                    trend_direction = "stable"
            else:
                trend_direction = "stable"

            return {
                "success": True,
                "period_hours": period_hours,
                "interval_minutes": interval_minutes,
                "total_alerts": len(filtered_alerts),
                "labels": labels,
                "total_counts": total_counts,
                "severity_counts": severity_counts,
                "type_counts": dict(type_counts),
                "peak_times": peak_times,
                "peak_count": max_count,
                "trend_direction": trend_direction
            }

        except Exception as e:
            logger.error(f"Failed to analyze alert trends: {e}")
            return {
                "success": False,
                "message": str(e)
            }

    def detect_anomaly_patterns(self, alerts: List[Dict], hours: int = 24) -> Dict:
        """
        異常パターンを検出

        Args:
            alerts: アラートリスト
            hours: 分析期間（時間）

        Returns:
            検出されたパターン
        """
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            filtered_alerts = [
                a for a in alerts
                if datetime.fromisoformat(a.get("timestamp", "")) >= cutoff_time
            ]

            if not filtered_alerts:
                return {
                    "success": False,
                    "message": "No alerts to analyze"
                }

            # 時間帯別の分布を分析（0-23時）
            hourly_distribution = [0] * 24
            for alert in filtered_alerts:
                alert_time = datetime.fromisoformat(alert.get("timestamp", ""))
                hour = alert_time.hour
                hourly_distribution[hour] += 1

            # 平均と標準偏差を計算
            mean_count = np.mean(hourly_distribution)
            std_count = np.std(hourly_distribution)

            # 異常な時間帯を検出（平均 + 2σ以上）
            anomalous_hours = []
            for hour, count in enumerate(hourly_distribution):
                if count > mean_count + 2 * std_count:
                    anomalous_hours.append({
                        "hour": hour,
                        "count": count,
                        "deviation": (count - mean_count) / std_count if std_count > 0 else 0
                    })

            # 繰り返し発生するアラートを検出
            message_counter = Counter(a.get("message", "") for a in filtered_alerts)
            recurring_alerts = [
                {"message": msg, "count": count}
                for msg, count in message_counter.most_common(5)
                if count >= 3  # 3回以上発生
            ]

            # アラート種類と深刻度の相関
            type_severity_correlation = defaultdict(lambda: defaultdict(int))
            for alert in filtered_alerts:
                alert_type = alert.get("type", "unknown")
                severity = alert.get("severity", "info")
                type_severity_correlation[alert_type][severity] += 1

            return {
                "success": True,
                "hourly_distribution": hourly_distribution,
                "anomalous_hours": anomalous_hours,
                "recurring_alerts": recurring_alerts,
                "type_severity_correlation": dict(type_severity_correlation),
                "analysis_period_hours": hours
            }

        except Exception as e:
            logger.error(f"Failed to detect anomaly patterns: {e}")
            return {
                "success": False,
                "message": str(e)
            }

    def generate_report(
        self,
        alerts: List[Dict],
        metrics_history: List[Dict],
        report_type: str = "weekly"
    ) -> Dict:
        """
        レポートを生成

        Args:
            alerts: アラートリスト
            metrics_history: メトリクス履歴
            report_type: レポートタイプ（weekly/monthly）

        Returns:
            生成されたレポート情報
        """
        try:
            # 期間を決定
            if report_type == "weekly":
                period_days = 7
                period_name = "週次"
            elif report_type == "monthly":
                period_days = 30
                period_name = "月次"
            else:
                period_days = 7
                period_name = "週次"

            cutoff_time = datetime.now() - timedelta(days=period_days)

            # アラートをフィルタ
            filtered_alerts = [
                a for a in alerts
                if datetime.fromisoformat(a.get("timestamp", "")) >= cutoff_time
            ]

            # 統計を計算
            total_alerts = len(filtered_alerts)

            severity_stats = Counter(a.get("severity", "info") for a in filtered_alerts)
            type_stats = Counter(a.get("type", "unknown") for a in filtered_alerts)

            # メトリクス統計
            filtered_metrics = [
                m for m in metrics_history
                if datetime.fromisoformat(m.get("timestamp", "")) >= cutoff_time
            ]

            if filtered_metrics:
                cpu_values = [m.get("cpu", 0) for m in filtered_metrics]
                memory_values = [m.get("memory", 0) for m in filtered_metrics]
                disk_values = [m.get("disk", 0) for m in filtered_metrics]

                metrics_stats = {
                    "cpu": {
                        "avg": float(np.mean(cpu_values)),
                        "max": float(np.max(cpu_values)),
                        "min": float(np.min(cpu_values))
                    },
                    "memory": {
                        "avg": float(np.mean(memory_values)),
                        "max": float(np.max(memory_values)),
                        "min": float(np.min(memory_values))
                    },
                    "disk": {
                        "avg": float(np.mean(disk_values)),
                        "max": float(np.max(disk_values)),
                        "min": float(np.min(disk_values))
                    }
                }
            else:
                metrics_stats = {}

            # 推奨事項を生成
            recommendations = self._generate_recommendations(
                severity_stats,
                type_stats,
                metrics_stats
            )

            # レポートデータを構築
            report_data = {
                "report_type": report_type,
                "period_days": period_days,
                "period_name": period_name,
                "generated_at": datetime.now().isoformat(),
                "start_date": cutoff_time.isoformat(),
                "end_date": datetime.now().isoformat(),
                "summary": {
                    "total_alerts": total_alerts,
                    "severity_breakdown": dict(severity_stats),
                    "type_breakdown": dict(type_stats)
                },
                "metrics_stats": metrics_stats,
                "recommendations": recommendations
            }

            # ファイルに保存
            report_filename = f"{report_type}_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            report_path = self.reports_dir / report_filename

            with open(report_path, 'w') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)

            # Markdownレポートも生成
            markdown_content = self._generate_markdown_report(report_data)
            markdown_filename = report_filename.replace('.json', '.md')
            markdown_path = self.reports_dir / markdown_filename

            with open(markdown_path, 'w') as f:
                f.write(markdown_content)

            logger.info(f"✅ Report generated: {report_filename}")

            return {
                "success": True,
                "report_path": str(report_path),
                "markdown_path": str(markdown_path),
                "report_data": report_data
            }

        except Exception as e:
            logger.error(f"Failed to generate report: {e}")
            return {
                "success": False,
                "message": str(e)
            }

    def _generate_recommendations(
        self,
        severity_stats: Counter,
        type_stats: Counter,
        metrics_stats: Dict
    ) -> List[str]:
        """推奨事項を生成"""
        recommendations = []

        # Critical アラートが多い場合
        if severity_stats.get("critical", 0) > 5:
            recommendations.append(
                f"⚠️ Critical アラートが {severity_stats['critical']} 件発生しています。"
                "システムの健全性を確認してください。"
            )

        # 異常検知アラートが多い場合
        if type_stats.get("anomaly_detection", 0) > 10:
            recommendations.append(
                f"🔍 異常検知アラートが {type_stats['anomaly_detection']} 件発生しています。"
                "ベースライン閾値の見直しを検討してください。"
            )

        # CPU平均が高い場合
        if metrics_stats.get("cpu", {}).get("avg", 0) > 70:
            recommendations.append(
                f"⚡ CPU平均使用率が {metrics_stats['cpu']['avg']:.1f}% です。"
                "パフォーマンス最適化を検討してください。"
            )

        # メモリ平均が高い場合
        if metrics_stats.get("memory", {}).get("avg", 0) > 80:
            recommendations.append(
                f"💾 メモリ平均使用率が {metrics_stats['memory']['avg']:.1f}% です。"
                "メモリリークの確認またはリソース増強を検討してください。"
            )

        # ディスク平均が高い場合
        if metrics_stats.get("disk", {}).get("avg", 0) > 85:
            recommendations.append(
                f"💿 ディスク平均使用率が {metrics_stats['disk']['avg']:.1f}% です。"
                "ディスク容量の拡張を検討してください。"
            )

        # 推奨事項がない場合
        if not recommendations:
            recommendations.append("✅ システムは正常に稼働しています。")

        return recommendations

    def _generate_markdown_report(self, report_data: Dict) -> str:
        """Markdownレポートを生成"""
        md = f"""# {report_data['period_name']}レポート

**生成日時**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**対象期間**: {datetime.fromisoformat(report_data['start_date']).strftime('%Y-%m-%d')} 〜 {datetime.fromisoformat(report_data['end_date']).strftime('%Y-%m-%d')}

---

## 📊 サマリー

- **総アラート数**: {report_data['summary']['total_alerts']} 件

### 深刻度別
"""
        for severity, count in report_data['summary']['severity_breakdown'].items():
            md += f"- **{severity.upper()}**: {count} 件\n"

        md += "\n### 種類別\n"
        for alert_type, count in report_data['summary']['type_breakdown'].items():
            md += f"- **{alert_type}**: {count} 件\n"

        if report_data['metrics_stats']:
            md += "\n---\n\n## 📈 メトリクス統計\n\n"
            for metric, stats in report_data['metrics_stats'].items():
                md += f"### {metric.upper()}\n"
                md += f"- 平均: {stats['avg']:.1f}%\n"
                md += f"- 最大: {stats['max']:.1f}%\n"
                md += f"- 最小: {stats['min']:.1f}%\n\n"

        md += "---\n\n## 💡 推奨事項\n\n"
        for i, rec in enumerate(report_data['recommendations'], 1):
            md += f"{i}. {rec}\n"

        md += "\n---\n\n**このレポートは自動生成されました。**\n"

        return md

    def get_recent_reports(self, limit: int = 10) -> List[Dict]:
        """最近のレポート一覧を取得"""
        try:
            report_files = sorted(
                self.reports_dir.glob("*.json"),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )[:limit]

            reports = []
            for report_file in report_files:
                with open(report_file, 'r') as f:
                    report_data = json.load(f)
                    reports.append({
                        "filename": report_file.name,
                        "path": str(report_file),
                        "generated_at": report_data.get("generated_at"),
                        "report_type": report_data.get("report_type"),
                        "total_alerts": report_data.get("summary", {}).get("total_alerts", 0)
                    })

            return reports

        except Exception as e:
            logger.error(f"Failed to get recent reports: {e}")
            return []

    # ============================================
    # Phase 15: Webhook配信時系列分析機能
    # ============================================

    def get_delivery_timeseries(
        self,
        interval: str = "1h",  # 1h, 6h, 1d
        hours: int = 24
    ) -> Dict:
        """
        配信の時系列データを取得

        Args:
            interval: データポイントの間隔（1h=1時間, 6h=6時間, 1d=1日）
            hours: 取得する時間範囲（時間）

        Returns:
            時系列データ（data_points配列）
        """
        try:
            if not self.delivery_logger:
                return {"success": False, "error": "Delivery logger not configured"}

            # 間隔を秒数に変換
            interval_seconds = self._parse_interval(interval)

            # 配信履歴を取得
            deliveries = self.delivery_logger.get_delivery_history(
                limit=10000,  # 大量取得
                hours=hours
            )

            # 時系列データポイントを生成
            data_points = self._aggregate_delivery_timeseries(
                deliveries,
                interval_seconds,
                hours
            )

            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)

            return {
                "success": True,
                "interval": interval,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "data_points": data_points,
                "total_points": len(data_points)
            }

        except Exception as e:
            logger.error(f"Failed to get delivery timeseries: {e}")
            return {
                "success": False,
                "error": str(e),
                "data_points": []
            }

    def _parse_interval(self, interval: str) -> int:
        """間隔文字列を秒数に変換"""
        interval_map = {
            "1h": 3600,      # 1時間
            "6h": 21600,     # 6時間
            "1d": 86400      # 1日
        }
        return interval_map.get(interval, 3600)

    def _aggregate_delivery_timeseries(
        self,
        deliveries: List[Dict],
        interval_seconds: int,
        hours: int
    ) -> List[Dict]:
        """
        配信データを時系列に集計

        Args:
            deliveries: 配信履歴リスト
            interval_seconds: 集計間隔（秒）
            hours: 時間範囲

        Returns:
            時系列データポイント配列
        """
        # バケットを作成（時刻→配信リストのマッピング）
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)

        # バケットの数を計算
        total_seconds = hours * 3600
        num_buckets = int(total_seconds / interval_seconds)

        # 各バケットの開始時刻を計算
        buckets = {}
        for i in range(num_buckets):
            bucket_time = start_time + timedelta(seconds=i * interval_seconds)
            bucket_key = bucket_time.replace(second=0, microsecond=0)
            buckets[bucket_key] = []

        # 配信を適切なバケットに振り分け
        for delivery in deliveries:
            delivery_time = datetime.fromisoformat(delivery['timestamp'])

            # 配信が属するバケットを探す
            for bucket_time in buckets.keys():
                bucket_end = bucket_time + timedelta(seconds=interval_seconds)
                if bucket_time <= delivery_time < bucket_end:
                    buckets[bucket_time].append(delivery)
                    break

        # 各バケットを集計
        data_points = []
        for bucket_time in sorted(buckets.keys()):
            bucket_deliveries = buckets[bucket_time]
            data_point = self._aggregate_delivery_bucket(bucket_time, bucket_deliveries)
            data_points.append(data_point)

        return data_points

    def _aggregate_delivery_bucket(
        self,
        timestamp: datetime,
        deliveries: List[Dict]
    ) -> Dict:
        """
        単一バケットの配信データを集計

        Args:
            timestamp: バケットのタイムスタンプ
            deliveries: このバケット内の配信リスト

        Returns:
            集計されたデータポイント
        """
        import statistics

        total = len(deliveries)
        successful = sum(1 for d in deliveries if d.get('success', False))
        failed = total - successful

        # レスポンスタイムの統計
        response_times = [
            d['response_time_ms']
            for d in deliveries
            if d.get('response_time_ms') is not None
        ]

        if response_times:
            avg_response_time = statistics.mean(response_times)
            sorted_times = sorted(response_times)
            p50 = self._percentile(sorted_times, 50)
            p95 = self._percentile(sorted_times, 95)
            p99 = self._percentile(sorted_times, 99)
        else:
            avg_response_time = 0
            p50 = 0
            p95 = 0
            p99 = 0

        # エラー内訳
        error_breakdown = defaultdict(int)
        for delivery in deliveries:
            if not delivery.get('success', False):
                error_type = delivery.get('error_type', 'unknown_error')
                error_breakdown[error_type] += 1

        # 成功率計算
        success_rate = round((successful / total * 100), 2) if total > 0 else 0.0

        return {
            "timestamp": timestamp.isoformat(),
            "total_deliveries": total,
            "successful": successful,
            "failed": failed,
            "success_rate": success_rate,
            "avg_response_time_ms": round(avg_response_time, 2),
            "p50_response_time_ms": round(p50, 2),
            "p95_response_time_ms": round(p95, 2),
            "p99_response_time_ms": round(p99, 2),
            "error_breakdown": dict(error_breakdown)
        }

    def _percentile(self, sorted_list: List[float], percentile: int) -> float:
        """パーセンタイルを計算"""
        if not sorted_list:
            return 0.0

        index = int(len(sorted_list) * percentile / 100)
        index = min(index, len(sorted_list) - 1)
        return sorted_list[index]

    def get_delivery_comparison(self, hours: int = 24) -> Dict:
        """
        配信の比較分析データを取得

        Args:
            hours: 分析期間（時間）

        Returns:
            ルール別・プロバイダー別の比較データ
        """
        try:
            if not self.delivery_logger:
                return {"success": False, "error": "Delivery logger not configured"}

            # 配信履歴を取得
            deliveries = self.delivery_logger.get_delivery_history(
                limit=10000,
                hours=hours
            )

            # ルール別集計
            rule_stats = self._aggregate_by_rule(deliveries)

            # プロバイダー別集計
            provider_stats = self._aggregate_by_provider(deliveries)

            # テンプレート別集計
            template_stats = self._aggregate_by_template(deliveries)

            return {
                "success": True,
                "hours": hours,
                "rule_comparison": rule_stats,
                "provider_comparison": provider_stats,
                "template_comparison": template_stats
            }

        except Exception as e:
            logger.error(f"Failed to get delivery comparison: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _aggregate_by_rule(self, deliveries: List[Dict]) -> List[Dict]:
        """ルール別に集計"""
        import statistics

        rule_buckets = defaultdict(list)

        for delivery in deliveries:
            rule_id = delivery.get('rule_id', 'unknown')
            rule_buckets[rule_id].append(delivery)

        rule_stats = []
        for rule_id, rule_deliveries in rule_buckets.items():
            total = len(rule_deliveries)
            successful = sum(1 for d in rule_deliveries if d.get('success', False))
            success_rate = round((successful / total * 100), 2) if total > 0 else 0.0

            # 平均レスポンスタイム
            response_times = [
                d['response_time_ms']
                for d in rule_deliveries
                if d.get('response_time_ms') is not None
            ]
            avg_response_time = round(statistics.mean(response_times), 2) if response_times else 0.0

            # ルール名を取得（最初の配信から）
            rule_name = rule_deliveries[0].get('rule_name', rule_id) if rule_deliveries else rule_id

            rule_stats.append({
                "rule_id": rule_id,
                "rule_name": rule_name,
                "total_deliveries": total,
                "successful": successful,
                "failed": total - successful,
                "success_rate": success_rate,
                "avg_response_time_ms": avg_response_time
            })

        # 成功率の高い順にソート
        rule_stats.sort(key=lambda x: x['success_rate'], reverse=True)
        return rule_stats

    def _aggregate_by_provider(self, deliveries: List[Dict]) -> List[Dict]:
        """プロバイダー別に集計"""
        import statistics

        provider_buckets = defaultdict(list)

        for delivery in deliveries:
            provider = delivery.get('provider', 'unknown')
            provider_buckets[provider].append(delivery)

        provider_stats = []
        for provider, provider_deliveries in provider_buckets.items():
            total = len(provider_deliveries)
            successful = sum(1 for d in provider_deliveries if d.get('success', False))
            success_rate = round((successful / total * 100), 2) if total > 0 else 0.0

            # 平均レスポンスタイム
            response_times = [
                d['response_time_ms']
                for d in provider_deliveries
                if d.get('response_time_ms') is not None
            ]
            avg_response_time = round(statistics.mean(response_times), 2) if response_times else 0.0

            provider_stats.append({
                "provider": provider,
                "total_deliveries": total,
                "successful": successful,
                "failed": total - successful,
                "success_rate": success_rate,
                "avg_response_time_ms": avg_response_time
            })

        # 成功率の高い順にソート
        provider_stats.sort(key=lambda x: x['success_rate'], reverse=True)
        return provider_stats

    def _aggregate_by_template(self, deliveries: List[Dict]) -> List[Dict]:
        """テンプレート別に集計"""
        import statistics

        template_buckets = defaultdict(list)

        for delivery in deliveries:
            template_id = delivery.get('template_id', 'no_template')
            template_buckets[template_id].append(delivery)

        template_stats = []
        for template_id, template_deliveries in template_buckets.items():
            total = len(template_deliveries)
            successful = sum(1 for d in template_deliveries if d.get('success', False))
            success_rate = round((successful / total * 100), 2) if total > 0 else 0.0

            # 平均レスポンスタイム
            response_times = [
                d['response_time_ms']
                for d in template_deliveries
                if d.get('response_time_ms') is not None
            ]
            avg_response_time = round(statistics.mean(response_times), 2) if response_times else 0.0

            template_stats.append({
                "template_id": template_id,
                "total_deliveries": total,
                "successful": successful,
                "failed": total - successful,
                "success_rate": success_rate,
                "avg_response_time_ms": avg_response_time
            })

        # 成功率の高い順にソート
        template_stats.sort(key=lambda x: x['success_rate'], reverse=True)
        return template_stats

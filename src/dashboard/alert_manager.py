#!/usr/bin/env python3
"""
アラート管理モジュール - Alert Management Module
アラート履歴、通知ルール、カスタム閾値の管理
"""

import json
import logging
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class AlertManager:
    """
    アラート管理システム

    機能:
    - アラート履歴の保存と取得
    - カスタム閾値の管理
    - 通知ルールの管理
    """

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.history_file = cache_dir / "alert_history.jsonl"
        self.config_file = cache_dir / "alert_config.json"

        # デフォルト閾値
        self.default_thresholds = {
            "cpu": {"warning": 85, "critical": 95},
            "memory": {"warning": 85, "critical": 95},
            "disk": {"warning": 90, "critical": 98},
            "prediction": {"warning": 90, "critical": 95}
        }

        # デフォルト通知ルール
        self.default_notification_rules = {
            "anomaly_detection": {
                "enabled": True,
                "min_severity": "warning",  # info, warning, critical
                "cooldown_minutes": 5
            },
            "prediction_alert": {
                "enabled": True,
                "min_severity": "warning",
                "cooldown_minutes": 5
            },
            "threshold_alert": {
                "enabled": True,
                "min_severity": "warning",
                "cooldown_minutes": 5
            }
        }

        # 現在の設定
        self.thresholds = self.default_thresholds.copy()
        self.notification_rules = self.default_notification_rules.copy()

        # メモリ内アラート履歴（最新500件）
        self.alert_history: deque = deque(maxlen=500)

        # 最終通知時刻（クールダウン管理）
        self.last_notification_time: Dict[str, datetime] = {}

        # 設定を読み込み
        self._load_config()
        self._load_history()

    def add_alert(
        self,
        alert_type: str,
        severity: str,
        message: str,
        metrics: Optional[Dict] = None
    ) -> Dict:
        """
        アラートを追加

        Args:
            alert_type: アラートの種類（anomaly_detection, prediction_alert, threshold_alert）
            severity: 深刻度（info, warning, critical）
            message: アラートメッセージ
            metrics: 関連するメトリクス

        Returns:
            追加されたアラート情報
        """
        alert = {
            "timestamp": datetime.now().isoformat(),
            "type": alert_type,
            "severity": severity,
            "message": message,
            "metrics": metrics or {}
        }

        # メモリに追加
        self.alert_history.append(alert)

        # ファイルに追記
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            with open(self.history_file, 'a') as f:
                f.write(json.dumps(alert, ensure_ascii=False) + '\n')
        except Exception as e:
            logger.error(f"Failed to save alert to file: {e}")

        logger.info(f"🚨 Alert added: [{severity.upper()}] {message}")
        return alert

    def get_recent_alerts(self, limit: int = 50, severity_filter: Optional[str] = None) -> List[Dict]:
        """
        最近のアラートを取得

        Args:
            limit: 取得する最大件数
            severity_filter: 深刻度フィルタ（None, info, warning, critical）

        Returns:
            アラートのリスト
        """
        alerts = list(self.alert_history)

        # 深刻度フィルタリング
        if severity_filter:
            severity_levels = {"info": 0, "warning": 1, "critical": 2}
            min_level = severity_levels.get(severity_filter, 0)
            alerts = [
                a for a in alerts
                if severity_levels.get(a.get("severity", "info"), 0) >= min_level
            ]

        # 新しい順にソート
        alerts.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

        return alerts[:limit]

    def get_alert_statistics(self, hours: int = 24) -> Dict:
        """
        アラート統計を取得

        Args:
            hours: 集計する時間範囲（時間）

        Returns:
            統計情報
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        cutoff_str = cutoff_time.isoformat()

        # 期間内のアラートをフィルタ
        recent_alerts = [
            a for a in self.alert_history
            if a.get("timestamp", "") >= cutoff_str
        ]

        # 種類別カウント
        type_counts = {}
        for alert in recent_alerts:
            alert_type = alert.get("type", "unknown")
            type_counts[alert_type] = type_counts.get(alert_type, 0) + 1

        # 深刻度別カウント
        severity_counts = {}
        for alert in recent_alerts:
            severity = alert.get("severity", "unknown")
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        return {
            "total": len(recent_alerts),
            "by_type": type_counts,
            "by_severity": severity_counts,
            "hours": hours
        }

    def should_notify(self, alert_type: str, severity: str) -> bool:
        """
        通知すべきかを判定

        Args:
            alert_type: アラートの種類
            severity: 深刻度

        Returns:
            通知すべきならTrue
        """
        # ルールが存在しない場合はデフォルトで通知
        rule = self.notification_rules.get(alert_type, {"enabled": True})

        # 無効化されている場合は通知しない
        if not rule.get("enabled", True):
            return False

        # 深刻度チェック
        severity_levels = {"info": 0, "warning": 1, "critical": 2}
        min_severity = rule.get("min_severity", "info")
        min_level = severity_levels.get(min_severity, 0)
        current_level = severity_levels.get(severity, 0)

        if current_level < min_level:
            return False

        # クールダウンチェック
        cooldown_minutes = rule.get("cooldown_minutes", 5)
        last_time = self.last_notification_time.get(alert_type)

        if last_time:
            elapsed = (datetime.now() - last_time).total_seconds() / 60
            if elapsed < cooldown_minutes:
                logger.debug(f"Notification suppressed (cooldown): {alert_type}")
                return False

        # 通知時刻を更新
        self.last_notification_time[alert_type] = datetime.now()
        return True

    def update_thresholds(self, thresholds: Dict) -> bool:
        """
        閾値を更新

        Args:
            thresholds: 新しい閾値設定

        Returns:
            成功フラグ
        """
        try:
            # 検証
            for metric in ["cpu", "memory", "disk", "prediction"]:
                if metric in thresholds:
                    if "warning" not in thresholds[metric] or "critical" not in thresholds[metric]:
                        logger.error(f"Invalid threshold format for {metric}")
                        return False

            # 更新
            self.thresholds.update(thresholds)
            self._save_config()

            logger.info(f"✅ Thresholds updated: {thresholds}")
            return True

        except Exception as e:
            logger.error(f"Failed to update thresholds: {e}")
            return False

    def update_notification_rules(self, rules: Dict) -> bool:
        """
        通知ルールを更新

        Args:
            rules: 新しい通知ルール

        Returns:
            成功フラグ
        """
        try:
            # 更新
            self.notification_rules.update(rules)
            self._save_config()

            logger.info(f"✅ Notification rules updated: {rules}")
            return True

        except Exception as e:
            logger.error(f"Failed to update notification rules: {e}")
            return False

    def reset_to_defaults(self) -> bool:
        """
        設定をデフォルトに戻す

        Returns:
            成功フラグ
        """
        try:
            self.thresholds = self.default_thresholds.copy()
            self.notification_rules = self.default_notification_rules.copy()
            self._save_config()

            logger.info("✅ Settings reset to defaults")
            return True

        except Exception as e:
            logger.error(f"Failed to reset settings: {e}")
            return False

    def get_config(self) -> Dict:
        """
        現在の設定を取得

        Returns:
            設定情報
        """
        return {
            "thresholds": self.thresholds,
            "notification_rules": self.notification_rules,
            "defaults": {
                "thresholds": self.default_thresholds,
                "notification_rules": self.default_notification_rules
            }
        }

    def clear_alert_history(self, hours: Optional[int] = None) -> int:
        """
        アラート履歴をクリア

        Args:
            hours: 指定時間より古いものを削除（Noneの場合は全削除）

        Returns:
            削除された件数
        """
        if hours is None:
            # 全削除
            count = len(self.alert_history)
            self.alert_history.clear()

            # ファイルも削除
            if self.history_file.exists():
                self.history_file.unlink()

            logger.info(f"🗑️ All alert history cleared ({count} items)")
            return count

        else:
            # 指定時間より古いものを削除
            cutoff_time = datetime.now() - timedelta(hours=hours)
            cutoff_str = cutoff_time.isoformat()

            original_count = len(self.alert_history)
            self.alert_history = deque(
                (a for a in self.alert_history if a.get("timestamp", "") >= cutoff_str),
                maxlen=500
            )

            deleted_count = original_count - len(self.alert_history)

            # ファイルも更新
            self._rewrite_history_file()

            logger.info(f"🗑️ Deleted {deleted_count} alerts older than {hours} hours")
            return deleted_count

    def _save_config(self):
        """設定をファイルに保存"""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

            config = {
                "thresholds": self.thresholds,
                "notification_rules": self.notification_rules,
                "updated_at": datetime.now().isoformat()
            }

            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)

            logger.debug(f"Config saved to {self.config_file}")

        except Exception as e:
            logger.error(f"Failed to save config: {e}")

    def _load_config(self):
        """設定をファイルから読み込み"""
        try:
            if not self.config_file.exists():
                logger.info("No saved config found, using defaults")
                return

            with open(self.config_file, 'r') as f:
                config = json.load(f)

            self.thresholds = config.get("thresholds", self.default_thresholds.copy())
            self.notification_rules = config.get("notification_rules", self.default_notification_rules.copy())

            logger.info(f"✅ Config loaded from {self.config_file}")

        except Exception as e:
            logger.error(f"Failed to load config: {e}")

    def _load_history(self):
        """アラート履歴をファイルから読み込み"""
        try:
            if not self.history_file.exists():
                logger.info("No alert history found")
                return

            with open(self.history_file, 'r') as f:
                for line in f:
                    try:
                        alert = json.loads(line.strip())
                        self.alert_history.append(alert)
                    except json.JSONDecodeError:
                        continue

            logger.info(f"✅ Loaded {len(self.alert_history)} alerts from history")

        except Exception as e:
            logger.error(f"Failed to load alert history: {e}")

    def _rewrite_history_file(self):
        """アラート履歴ファイルを全書き換え"""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

            with open(self.history_file, 'w') as f:
                for alert in self.alert_history:
                    f.write(json.dumps(alert, ensure_ascii=False) + '\n')

            logger.debug(f"Alert history file rewritten ({len(self.alert_history)} items)")

        except Exception as e:
            logger.error(f"Failed to rewrite history file: {e}")

    # ============================================
    # Phase 15: Webhook配信アラート機能
    # ============================================

    def check_delivery_alerts(
        self,
        delivery_stats: Dict,
        hours: int = 1
    ) -> List[Dict]:
        """
        配信統計からアラートを生成

        Args:
            delivery_stats: 配信統計データ（get_delivery_stats の返り値）
            hours: 分析期間（時間）

        Returns:
            発生したアラートのリスト
        """
        alerts = []

        try:
            # 成功率低下アラート（90%未満）
            success_rate = delivery_stats.get('success_rate', 100.0)
            if success_rate < 90.0:
                severity = "critical" if success_rate < 80.0 else "warning"
                alerts.append({
                    "alert_id": f"delivery_success_rate_low_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "alert_type": "delivery_success_rate_low",
                    "severity": severity,
                    "title": "配信成功率低下",
                    "message": f"過去{hours}時間の配信成功率が{success_rate}%に低下しています（閾値: 90%）",
                    "threshold": 90.0,
                    "current_value": success_rate,
                    "triggered_at": datetime.now().isoformat(),
                    "acknowledged": False,
                    "metadata": {
                        "time_window": f"{hours}h",
                        "total_deliveries": delivery_stats.get('total_deliveries', 0),
                        "failed_deliveries": delivery_stats.get('failed', 0)
                    }
                })

            # エラー急増アラート（5件以上の失敗）
            failed_count = delivery_stats.get('failed', 0)
            if failed_count >= 5:
                severity = "critical" if failed_count >= 10 else "warning"
                alerts.append({
                    "alert_id": f"delivery_error_spike_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "alert_type": "delivery_error_spike",
                    "severity": severity,
                    "title": "配信エラー急増",
                    "message": f"過去{hours}時間で{failed_count}件の配信が失敗しています",
                    "threshold": 5,
                    "current_value": failed_count,
                    "triggered_at": datetime.now().isoformat(),
                    "acknowledged": False,
                    "metadata": {
                        "time_window": f"{hours}h",
                        "error_breakdown": delivery_stats.get('error_breakdown', {}),
                        "primary_error": self._get_primary_error(delivery_stats.get('error_breakdown', {}))
                    }
                })

            # レスポンスタイム悪化アラート（平均500ms超過）
            avg_response_time = delivery_stats.get('avg_response_time_ms', 0)
            if avg_response_time > 500:
                severity = "critical" if avg_response_time > 1000 else "warning"
                alerts.append({
                    "alert_id": f"delivery_response_time_high_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    "alert_type": "delivery_response_time_high",
                    "severity": severity,
                    "title": "レスポンスタイム悪化",
                    "message": f"過去{hours}時間の平均レスポンスタイムが{avg_response_time}msに悪化しています（閾値: 500ms）",
                    "threshold": 500,
                    "current_value": avg_response_time,
                    "triggered_at": datetime.now().isoformat(),
                    "acknowledged": False,
                    "metadata": {
                        "time_window": f"{hours}h",
                        "total_deliveries": delivery_stats.get('total_deliveries', 0)
                    }
                })

            # 各アラートを履歴に追加
            for alert in alerts:
                self.add_alert(
                    alert_type=alert['alert_type'],
                    severity=alert['severity'],
                    title=alert['title'],
                    message=alert['message'],
                    metadata=alert['metadata']
                )

            return alerts

        except Exception as e:
            logger.error(f"Failed to check delivery alerts: {e}")
            return []

    def _get_primary_error(self, error_breakdown: Dict) -> str:
        """最も多いエラータイプを取得"""
        if not error_breakdown:
            return "unknown"

        max_count = 0
        primary_error = "unknown"

        for error_type, count in error_breakdown.items():
            if count > max_count:
                max_count = count
                primary_error = error_type

        return primary_error

    def get_active_delivery_alerts(self, hours: int = 24) -> List[Dict]:
        """
        アクティブな配信アラートを取得

        Args:
            hours: 期間（時間）

        Returns:
            アクティブアラートのリスト
        """
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            cutoff_str = cutoff_time.isoformat()

            # 配信関連のアラートタイプ
            delivery_alert_types = [
                "delivery_success_rate_low",
                "delivery_error_spike",
                "delivery_response_time_high"
            ]

            active_alerts = []
            for alert in self.alert_history:
                # 期間内のアラート
                if alert.get('timestamp', '') < cutoff_str:
                    continue

                # 配信関連のアラート
                if alert.get('type') not in delivery_alert_types:
                    continue

                # 未確認のアラート
                if alert.get('acknowledged', False):
                    continue

                active_alerts.append(alert)

            # 新しい順にソート
            active_alerts.sort(key=lambda x: x.get('timestamp', ''), reverse=True)

            return active_alerts

        except Exception as e:
            logger.error(f"Failed to get active delivery alerts: {e}")
            return []

    def acknowledge_alert(self, alert_id: str) -> bool:
        """
        アラートを確認済みにする

        Args:
            alert_id: アラートID（timestampを使用）

        Returns:
            成功したか
        """
        try:
            # 履歴からアラートを探して更新
            for alert in self.alert_history:
                if alert.get('timestamp') == alert_id:
                    alert['acknowledged'] = True
                    alert['acknowledged_at'] = datetime.now().isoformat()

                    # ファイルを再書き込み
                    self._rewrite_history_file()

                    logger.info(f"✅ Alert acknowledged: {alert_id}")
                    return True

            logger.warning(f"Alert not found: {alert_id}")
            return False

        except Exception as e:
            logger.error(f"Failed to acknowledge alert: {e}")
            return False

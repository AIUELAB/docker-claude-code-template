"""
Phase 14: Webhook配信ログシステム

Webhook送信結果のログ記録、統計情報の集計、配信履歴の管理
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict
import logging
import uuid

logger = logging.getLogger(__name__)


class WebhookDeliveryLogger:
    """Webhook配信ログシステム"""

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.delivery_log_file = cache_dir / "webhook_delivery_log.jsonl"
        self._ensure_log_file()

    def _ensure_log_file(self):
        """ログファイルの存在を確認"""
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        if not self.delivery_log_file.exists():
            self.delivery_log_file.touch()
            logger.info(f"Created webhook delivery log: {self.delivery_log_file}")

    def log_delivery(
        self,
        rule_id: str,
        rule_name: str,
        webhook_url: str,
        provider: str,
        payload: Dict[str, Any],
        template_id: Optional[str],
        http_status: Optional[int],
        response_body: Optional[str],
        response_time_ms: Optional[int],
        error_message: Optional[str] = None
    ) -> str:
        """
        Webhook送信結果をログに記録

        Args:
            rule_id: ルールID
            rule_name: ルール名
            webhook_url: WebhookURL
            provider: プロバイダー（slack/discord/generic）
            payload: 送信ペイロード
            template_id: テンプレートID（Phase 13統合）
            http_status: HTTPステータスコード
            response_body: レスポンス本文
            response_time_ms: レスポンスタイム（ミリ秒）
            error_message: エラーメッセージ

        Returns:
            配信ID
        """
        try:
            delivery_id = self._generate_delivery_id()
            timestamp = datetime.now().isoformat()

            # 成功/失敗判定
            success = http_status is not None and 200 <= http_status < 300

            # エラー分類
            error_type = None
            if not success:
                error_type = self._classify_error(http_status, error_message)

            # ログエントリ作成
            log_entry = {
                "id": delivery_id,
                "timestamp": timestamp,
                "rule_id": rule_id,
                "rule_name": rule_name,
                "webhook_url": webhook_url,
                "provider": provider,
                "payload": payload,
                "template_id": template_id,
                "http_status": http_status,
                "response_body": response_body,
                "response_time_ms": response_time_ms,
                "success": success,
                "error_type": error_type,
                "error_message": error_message,
                "retry_count": 0
            }

            # ログファイルに追記
            with open(self.delivery_log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

            logger.info(f"Logged webhook delivery: {delivery_id} - {'success' if success else 'failed'}")
            return delivery_id

        except Exception as e:
            logger.error(f"Failed to log webhook delivery: {e}")
            return ""

    def _generate_delivery_id(self) -> str:
        """配信IDを生成"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        return f"delivery_{timestamp}_{unique_id}"

    def _classify_error(self, http_status: Optional[int], error_message: Optional[str]) -> str:
        """エラーを分類"""
        if http_status is None:
            if error_message and "timeout" in error_message.lower():
                return "timeout"
            if error_message and "connection" in error_message.lower():
                return "network_error"
            return "unknown_error"

        if http_status == 401 or http_status == 403:
            return "auth_error"
        elif http_status == 404:
            return "not_found"
        elif http_status == 429:
            return "rate_limit"
        elif 400 <= http_status < 500:
            return "client_error"
        elif 500 <= http_status < 600:
            return "server_error"
        else:
            return "unknown_error"

    def get_delivery_history(
        self,
        limit: int = 100,
        rule_id: Optional[str] = None,
        success_only: Optional[bool] = None,
        hours: int = 24
    ) -> List[Dict]:
        """
        配信履歴を取得

        Args:
            limit: 取得件数
            rule_id: ルールIDでフィルター
            success_only: 成功のみ/失敗のみ
            hours: 過去N時間以内

        Returns:
            配信履歴のリスト
        """
        try:
            if not self.delivery_log_file.exists():
                return []

            # 時間フィルター用の閾値
            cutoff_time = datetime.now() - timedelta(hours=hours)

            deliveries = []
            with open(self.delivery_log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if not line.strip():
                        continue

                    try:
                        entry = json.loads(line)

                        # 時間フィルター
                        entry_time = datetime.fromisoformat(entry['timestamp'])
                        if entry_time < cutoff_time:
                            continue

                        # ルールIDフィルター
                        if rule_id and entry.get('rule_id') != rule_id:
                            continue

                        # 成功/失敗フィルター
                        if success_only is not None:
                            if success_only and not entry.get('success'):
                                continue
                            if not success_only and entry.get('success'):
                                continue

                        deliveries.append(entry)

                    except json.JSONDecodeError:
                        continue

            # 最新順にソート
            deliveries.sort(key=lambda x: x['timestamp'], reverse=True)

            # 制限適用
            return deliveries[:limit]

        except Exception as e:
            logger.error(f"Failed to get delivery history: {e}")
            return []

    def get_delivery_stats(self, hours: int = 24) -> Dict[str, Any]:
        """
        配信統計を取得

        Args:
            hours: 過去N時間以内の統計

        Returns:
            統計情報
        """
        try:
            deliveries = self.get_delivery_history(limit=10000, hours=hours)

            if not deliveries:
                return {
                    "total_deliveries": 0,
                    "successful_deliveries": 0,
                    "failed_deliveries": 0,
                    "success_rate": 0.0,
                    "average_response_time_ms": 0,
                    "error_breakdown": {},
                    "rule_stats": {},
                    "provider_stats": {}
                }

            # 基本統計
            total = len(deliveries)
            successful = sum(1 for d in deliveries if d.get('success'))
            failed = total - successful
            success_rate = (successful / total * 100) if total > 0 else 0.0

            # 平均レスポンスタイム
            response_times = [d.get('response_time_ms', 0) for d in deliveries if d.get('response_time_ms')]
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0

            # エラー分類
            error_breakdown = defaultdict(int)
            for d in deliveries:
                if not d.get('success') and d.get('error_type'):
                    error_breakdown[d['error_type']] += 1

            # ルール別統計
            rule_stats = defaultdict(lambda: {"total": 0, "success": 0, "failed": 0})
            for d in deliveries:
                rule_id = d.get('rule_id', 'unknown')
                rule_stats[rule_id]["total"] += 1
                if d.get('success'):
                    rule_stats[rule_id]["success"] += 1
                else:
                    rule_stats[rule_id]["failed"] += 1

            # プロバイダー別統計
            provider_stats = defaultdict(lambda: {"total": 0, "success": 0, "failed": 0})
            for d in deliveries:
                provider = d.get('provider', 'unknown')
                provider_stats[provider]["total"] += 1
                if d.get('success'):
                    provider_stats[provider]["success"] += 1
                else:
                    provider_stats[provider]["failed"] += 1

            return {
                "total_deliveries": total,
                "successful_deliveries": successful,
                "failed_deliveries": failed,
                "success_rate": round(success_rate, 2),
                "average_response_time_ms": int(avg_response_time),
                "error_breakdown": dict(error_breakdown),
                "rule_stats": dict(rule_stats),
                "provider_stats": dict(provider_stats),
                "period_hours": hours
            }

        except Exception as e:
            logger.error(f"Failed to get delivery stats: {e}")
            return {}

    def get_delivery_by_id(self, delivery_id: str) -> Optional[Dict]:
        """
        配信IDから配信情報を取得

        Args:
            delivery_id: 配信ID

        Returns:
            配信情報
        """
        try:
            if not self.delivery_log_file.exists():
                return None

            with open(self.delivery_log_file, 'r', encoding='utf-8') as f:
                for line in f:
                    if not line.strip():
                        continue

                    try:
                        entry = json.loads(line)
                        if entry.get('id') == delivery_id:
                            return entry
                    except json.JSONDecodeError:
                        continue

            return None

        except Exception as e:
            logger.error(f"Failed to get delivery by ID: {e}")
            return None

    def update_delivery_retry(self, delivery_id: str, retry_count: int, success: bool):
        """
        配信の再送情報を更新

        Args:
            delivery_id: 配信ID
            retry_count: 再送回数
            success: 成功フラグ
        """
        # 注: JSONLファイルの更新は複雑なため、再送履歴は別途記録
        # この実装では簡易的に新しいログエントリとして記録
        try:
            original = self.get_delivery_by_id(delivery_id)
            if not original:
                return

            retry_entry = original.copy()
            retry_entry["id"] = f"{delivery_id}_retry_{retry_count}"
            retry_entry["timestamp"] = datetime.now().isoformat()
            retry_entry["retry_count"] = retry_count
            retry_entry["success"] = success
            retry_entry["original_delivery_id"] = delivery_id

            with open(self.delivery_log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(retry_entry, ensure_ascii=False) + '\n')

            logger.info(f"Updated delivery retry: {delivery_id} - retry {retry_count}")

        except Exception as e:
            logger.error(f"Failed to update delivery retry: {e}")

"""
Phase 14: Webhook再送管理システム

失敗したWebhook送信の自動再送、指数バックオフ、再送キュー管理
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import threading
import time
import httpx

logger = logging.getLogger(__name__)


class WebhookRetryManager:
    """Webhook再送管理システム"""

    def __init__(self, cache_dir: Path, delivery_logger):
        self.cache_dir = cache_dir
        self.retry_queue_file = cache_dir / "webhook_retry_queue.json"
        self.delivery_logger = delivery_logger
        self.retry_queue: List[Dict] = []
        self.max_retries = 3
        self.backoff_multiplier = 5  # 5倍ずつ増加
        self.initial_backoff_seconds = 60  # 初回1分
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self.load_retry_queue()

    def load_retry_queue(self):
        """再送キューを読み込み"""
        try:
            if self.retry_queue_file.exists():
                with open(self.retry_queue_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.retry_queue = data.get('queue', [])
                    logger.info(f"Loaded {len(self.retry_queue)} items from retry queue")
            else:
                self.retry_queue = []
        except Exception as e:
            logger.error(f"Failed to load retry queue: {e}")
            self.retry_queue = []

    def save_retry_queue(self):
        """再送キューを保存"""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

            data = {
                'queue': self.retry_queue,
                'updated_at': datetime.now().isoformat()
            }

            with open(self.retry_queue_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.info(f"Saved {len(self.retry_queue)} items to retry queue")
        except Exception as e:
            logger.error(f"Failed to save retry queue: {e}")

    def should_retry(self, http_status: Optional[int], error_message: Optional[str]) -> bool:
        """
        再送すべきかを判定

        Args:
            http_status: HTTPステータスコード
            error_message: エラーメッセージ

        Returns:
            再送すべきか
        """
        # 5xx系エラーは再送
        if http_status and 500 <= http_status < 600:
            return True

        # タイムアウトエラーは再送
        if error_message and "timeout" in error_message.lower():
            return True

        # ネットワークエラーは再送
        if error_message and ("connection" in error_message.lower() or "network" in error_message.lower()):
            return True

        # 429 Rate Limitは再送
        if http_status == 429:
            return True

        # その他（4xx系など）は再送しない
        return False

    def add_to_retry_queue(
        self,
        delivery_id: str,
        rule_id: str,
        rule_name: str,
        webhook_url: str,
        provider: str,
        payload: Dict[str, Any],
        template_id: Optional[str],
        http_status: Optional[int],
        error_message: Optional[str]
    ):
        """
        再送キューに追加

        Args:
            delivery_id: 配信ID
            rule_id: ルールID
            rule_name: ルール名
            webhook_url: WebhookURL
            provider: プロバイダー
            payload: ペイロード
            template_id: テンプレートID
            http_status: HTTPステータスコード
            error_message: エラーメッセージ
        """
        try:
            # 再送すべきかチェック
            if not self.should_retry(http_status, error_message):
                logger.info(f"Delivery {delivery_id} will not be retried (status: {http_status})")
                return

            with self._lock:
                # 既に同じdelivery_idがキューにある場合はスキップ
                if any(item['delivery_id'] == delivery_id for item in self.retry_queue):
                    logger.warning(f"Delivery {delivery_id} already in retry queue")
                    return

                # 次回再送時刻を計算（初回: 1分後）
                next_retry_at = datetime.now() + timedelta(seconds=self.initial_backoff_seconds)

                retry_item = {
                    "delivery_id": delivery_id,
                    "rule_id": rule_id,
                    "rule_name": rule_name,
                    "webhook_url": webhook_url,
                    "provider": provider,
                    "payload": payload,
                    "template_id": template_id,
                    "retry_count": 1,
                    "max_retries": self.max_retries,
                    "next_retry_at": next_retry_at.isoformat(),
                    "backoff_seconds": self.initial_backoff_seconds,
                    "last_error": error_message or f"HTTP {http_status}",
                    "added_at": datetime.now().isoformat()
                }

                self.retry_queue.append(retry_item)
                self.save_retry_queue()

                logger.info(f"Added delivery {delivery_id} to retry queue (retry in {self.initial_backoff_seconds}s)")

        except Exception as e:
            logger.error(f"Failed to add to retry queue: {e}")

    def start_retry_worker(self):
        """再送ワーカースレッドを開始"""
        if self._running:
            logger.warning("Retry worker is already running")
            return

        self._running = True
        self._thread = threading.Thread(target=self._retry_worker_loop, daemon=True)
        self._thread.start()
        logger.info("Retry worker thread started")

    def stop_retry_worker(self):
        """再送ワーカースレッドを停止"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Retry worker thread stopped")

    def _retry_worker_loop(self):
        """再送ワーカーのメインループ"""
        logger.info("Retry worker loop started")

        while self._running:
            try:
                self.process_retry_queue()
                time.sleep(10)  # 10秒ごとにチェック
            except Exception as e:
                logger.error(f"Error in retry worker loop: {e}")
                time.sleep(30)  # エラー時は30秒待機

    def process_retry_queue(self):
        """再送キューを処理"""
        try:
            with self._lock:
                now = datetime.now()
                items_to_process = []
                remaining_items = []

                for item in self.retry_queue:
                    next_retry_at = datetime.fromisoformat(item['next_retry_at'])

                    if now >= next_retry_at:
                        items_to_process.append(item)
                    else:
                        remaining_items.append(item)

                # キューを更新
                self.retry_queue = remaining_items

            # 再送実行（ロック外で実行）
            for item in items_to_process:
                self._retry_webhook(item)

            # キューを保存
            if items_to_process:
                with self._lock:
                    self.save_retry_queue()

        except Exception as e:
            logger.error(f"Failed to process retry queue: {e}")

    def _retry_webhook(self, item: Dict):
        """Webhookを再送"""
        try:
            delivery_id = item['delivery_id']
            retry_count = item['retry_count']

            logger.info(f"Retrying delivery {delivery_id} (attempt {retry_count}/{item['max_retries']})")

            # Webhook送信
            success, http_status, response_body, response_time_ms, error_message = self._send_webhook(
                item['webhook_url'],
                item['payload']
            )

            # ログに記録
            self.delivery_logger.log_delivery(
                rule_id=item['rule_id'],
                rule_name=item['rule_name'],
                webhook_url=item['webhook_url'],
                provider=item['provider'],
                payload=item['payload'],
                template_id=item['template_id'],
                http_status=http_status,
                response_body=response_body,
                response_time_ms=response_time_ms,
                error_message=error_message
            )

            # 再送履歴を更新
            self.delivery_logger.update_delivery_retry(delivery_id, retry_count, success)

            if success:
                logger.info(f"Retry succeeded for delivery {delivery_id}")
            else:
                # 再送失敗 - 最大再送回数チェック
                if retry_count < item['max_retries']:
                    # 再度キューに追加（指数バックオフ）
                    new_backoff_seconds = item['backoff_seconds'] * self.backoff_multiplier
                    next_retry_at = datetime.now() + timedelta(seconds=new_backoff_seconds)

                    item['retry_count'] += 1
                    item['backoff_seconds'] = new_backoff_seconds
                    item['next_retry_at'] = next_retry_at.isoformat()
                    item['last_error'] = error_message or f"HTTP {http_status}"

                    with self._lock:
                        self.retry_queue.append(item)

                    logger.warning(f"Retry failed for delivery {delivery_id}, will retry in {new_backoff_seconds}s")
                else:
                    logger.error(f"Delivery {delivery_id} failed after {item['max_retries']} retries, giving up")

        except Exception as e:
            logger.error(f"Failed to retry webhook: {e}")

    def _send_webhook(self, url: str, payload: Dict) -> tuple:
        """
        Webhookを送信

        Returns:
            (success, http_status, response_body, response_time_ms, error_message)
        """
        try:
            start_time = time.time()

            with httpx.Client(timeout=30.0) as client:
                response = client.post(url, json=payload)

            response_time_ms = int((time.time() - start_time) * 1000)

            return (
                response.is_success,
                response.status_code,
                response.text[:1000],  # 最大1000文字
                response_time_ms,
                None
            )

        except httpx.TimeoutException as e:
            return (False, None, None, None, f"Timeout: {str(e)}")
        except httpx.NetworkError as e:
            return (False, None, None, None, f"Network error: {str(e)}")
        except Exception as e:
            return (False, None, None, None, f"Error: {str(e)}")

    def retry_delivery_manually(self, delivery_id: str) -> bool:
        """
        配信を手動で再送

        Args:
            delivery_id: 配信ID

        Returns:
            成功したか
        """
        try:
            # 配信情報を取得
            delivery = self.delivery_logger.get_delivery_by_id(delivery_id)
            if not delivery:
                logger.error(f"Delivery {delivery_id} not found")
                return False

            # Webhook送信
            success, http_status, response_body, response_time_ms, error_message = self._send_webhook(
                delivery['webhook_url'],
                delivery['payload']
            )

            # ログに記録
            self.delivery_logger.log_delivery(
                rule_id=delivery['rule_id'],
                rule_name=delivery['rule_name'],
                webhook_url=delivery['webhook_url'],
                provider=delivery['provider'],
                payload=delivery['payload'],
                template_id=delivery.get('template_id'),
                http_status=http_status,
                response_body=response_body,
                response_time_ms=response_time_ms,
                error_message=error_message
            )

            # 再送履歴を更新
            retry_count = delivery.get('retry_count', 0) + 1
            self.delivery_logger.update_delivery_retry(delivery_id, retry_count, success)

            logger.info(f"Manual retry for delivery {delivery_id}: {'success' if success else 'failed'}")
            return success

        except Exception as e:
            logger.error(f"Failed to manually retry delivery: {e}")
            return False

    def get_retry_queue_status(self) -> Dict[str, Any]:
        """再送キューの状態を取得"""
        with self._lock:
            return {
                "queue_size": len(self.retry_queue),
                "items": [
                    {
                        "delivery_id": item['delivery_id'],
                        "rule_name": item['rule_name'],
                        "retry_count": item['retry_count'],
                        "max_retries": item['max_retries'],
                        "next_retry_at": item['next_retry_at'],
                        "last_error": item['last_error']
                    }
                    for item in self.retry_queue
                ],
                "worker_running": self._running
            }

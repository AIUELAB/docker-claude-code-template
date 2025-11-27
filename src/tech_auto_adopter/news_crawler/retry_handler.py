"""
Retry Handler - 指数バックオフ付き再試行ハンドラー
"""

import asyncio
import logging
from typing import Optional, Callable, Any
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)


@dataclass
class RetryConfig:
    """再試行設定"""

    max_retries: int = 3
    initial_backoff: float = 1.0  # 初期待機時間（秒）
    max_backoff: float = 60.0  # 最大待機時間（秒）
    backoff_multiplier: float = 2.0  # バックオフ倍率
    retry_on_timeout: bool = True
    retry_on_429: bool = True  # Rate Limit
    retry_on_5xx: bool = True  # Server Error


class RetryHandler:
    """再試行ハンドラー"""

    def __init__(self, config: Optional[RetryConfig] = None):
        """
        初期化

        Args:
            config: 再試行設定
        """
        self.config = config or RetryConfig()

    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Optional[Any]:
        """
        関数を再試行付きで実行

        Args:
            func: 実行する非同期関数
            *args: 関数の引数
            **kwargs: 関数のキーワード引数

        Returns:
            関数の戻り値（失敗時None）
        """
        last_exception = None

        for attempt in range(self.config.max_retries):
            try:
                result = await func(*args, **kwargs)
                return result

            except httpx.TimeoutException as e:
                last_exception = e
                if not self.config.retry_on_timeout:
                    logger.error(f"Timeout (no retry): {e}")
                    return None

                wait_time = self._calculate_backoff(attempt)
                logger.warning(f"Timeout, retry {attempt + 1}/{self.config.max_retries} in {wait_time:.1f}s")
                await asyncio.sleep(wait_time)

            except httpx.HTTPStatusError as e:
                last_exception = e

                if e.response.status_code == 429 and self.config.retry_on_429:
                    # Rate Limit
                    retry_after = e.response.headers.get('Retry-After')
                    if retry_after:
                        try:
                            wait_time = min(int(retry_after), self.config.max_backoff)
                        except ValueError:
                            wait_time = self._calculate_backoff(attempt)
                    else:
                        wait_time = self._calculate_backoff(attempt)

                    logger.warning(f"Rate limited (429), retry in {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)

                elif 500 <= e.response.status_code < 600 and self.config.retry_on_5xx:
                    # Server Error
                    wait_time = self._calculate_backoff(attempt)
                    logger.warning(
                        f"Server error {e.response.status_code}, "
                        f"retry {attempt + 1}/{self.config.max_retries} in {wait_time:.1f}s"
                    )
                    await asyncio.sleep(wait_time)

                else:
                    # その他のHTTPエラーは再試行しない
                    logger.error(f"HTTP error {e.response.status_code}: {e}")
                    return None

            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error: {e}", exc_info=True)
                return None

        # 全再試行失敗
        logger.error(f"All {self.config.max_retries} retries failed: {last_exception}")
        return None

    def _calculate_backoff(self, attempt: int) -> float:
        """
        指数バックオフ待機時間を計算

        Args:
            attempt: 試行回数（0始まり）

        Returns:
            待機時間（秒）
        """
        backoff = min(
            self.config.initial_backoff * (self.config.backoff_multiplier ** attempt),
            self.config.max_backoff
        )
        return backoff


class RateLimiter:
    """レート制限器"""

    def __init__(self, requests_per_second: float = 1.0):
        """
        初期化

        Args:
            requests_per_second: 秒あたりのリクエスト数
        """
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second
        self.last_request_time = 0.0

    async def acquire(self):
        """リクエスト許可を取得（必要に応じて待機）"""
        import time

        now = time.time()
        time_since_last = now - self.last_request_time

        if time_since_last < self.min_interval:
            wait_time = self.min_interval - time_since_last
            await asyncio.sleep(wait_time)

        self.last_request_time = time.time()


# グローバルレート制限器（サイト別）
_rate_limiters = {}


def get_rate_limiter(site: str, requests_per_second: float = 1.0) -> RateLimiter:
    """
    サイト別レート制限器を取得

    Args:
        site: サイトID
        requests_per_second: 秒あたりのリクエスト数

    Returns:
        RateLimiter instance
    """
    if site not in _rate_limiters:
        _rate_limiters[site] = RateLimiter(requests_per_second)
    return _rate_limiters[site]

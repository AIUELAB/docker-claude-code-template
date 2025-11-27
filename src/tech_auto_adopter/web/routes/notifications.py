#!/usr/bin/env python3
"""
Notification History API Routes

通知履歴をWebダッシュボードに公開するAPIエンドポイント
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter()

# キャッシュディレクトリ
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
CACHE_DIR = PROJECT_ROOT / ".tech_cache"
HISTORY_FILE = CACHE_DIR / "notification_history.jsonl"


# ========================================
# Pydantic Models
# ========================================


class NotificationHistoryItem(BaseModel):
    """通知履歴アイテム"""

    timestamp: str = Field(..., description="通知送信日時（ISO 8601形式）")
    title: str = Field(..., description="通知タイトル")
    message: str = Field(..., description="通知メッセージ")
    level: str = Field(..., description="通知レベル（info/success/warning/error/critical）")
    type: str = Field(..., description="通知タイプ（high_score_candidate/auto_adopted等）")
    metadata: dict = Field(default_factory=dict, description="追加メタデータ")
    sent_to_slack: bool = Field(..., description="Slackへの送信成否")
    sent_to_email: bool = Field(..., description="Emailへの送信成否")


class NotificationHistoryResponse(BaseModel):
    """通知履歴レスポンス"""

    total: int = Field(..., description="総通知数")
    items: List[NotificationHistoryItem] = Field(..., description="通知履歴アイテムリスト")
    has_more: bool = Field(..., description="さらに通知がある場合True")


class NotificationStats(BaseModel):
    """通知統計"""

    total_notifications: int = Field(..., description="総通知数")
    by_level: dict[str, int] = Field(..., description="レベル別通知数")
    by_type: dict[str, int] = Field(..., description="タイプ別通知数")
    slack_success_rate: float = Field(..., description="Slack送信成功率（%）")
    email_success_rate: float = Field(..., description="Email送信成功率（%）")
    last_24h_count: int = Field(..., description="過去24時間の通知数")


class RecentNotification(BaseModel):
    """最近の通知（簡易版）"""

    timestamp: str
    title: str
    level: str
    type: str
    sent_to_slack: bool
    sent_to_email: bool


# ========================================
# Helper Functions
# ========================================


def _load_notification_history(limit: int = 100, offset: int = 0) -> tuple[List[dict], int]:
    """
    通知履歴をJSONLファイルから読み込み

    Args:
        limit: 取得件数
        offset: スキップ件数

    Returns:
        (通知リスト, 総件数)
    """
    if not HISTORY_FILE.exists():
        logger.warning(f"Notification history file not found: {HISTORY_FILE}")
        return [], 0

    notifications = []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()

        total_count = len(lines)

        # 新しい順にソート（最新が先頭）
        lines.reverse()

        # ページネーション
        start = offset
        end = offset + limit

        for line in lines[start:end]:
            if not line.strip():
                continue

            try:
                notification = json.loads(line)
                notifications.append(notification)
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse notification line: {e}")
                continue

        return notifications, total_count

    except Exception as e:
        logger.error(f"Failed to load notification history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to load notification history: {str(e)}")


def _calculate_stats() -> dict:
    """
    通知統計を計算

    Returns:
        統計情報辞書
    """
    if not HISTORY_FILE.exists():
        return {
            "total_notifications": 0,
            "by_level": {},
            "by_type": {},
            "slack_success_rate": 0.0,
            "email_success_rate": 0.0,
            "last_24h_count": 0,
        }

    stats = {
        "total_notifications": 0,
        "by_level": {},
        "by_type": {},
        "slack_sent": 0,
        "slack_total": 0,
        "email_sent": 0,
        "email_total": 0,
        "last_24h_count": 0,
    }

    now = datetime.now(timezone.utc)
    last_24h = now - timedelta(hours=24)

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue

                try:
                    notification = json.loads(line)
                    stats["total_notifications"] += 1

                    # レベル別カウント
                    level = notification.get("level", "unknown")
                    stats["by_level"][level] = stats["by_level"].get(level, 0) + 1

                    # タイプ別カウント
                    ntype = notification.get("type", "unknown")
                    stats["by_type"][ntype] = stats["by_type"].get(ntype, 0) + 1

                    # Slack送信統計
                    if notification.get("sent_to_slack") is not None:
                        stats["slack_total"] += 1
                        if notification.get("sent_to_slack"):
                            stats["slack_sent"] += 1

                    # Email送信統計
                    if notification.get("sent_to_email") is not None:
                        stats["email_total"] += 1
                        if notification.get("sent_to_email"):
                            stats["email_sent"] += 1

                    # 過去24時間の通知数
                    timestamp_str = notification.get("timestamp", "")
                    if timestamp_str:
                        timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                        if timestamp >= last_24h:
                            stats["last_24h_count"] += 1

                except json.JSONDecodeError:
                    continue

    except Exception as e:
        logger.error(f"Failed to calculate stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to calculate stats: {str(e)}")

    # 成功率を計算
    stats["slack_success_rate"] = (
        (stats["slack_sent"] / stats["slack_total"] * 100.0) if stats["slack_total"] > 0 else 0.0
    )
    stats["email_success_rate"] = (
        (stats["email_sent"] / stats["email_total"] * 100.0) if stats["email_total"] > 0 else 0.0
    )

    # 不要なキーを削除
    del stats["slack_sent"]
    del stats["slack_total"]
    del stats["email_sent"]
    del stats["email_total"]

    return stats


# ========================================
# API Endpoints
# ========================================


@router.get("/notifications/history", response_model=NotificationHistoryResponse)
async def get_notification_history(
    limit: int = Query(default=20, ge=1, le=100000, description="取得件数（1-100000）"),
    offset: int = Query(default=0, ge=0, description="スキップ件数"),
):
    """
    通知履歴を取得

    Args:
        limit: 取得件数（デフォルト: 20、最大: 100）
        offset: スキップ件数（ページネーション用）

    Returns:
        NotificationHistoryResponse: 通知履歴レスポンス
    """
    logger.info(f"Fetching notification history: limit={limit}, offset={offset}")

    notifications, total_count = _load_notification_history(limit=limit, offset=offset)

    items = [NotificationHistoryItem(**notif) for notif in notifications]

    has_more = (offset + limit) < total_count

    return NotificationHistoryResponse(total=total_count, items=items, has_more=has_more)


@router.get("/notifications/stats", response_model=NotificationStats)
async def get_notification_stats():
    """
    通知統計を取得

    Returns:
        NotificationStats: 通知統計情報
    """
    logger.info("Fetching notification stats")

    stats = _calculate_stats()

    return NotificationStats(**stats)


@router.get("/notifications/recent", response_model=List[RecentNotification])
async def get_recent_notifications(
    limit: int = Query(default=10, ge=1, le=50, description="取得件数（1-50）"),
):
    """
    最近の通知を取得（簡易版）

    Args:
        limit: 取得件数（デフォルト: 10、最大: 50）

    Returns:
        List[RecentNotification]: 最近の通知リスト
    """
    logger.info(f"Fetching recent notifications: limit={limit}")

    notifications, _ = _load_notification_history(limit=limit, offset=0)

    recent = [
        RecentNotification(
            timestamp=notif.get("timestamp", ""),
            title=notif.get("title", ""),
            level=notif.get("level", "info"),
            type=notif.get("type", "unknown"),
            sent_to_slack=notif.get("sent_to_slack", False),
            sent_to_email=notif.get("sent_to_email", False),
        )
        for notif in notifications
    ]

    return recent


@router.get("/notifications/count")
async def get_notification_count():
    """
    通知総数を取得（軽量エンドポイント）

    Returns:
        dict: {"count": int}
    """
    if not HISTORY_FILE.exists():
        return {"count": 0}

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            count = sum(1 for line in f if line.strip())

        return {"count": count}

    except Exception as e:
        logger.error(f"Failed to count notifications: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to count notifications: {str(e)}")

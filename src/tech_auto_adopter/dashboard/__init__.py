"""
YouTube API Quota Management Dashboard

FastAPIベースのリアルタイム監視ダッシュボード
"""

from .app import app, start_dashboard

__all__ = ["app", "start_dashboard"]

#!/usr/bin/env python3
"""
Unified Analytics Platform

RCA-Kaizen、KAIROS、OpenAI Costの3システムを統合した分析プラットフォーム

Modules:
    dashboard_manager: 統合ダッシュボードマネージャー
    dashboard: Streamlit統合ダッシュボード
    api: 統合RESTful/GraphQL API
    reports: 統合レポート生成

Version: 1.0.0 (Phase 7)
"""

__version__ = "1.0.0"
__author__ = "AIUELAB"

from .dashboard_manager import UnifiedDashboardManager

__all__ = [
    "UnifiedDashboardManager",
]

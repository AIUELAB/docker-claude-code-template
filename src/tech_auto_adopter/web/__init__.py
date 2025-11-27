#!/usr/bin/env python3
"""
Tech Auto-Adopter Web Dashboard

FastAPI ベースのリアルタイムダッシュボード
"""

from .app import app, create_app
from .models import (
    CandidateResponse,
    DiscoveryResponse,
    PullRequestResponse,
    StatsResponse,
)

__all__ = [
    "app",
    "create_app",
    "DiscoveryResponse",
    "CandidateResponse",
    "PullRequestResponse",
    "StatsResponse",
]

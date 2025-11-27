"""
RCA-Kaizen Loop - 再発防止・自己改善サイクル
Root Cause Analysis and Continuous Improvement Loop

起動時の問題を記録・学習・再発防止するシステム
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING

from .failure_detector import (
    FailureCategory,
    FailureDetector,
    FailureEvent,
    FailureSeverity,
    create_detector,
)
from .startup_issue_tracker import StartupIssueTracker, get_tracker

# Optional features ---------------------------------------------------------

def _optional_import(module: str) -> bool:
    try:
        import_module(module)
    except Exception:
        return False
    return True


ML_AVAILABLE = _optional_import("src.rca_kaizen.ml_analyzer")
PROACTIVE_AVAILABLE = _optional_import("src.rca_kaizen.proactive_monitor")
KNOWLEDGE_GRAPH_AVAILABLE = _optional_import("src.rca_kaizen.knowledge_graph")

if TYPE_CHECKING:
    if ML_AVAILABLE:
        from .ml_analyzer import create_ml_analyzer as _create_ml_analyzer
    if KNOWLEDGE_GRAPH_AVAILABLE:
        from .knowledge_graph import create_knowledge_graph as _create_knowledge_graph
    if PROACTIVE_AVAILABLE:
        from .proactive_monitor import create_proactive_monitor as _create_proactive_monitor

__all__ = [
    "StartupIssueTracker",
    "get_tracker",
    "FailureCategory",
    "FailureDetector",
    "FailureEvent",
    "FailureSeverity",
    "create_detector",
    "ML_AVAILABLE",
    "KNOWLEDGE_GRAPH_AVAILABLE",
    "PROACTIVE_AVAILABLE",
]

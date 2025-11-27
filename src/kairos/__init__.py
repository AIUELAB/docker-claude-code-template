#!/usr/bin/env python3
"""
KAIROS (カイロス) システム
Kaizen Automated Intelligent Root-cause Orchestration System

適切なタイミングで適切なエージェントを自動起動し、
二度手間を防止する知的オーケストレーションシステム

Modules:
    core_engine: KAIROSコアエンジン
    complexity_analyzer: タスク複雑度の自動判定
    context_manager: コンテキスト最適化（Write/Select/Compress/Isolate）
    agent_orchestrator: サブエージェント自動起動
    memory_manager: Serena MCP統合メモリ管理
    learning_engine: RCA-Kaizen統合学習エンジン
    duplicate_detector: 二度手間検出器
    prevention_engine: プロアクティブ再発防止エンジン
    system_integrations: 既存システム統合マネージャー
    dashboard_manager: ダッシュボード管理
"""

__version__ = "1.4.0"  # Phase 6ダッシュボード追加
__author__ = "AIUELAB"

from .agent_orchestrator import AgentOrchestrator, create_orchestrator
from .complexity_analyzer import ComplexityAnalyzer, ComplexityLevel
from .core_engine import KairosEngine, get_kairos_engine
from .dashboard_manager import DashboardManager
from .duplicate_detector import DuplicateDetector
from .learning_engine import LearningEngine
from .memory_manager import MemoryManager
from .prevention_engine import PreventionEngine, RiskLevel
from .system_integrations import SystemIntegrationManager, create_integration_manager

__all__ = [
    "AgentOrchestrator",
    "ComplexityAnalyzer",
    "ComplexityLevel",
    "DashboardManager",
    "DuplicateDetector",
    "KairosEngine",
    "LearningEngine",
    "MemoryManager",
    "PreventionEngine",
    "RiskLevel",
    "SystemIntegrationManager",
    "create_integration_manager",
    "create_orchestrator",
    "get_kairos_engine",
]

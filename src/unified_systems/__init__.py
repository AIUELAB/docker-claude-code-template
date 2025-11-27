"""
Unified Systems - 統合システムパッケージ

システム間のデータ重複を解消し、
統一されたデータレイヤーと学習エンジンを提供。

主要コンポーネント:
- UnifiedFailureDatabase: 統一失敗記録データベース
- Adapters: 既存システムとの互換性レイヤー
"""

from .adapters.kairos_adapter import KAIROSAdapter, create_kairos_adapter
from .adapters.pdca_adapter import PDCAAdapter, create_pdca_adapter
from .adapters.rca_adapter import RCAAdapter, create_rca_adapter
from .failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
    UnifiedFailureEntry,
    get_database,
)

__all__ = [
    # Enums
    "FailureSeverity",
    # Adapters
    "KAIROSAdapter",
    "PDCAAdapter",
    "RCAAdapter",
    "ResolutionStatus",
    "SourceSystem",
    # Core
    "UnifiedFailureDatabase",
    "UnifiedFailureEntry",
    # Factories
    "create_kairos_adapter",
    "create_pdca_adapter",
    "create_rca_adapter",
    "get_database",
]

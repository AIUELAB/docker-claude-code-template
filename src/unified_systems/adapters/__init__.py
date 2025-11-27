"""
Adapters - アダプターパッケージ

既存システムとUnifiedFailureDatabaseの橋渡しを行う
アダプターコンポーネント。
"""

from .base_adapter import BaseAdapter
from .kairos_adapter import KAIROSAdapter, create_kairos_adapter
from .pdca_adapter import PDCAAdapter, create_pdca_adapter
from .rca_adapter import RCAAdapter, create_rca_adapter

__all__ = [
    "BaseAdapter",
    "KAIROSAdapter",
    "PDCAAdapter",
    "RCAAdapter",
    "create_kairos_adapter",
    "create_pdca_adapter",
    "create_rca_adapter",
]

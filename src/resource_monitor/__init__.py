"""
Cursor クラッシュ防止用リソースモニター

このパッケージは、Cursorやプロジェクト関連プロセスのリソース使用状況を監視し、
クラッシュリスクを事前に検出・警告するシステムです。
"""

from .monitor import ResourceMonitor
from .analyzer import LoadAnalyzer, CrashRiskEvaluator
from .warnings import WarningSystem

__all__ = [
    "ResourceMonitor",
    "LoadAnalyzer",
    "CrashRiskEvaluator",
    "WarningSystem",
]

__version__ = "1.0.0"

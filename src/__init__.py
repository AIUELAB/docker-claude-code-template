"""
Claude Code Template MCP - Source Package
"""

__version__ = "1.0.0"
__author__ = "AIUELAB"

# Make modules importable
from . import (
    auto_performance_tuner,
    cache_manager,
    performance_optimizer,
    superclaude_framework,
    superclaude_project_config,
)

__all__ = [
    "auto_performance_tuner",
    "cache_manager",
    "performance_optimizer",
    "superclaude_framework",
    "superclaude_project_config",
]

"""
Fast Mode Security System
=========================

Emergency response system for Claude Code fast mode auto-configuration.
Provides multi-layered protection against unintended destructive operations.

Phase 0 Components (Emergency Response):
- Environment Detection
- Operation Blocking
- Audit Logging
- Controller Integration
"""

from .audit_logger import AuditLogger
from .environment_detector import EnvironmentDetector
from .fast_mode_controller import FastModeController
from .operation_blocker import OperationBlocker

__all__ = ["AuditLogger", "EnvironmentDetector", "FastModeController", "OperationBlocker"]

__version__ = "1.0.0"

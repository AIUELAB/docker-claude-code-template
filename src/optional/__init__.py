"""
Optional Features
=================

This package contains optional features that can be installed separately.

Available optional features:
- ollama: Local LLM integration for offline code analysis
- mkdocs: Documentation generation (install with pip install ".[docs]")

To check if a feature is available:
    from src.optional import OLLAMA_AVAILABLE
    if OLLAMA_AVAILABLE:
        from src.optional.ollama import OllamaManager
"""

# Check for optional dependencies
try:
    from .ollama import OLLAMA_AVAILABLE
except ImportError:
    OLLAMA_AVAILABLE = False

__all__ = ["OLLAMA_AVAILABLE"]

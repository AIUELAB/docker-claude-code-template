"""
Ollama Integration (Optional)
=============================

This is an optional feature for local LLM capabilities.
To use this feature, install with: pip install ".[ollama]"
"""

from typing import Never

try:
    from .ollama_integration import (
        OllamaManager,
        code_review,
        explain_code,
        generate_tests,
        refactor_code,
    )

    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

    def _not_available(*args, **kwargs) -> Never:
        raise ImportError(
            "Ollama integration is not installed. " "Please install with: pip install '.[ollama]'"
        )

    OllamaManager = _not_available
    code_review = _not_available
    explain_code = _not_available
    generate_tests = _not_available
    refactor_code = _not_available

__all__ = [
    "OLLAMA_AVAILABLE",
    "OllamaManager",
    "code_review",
    "explain_code",
    "generate_tests",
    "refactor_code",
]

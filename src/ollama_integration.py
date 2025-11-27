"""
Compatibility wrapper for optional Ollama integration.

Some test modules import `src.ollama_integration` directly. This module
re-exports the optional implementation located under
`src.optional.ollama.ollama_integration`.
"""

from __future__ import annotations

try:
    from src.optional.ollama.ollama_integration import *  # noqa: F401,F403
except Exception as exc:  # pragma: no cover
    raise ImportError(
        "Optional Ollama integration is not available. "
        "Install the dependencies listed in requirements-ollama.txt."
    ) from exc

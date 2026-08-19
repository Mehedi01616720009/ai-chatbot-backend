"""
LLM provider selector.

This module exposes a single `call_llm` function to the rest of the app.
To switch the active LLM provider, change the import below — nothing else
in the codebase needs to change.

Available providers:
    from app.services.llm_openrouter import call_llm   ← OpenRouter (active)
    from app.services.llm_anthropic import call_llm    ← Anthropic Claude (direct)

Each provider module implements the same interface:
    call_llm(query: str, context: str) -> str
"""

# ── Active provider ───────────────────────────────────────────────────────────
from app.services.llm_openrouter import call_llm  # noqa: F401

# To switch to Anthropic, replace the line above with:
# from app.services.llm_anthropic import call_llm  # noqa: F401
# ─────────────────────────────────────────────────────────────────────────────

__all__ = ["call_llm"]

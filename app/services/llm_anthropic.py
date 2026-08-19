"""
Anthropic Claude LLM service.

Implements the standard LLM provider interface:
    call_llm(query: str, context: str) -> str

To activate: in llm.py, change the import to:
    from app.services.llm_anthropic import call_llm
"""

import anthropic

from app.config import settings

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """You are a helpful merchant assistant. \
Answer the user's question using ONLY the product information provided below. \
Do not hallucinate or invent products not listed in the context. \
If the answer cannot be found in the context, say so clearly.

PRODUCT CONTEXT:
{context}"""


def call_llm(query: str, context: str) -> str:
    """
    Call Anthropic Claude grounded by RAG context.
    Returns the assistant's response as a plain string.
    """
    message = _client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1024,
        system=SYSTEM_PROMPT.format(context=context),
        messages=[{"role": "user", "content": query}],
    )
    return message.content[0].text

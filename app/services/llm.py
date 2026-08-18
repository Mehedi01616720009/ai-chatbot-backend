"""
Anthropic Claude LLM wrapper.
Builds a grounded prompt from RAG context and returns the model's answer.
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
    Call Anthropic Claude with the user query grounded by RAG context.
    Returns the assistant's response as a plain string.
    """
    message = _client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=1024,
        system=SYSTEM_PROMPT.format(context=context),
        messages=[{"role": "user", "content": query}],
    )
    return message.content[0].text

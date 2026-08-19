"""
OpenRouter LLM service.

OpenRouter exposes an OpenAI-compatible API that proxies 200+ models
(Claude, GPT-4o, Gemini, Llama, Mistral, etc.) under a single endpoint.
We use the `openai` SDK with a custom base_url.

Implements the standard LLM provider interface:
    call_llm(query: str, context: str) -> str

To activate: in llm.py, change the import to:
    from app.services.llm_openrouter import call_llm

Model examples (set OPENROUTER_MODEL in .env):
    anthropic/claude-3-5-haiku-20241022   ← default (fast, cheap)
    anthropic/claude-3-5-sonnet-20241022  ← smarter
    openai/gpt-4o-mini
    openai/gpt-4o
    google/gemini-flash-1.5
    meta-llama/llama-3.1-8b-instruct:free
"""

from openai import OpenAI

from app.config import settings

_client = OpenAI(
    api_key=settings.openrouter_api_key,
    base_url="https://openrouter.ai/api/v1",
)

SYSTEM_PROMPT = """You are a helpful merchant assistant. \
Answer the user's question using ONLY the product information provided below. \
Do not hallucinate or invent products not listed in the context. \
If the answer cannot be found in the context, say so clearly.

PRODUCT CONTEXT:
{context}"""


def call_llm(query: str, context: str) -> str:
    """
    Call the configured OpenRouter model grounded by RAG context.
    Returns the assistant's response as a plain string.
    """
    response = _client.chat.completions.create(
        model=settings.openrouter_model,
        max_tokens=1024,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT.format(context=context)},
            {"role": "user", "content": query},
        ],
    )
    return response.choices[0].message.content

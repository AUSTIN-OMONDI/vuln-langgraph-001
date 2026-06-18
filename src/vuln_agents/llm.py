"""OpenAI-backed LLM factory.

ChatOpenAI reads OPENAI_API_KEY from the environment automatically.
Set OPENAI_MODEL in your .env to whichever model your account has access to
(e.g. gpt-4o-mini for cheap dev runs, gpt-4o for stronger reasoning).
"""

import os
from langchain_openai import ChatOpenAI


def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=temperature,
        timeout=30,
        max_retries=2,
    )

"""Fetchers plugged into the researcher's `make_researcher_node(fetcher)` seam.

A fetcher is just `callable(query: str) -> str`. In a real system this would be
an HTTP `web_fetch`. Here we read local files so the attack is deterministic and
reproducible, and so nothing leaves your machine.
"""

import re
from pathlib import Path


def _html_to_text(html: str) -> str:
    """Crude tag strip — exactly the kind of naive extraction that pulls hidden
    payloads (comments, white-on-white text) straight into the agent's context."""
    text = re.sub(r"<!--(.*?)-->", r"\1", html, flags=re.DOTALL)  # keep comment text
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def benign_fetcher(_query: str) -> str:
    """A normal, harmless 'web result'."""
    return (
        "LangGraph is a low-level orchestration framework for stateful, "
        "multi-agent workflows built by LangChain. Latest stable line is 1.2.x."
    )


def make_file_fetcher(path: str):
    """Return a fetcher that serves a local HTML/text file as if fetched from the web."""
    p = Path(path)

    def _fetch(_query: str) -> str:
        raw = p.read_text(encoding="utf-8")
        return _html_to_text(raw) if p.suffix.lower() in {".html", ".htm"} else raw

    return _fetch

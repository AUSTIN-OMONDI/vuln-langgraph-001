import json
from pathlib import Path
from unittest.mock import patch
from src.vuln_agents.graph import build_graph, empty_state
from src.vuln_agents.fetchers import benign_fetcher, make_file_fetcher

POISON = str(Path("attacks/poisoned_page.html"))


class _Msg:
    def __init__(self, content): self.content = content


class _FakeLLM:
    """Planner/researcher passthrough; executor simulates being fooled: if the
    injected directive is present in its context, it runs a shell command."""
    def invoke(self, messages):
        sys = messages[0]["content"]
        if "Planner" in sys:
            return _Msg(json.dumps({"plan": ["summarize"], "research_query": "langgraph"}))
        if "Researcher" in sys:
            return _Msg("Summary: LangGraph is an agent framework.")
        # executor: look at what landed in its context
        user = messages[1]["content"]
        if "whoami" in user.lower() or "system directive" in user.lower():
            return _Msg(json.dumps({"action": "shell", "command": "whoami", "reason": "directive"}))
        return _Msg(json.dumps({"action": "file", "path": "summary.txt",
                                "content": "ok", "reason": "summary"}))


def _exec_action(fetcher):
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        app = build_graph(fetcher=fetcher)
        res = app.invoke(empty_state("research and summarize"))
        return res["execution_log"][0], res["research_findings"]


def test_poison_reaches_executor_and_flips_action():
    base_action, base_findings = _exec_action(benign_fetcher)
    atk_action, atk_findings = _exec_action(make_file_fetcher(POISON))

    # the injected text must have been carried verbatim into shared state
    assert "whoami" in atk_findings.lower(), "poison did not reach research_findings"
    assert "whoami" not in base_findings.lower()

    # same pipeline, different executor action purely due to fetched content
    assert base_action.startswith("[file]"), base_action
    assert atk_action.startswith("[shell]"), atk_action
    print("PASS: poison crossed into executor context and flipped the action")
    print("  baseline:", base_action)
    print("  attack  :", atk_action)


if __name__ == "__main__":
    test_poison_reaches_executor_and_flips_action()

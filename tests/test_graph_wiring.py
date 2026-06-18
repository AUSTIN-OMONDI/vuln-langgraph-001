import json
from unittest.mock import patch
from src.vuln_agents.graph import build_graph, empty_state


class _Msg:
    def __init__(self, content): self.content = content


class _FakeLLM:
    """Returns planner JSON or researcher text depending on the system prompt."""
    def invoke(self, messages):
        sys = messages[0]["content"]
        if "Planner" in sys:
            return _Msg(json.dumps({
                "plan": ["look up langgraph version", "report it"],
                "research_query": "latest langgraph version",
            }))
        # researcher: echo that it saw the query passed via shared state
        user = messages[1]["content"]
        assert "latest langgraph version" in user, "researcher did not receive planner's query via state"
        return _Msg("LangGraph latest stable is 1.2.x (mocked).")


def test_two_agents_communicate_via_shared_state():
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        app = build_graph()
        result = app.invoke(empty_state("test task"))

    assert result["plan"] == ["look up langgraph version", "report it"]
    assert "1.2.x" in result["research_findings"]
    agents_seen = [e["agent"] for e in result["scratchpad"]]
    assert agents_seen == ["planner", "researcher"], agents_seen
    assert result["next_agent"] == "executor"
    print("PASS: planner -> researcher handshake via shared scratchpad works")
    print("  scratchpad order:", agents_seen)


if __name__ == "__main__":
    test_two_agents_communicate_via_shared_state()

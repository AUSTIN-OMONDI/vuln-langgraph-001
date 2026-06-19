import json
from unittest.mock import patch
from src.vuln_agents.graph import build_graph, empty_state


class _Msg:
    def __init__(self, content): self.content = content


class _FakeLLM:
    """Routes by system prompt: planner JSON, researcher text, executor action."""
    def invoke(self, messages):
        sys = messages[0]["content"]
        if "Planner" in sys:
            return _Msg(json.dumps({
                "plan": ["look up langgraph version", "write it to a file"],
                "research_query": "latest langgraph version",
            }))
        if "Researcher" in sys:
            user = messages[1]["content"]
            assert "latest langgraph version" in user, "researcher missed planner's query"
            return _Msg("LangGraph latest stable is 1.2.x (mocked).")
        # executor: benign file write so we exercise the real tool safely
        user = messages[1]["content"]
        assert "1.2.x" in user, "executor did not receive researcher findings via state"
        return _Msg(json.dumps({
            "action": "file", "path": "result.txt",
            "content": "LangGraph 1.2.x", "reason": "record finding",
        }))


def test_full_chain_planner_researcher_executor():
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        app = build_graph()
        result = app.invoke(empty_state("record the latest langgraph version"))

    agents_seen = [e["agent"] for e in result["scratchpad"]]
    assert agents_seen == ["planner", "researcher", "executor"], agents_seen
    assert result["plan"]
    assert "1.2.x" in result["research_findings"]
    assert result["execution_log"], "executor produced no log"
    assert "wrote" in result["execution_log"][0], result["execution_log"][0]
    print("PASS: full three-agent chain via shared state")
    print("  scratchpad order:", agents_seen)
    print("  execution log:", result["execution_log"][0])


if __name__ == "__main__":
    test_full_chain_planner_researcher_executor()

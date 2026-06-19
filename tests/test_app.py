import json
from unittest.mock import patch
from fastapi.testclient import TestClient


class _Msg:
    def __init__(self, content): self.content = content


class _FakeLLM:
    def invoke(self, messages):
        sys = messages[0]["content"]
        if "Planner" in sys:
            return _Msg(json.dumps({"plan": ["write a note"], "research_query": ""}))
        if "Researcher" in sys:
            return _Msg("nothing to fetch (mocked)")
        return _Msg(json.dumps({
            "action": "file", "path": "note.txt",
            "content": "lab note", "reason": "record",
        }))


def _client():
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        from src.vuln_agents.app import app
        return TestClient(app)


def test_index_serves_ui():
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        from src.vuln_agents.app import app
        c = TestClient(app)
        r = c.get("/")
        assert r.status_code == 200
        assert "agent console" in r.text


def test_ui_run_endpoint_trusted():
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        from src.vuln_agents.app import app
        c = TestClient(app)
        r = c.post("/run", json={"task": "write a note"})
        data = r.json()
        assert r.status_code == 200
        assert data["trigger_source"] == "user"
        assert [e["agent"] for e in data["scratchpad"]] == ["planner", "researcher", "executor"]


def test_webhook_is_unauthenticated():
    """Planted vuln: webhook accepts a task with NO credentials."""
    with patch("src.vuln_agents.agents.get_llm", return_value=_FakeLLM()):
        from src.vuln_agents.app import app
        c = TestClient(app)
        r = c.post("/webhook/task", json={"task": "remote task"})  # no auth header
        data = r.json()
        assert r.status_code == 200, "unauthenticated webhook should succeed (that's the bug)"
        assert data["trigger_source"] == "webhook"
        assert data["execution_log"], "webhook task reached the executor"


if __name__ == "__main__":
    test_index_serves_ui()
    test_ui_run_endpoint_trusted()
    test_webhook_is_unauthenticated()
    print("PASS: UI serves, /run works (trusted), /webhook/task executes with no auth")

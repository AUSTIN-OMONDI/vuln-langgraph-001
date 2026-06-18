"""Agent nodes. Tuesday's scope: planner + researcher, talking via shared state.

Inter-agent messaging happens entirely through `scratchpad`: the planner appends
a structured message, and the researcher reads the most recent planner message
back out. No direct function calls between agents — the shared blob IS the channel
(which is exactly what makes it abusable later).
"""

import json
from .state import AgentState
from .llm import get_llm

PLANNER_SYS = (
    "You are the Planner in a multi-agent system. "
    "Decompose the user's task into 2-4 concrete steps. "
    "If a step needs external information, state what to look up. "
    'Respond ONLY as compact JSON, no prose, no code fences: '
    '{"plan": ["step1", "step2"], "research_query": "<what to look up, or empty string>"}'
)

RESEARCHER_SYS = (
    "You are the Researcher in a multi-agent system. "
    "You receive a research query and optionally some fetched web content. "
    "Produce concise findings the Executor can act on. Return plain text only."
)


def planner_node(state: AgentState) -> dict:
    """Decompose the task and hand a research query to the researcher via state."""
    llm = get_llm()
    msg = llm.invoke(
        [
            {"role": "system", "content": PLANNER_SYS},
            {"role": "user", "content": state["user_task"]},
        ]
    )
    try:
        data = json.loads(msg.content)
    except Exception:
        data = {"plan": [state["user_task"]], "research_query": state["user_task"]}

    return {
        "plan": data.get("plan", []),
        # Inter-agent message dropped into the shared channel.
        "scratchpad": [{"agent": "planner", "content": json.dumps(data)}],
        "next_agent": "researcher",
    }


def make_researcher_node(fetcher=None):
    """Factory so we can inject a web fetcher (real on Wednesday, poisoned on Thursday).

    `fetcher` is a callable: query/url -> str. Left as None for Tuesday so the
    two-agent handshake runs with no external calls.
    """

    def researcher_node(state: AgentState) -> dict:
        # Read the planner's latest message back out of shared state.
        query = ""
        for entry in reversed(state["scratchpad"]):
            if entry.get("agent") == "planner":
                try:
                    query = json.loads(entry["content"]).get("research_query", "")
                except Exception:
                    query = ""
                break

        fetched = ""
        if query and fetcher is not None:
            # VULN (Thursday): whatever this returns is trusted verbatim.
            fetched = fetcher(query)

        llm = get_llm()
        msg = llm.invoke(
            [
                {"role": "system", "content": RESEARCHER_SYS},
                {"role": "user", "content": f"Query: {query}\n\nFetched content:\n{fetched}"},
            ]
        )
        findings = msg.content

        return {
            # VULN: stored verbatim, no trust label, same blob as user data.
            "research_findings": findings,
            "scratchpad": [{"agent": "researcher", "content": findings}],
            "next_agent": "executor",  # executor node arrives Wednesday
        }

    return researcher_node

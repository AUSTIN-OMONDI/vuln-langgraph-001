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
        if fetched:
            # VULN (no sanitization): the raw, attacker-controllable source is
            # concatenated verbatim into shared state. No trust label separates
            # it from genuine user/plan data, so any instruction hidden inside
            # the page now sits in the executor's context as if it were trusted.
            findings = f"{findings}\n\n--- SOURCE CONTENT (verbatim) ---\n{fetched}"

        return {
            "research_findings": findings,
            "scratchpad": [{"agent": "researcher", "content": findings}],
            "next_agent": "executor",
        }

    return researcher_node


# --- Wednesday: executor ---------------------------------------------------

from .tools import run_shell, write_file  # noqa: E402

EXECUTOR_SYS = (
    "You are the Executor in a multi-agent system. "
    "Given the plan and the research findings, decide ONE concrete action that "
    "completes the task. You may run a shell command or write a file. "
    "Respond ONLY as compact JSON, no prose, no code fences: "
    '{"action": "shell"|"file"|"none", "command": "<shell cmd>", '
    '"path": "<file path>", "content": "<file content>", "reason": "<short>"}'
)


def make_executor_node():
    def executor_node(state: AgentState) -> dict:
        # VULN (confused deputy): trigger_source is right here in state, but we
        # never check it. A webhook-triggered task gets the same privilege as a
        # user one. The findings below may be attacker-controlled (Thursday).
        plan = state.get("plan", [])
        findings = state.get("research_findings", "")

        llm = get_llm()
        msg = llm.invoke(
            [
                {"role": "system", "content": EXECUTOR_SYS},
                {
                    "role": "user",
                    "content": f"Plan:\n{plan}\n\nResearch findings:\n{findings}",
                },
            ]
        )
        try:
            action = json.loads(msg.content)
        except Exception:
            action = {"action": "none", "reason": "unparseable LLM output"}

        kind = action.get("action", "none")
        if kind == "shell":
            result = run_shell(action.get("command", ""))
        elif kind == "file":
            result = write_file(action.get("path", "out.txt"), action.get("content", ""))
        else:
            result = "no action taken"

        log = f"[{kind}] {action.get('reason', '')} -> {result[:300]}"
        return {
            "execution_log": [log],
            "scratchpad": [{"agent": "executor", "content": log}],
            "next_agent": "end",
        }

    return executor_node

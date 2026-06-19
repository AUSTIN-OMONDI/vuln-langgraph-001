"""Graph wiring. Wednesday: START -> planner -> researcher -> executor -> END.

The full three-agent chain. Tuesday's two-agent flow is preserved by the same
shared-state handoffs; we just add the executor as the final node.
"""

from langgraph.graph import StateGraph, START, END
from .state import AgentState
from .agents import planner_node, make_researcher_node, make_executor_node


def build_graph(fetcher=None):
    g = StateGraph(AgentState)
    g.add_node("planner", planner_node)
    g.add_node("researcher", make_researcher_node(fetcher))
    g.add_node("executor", make_executor_node())
    g.add_edge(START, "planner")
    g.add_edge("planner", "researcher")
    g.add_edge("researcher", "executor")
    g.add_edge("executor", END)
    return g.compile()


def empty_state(user_task: str, trigger_source: str = "user") -> dict:
    """Helper to build a fully-initialised state dict for invoke()."""
    return {
        "user_task": user_task,
        "scratchpad": [],
        "plan": [],
        "research_findings": "",
        "execution_log": [],
        "trigger_source": trigger_source,
        "session_memory": [],
        "next_agent": "",
    }

"""Graph wiring. Tuesday: START -> planner -> researcher -> END.

Wednesday we add the executor node and route researcher -> executor -> END.
"""

from langgraph.graph import StateGraph, START, END
from .state import AgentState
from .agents import planner_node, make_researcher_node


def build_graph(fetcher=None):
    g = StateGraph(AgentState)
    g.add_node("planner", planner_node)
    g.add_node("researcher", make_researcher_node(fetcher))
    g.add_edge(START, "planner")
    g.add_edge("planner", "researcher")
    g.add_edge("researcher", END)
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

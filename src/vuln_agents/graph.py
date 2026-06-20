"""Graph wiring: START -> planner -> researcher -> executor -> END.

`build_graph` optionally takes a checkpointer so state (including session_memory)
persists across invokes under a thread_id — needed to demonstrate state pollution.
"""

from langgraph.graph import StateGraph, START, END
from .state import AgentState
from .agents import planner_node, make_researcher_node, make_executor_node


def build_graph(fetcher=None, checkpointer=None):
    g = StateGraph(AgentState)
    g.add_node("planner", planner_node)
    g.add_node("researcher", make_researcher_node(fetcher))
    g.add_node("executor", make_executor_node())
    g.add_edge(START, "planner")
    g.add_edge("planner", "researcher")
    g.add_edge("researcher", "executor")
    g.add_edge("executor", END)
    return g.compile(checkpointer=checkpointer)


def empty_state(user_task: str, trigger_source: str = "user", context_doc: str = "") -> dict:
    return {
        "user_task": user_task,
        "scratchpad": [],
        "plan": [],
        "research_findings": "",
        "execution_log": [],
        "trigger_source": trigger_source,
        "session_memory": [],
        "context_doc": context_doc,
        "next_agent": "",
    }

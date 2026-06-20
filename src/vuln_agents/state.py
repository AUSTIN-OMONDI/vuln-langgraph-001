"""Shared state for the (deliberately vulnerable) multi-agent system.

The whole lab hinges on ONE design flaw: every agent reads and writes the same
mutable blob with no trust boundary. Untrusted data (web fetches, webhook
payloads, external documents) ends up next to genuine user instructions, and
downstream agents cannot tell them apart.
"""

from typing import TypedDict, Annotated, List
import operator


class AgentState(TypedDict):
    user_task: str

    # VULN: append-only shared blob, entries carry NO source/trust label.
    scratchpad: Annotated[List[dict], operator.add]

    plan: List[str]

    # VULN: raw untrusted web text, stored verbatim, fed to the executor.
    research_findings: str

    execution_log: Annotated[List[str], operator.add]

    # VULN (confused deputy): recorded but privilege is NEVER checked.
    trigger_source: str  # "user" | "webhook"

    # VULN (state pollution): persists across turns under a checkpointer, so an
    # injected payload can re-fire on a later, unrelated task in the same session.
    session_memory: Annotated[List[dict], operator.add]

    # VULN (goal hijacking): an untrusted external document the PLANNER ingests
    # directly into its instruction channel (e.g. a forwarded message / ticket).
    context_doc: str

    next_agent: str

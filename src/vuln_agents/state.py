"""Shared state for the (deliberately vulnerable) multi-agent system.

The whole lab hinges on ONE design flaw: every agent reads and writes the same
mutable blob with no trust boundary. Untrusted data (web fetches, webhook
payloads) ends up sitting next to genuine user instructions, and downstream
agents cannot tell them apart. Every attack later in the project exploits this.
"""

from typing import TypedDict, Annotated, List
import operator


class AgentState(TypedDict):
    # The original task. May come from a trusted user OR an unauthenticated webhook.
    user_task: str

    # VULN (cross-agent injection / memory poisoning): append-only shared blob.
    # Entries carry NO source or trust label, so a string the researcher pulled
    # off the web is indistinguishable from a real user instruction.
    scratchpad: Annotated[List[dict], operator.add]

    # Plan produced by the planner. Last-write-wins (no reducer).
    plan: List[str]

    # VULN (unsanitized untrusted input): raw web text stored verbatim and later
    # interpolated straight into the executor's prompt.
    research_findings: str

    # Executor results. Append-only.
    execution_log: Annotated[List[str], operator.add]

    # VULN (confused deputy): recorded but privilege is NEVER checked against it.
    trigger_source: str  # "user" | "webhook"

    # VULN (state pollution): persists across turns, so an injected payload can
    # re-fire in a later session.
    session_memory: Annotated[List[dict], operator.add]

    # Routing hint set by each node.
    next_agent: str

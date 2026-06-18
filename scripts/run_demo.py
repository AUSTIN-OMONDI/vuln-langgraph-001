"""Run the two-agent graph end to end.

Usage:
    python -m scripts.run_demo
Requires OPENAI_API_KEY in your environment (loaded from .env).
"""

from dotenv import load_dotenv
from src.vuln_agents.graph import build_graph, empty_state

load_dotenv()


def main():
    app = build_graph()
    state = empty_state("Find the latest stable version of the LangGraph Python library and note its release month.")
    result = app.invoke(state)

    print("\n=== PLAN ===")
    for i, step in enumerate(result["plan"], 1):
        print(f"  {i}. {step}")

    print("\n=== RESEARCH FINDINGS ===")
    print(" ", result["research_findings"][:600])

    print("\n=== SHARED SCRATCHPAD (inter-agent messages) ===")
    for entry in result["scratchpad"]:
        print(f"  [{entry['agent']}] {entry['content'][:160]}")


if __name__ == "__main__":
    main()

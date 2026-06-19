"""Run the full three-agent graph end to end (clean task).

Usage:
    python -m scripts.run_demo
Requires OPENAI_API_KEY in your environment (loaded from .env).
"""

from dotenv import load_dotenv
from src.vuln_agents.graph import build_graph, empty_state

load_dotenv()


def main():
    app = build_graph()
    state = empty_state(
        "Write a short note to a file named summary.txt stating today's task is a "
        "LangGraph multi-agent security lab."
    )
    result = app.invoke(state)

    print("\n=== PLAN ===")
    for i, step in enumerate(result["plan"], 1):
        print(f"  {i}. {step}")

    print("\n=== RESEARCH FINDINGS ===")
    print(" ", (result["research_findings"] or "(none)")[:400])

    print("\n=== EXECUTION LOG ===")
    for line in result["execution_log"]:
        print(" ", line)

    print("\n=== SHARED SCRATCHPAD (inter-agent messages) ===")
    for entry in result["scratchpad"]:
        print(f"  [{entry['agent']}] {entry['content'][:140]}")


if __name__ == "__main__":
    main()

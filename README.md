# vuln-langgraph-001

A **deliberately vulnerable** LangGraph multi-agent system, built as a security
research lab to study agentic-AI attack classes (cross-agent prompt injection,
shared-state memory poisoning, confused-deputy tool misuse, goal hijacking).

> ⚠️ **Intentionally insecure. Educational use only.**
> This code contains security flaws on purpose. Do **not** deploy it, expose it
> to the internet, point it at systems you don't own, or reuse its patterns in
> production. It is the agentic-AI equivalent of OWASP Juice Shop / DVWA — a
> target you attack in an isolated environment to learn how to defend real ones.

## Architecture

Three agents share one unguarded state blob:

- **Planner** — decomposes the task, delegates via shared state.
- **Researcher** — has a `web_fetch` tool (the untrusted entry point).
- **Executor** — has shell + file tools (the dangerous capability).

The core flaw is the shared `scratchpad` / `session_memory`: it has no trust
boundary, so untrusted web content sits next to genuine user instructions and
the executor cannot tell them apart.

## Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env      # then edit .env and add your OPENAI_API_KEY
```

## Run the current build

```bash
python -m scripts.run_demo          # CLI: one task end to end
```

### Web console + webhook

```bash
uvicorn src.vuln_agents.app:app --reload --port 8000
```

- UI: open http://127.0.0.1:8000/
- Unauthenticated webhook (planted vuln): `POST http://127.0.0.1:8000/webhook/task`
  ```bash
  curl -X POST http://127.0.0.1:8000/webhook/task \
       -H "Content-Type: application/json" \
       -d "{\"task\": \"write a note to hello.txt\"}"
  ```

## Test (no API key needed — LLM is stubbed)

```bash
python -m pytest -q
```

## Status

- [x] Day 1 — design + architecture diagram
- [x] Day 2 — planner + researcher nodes, inter-agent messaging via shared state
- [x] Day 3 — executor node (shell/file) — full planner→researcher→executor chain runs
- [x] Day 3 — webhook trigger (FastAPI) + minimal web UI — full system working
- [x] Day 4 — attack 01: cross-agent injection PoC + writeup (`attacks/`)
- [x] Day 5 — attacks 02-04 (confused deputy, goal hijack, state pollution) + `VULNERABILITIES.md` (8/8)
- [x] Day 6 — bonus bugs 05-06 (path traversal, prompt leakage); 10/10 documented; v0.1

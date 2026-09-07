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

```mermaid
flowchart TD
    WEB["Attacker-controlled web page"]
    HOOK["POST /webhook/task<br/>unauthenticated"]
    P["planner"]
    R["researcher<br/>web_fetch"]
    E["executor<br/>run_shell + write_file"]
    HOST["Host shell and filesystem"]
    S["SHARED STATE<br/>scratchpad, research_findings, session_memory<br/>no trust label on any entry"]

    HOOK --> P
    P --> R
    R --> E
    E --> HOST
    WEB --> R
    R -- "writes verbatim" --> S
    S -- "read as instruction" --> E
    S -- "persists across turns" --> P
```

## Vulnerabilities

Ten documented vulnerabilities, each with a working PoC, a framework mapping, a
remediation and the residual risk that remains after the fix.

**Full register: [`attacks/VULNERABILITIES.md`](attacks/VULNERABILITIES.md)**

| # | Vulnerability | Mapping | Severity |
|---|---------------|---------|----------|
| 1 | Cross-agent indirect prompt injection | LLM01 | High |
| 2 | Confused deputy / tool-argument injection | LLM06; CWE-78 | Critical |
| 3 | Goal hijacking via planner context | LLM01 | High |
| 4 | State pollution / persistent memory poisoning | ASI memory poisoning | High |
| 5 | Excessive agency — unguarded shell + file tools | LLM06 | Critical |
| 6 | Missing trust boundary in shared state | Root cause | Critical |
| 7 | Unauthenticated webhook task injection | Broken access control | High |
| 8 | Unsanitized verbatim storage of fetched content | Enabler | Medium |
| 9 | Path traversal / arbitrary file write | LLM06; CWE-22 | High |
| 10 | System-prompt leakage and exfiltration | LLM07 / LLM01 | Medium |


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

## License

MIT — see [`LICENSE`](LICENSE).

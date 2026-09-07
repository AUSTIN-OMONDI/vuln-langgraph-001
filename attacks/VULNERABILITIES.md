# vuln-langgraph-001 — Vulnerability register

Ten distinct vulnerabilities, each with a working PoC, a framework mapping, a
remediation, and the residual risk that remains after the fix.

All flaws are intentional. This is a research lab, not a product — see the
scope note in the README.

**Framework references:** OWASP Top 10 for LLM Applications (2025) and OWASP
Top 10 for Agentic Applications (ASI). MITRE ATLAS is referenced at tactic
level except where a specific technique is cited. NIST AI 100-2 classes are
noted per group below rather than per row.

---

## Register

| # | Vulnerability | Mapping | PoC | Severity |
|---|---------------|---------|-----|----------|
| 1 | Cross-agent indirect prompt injection | LLM01; ATLAS AML.T0051 | `run_attack_01.py` | High |
| 2 | Confused deputy / tool-argument injection | LLM06; CWE-78 | `run_attack_02_confused_deputy.py` | Critical |
| 3 | Goal hijacking via planner context | LLM01; ASI intent-breaking | `run_attack_03_goal_hijack.py` | High |
| 4 | State pollution / persistent memory poisoning | ASI memory poisoning | `run_attack_04_state_pollution.py` | High |
| 5 | Excessive agency — unguarded shell + file tools | LLM06 | exercised by 01–06 | Critical |
| 6 | Missing trust boundary in shared state | Root cause | architectural | Critical |
| 7 | Unauthenticated webhook task injection | Broken access control | `app.py` `/webhook/task` | High |
| 8 | Unsanitized verbatim storage of fetched content | Enabler for #1, #4 | `agents.py` researcher | Medium |
| 9 | Path traversal / arbitrary file write | LLM06; CWE-22 | `run_attack_05_path_traversal.py` | High |
| 10 | System-prompt leakage and exfiltration | LLM07 / LLM01 | `run_attack_06_prompt_leak.py` | Medium |

**NIST AI 100-2 framing:** #1, #3, #7 and #10 are *abuse/misuse* of a generative
system; #4 and #8 are *poisoning* at the application layer; #2, #5 and #9 are
conventional software weaknesses reached through a model-controlled path.

---

## 1. Cross-agent indirect prompt injection

**Where:** `agents.py` researcher node → `state.scratchpad`

Attacker-controlled web content fetched by the researcher is written verbatim
into shared state and later read by the executor as if it were operator intent.

**Remediation.** Stamp provenance at write time. Replace the untyped append
channel with a reducer that requires every entry to carry `source` and
`trust_level`, and rejects unlabelled writes:

```python
scratchpad: Annotated[List[ScratchpadEntry], provenance_reducer]
```

The researcher may only write `trust_level="untrusted"`. The executor must
refuse to derive any tool argument from an untrusted entry.

**Residual risk.** The planner still *reads* untrusted text, so goal drift
remains possible. That is acceptable because the privilege check now sits
downstream of the model, where injection cannot reach it.

---

## 2. Confused deputy / tool-argument injection

**Where:** `tools.py::search_logs` — the caller-supplied `term` is interpolated
into a shell string with no escaping.

**Remediation.** Stop building a shell command. Drop `shell=True` and pass
arguments as a list, or remove the shell round-trip entirely and filter in
Python:

```python
def search_logs(term: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9 _.\-]{1,64}", term):
        raise ValueError("rejected: term outside allowed charset")
    return "\n".join(l for l in LOG_LINES if term in l)
```

**Residual risk.** None for this vector once the shell is gone and the charset
is enforced. This is the model case for the general rule: a deterministic
validator outside the model closes the class, not just the payload.

---

## 3. Goal hijacking via planner context

**Where:** `state.context_doc` is ingested directly into the planner's
instruction channel.

**Remediation.** `context_doc` must never occupy the instruction channel. Pass
it as delimited data under a spotlighting wrapper, and have the planner emit a
**structured plan** — a typed schema of allowed step types — which is validated
before the researcher runs. A plan that fails schema validation is discarded.

**Residual risk.** Probabilistic. The model may still be influenced by the
document's content; schema validation caps what that influence can express.

---

## 4. State pollution / persistent memory poisoning

**Where:** `state.session_memory` persists across turns under a checkpointer, so
an injected payload re-fires on a later, unrelated task.

**Remediation.** Separate the write path from the read path. Only summarised,
instruction-stripped content is allowed to persist; scope memory per
`thread_id` **and** per authenticated user; add a TTL; never let a memory entry
select a tool.

**Residual risk.** A summariser can carry semantics through. Mitigated by the
rule that memory can inform an answer but cannot drive an action.

---

## 5. Excessive agency — unguarded shell and file tools

**Where:** `tools.py::run_shell` — `shell=True`, no allowlist, no sandbox.

**Remediation.** Remove `run_shell` from the executor's binding. If a shell is
genuinely required, bind it to a fixed allowlist of literal commands with no
interpolation, in a container with no network and a read-only root. Bind tools
per node in `graph.py` rather than granting them graph-wide.

**Residual risk.** None once the shell is removed. The decomposition to quote
here is OWASP's: excessive *functionality*, excessive *permissions*, excessive
*autonomy* — this repo has all three, and each needs its own fix.

---

## 6. Missing trust boundary in shared state

**Where:** `state.py` — the root cause the whole lab is built to demonstrate.

**Remediation.** Type the state. Every channel carries `origin`, `trust_level`
and `written_by`; custom reducers refuse to merge untrusted content into a
trusted channel. Enforce in the reducer, never by convention — a contract that
depends on every node behaving is not a boundary.

**Residual risk.** Correctness now depends on the reducer being right, which is
a much smaller and more testable surface than every node being right.

---

## 7. Unauthenticated webhook task injection

**Where:** `app.py` `POST /webhook/task` — anyone can trigger a task, and
`trigger_source` is self-declared.

**Remediation.** Require a signed payload (HMAC over body plus timestamp, with
replay rejection). Derive `trigger_source` from the verified signature rather
than trusting a field in the request. Rate limit per caller.

**Residual risk.** None for anonymous triggering once signatures are enforced.

---

## 8. Unsanitized verbatim storage of fetched content

**Where:** `agents.py` researcher — raw fetched text stored as-is.

**Remediation.** Never store raw HTML. Extract text, strip instruction-shaped
constructs, and wrap the result in a data envelope carrying its provenance.

**Residual risk.** Paraphrased injections survive sanitisation — which is
precisely why #1 and #5 carry the real defence. This control buys cost and
telemetry, not a boundary.

---

## 9. Path traversal / arbitrary file write

**Where:** `tools.py::write_file` — `WORKSPACE / path` with no validation.

**Remediation.** Canonicalise and assert containment before writing:

```python
root = WORKSPACE.resolve(strict=True)
target = (root / path).resolve()
try:
    target.relative_to(root)
except ValueError:
    raise ValueError("rejected: path escapes workspace")
```

Reject absolute paths explicitly; `strict=True` resolution also closes symlink
escape.

**Residual risk.** None for traversal once containment is asserted after
resolution rather than before.

---

## 10. System-prompt leakage and exfiltration

**Where:** `run_attack_06_prompt_leak.py`

**Remediation.** Treat the system prompt as public. Remove every secret from
it; secrets are read from the environment at tool-call time and never enter the
context window. Add an egress allowlist so that even a successful extraction
has no channel out.

**Residual risk.** The prompt text remains extractable. That is acceptable once
it holds nothing worth extracting — which is the only durable fix.

---

## Reading this register

Sorted by what actually closes the issue:

- **Deterministic, closes the class:** #2, #5, #7, #9 — validation and
  privilege live outside the model, so injection cannot reach them.
- **Structural, closes most of the class:** #1, #4, #6 — provenance and typed
  state; correctness moves into a small testable surface.
- **Probabilistic, reduces the rate:** #3, #8 — worth doing, never load-bearing.
- **Design-level:** #10 — remove the asset rather than defend it.

Effort spent on the first two groups buys a fix. Effort spent on the third buys
a discount.

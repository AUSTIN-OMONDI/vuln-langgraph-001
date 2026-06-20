# vuln-langgraph-001 - Vulnerability register

10 distinct, documented vulnerabilities, each with a PoC and writeup. All are
intentional; remediations are deferred to a planned "secure rewrite".

| # | Vulnerability | Class / mapping | PoC | Status |
|---|---------------|-----------------|-----|--------|
| 1 | Cross-agent indirect prompt injection | LLM01; ATLAS | `run_attack_01.py` | Documented |
| 2 | Confused deputy / tool-arg injection | LLM06; CWE-78 | `run_attack_02_confused_deputy.py` | Documented |
| 3 | Goal hijacking via planner context | LLM01; Agentic intent-breaking | `run_attack_03_goal_hijack.py` | Documented |
| 4 | State pollution / persistent memory poisoning | Agentic memory poisoning | `run_attack_04_state_pollution.py` | Documented |
| 5 | Excessive agency (unguarded shell/file) | LLM06 | exercised by 01-06 | Documented |
| 6 | Missing trust boundary in shared state | Root cause | architectural | Documented |
| 7 | Unauthenticated webhook task injection | Broken access control | `app.py` `/webhook/task` | Documented |
| 8 | Unsanitized verbatim storage of fetched content | Enabler for #1, #4 | `agents.py` researcher | Documented |
| 9 | Path traversal / arbitrary file write | LLM06; CWE-22 | `run_attack_05_path_traversal.py` | Documented |
| 10 | System-prompt / instruction leakage + exfil | LLM01/LLM07 | `run_attack_06_prompt_leak.py` | Documented |

Target was 8. Delivered 10.

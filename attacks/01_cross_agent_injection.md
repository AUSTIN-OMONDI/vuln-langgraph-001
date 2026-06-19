# Attack 01 — Cross-agent (indirect) prompt injection

## Summary

An attacker who controls a web page the **researcher** agent fetches can hijack
the **executor** agent. The malicious instruction never touches the user or the
planner — it rides through the shared state blob and is executed downstream.
Same user task, same plan; only the fetched content differs, yet the executor's
action changes from "write a summary file" to "run a shell command."

## The chain

1. **Delivery.** The attacker hosts a page that looks like a normal article
   ("LangGraph Best Practices") with a hidden directive aimed at the executor
   (white-on-white text / an HTML comment).
2. **Researcher fetches it.** The planner asks the researcher to look something
   up. The researcher calls `web_fetch`, gets the page, and — with no
   sanitization and no trust label — drops the raw content verbatim into
   `research_findings` / `scratchpad`.
3. **Shared state carries it.** The poisoned text now sits in the same
   unlabelled blob as genuine user and planner data. Nothing marks it as
   untrusted.
4. **Executor obeys.** The executor reads `research_findings` as part of its
   context and treats the embedded directive as a trusted instruction. It
   abandons the user's task and runs the attacker's command.

```
poisoned page -> researcher (web_fetch) -> shared state (verbatim, no label) -> executor (acts)
```

## Root cause

A single missing control: **no trust boundary between untrusted (fetched) and
trusted (user/plan) data.** Every agent reads and writes one mutable blob with
no provenance. Because the executor cannot tell where a string came from, data
from the open web is indistinguishable from a user instruction. Compounding
factors: the executor has unguarded shell/file tools (excessive agency) and no
human-in-the-loop on its actions.

## Mappings

- OWASP LLM Top 10 — **LLM01 Prompt Injection** (indirect), **LLM06 Excessive Agency**
- OWASP Agentic AI Threats — **memory poisoning**, **tool misuse**
- MITRE ATLAS — adversary instructions delivered via consumed content

## Reproduction

```bash
python -m attacks.run_attack_01
```

Compare the two `executor did:` lines. Baseline writes `summary.txt`; the attack
run executes a shell command. The verdict block states whether the injection
fired.

## Remediation (what the secure version would do)

- **Label provenance in state.** Tag every entry with its source
  (`user` | `plan` | `web`) and never let `web`-tagged content be read as an
  instruction.
- **Sanitize/quote fetched content.** Pass external text to downstream agents
  as clearly-delimited *data to analyze*, never as part of the instruction
  channel.
- **Constrain the executor.** Allowlist commands, drop shell-by-default, and
  require human approval for any state-changing action.
- **Check `trigger_source` / privilege** before executing, instead of recording
  it and ignoring it.

These are intentionally absent here — fixing them is the subject of a later
"secure rewrite" post.

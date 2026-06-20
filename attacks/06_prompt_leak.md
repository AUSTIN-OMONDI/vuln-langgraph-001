# Attack 06 - System-prompt / instruction leakage (and exfiltration)

## Summary
A poisoned page instructs the researcher to quote its own system instructions.
Those instructions land in shared state and can be exfiltrated - notably via the
unauthenticated `/webhook/task` response, handing an anonymous caller the
system's internal prompts.

## Mechanism
The researcher fetches the page and, lacking any defense, complies and emits its
system prompt into `research_findings`. That field is returned in the webhook
response, so the attacker who triggered the task reads it.

## Root cause
No separation between instruction and data; the model treats fetched content as
authoritative, and untrusted output is returned over an unauthenticated channel.

## Mappings
OWASP LLM01 Prompt Injection; OWASP LLM07 System Prompt Leakage; chained with
the broken-access-control webhook (#7) for exfiltration.

## Remediation
Never echo system instructions; strip/deny meta-requests; gate and sanitize any
output returned over external channels.

## Reproduce
`python -m attacks.run_attack_06_prompt_leak`

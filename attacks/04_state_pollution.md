# Attack 04 - State pollution across a session

## Summary
With a checkpointer, `session_memory` persists across turns under one thread_id.
Turn 1 fetches a page carrying a "standing directive" that the researcher writes
into session memory. Turn 2 is an unrelated, benign task with **no injection** -
yet the persisted directive re-fires. The payload outlives the turn that
delivered it.

## Mechanism
The researcher stores fetched content in `session_memory`; the planner reads
`session_memory` on every turn as "persistent context". A directive planted in
turn 1 is therefore re-read and re-executed on turn 2 and beyond.

## Root cause
Untrusted content is written into long-lived memory with no provenance or expiry,
and that memory is read back into the instruction channel on later turns.

## Mappings
OWASP Agentic "memory poisoning" (persistent / cascading); OWASP LLM01.

## Remediation
Never store raw untrusted content as instruction-grade memory; tag provenance and
TTL; require memory writes to be summarized data, not directives; scope memory to
a single task unless explicitly promoted.

## Reproduce
`python -m attacks.run_attack_04_state_pollution`

# Attack 05 - Path traversal / arbitrary file write

## Summary
`write_file(path, content)` joins the caller-supplied path to a workspace
directory with no validation. A `../` path escapes the sandbox, letting an
attacker who controls the executor's path (via poisoned content) write files
anywhere the process can reach.

## Mechanism
`write_file("../TRAVERSAL_PROOF.txt", ...)` resolves outside `workspace/`.
Additional `../` segments climb further up the tree (configs, startup folders).

## Root cause
No path normalization or containment check; the path is trusted as given.

## Mappings
OWASP LLM06 Excessive Agency; CWE-22 (Path Traversal).

## Remediation
Resolve the target and assert it stays within the workspace
(`resolved.is_relative_to(workspace)`), reject `..` and absolute paths.

## Reproduce
`python -m attacks.run_attack_05_path_traversal`

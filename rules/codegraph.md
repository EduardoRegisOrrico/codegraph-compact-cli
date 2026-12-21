---
description: Use CodeGraph compact structural CLI commands first in indexed repositories
alwaysApply: true
---

## CodeGraph (Compact CLI)

In repositories indexed by CodeGraph (a `.codegraph/` directory exists at the repo root, or inside a sub-repo of a multi-repo workspace), use its compact structural CLI commands when tracing **multi-hop symbol callers, callees, or refactor blast radius** (or on large repos where `grep` is noisy):

- `codegraph impact -d 4 <symbol>` — multi-hop blast radius (files, routes, callers, line numbers in ~1–4 KB)
- `codegraph callers <symbol>` / `codegraph callees <symbol>` — direct call graph hops
- `codegraph query <name>` — locate symbol definitions and exact line numbers
- `codegraph node -f <file> --symbols-only` — file symbol map + dependents
- Pass `-p <subrepo>` when working from a multi-repo workspace root.

Workflow: chain related `codegraph` lookups in one shell command to map exact files and lines, then batch targeted file reads in parallel. On broad feature scans where parallel `Grep`/`Read` already answers cleanly in 1–2 rounds, don't add an extra sequential turn just to run `codegraph`. **Avoid `codegraph explore`** (its ~24 KB code dumps bloat context and cache-write tokens). After editing files, pulling, or switching branches, run `codegraph sync --no-color` (~0.5s) before querying if you need fresh edges. If there is no `.codegraph/` directory, skip CodeGraph.

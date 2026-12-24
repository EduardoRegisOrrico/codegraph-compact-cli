---
description: Use cg (direct SQLite CodeGraph CLI) for fast, low-token codebase exploration
alwaysApply: true
---

## CodeGraph (`cg` SQLite CLI)

In repositories indexed by CodeGraph (a `.codegraph/codegraph.db` file exists at the repo root, or inside a sub-repo of a multi-repo workspace), use `cg` in Round 1 to collapse multi-round exploration into **2–3 API rounds**:

- `cg blast <file_or_symbol>` — full multi-hop blast radius (exported signatures, direct & indirect callers with line numbers, reached HTTP routes, cross-tier UI/mobile route consumers, and test refs) in one ~50ms call. Long answers are shortened to counts per file and say so; run it on one symbol, or add `--full`, for the rest
- `cg area <keyword...>` — complete subsystem map across backend, libs, UI, and mobile (all matching files, exported symbols, signatures, exact line ranges, and external callers into the subsystem) in one ~90ms call
- `cg outline <file_or_glob...>` — compact symbol + signature + line-range outline for multiple files at once
- `cg query <term>` — fast symbol lookup with exact line ranges and caller counts
- Pass `-p <subrepo>` when working from a multi-repo workspace root.

Workflow:
1. For **multi-file** tasks (refactors, cross-module bugs, blast-radius analysis, subsystem traces), run **one** `cg blast` or `cg area` command in **Round 1** (do not chain 3 redundant `cg` calls; combine with `Glob`/`Grep` in the same round only if checking E2E specs or schema files).
2. **Skip `cg` on single-file bugs/edits** where you already know the target file — just `Read` that file directly.
3. Treat `cg`'s file paths, symbol names, signatures, line ranges, and call edges as authoritative — then batch targeted `Read` calls in **Round 2** for the specific files/lines you need to inspect or edit.
4. **Never run `codegraph sync` upfront** (it wastes an API round on clean repos) — only run `codegraph sync --no-color` (~0.5s) if you have already edited files, pulled, or switched branches in this session and need updated edges.
5. **Avoid `codegraph explore`** (its ~24 KB verbatim dumps bloat cache-write tokens and context). If there is no `.codegraph/` directory, skip `cg`.

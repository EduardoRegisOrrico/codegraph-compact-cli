# CodeGraph Compact CLI (`cg`)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![SWE-Bench Hono](https://img.shields.io/badge/SWE--Bench_Hono-3%2F3_PASS_%C2%B7_-24%25_multi--file_tok-22c55e)](#real-swe-bench-coding-benchmark-honojs-hono--reproducible)
[![Claude Opus 5.6](https://img.shields.io/badge/Claude_Opus_5.6--36.0%25_tokens-22c55e)](#claude-code--opus-56-4-way-exploration-benchmark)
[![Claude Opus 5.5](https://img.shields.io/badge/Claude_Opus_5.5--15.2%25_USD-22c55e)](#claude-code--opus-55-2-multi-file-tasks-combined)
[![Antigravity](https://img.shields.io/badge/Antigravity--32.7%25_tokens-22c55e)](#antigravity--gemini-neon-3-multi-file-tasks-combined)
[![Agents](https://img.shields.io/badge/Agents-Claude_Code_%C2%B7_Cursor_%C2%B7_Antigravity_%C2%B7_Codex_%C2%B7_OpenCode_%C2%B7_Pi_%C2%B7_Grok-6366f1)](#quick-start-manual)

**Cut real AI coding-agent token consumption by 36% even on Claude Opus 5.6 — by querying [CodeGraph](https://github.com/colbymchenry/codegraph)'s local SQLite graph directly instead of using its bloated default MCP server.**

By default, `codegraph install` wires an MCP server (`codegraph_explore`, ~24 KB of verbatim code per call) plus a `UserPromptSubmit` hook (~9 KB of guessed context on every prompt). Across **every model we benchmarked**, Default CodeGraph MCP **lost on real cost/quota** (+209% tokens on Antigravity, +8.2% USD on Opus 5.5, +10.5% total / +18.5% uncached tokens / +15.5% USD on Opus 5.6).

And on **Claude Opus 5.6**, native parallel `Read` + `Grep` got so fast (4–5 batched API rounds) that even standard single-symbol `codegraph` CLI commands lost (+17% total tokens).

**The fix: [`bin/cg`](bin/cg)** — a zero-dependency Python CLI that queries `.codegraph/codegraph.db` directly in ~50–97ms with compound primitives built for parallel-tool agents (`cg blast`, `cg area`, `cg outline`, `cg query`), collapsing exploration from 4–5 API rounds down to **3 rounds** with identical answer accuracy:
- **-36.0% total tokens** on Claude Opus 5.6 (-44.4% on blast-radius tasks, -25.1% on cross-stack traces)
- **-11.1% uncached/cache-write tokens** & **-15.1% real USD cost**
- **-59.6% fewer tool calls** & **-29.5% faster** wall-clock time

---

## Set it up with your AI agent (copy & paste)

Paste this prompt into **Claude Code, Cursor, Antigravity, Codex, OpenCode, Pi, or T3 Code** and let your agent set everything up for you:

```text
Set up CodeGraph Compact CLI (`cg`) from https://github.com/EduardoRegisOrrico/codegraph-compact-cli on this machine:

1. Clone https://github.com/EduardoRegisOrrico/codegraph-compact-cli to a temporary directory (or ~/codegraph-compact-cli if you prefer keeping it) and inspect install.sh before running it.
2. Run `./install.sh --clean-mcp` so the standalone `codegraph` CLI is installed with telemetry disabled, any bloated default `codegraph` MCP server or `prompt-hook` is removed, `cg` and `codegraph-bench` are installed to ~/.local/bin, and the `cg` rules are written for all my installed coding agents.
3. Index the current repository with `codegraph init --yes --local-only` (keeping `.codegraph/` completely untracked by git) and confirm `git status` is clean.
4. Run a quick smoke check with `cg query` (or `cg area`) to confirm the SQLite graph responds in milliseconds, then summarize what was configured.
```

---

## Real SWE-Bench Coding Benchmark (`honojs/hono` — Reproducible)

To test **actual coding proficiency (not just exploration)**, [`bench/swe_bench_hono.py`](bench/swe_bench_hono.py) checks out 3 real late-2026 `honojs/hono` bugfix PRs at `commit~1` in isolated worktrees, lets **Claude Opus 5.6** edit code and run tests, and grades every arm objectively by applying ONLY each PR's **held-out official test patch** + `tsc -p tsconfig.spec.json --noEmit`:

<img src="assets/benchmark-swe-hono.png" alt="Real SWE-Bench Coding Benchmark on honojs/hono with Claude Opus 5.6" width="100%" />

<details>
<summary>Raw per-PR results &amp; how to reproduce</summary>

| PR | Scope | Control (`Read`+`Grep`) | Default MCP | `cg` SQLite CLI |
|---|---|---:|---:|---:|
| **#5746** (`9ead0de`) | Reject `:__proto__` across 4 routers (9 files) | PASS · 351k · 6 rds · $0.63 | PASS · 380k · 6 rds · $0.78 | **PASS · 229k (-35%) · 4 rds · $0.62** |
| **#5745** (`0335824`) | Reject regex backrefs/named groups (5 files) | PASS · 239k · 5 rds · $0.45 | PASS · 340k · 6 rds · $0.56 | **PASS · 218k (-9%) · 4 rds** · $0.52 |
| **#5779** (`2b07503`) | Preserve JSX DOM focus on list update (1 file) | PASS · 189k · 4 rds · $0.47 | **PASS · 142k · 3 rds · $0.43** | PASS · 231k · 4 rds · $0.58 *(single-file: skip `cg`)* |
| **Combined (all 3)** | **3/3 PASS + `tsc` across all 9 runs** | **779k · 15 rds · $1.55** | **861k (+10.5%) · 15 rds · $1.76 (+14%)** | **678k (-13.0%) · 12 rds (-20%) · $1.72** |

Reproduce yourself:
```bash
git clone --depth 80 https://github.com/honojs/hono.git /tmp/bench-hono
(cd /tmp/bench-hono && CI=true pnpm install --ignore-scripts --frozen-lockfile)
python3 bench/swe_bench_hono.py --verify-tasks
python3 bench/swe_bench_hono.py --model claude-opus-5-6
```

</details>

---

## Exploration Benchmarks (1,307-file TypeScript Monorepo)

| Approach | What the agent gets per call | Typical payload | Opus 5.6 Total Tokens |
|---|---|---:|---:|
| **Control (`Read` + `Grep` + `Glob`)** | Parallel text search + full file reads (4–5 rounds) | Variable | 1.24M (baseline) |
| **Default CodeGraph MCP** | `codegraph_explore` verbatim code dumps + 9 KB `prompt-hook` | ~24 KB | 1.37M (+10.5% · +15.5% USD) |
| **Standard `codegraph` CLI** | Single-symbol `impact`/`callers` + defensive `sync` round | 1–3.6 KB | 1.45M (+17.0% · +4.2% USD) |
| **`cg` SQLite CLI (`cg blast` / `cg area`)** | Full multi-hop graph + cross-tier HTTP routes + subsystem map in 1 call (3 rounds) | **~8 KB** | **794k (-36.0% · -15.1% USD)** |

### Claude Code / Opus 5.6 (4-Way Exploration Benchmark)

<img src="assets/benchmark-claude-opus-5-6.png" alt="Claude Code Opus 5.6 4-Way Token Benchmark: Control vs Default MCP vs codegraph CLI vs cg SQLite CLI" width="100%" />

<details>
<summary>Raw numbers table (Claude Code / Opus 5.6 · T2 Blast Radius + T3 Push Web+Mobile)</summary>

| Setup | Total Tokens | Uncached / Cache Write | Final Context | API Rounds | Tool Calls | Real Cost (USD) | Wall Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Control (`Read` + `Grep` + `Glob`) | 1.24M | 293k | 319k | 9 (5+4) | 52 | $2.76 | 85.5s |
| Default CodeGraph MCP (`codegraph_explore`) | 1.37M (+10.5%) | 347k (+18.5%) | 362k (+13.4%) | 9 (5+4) | 35 (-33%) | $3.19 (+15.5%) | 80.4s (-6%) |
| Standard `codegraph` CLI | 1.45M (+17.0%) | 305k (+4.0%) | 334k (+4.6%) | 10 (5+5) | 23 (-56%) | $2.88 (+4.2%) | 82.8s (-3%) |
| **`cg` SQLite CLI (`blast` / `area`)** | **794k (-36.0%)** | **260k (-11.1%)** | **292k (-8.6%)** | **6 (3+3, -33%)** | **21 (-60%)** | **$2.34 (-15.1%)** | **60.3s (-30%)** |

*Per-task split on Opus 5.6 (`cg` vs Control): **T2 Blast Radius** `391k` vs `702k` (**-44.4%** total tokens, **-18.6%** uncached, **-22.4%** USD, 8 vs 27 tools, 10/10 coverage); **T3 Push Flow** `403k` vs `538k` (**-25.1%** total tokens, **-3.2%** uncached, **-7.2%** USD, 13 vs 25 tools, 9/10 coverage).*

</details>

### Claude Code / Opus 5.5 (2 multi-file tasks combined)

<img src="assets/benchmark-claude-opus.png" alt="Claude Code Opus 5.5 3-Way Benchmark: Control vs Default CodeGraph MCP vs Compact CodeGraph CLI" width="100%" />

<details>
<summary>Raw numbers table (Claude Code / Opus 5.5 · 1,307-file TS monorepo)</summary>

| Setup | Real Cost (USD) | Total Tokens | Uncached / Cache Write | Final Context | Tool Calls | Wall Time |
|---|---:|---:|---:|---:|---:|---:|
| Control (`Read` + `Grep` + `Glob`) | $3.645 | 4.31M | 306k | 332k | 70 | 180s |
| Default CodeGraph MCP (`codegraph_explore`) | $3.943 (+8.2%) | 2.90M (-33%) | 390k (+28%) | 405k (+22%) | 16 | 144s |
| **Compact CodeGraph CLI** | **$3.089 (-15.2%)** | **3.51M (-19%)** | **264k (-14%)** | **295k (-11%)** | **31 (-56%)** | **156s (-13%)** |

</details>

### Antigravity / Gemini Neon (3 multi-file tasks combined)

<img src="assets/benchmark-antigravity.png" alt="Antigravity Gemini Neon 3-Way Benchmark: Control vs Default CodeGraph MCP vs Compact CodeGraph CLI" width="100%" />

<details>
<summary>Raw numbers table (Antigravity / Gemini Neon · 1,307-file TS monorepo)</summary>

| Setup | Total Tokens | Uncached Input | Final Context | Tool Calls / Turns | Wall Time |
|---|---:|---:|---:|---:|---:|
| Control (`rg` + `read_file`) | 2.03M | 299k | 288k | 127 / 35 | 327s |
| Default CodeGraph MCP (`codegraph_explore`) | 6.27M (+209%) | 653k (+119%) | 616k (+114%) | 137 / 52 | 448s (+37%) |
| **Compact CodeGraph CLI** | **1.36M (-32.7%)** | **244k (-18.3%)** | **233k (-19.4%)** | **108 / 31 (-15%)** | **310s (-5%)** |

</details>

---

## Quick Start (manual)

```bash
git clone https://github.com/EduardoRegisOrrico/codegraph-compact-cli.git
cd codegraph-compact-cli
./install.sh --clean-mcp
```

What `install.sh` does:
1. Installs standalone `codegraph` CLI to `~/.local/bin/codegraph` (if missing) and disables telemetry.
2. Installs `bin/cg` and `bin/codegraph-bench` to `~/.local/bin/`.
3. Writes [rules/codegraph.md](rules/codegraph.md) into every detected agent (`Claude Code`, `Antigravity`, `Cursor`, `OpenCode`, `Pi`, `Grok Build`, `Codex`).
4. With `--clean-mcp`, removes any existing `codegraph` MCP server and `prompt-hook` entries from agent configs.

Preview without changing anything: `./install.sh --dry-run`

### Index your repositories

Run once per repository (`--local-only` keeps `.codegraph/` completely invisible to `git status`):

```bash
cd /path/to/repo
codegraph init --yes --local-only
```

### `cg` Commands

```bash
cg blast lib/auth.ts            # Multi-hop callers + reached HTTP routes + cross-tier UI/test refs (~50ms)
cg blast lib/auth.ts --full     # Same, without the size limit described below
cg area push                    # Full subsystem map: files, exports, signatures, line ranges, external callers (~90ms)
cg outline "src/api/*.ts"       # Compact symbol + signature + line-range outline for multiple files
cg query authenticateUser       # Fast symbol lookup with line ranges & caller counts
```

`cg blast` keeps its answer near 8 KB. When a file is used by most of the project, routes declared in test files, other routes, long test lists and the farthest callers are replaced, in that order, by counts per file. Seed symbols and direct callers are always listed in full, so an answer can still go over the limit. The last lines say what was shortened and how to get the details.

### T3 Code worktrees (automatic indexing)

Add an async `runOnWorktreeCreate` script to each T3 Code project so new worktrees index in the background without blocking thread creation:

```bash
# Single-repo project:
[ -d .codegraph ] || ~/.local/bin/codegraph init --yes --local-only

# Multi-repo workspace (indexes non-symlink git sub-repos):
for d in */; do [ ! -L "${d%/}" ] && [ -e "$d/.git" ] && [ ! -d "$d/.codegraph" ] && ~/.local/bin/codegraph init --yes --local-only "$d"; done; true
```

---

## Benchmark on your own repos (`codegraph-bench`)

Don't take anyone's benchmarks on faith — test it on your own codebase:

```bash
# Head-to-head A/B test on Claude Code (`cg` SQLite CLI vs Control, exact tokens + USD)
codegraph-bench ab --repo /path/to/repo --model claude-opus-5-6 --mode cg \
  --prompt "Analyze the blast radius of changing ..."

# Compare against standard CLI or Default MCP too
codegraph-bench ab --repo /path/to/repo --model claude-opus-5-6 --mode mcp \
  --prompt "Analyze the blast radius of changing ..."

# Audit your real daily Claude Code + Antigravity sessions
codegraph-bench audit --days 7

# Compare any two Antigravity transcript IDs directly
codegraph-bench compare CONTROL_ID:CODEGRAPH_ID
```

---

## FAQ & Uninstall

- **Does `.codegraph/` pollute git?** No — `--local-only` puts a self-ignoring `.gitignore` inside `.codegraph/`, so `git status` stays clean and nothing needs to be committed.
- **How does the index stay fresh without the MCP file watcher?** Agents don't waste Round 1 on `codegraph sync`; they only run `codegraph sync --no-color` (~0.5s on a 1,300-file repo) if they have edited files, pulled, or switched branches in the current session and need updated edges.
- **Does `cg` work on any language?** Yes — it queries `.codegraph/codegraph.db` directly, so it works on all 30+ languages CodeGraph indexes (TypeScript, Python, Go, Rust, Java, Swift, Kotlin, C/C++, etc.).
- **How do I revert everything cleanly?**
  ```bash
  ./uninstall.sh              # removes all agent rules/sections, cg, and codegraph-bench
  ./uninstall.sh --remove-cli # also removes ~/.local/bin/codegraph
  ```

## Credits & License

Built on top of [CodeGraph](https://github.com/colbymchenry/codegraph) (MIT) by Colby McHenry. This repo is licensed under the [MIT License](LICENSE).

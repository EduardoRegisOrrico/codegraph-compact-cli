# CodeGraph Compact CLI Setup

Portable, benchmark-backed setup for using [CodeGraph](https://github.com/colbymchenry/codegraph) across **Claude Code, Antigravity, Cursor, OpenCode, Pi, Grok Build, Codex, and T3 Code** — using its compact structural CLI instead of the default MCP server.

## Why Compact CLI instead of the default MCP server?

By default, `codegraph install` wires an MCP server exposing `codegraph_explore` (~24 KB of verbatim source per call) plus a `UserPromptSubmit` `prompt-hook` (~9 KB of guessed context injected before every prompt).

In controlled A/B benchmarks on a 1,307-file TypeScript monorepo (Next.js API + web + Expo mobile), the default MCP server **increased** real token/dollar cost on both Antigravity and Claude Code, while switching to CodeGraph's compact structural CLI (`impact -d 4`, `callers`, `callees`, `query`, `node --symbols-only`, ~1–3.6 KB per call) **beat both Control and Default MCP on every metric**:

### Claude Code / Opus 5.5 (2 multi-file tasks combined)

<img src="assets/benchmark-claude-opus.png" alt="Claude Code Opus 5.5 3-Way Benchmark: Control vs Default CodeGraph MCP vs Compact CodeGraph CLI" width="100%" />

<details>
<summary>Raw numbers table (Claude Code / Opus 5.5)</summary>

| Setup | Real Cost (USD) | Total Tokens | Uncached / Cache Write | Final Context | Tool Calls | Wall Time |
|---|---:|---:|---:|---:|---:|---:|
| Control (`Read` + `Grep` + `Glob`) | $3.645 | 4.31M | 306k | 332k | 70 | 180s |
| Default CodeGraph MCP (`codegraph_explore`) | $3.943 (+8.2%) | 2.90M (-33%) | 390k (+28%) | 405k (+22%) | 16 | 144s |
| **Compact CodeGraph CLI** | **$3.089 (-15.2%)** | **3.51M (-19%)** | **264k (-14%)** | **295k (-11%)** | **31 (-56%)** | **156s (-13%)** |

</details>

### Antigravity / Gemini Neon (3 multi-file tasks combined)

<img src="assets/benchmark-antigravity.png" alt="Antigravity Gemini Neon 3-Way Benchmark: Control vs Default CodeGraph MCP vs Compact CodeGraph CLI" width="100%" />

<details>
<summary>Raw numbers table (Antigravity / Gemini Neon)</summary>

| Setup | Total Tokens | Uncached Input | Final Context | Tool Calls / Turns | Wall Time |
|---|---:|---:|---:|---:|---:|
| Control (`rg` + `read_file`) | 2.03M | 299k | 288k | 127 / 35 | 327s |
| Default CodeGraph MCP (`codegraph_explore`) | 6.27M (+209%) | 653k (+119%) | 616k (+114%) | 137 / 52 | 448s (+37%) |
| **Compact CodeGraph CLI** | **1.36M (-32.7%)** | **244k (-18.3%)** | **233k (-19.4%)** | **108 / 31 (-15%)** | **310s (-5%)** |

</details>

## Quick Start (new Mac or VPS)

```bash
git clone https://github.com/EduardoRegisOrrico/codegraph-compact-cli.git
cd codegraph-compact-cli
./install.sh
```

What `install.sh` does:
1. Installs standalone `codegraph` CLI to `~/.local/bin/codegraph` (if not already installed) and disables telemetry.
2. Installs `bin/codegraph-bench` to `~/.local/bin/codegraph-bench`.
3. Writes the Compact CLI rule into every detected agent (`Claude Code`, `Antigravity`, `Cursor`, `OpenCode`, `Pi`, `Grok Build`, `Codex`).

Options:
- `./install.sh --dry-run` — preview what will be installed/updated without writing files.
- `./install.sh --clean-mcp` — also remove any existing `codegraph` MCP server & `prompt-hook` entries from agent configs.

## Indexing a project

Run once per repository (`--local-only` keeps `.codegraph/` invisible to `git status`):

```bash
cd /path/to/repo
codegraph init --yes --local-only
```

### T3 Code worktrees (automatic indexing)

Add an async `runOnWorktreeCreate` script to each T3 Code project:

```bash
# Single-repo project:
[ -d .codegraph ] || ~/.local/bin/codegraph init --yes --local-only

# Multi-repo workspace (indexes non-symlink git sub-repos):
for d in */; do [ ! -L "${d%/}" ] && [ -e "$d/.git" ] && [ ! -d "$d/.codegraph" ] && ~/.local/bin/codegraph init --yes --local-only "$d"; done; true
```

## Benchmarking & Auditing (`codegraph-bench`)

```bash
# Head-to-head A/B test on Claude Code (Compact CLI vs Control, exact tokens + USD)
codegraph-bench ab --repo /path/to/repo --model opus --mode cli \
  --prompt "Analyze the blast radius of changing ..."

# Compare against Default MCP too
codegraph-bench ab --repo /path/to/repo --model opus --mode mcp \
  --prompt "Analyze the blast radius of changing ..."

# Audit your real daily Claude Code + Antigravity sessions
codegraph-bench audit --days 7

# Compare any two Antigravity transcript IDs
codegraph-bench compare CONTROL_ID:CODEGRAPH_ID
```

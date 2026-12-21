# CodeGraph Compact CLI Setup

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Claude Opus 5.6](https://img.shields.io/badge/Claude_Opus_5.6-Benchmarked-3b82f6)](#claude-code--opus-56-token--quota-focus)
[![Claude Opus 5.5](https://img.shields.io/badge/Claude_Opus_5.5--15.2%25_USD-22c55e)](#claude-code--opus-55-2-multi-file-tasks-combined)
[![Antigravity](https://img.shields.io/badge/Antigravity--32.7%25_tokens-22c55e)](#antigravity--gemini-neon-3-multi-file-tasks-combined)
[![Agents](https://img.shields.io/badge/Agents-Claude_Code_%C2%B7_Cursor_%C2%B7_Antigravity_%C2%B7_Codex_%C2%B7_OpenCode_%C2%B7_Pi_%C2%B7_Grok-6366f1)](#quick-start-manual)

**Measured, honest guide to using [CodeGraph](https://github.com/colbymchenry/codegraph) without burning extra tokens or subscription quota.**

By default, `codegraph install` wires an MCP server (`codegraph_explore`, ~24 KB of verbatim code per call) plus a `UserPromptSubmit` hook (~9 KB of guessed context on every prompt). Across **three models/harnesses** on a real 1,307-file TypeScript monorepo, **Default CodeGraph MCP lost on real cost/quota every single time** (+209% tokens on Antigravity, +8.2% USD on Opus 5.5, +18.5% uncached tokens / +15.5% USD on Opus 5.6).

Switching to CodeGraph's **compact structural CLI** (`impact -d 4`, `callers`, `callees`, `query`, `node --symbols-only` — 1–3.6 KB per call) delivers major wins on **Antigravity (-32.7% tokens)** and **Claude Opus 5.5 (-15.2% USD, -18.6% tokens)** — while on **Claude Opus 5.6**, native parallel `Read`+`Grep` got so fast (4–5 batched rounds) that Compact CLI only beats Control on multi-hop **blast-radius** queries (-2.7% uncached tokens, -70% tool calls) and shouldn't be forced on broad feature scans.

---

## Set it up with your AI agent (copy & paste)

Paste this prompt into **Claude Code, Cursor, Antigravity, Codex, OpenCode, Pi, or T3 Code** and let your agent set everything up for you:

```text
Set up CodeGraph Compact CLI from https://github.com/EduardoRegisOrrico/codegraph-compact-cli on this machine:

1. Clone https://github.com/EduardoRegisOrrico/codegraph-compact-cli to a temporary directory (or ~/codegraph-compact-cli if you prefer keeping it) and inspect install.sh before running it.
2. Run `./install.sh --clean-mcp` so the standalone `codegraph` CLI is installed with telemetry disabled, any bloated default `codegraph` MCP server or `prompt-hook` is removed, `codegraph-bench` is installed to ~/.local/bin, and the compact CLI rules are written for all my installed coding agents.
3. Index the current repository with `codegraph init --yes --local-only` (keeping `.codegraph/` completely untracked by git) and confirm `git status` is clean.
4. Run a quick smoke check with `codegraph status` and one `codegraph query` to confirm the index works, then summarize what was configured.
```

---

## Why Compact CLI beats the default MCP server

| Approach | What the agent gets per call | Typical payload | Real effect |
|---|---|---:|---|
| **Control (`grep` / `read`)** | Iterative text search + full file reads | Variable | High turn count, repeated file scans |
| **Default CodeGraph MCP** | `codegraph_explore` verbatim code dumps + 9 KB `prompt-hook` | ~24 KB | Spikes Anthropic cache-write cost (+28%) & triggers harness spill-to-file |
| **Compact CodeGraph CLI** | Pure call-graph map (`impact`, `callers`, `callees`, `query`, `node --symbols-only`) + targeted file reads | **1–3.6 KB** | **Lower real USD cost, fewer turns, smaller final context** |

### Claude Code / Opus 5.6 (token & quota focus)

<img src="assets/benchmark-claude-opus-5-6.png" alt="Claude Code Opus 5.6 3-Way Token Benchmark: Control vs Default CodeGraph MCP vs Compact CodeGraph CLI" width="100%" />

<details>
<summary>Raw numbers table (Claude Code / Opus 5.6 · 1,307-file TS monorepo)</summary>

| Setup | Total Tokens | Uncached / Cache Write | Final Context | API Rounds | Tool Calls | Real Cost (USD) |
|---|---:|---:|---:|---:|---:|---:|
| **Control (`Read` + `Grep` + `Glob`)** | **1.24M** | **293k** | **319k** | **9 (5 + 4)** | 52 | **$2.759** |
| Default CodeGraph MCP (`codegraph_explore`) | 1.37M (+10.5%) | 347k (+18.5%) | 362k (+13.4%) | 9 (5 + 4) | 35 (-33%) | $3.186 (+15.5%) |
| Compact CodeGraph CLI | 1.45M (+17.0%) | 305k (+4.0%) | 334k (+4.6%) | 10 (5 + 5) | **23 (-56%)** | $2.875 (+4.2%) |

*Per-task split on Opus 5.6: on **T2 (Blast Radius)** Compact CLI edged Control on uncached tokens (-2.7%), cost (-2.7%), and tool calls (-70%, 8 vs 27). On **T3 (Broad Web+Mobile Push Flow)** Control finished in 4 batched rounds vs CLI's 5 rounds, saving ~204k cached-read tokens. That's why [rules/codegraph.md](rules/codegraph.md) scopes Compact CLI to multi-hop symbol/blast-radius lookups and large repos instead of forcing an extra round on broad scans.*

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
1. Installs standalone `codegraph` CLI to `~/.local/bin/codegraph` (if missing) and turns telemetry off.
2. Installs `bin/codegraph-bench` to `~/.local/bin/codegraph-bench`.
3. Writes [rules/codegraph.md](rules/codegraph.md) into every detected agent (`Claude Code`, `Antigravity`, `Cursor`, `OpenCode`, `Pi`, `Grok Build`, `Codex`).
4. With `--clean-mcp`, removes any existing `codegraph` MCP server and `prompt-hook` entries from agent configs.

Preview without changing anything: `./install.sh --dry-run`

### Index your repositories

Run once per repository (`--local-only` keeps `.codegraph/` completely invisible to `git status`):

```bash
cd /path/to/repo
codegraph init --yes --local-only
```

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
# Head-to-head A/B test on Claude Code (Compact CLI vs Control, exact tokens + USD)
codegraph-bench ab --repo /path/to/repo --model opus --mode cli \
  --prompt "Analyze the blast radius of changing ..."

# Compare against Default MCP too
codegraph-bench ab --repo /path/to/repo --model opus --mode mcp \
  --prompt "Analyze the blast radius of changing ..."

# Audit your real daily Claude Code + Antigravity sessions
codegraph-bench audit --days 7

# Compare any two Antigravity transcript IDs directly
codegraph-bench compare CONTROL_ID:CODEGRAPH_ID
```

---

## FAQ & Uninstall

- **Does `.codegraph/` pollute git?** No — `--local-only` puts a self-ignoring `.gitignore` inside `.codegraph/`, so `git status` stays clean and nothing needs to be committed to your repo.
- **How does the index stay fresh without the MCP file watcher?** The rule tells agents to run `codegraph sync --no-color` (~0.5s on a 1,300-file repo) after edits, pulls, or branch switches when they need updated graph edges.
- **Does it work with any model (Opus 5.5/5.6, Sonnet, Gemini, Grok, Codex)?** Yes — it's plain CLI commands + global agent instructions, completely model-agnostic.
- **How do I revert everything cleanly?**
  ```bash
  ./uninstall.sh              # removes all agent rules/sections + codegraph-bench
  ./uninstall.sh --remove-cli # also removes ~/.local/bin/codegraph
  ```

## Credits & License

Built on top of [CodeGraph](https://github.com/colbymchenry/codegraph) (MIT) by Colby McHenry. This repo is licensed under the [MIT License](LICENSE).

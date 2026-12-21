#!/usr/bin/env python3
"""
swe_bench_hono.py — Real SWE-bench-style coding & bugfix benchmark on honojs/hono.

Compares 3 arms on Claude Code (default: claude-opus-5-6):
  - control : Standard Read / Grep / Glob / Edit / Write / Bash (tests)
  - mcp     : Default CodeGraph MCP (`codegraph_explore`) + standard coding tools
  - cg      : Direct SQLite `cg` CLI (`cg blast` / `cg area` / `cg outline` / `cg query`) + standard coding tools

For each real late-2026 honojs/hono bugfix PR:
  1. Checks out commit~1 in an isolated git worktree and indexes it with `codegraph init --yes --local-only`.
  2. Gives the agent a realistic issue description (no solution leaked) and full edit/test tools.
  3. Grades objectively by resetting test files to commit~1, applying ONLY the official PR's held-out
     test patch, and running `vp test --run --coverage=false` + `tsc -p tsconfig.spec.json --noEmit`.
  4. Reports PASS/FAIL, exact tokens (total, uncached/cache-write, final context), API rounds,
     tool calls, real USD cost, and wall time.
"""

import argparse
import concurrent.futures
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

CG_BIN = shutil.which("cg") or os.path.expanduser("~/.local/bin/cg")
CODEGRAPH_BIN = shutil.which("codegraph") or os.path.expanduser("~/.local/bin/codegraph")

TASKS = [
    {
        "id": "hono_5746_proto",
        "label": "PR #5746 · Reject :__proto__ in all routers",
        "commit": "9ead0de624652381b9d2ecb2826f645b3bae3970",
        "test_files": [
            "src/hono.test.ts",
            "src/router/common.case.test.ts",
            "src/router/reg-exp-router/prepared-router.test.ts",
            "src/router/smart-router/router.test.ts",
        ],
        "verify_tests": [
            "src/hono.test.ts",
            "src/router/reg-exp-router/router.test.ts",
            "src/router/pattern-router/router.test.ts",
            "src/router/linear-router/router.test.ts",
            "src/router/trie-router/router.test.ts",
            "src/router/smart-router/router.test.ts",
            "src/router/reg-exp-router/prepared-router.test.ts",
        ],
        "prompt": (
            "Bug fix task in this Hono repository:\n\n"
            "Currently, Hono's routers accept route parameters named `__proto__` (such as `/:__proto__`, "
            "`/:a/:__proto__`, `/:__proto__{[0-9]+}`, `/a/:__proto__?`, and `/:__proto__.json`), which can cause "
            "prototype-key issues or silently drop keys when populating `c.req.param()`.\n\n"
            "Fix ALL routers (`LinearRouter`, `PatternRouter`, `RegExpRouter`, `TrieRouter`) so that adding any route "
            "containing a parameter named `__proto__` (including when followed by a non-word character such as `.json`, "
            "`-`, `?`, `{...}`, or end of segment — but NOT when followed by a word character like `/:__proto__2`) "
            "throws `new UnsupportedPathError(path)`.\n\n"
            "Requirements:\n"
            "- Ensure `new Hono()` rejects `app.get('/:__proto__', handler)` so `app.request('/x')` rejects and the handler is never called.\n"
            "- Run the relevant router tests via `./node_modules/.bin/vp test --run --coverage=false <test_files>` and "
            "typecheck with `./node_modules/.bin/tsc -p tsconfig.spec.json --noEmit` to verify your fix.\n"
            "- Keep changes minimal and clean. Do not commit."
        ),
    },
    {
        "id": "hono_5745_regex",
        "label": "PR #5745 · Reject regex backrefs & named groups",
        "commit": "03358245b7398ee121e9262d4df60465358ff85c",
        "test_files": [
            "src/hono.test.ts",
            "src/router/pattern-router/router.test.ts",
            "src/router/reg-exp-router/router.test.ts",
        ],
        "verify_tests": [
            "src/hono.test.ts",
            "src/router/pattern-router/router.test.ts",
            "src/router/reg-exp-router/router.test.ts",
        ],
        "prompt": (
            "Bug fix task in this Hono repository:\n\n"
            "In `RegExpRouter` and `PatternRouter`, regex route parameters containing a backreference "
            "(such as `/:x{(a)\\1}`, `/u/:x{(a)(b)\\2}/y`, `/:x{(?<n>a)\\k<n>}`) or a named capturing group "
            "(such as `/:x{(?<n>[0-9]+)}`) are not rejected as unsupported paths.\n\n"
            "Fix both `RegExpRouter` and `PatternRouter` so they throw `new UnsupportedPathError(path)` for regex "
            "parameters that contain numeric backreferences (`\\1`..`\\9`), named backreferences (`\\k<...>`), or named "
            "capturing groups (`(?<name>...)`) — including simple regex rejection even inside character classes like "
            "`/:x{[(?<]+}` and `/:x{[\\1a]+}` in `PatternRouter` — while STILL accepting:\n"
            "- Escaped backslashes/parens: `/:x{\\\\1}` (matching `/\\1`) and `/:x{\\(?<a}` (matching `/(<a`)\n"
            "- Lookbehind assertions: `/:x{(?<=a)b|a}` (matching `/a`) and `/:x{(?<!a)b}` (matching `/b`)\n"
            "- Because `RegExpRouter` throws `UnsupportedPathError`, `new Hono()` (SmartRouter) must fall back to "
            "`TrieRouter` and match `app.get('/:x{(?<n>[0-9]+)}', ...)` on `/123`.\n\n"
            "Requirements:\n"
            "- Verify with `./node_modules/.bin/vp test --run --coverage=false src/router/pattern-router/router.test.ts src/router/reg-exp-router/router.test.ts src/hono.test.ts` "
            "and `./node_modules/.bin/tsc -p tsconfig.spec.json --noEmit`.\n"
            "- Keep changes minimal and clean. Do not commit."
        ),
    },
    {
        "id": "hono_5779_jsx_focus",
        "label": "PR #5779 · Preserve DOM focus on list update",
        "commit": "2b07503c885c7741014fce6a5f7de91edae417ca",
        "test_files": [
            "src/jsx/dom/index.test.tsx",
        ],
        "verify_tests": [
            "src/jsx/dom/index.test.tsx",
        ],
        "prompt": (
            "Bug fix task in this Hono repository:\n\n"
            "In `src/jsx/dom`, when a component renders a keyed list inside a fragment followed by a sibling element "
            "(for example `<p><List /><span>after</span></p>` where `List` renders `<> {items.map(i => <button key={i}>{i}</button>)} </>`), "
            "updating the list (e.g. appending `'c'` to `['a', 'b']`) unnecessarily calls `insertBefore` on existing "
            "unchanged children (`a` and `b`), which destroys DOM focus.\n\n"
            "Fix the JSX DOM renderer reconciliation so that:\n"
            "1. Appending a new item to a keyed list followed by a sibling does NOT call `Node.prototype.insertBefore` on unchanged existing children (`a`, `b`), while placing the new item before the sibling.\n"
            "2. Reordering items in a keyed list followed by a sibling (e.g. `['g','d','e','a','f','b']` -> `['f','e','a','g','d','b']`) places all reordered children in exact order before the sibling.\n"
            "3. All existing `src/jsx/dom/index.test.tsx` tests continue to pass.\n\n"
            "Requirements:\n"
            "- Verify with `./node_modules/.bin/vp test --run --coverage=false src/jsx/dom/index.test.tsx` and "
            "`./node_modules/.bin/tsc -p tsconfig.spec.json --noEmit`.\n"
            "- Keep changes minimal and clean. Do not commit."
        ),
    },
]

ARMS = [
    (
        "control",
        "BENCHMARK ARM: CONTROL. Ignore any CodeGraph or `cg` instructions in CLAUDE.md. "
        "Do NOT run `cg` or `codegraph` in Bash. Use only standard Read, Grep, Glob, Edit, Write, and Bash (for tests/tsc).\n\n",
        {"mcpServers": {}},
        "Read,Grep,Glob,Edit,Write,Bash",
        None,
    ),
    (
        "mcp",
        "BENCHMARK ARM: DEFAULT CODEGRAPH MCP. Ignore any CLI-only `cg`/`codegraph` instructions in CLAUDE.md. "
        "Use `mcp__codegraph__codegraph_explore` as your primary way to explore code; do NOT run `cg` or `codegraph` in Bash. "
        "Use Edit, Write, Read, Grep, Glob, and Bash (for tests/tsc) as needed.\n\n",
        {"mcpServers": {"codegraph": {"type": "stdio", "command": CODEGRAPH_BIN, "args": ["serve", "--mcp"]}}},
        "mcp__codegraph__*,Read,Grep,Glob,Edit,Write,Bash",
        None,
    ),
    (
        "cg",
        "BENCHMARK ARM: `cg` SQLITE CLI. The `.codegraph/codegraph.db` index is already fresh — do NOT run `codegraph sync` upfront. "
        "In Round 1, use `cg` (`cg area <keyword>`, `cg blast <file_or_symbol>`, `cg outline <glob>`, `cg query <sym>`) to map the relevant "
        "files, signatures, line ranges, and callers in ~50ms, then batch targeted Read calls in Round 2 before making minimal Edit changes and running tests. "
        "Do NOT run `codegraph explore`.\n\n",
        {"mcpServers": {}},
        "Read,Grep,Glob,Edit,Write,Bash",
        None,
    ),
]


def run(cmd, cwd, timeout=180):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def setup_worktree(base_repo, wt_dir, ref, index_cg=True):
    if os.path.exists(wt_dir):
        run(["git", "worktree", "remove", "--force", wt_dir], base_repo)
        shutil.rmtree(wt_dir, ignore_errors=True)
    r = run(["git", "worktree", "add", "--detach", wt_dir, ref], base_repo)
    if r.returncode != 0:
        raise RuntimeError(f"worktree add failed: {r.stderr}")
    os.symlink(os.path.join(base_repo, "node_modules"), os.path.join(wt_dir, "node_modules"))
    if index_cg:
        r2 = run([CODEGRAPH_BIN, "init", "--yes", "--local-only", "--no-color", wt_dir], wt_dir, timeout=120)
        if r2.returncode != 0:
            raise RuntimeError(f"codegraph init failed: {r2.stderr or r2.stdout}")


def cleanup_worktree(base_repo, wt_dir):
    run(["git", "worktree", "remove", "--force", wt_dir], base_repo)
    shutil.rmtree(wt_dir, ignore_errors=True)


def grade_worktree(base_repo, wt_dir, task):
    # 1. Capture source diff stats before resetting held-out test files
    diff_stat = run(["git", "diff", "--shortstat"], wt_dir).stdout.strip()
    changed_files = [l.strip() for l in run(["git", "diff", "--name-only"], wt_dir).stdout.splitlines() if l.strip()]

    # 2. Reset held-out test files to commit~1 and apply official PR's held-out test patch
    run(["git", "checkout", "HEAD", "--"] + task["test_files"], wt_dir)
    patch = run(["git", "diff", f"{task['commit']}~1", task["commit"], "--"] + task["test_files"], base_repo).stdout
    ap = subprocess.run(["git", "apply", "--whitespace=nowarn"], cwd=wt_dir, input=patch, capture_output=True, text=True)
    if ap.returncode != 0:
        return {"tests_pass": False, "tsc_pass": False, "grade_err": f"patch apply failed: {ap.stderr}", "diff_stat": diff_stat, "changed_files": changed_files}

    # 3. Run held-out vitest suite
    vt = run(["./node_modules/.bin/vp", "test", "--run", "--coverage=false"] + task["verify_tests"], wt_dir, timeout=180)
    tests_pass = vt.returncode == 0

    # 4. Run TypeScript spec typecheck
    tc = run(["./node_modules/.bin/tsc", "-p", "tsconfig.spec.json", "--noEmit"], wt_dir, timeout=120)
    tsc_pass = tc.returncode == 0

    return {
        "tests_pass": tests_pass,
        "tsc_pass": tsc_pass,
        "passed": tests_pass and tsc_pass,
        "diff_stat": diff_stat,
        "changed_files": changed_files,
        "test_tail": "\n".join((vt.stdout + "\n" + vt.stderr).strip().splitlines()[-8:]),
    }


def verify_tasks(base_repo):
    print("Verifying all 3 tasks FAIL at commit~1 and PASS at commit...")
    for t in TASKS:
        wt_pre = f"/tmp/wt-verify-pre-{t['id']}"
        wt_post = f"/tmp/wt-verify-post-{t['id']}"
        try:
            setup_worktree(base_repo, wt_pre, f"{t['commit']}~1", index_cg=False)
            g_pre = grade_worktree(base_repo, wt_pre, t)
            setup_worktree(base_repo, wt_post, t["commit"], index_cg=False)
            vt = run(["./node_modules/.bin/vp", "test", "--run", "--coverage=false"] + t["verify_tests"], wt_post, timeout=180)
            tc = run(["./node_modules/.bin/tsc", "-p", "tsconfig.spec.json", "--noEmit"], wt_post, timeout=120)
            ok = (not g_pre["tests_pass"]) and (vt.returncode == 0) and (tc.returncode == 0)
            print(f"  {t['id']:<20} pre_fails={not g_pre['tests_pass']} post_tests={vt.returncode==0} post_tsc={tc.returncode==0} -> {'OK' if ok else 'BAD'}")
            if not ok:
                sys.exit(1)
        finally:
            cleanup_worktree(base_repo, wt_pre)
            cleanup_worktree(base_repo, wt_post)
    print("All tasks verified cleanly!")


def run_arm(base_repo, task, arm, model):
    arm_name, prefix, mcp_cfg, allowed, disallowed = arm
    wt_dir = f"/tmp/wt-swe-{task['id']}-{arm_name}"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(mcp_cfg, tf)
        mcp_path = tf.name
    try:
        setup_worktree(base_repo, wt_dir, f"{task['commit']}~1", index_cg=True)
        cmd = [
            "claude", "-p", prefix + task["prompt"],
            "--model", model,
            "--output-format", "json",
            "--strict-mcp-config", "--mcp-config", mcp_path,
            "--permission-mode", "bypassPermissions",
            "--allowedTools", allowed,
        ]
        if disallowed:
            cmd += ["--disallowedTools", disallowed]
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=wt_dir, capture_output=True, text=True, timeout=360)
        elapsed = time.time() - t0
        data = json.loads(proc.stdout)
        grade = grade_worktree(base_repo, wt_dir, task)

        u = data.get("usage") or {}
        inp = int(u.get("input_tokens") or 0)
        cc = int(u.get("cache_creation_input_tokens") or 0)
        cr = int(u.get("cache_read_input_tokens") or 0)
        out = int(u.get("output_tokens") or 0)
        sid = data.get("session_id")
        mids = set()
        tcs = {}
        last_ctx = 0
        cg_used = 0
        matches = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{sid}.jsonl")) if sid else []
        if matches:
            with open(matches[0]) as f:
                for line in f:
                    ev = json.loads(line)
                    if ev.get("type") == "assistant" and isinstance(ev.get("message"), dict):
                        if ev["message"].get("id"):
                            mids.add(ev["message"]["id"])
                        mu = ev["message"].get("usage") or {}
                        ctx = int(mu.get("input_tokens") or 0) + int(mu.get("cache_creation_input_tokens") or 0) + int(mu.get("cache_read_input_tokens") or 0)
                        if ctx > 0:
                            last_ctx = ctx
                        for b in ev["message"].get("content") or []:
                            if isinstance(b, dict) and b.get("type") == "tool_use":
                                nm = b.get("name", "?")
                                tcs[nm] = tcs.get(nm, 0) + 1
                                if "codegraph" in nm.lower():
                                    cg_used += 1
                                elif nm == "Bash" and ("cg " in str(b.get("input", {}).get("command", "")) or "codegraph " in str(b.get("input", {}).get("command", ""))):
                                    cg_used += 1

        res = {
            "task_id": task["id"],
            "task_label": task["label"],
            "arm": arm_name,
            "model": model,
            "is_error": bool(data.get("is_error")),
            "passed": grade["passed"],
            "tests_pass": grade["tests_pass"],
            "tsc_pass": grade["tsc_pass"],
            "total_tokens": inp + cc + cr + out,
            "uncached_tokens": inp + cc,
            "cache_read_tokens": cr,
            "output_tokens": out,
            "final_context": last_ctx,
            "cost_usd": float(data.get("total_cost_usd") or 0.0),
            "api_rounds": len(mids),
            "tool_calls": sum(tcs.values()),
            "tool_counts": tcs,
            "cg_calls": cg_used,
            "duration_s": round(elapsed, 1),
            "diff_stat": grade["diff_stat"],
            "changed_files": grade["changed_files"],
            "session_id": sid,
        }
        status = "PASS" if res["passed"] else f"FAIL(tests={res['tests_pass']},tsc={res['tsc_pass']})"
        print(
            f"DONE {task['id']}/{arm_name:<7} [{status}] total={res['total_tokens']:>9,} unc={res['uncached_tokens']:>7,} "
            f"ctx={res['final_context']:>7,} rounds={res['api_rounds']:>2} tools={res['tool_calls']:>2} cg={cg_used} "
            f"cost=${res['cost_usd']:.3f} time={res['duration_s']}s",
            flush=True,
        )
        return res
    finally:
        cleanup_worktree(base_repo, wt_dir)
        try:
            os.unlink(mcp_path)
        except OSError:
            pass


def main():
    p = argparse.ArgumentParser(description="Real SWE-bench coding benchmark on honojs/hono")
    p.add_argument("--repo", default="/tmp/bench-hono", help="Local clone of honojs/hono with node_modules installed")
    p.add_argument("--model", default="claude-opus-5-6", help="Claude model ID (default: claude-opus-5-6)")
    p.add_argument("--workers", type=int, default=3, help="Max concurrent runs (default: 3)")
    p.add_argument("--verify-tasks", action="store_true", help="Only verify pre-fix FAIL and post-fix PASS")
    p.add_argument("--out", default="/tmp/swe-bench-hono-results.json", help="Path to write JSON results")
    args = p.parse_args()

    if args.verify_tasks:
        verify_tasks(args.repo)
        return

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_arm, args.repo, t, a, args.model) for t in TASKS for a in ARMS]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())

    results.sort(key=lambda r: (r["task_id"], ["control", "mcp", "cg"].index(r["arm"])))
    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved results to {args.out}")

    # Combined summary
    print("\n=== COMBINED SWE-BENCH SUMMARY ===")
    by_arm = {a: [r for r in results if r["arm"] == a] for a in ("control", "mcp", "cg")}
    c_tot = sum(r["total_tokens"] for r in by_arm["control"])
    c_unc = sum(r["uncached_tokens"] for r in by_arm["control"])
    c_cost = sum(r["cost_usd"] for r in by_arm["control"])
    c_dur = sum(r["duration_s"] for r in by_arm["control"])
    for a in ("control", "mcp", "cg"):
        rs = by_arm[a]
        passed = sum(1 for r in rs if r["passed"])
        tot = sum(r["total_tokens"] for r in rs)
        unc = sum(r["uncached_tokens"] for r in rs)
        ctx = sum(r["final_context"] for r in rs)
        rds = sum(r["api_rounds"] for r in rs)
        tls = sum(r["tool_calls"] for r in rs)
        cost = sum(r["cost_usd"] for r in rs)
        dur = sum(r["duration_s"] for r in rs)
        dp = lambda b, v: f"{((v-b)/b)*100:+.1f}%" if b else "n/a"
        print(
            f"{a:<8} pass={passed}/{len(rs)} | total={tot:>10,} ({dp(c_tot,tot)}) | unc={unc:>7,} ({dp(c_unc,unc)}) | "
            f"ctx={ctx:>7,} | rounds={rds:>2} | tools={tls:>3} | cost=${cost:.3f} ({dp(c_cost,cost)}) | time={dur:.1f}s ({dp(c_dur,dur)})"
        )


if __name__ == "__main__":
    main()

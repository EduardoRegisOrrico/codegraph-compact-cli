#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
REMOVE_CLI=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --remove-cli) REMOVE_CLI=1 ;;
    -h|--help)
      echo "Usage: ./uninstall.sh [--dry-run] [--remove-cli]"
      echo "  --dry-run     Print planned removals without modifying files"
      echo "  --remove-cli  Also remove ~/.local/bin/codegraph and ~/.codegraph"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 1
      ;;
  esac
done

python3 - "$DRY_RUN" "$REMOVE_CLI" <<'PYEOF'
import os, re, shutil, sys

dry_run = sys.argv[1] == "1"
remove_cli = sys.argv[2] == "1"
H = os.path.expanduser

def note(msg):
    prefix = "(dry-run) " if dry_run else ""
    print(f"[codegraph-compact-cli] {prefix}{msg}")

# 1. Remove rule files created by install.sh
for rel in [
    "~/.gemini/rules/codegraph.md",
    "~/.cursor/rules/codegraph.md",
    "~/.grok/rules/codegraph.md",
]:
    p = H(rel)
    if os.path.exists(p):
        note(f"Remove rule: {rel}")
        if not dry_run:
            os.unlink(p)

# 1b. Remove Antigravity global plugin (and any per-provider symlinks in T3 Code)
ag_plugin = H("~/.gemini/config/plugins/codegraph")
if os.path.lexists(ag_plugin):
    note("Remove Antigravity plugin: ~/.gemini/config/plugins/codegraph")
    if not dry_run:
        if os.path.isdir(ag_plugin) and not os.path.islink(ag_plugin):
            shutil.rmtree(ag_plugin)
        else:
            os.unlink(ag_plugin)
t3_ag_root = H("~/.t3/userdata/providers/antigravity")
if os.path.isdir(t3_ag_root):
    for entry in os.listdir(t3_ag_root):
        sub_link = os.path.join(t3_ag_root, entry, "config", "plugins", "codegraph")
        if os.path.islink(sub_link):
            note(f"Remove T3 Antigravity plugin link: {sub_link}")
            if not dry_run:
                os.unlink(sub_link)

# 2. Strip marker-fenced CodeGraph block from instruction files
for rel in [
    "~/.claude/CLAUDE.md",
    "~/.codex/AGENTS.md",
    "~/.config/opencode/AGENTS.md",
    "~/.pi/agent/AGENTS.md",
]:
    p = H(rel)
    if os.path.exists(p):
        s = open(p, "r", encoding="utf-8").read()
        if "<!-- CODEGRAPH_START -->" in s:
            note(f"Strip CodeGraph section from {rel}")
            if not dry_run:
                s2 = re.sub(r"\n*<!-- CODEGRAPH_START -->.*?<!-- CODEGRAPH_END -->\n*", "\n", s, flags=re.S).strip()
                if s2:
                    open(p, "w", encoding="utf-8").write(s2 + "\n")
                else:
                    os.unlink(p)

# 3. Remove cg and codegraph-bench
for tool in ("cg", "codegraph-bench"):
    p = H(f"~/.local/bin/{tool}")
    if os.path.exists(p):
        note(f"Remove ~/.local/bin/{tool}")
        if not dry_run:
            os.unlink(p)

# 4. Optionally remove standalone codegraph CLI
if remove_cli:
    for rel in ["~/.local/bin/codegraph", "~/.codegraph"]:
        p = H(rel)
        if os.path.lexists(p):
            note(f"Remove {rel}")
            if not dry_run:
                if os.path.isdir(p) and not os.path.islink(p):
                    shutil.rmtree(p)
                else:
                    os.unlink(p)
PYEOF

echo "[codegraph-compact-cli] Done. Per-repo .codegraph/ folders (if any) were left untouched; remove them with 'codegraph uninit'."

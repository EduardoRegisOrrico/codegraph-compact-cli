#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
RULE_SRC="${SCRIPT_DIR}/rules/codegraph.md"
CG_SRC="${SCRIPT_DIR}/bin/cg"
BENCH_SRC="${SCRIPT_DIR}/bin/codegraph-bench"

DRY_RUN=0
CLEAN_MCP=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --clean-mcp) CLEAN_MCP=1 ;;
    -h|--help)
      echo "Usage: ./install.sh [--dry-run] [--clean-mcp]"
      echo "  --dry-run    Print planned changes without modifying files"
      echo "  --clean-mcp  Remove any existing codegraph MCP server & prompt-hook entries"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 1
      ;;
  esac
done

log() { echo "[codegraph-compact-cli] $*"; }

# 1. Ensure standalone codegraph CLI is installed
if ! command -v codegraph >/dev/null 2>&1 && [ ! -x "${BIN_DIR}/codegraph" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    log "(dry-run) Would install standalone CodeGraph CLI to ${BIN_DIR}/codegraph"
  else
    log "Installing standalone CodeGraph CLI..."
    curl -fsSL https://raw.githubusercontent.com/colbymchenry/codegraph/main/install.sh | sh
  fi
else
  log "CodeGraph CLI already installed: $(command -v codegraph || echo "${BIN_DIR}/codegraph")"
fi

# 2. Disable telemetry
CG_BIN="$(command -v codegraph || echo "${BIN_DIR}/codegraph")"
if [ -x "$CG_BIN" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    log "(dry-run) Would run: ${CG_BIN} telemetry off"
  else
    "$CG_BIN" telemetry off >/dev/null 2>&1 || true
    log "Telemetry disabled"
  fi
fi

# 3. Install cg and codegraph-bench
if [ "$DRY_RUN" -eq 1 ]; then
  log "(dry-run) Would install ${CG_SRC} -> ${BIN_DIR}/cg"
  log "(dry-run) Would install ${BENCH_SRC} -> ${BIN_DIR}/codegraph-bench"
else
  mkdir -p "$BIN_DIR"
  cp "$CG_SRC" "${BIN_DIR}/cg"
  cp "$BENCH_SRC" "${BIN_DIR}/codegraph-bench"
  chmod +x "${BIN_DIR}/cg" "${BIN_DIR}/codegraph-bench"
  log "Installed ${BIN_DIR}/cg and ${BIN_DIR}/codegraph-bench"
fi

# 4. Install Compact CLI rules into detected agents (+ optional MCP cleanup)
python3 - "$RULE_SRC" "$DRY_RUN" "$CLEAN_MCP" <<'PYEOF'
import json, os, re, sys

rule_src = sys.argv[1]
dry_run = sys.argv[2] == "1"
clean_mcp = sys.argv[3] == "1"
H = os.path.expanduser

full_rule = open(rule_src, "r", encoding="utf-8").read()
# Extract body after YAML frontmatter
m = re.match(r"^---\n.*?\n---\n+(.*)$", full_rule, flags=re.S)
body = (m.group(1) if m else full_rule).strip()
fenced = f"<!-- CODEGRAPH_START -->\n{body}\n<!-- CODEGRAPH_END -->"

def note(msg):
    prefix = "(dry-run) " if dry_run else ""
    print(f"[codegraph-compact-cli] {prefix}{msg}")

# Frontmatter rule agents (Cursor, Grok Build, legacy ~/.gemini/rules)
for base_dir, rel_target in [
    ("~/.gemini", "~/.gemini/rules/codegraph.md"),
    ("~/.cursor", "~/.cursor/rules/codegraph.md"),
    ("~/.grok", "~/.grok/rules/codegraph.md"),
]:
    if os.path.isdir(H(base_dir)):
        target = H(rel_target)
        note(f"Write rule: {rel_target}")
        if not dry_run:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8") as f:
                f.write(full_rule)

# Antigravity global plugin (~/.gemini/config/plugins/codegraph) + T3 Code Antigravity provider configs
ag_config_dir = H("~/.gemini/config")
t3_ag_root = H("~/.t3/userdata/providers/antigravity")
has_t3_ag = os.path.isdir(t3_ag_root)
if os.path.isdir(ag_config_dir) or has_t3_ag:
    plugin_dir = os.path.join(ag_config_dir, "plugins", "codegraph")
    note("Install Antigravity plugin: ~/.gemini/config/plugins/codegraph")
    if not dry_run:
        os.makedirs(os.path.join(plugin_dir, "rules"), exist_ok=True)
        with open(os.path.join(plugin_dir, "plugin.json"), "w", encoding="utf-8") as f:
            json.dump({
                "name": "codegraph-compact-cli",
                "repository": "https://github.com/EduardoRegisOrrico/codegraph-compact-cli",
            }, f, indent=2)
            f.write("\n")
        with open(os.path.join(plugin_dir, "rules", "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write(body + "\n")
    if has_t3_ag:
        for entry in os.listdir(t3_ag_root):
            cfg = os.path.join(t3_ag_root, entry, "config")
            if os.path.isdir(cfg):
                link_path = os.path.join(cfg, "plugins")
                if not os.path.lexists(link_path):
                    note(f"Link Antigravity plugins into T3 Code provider: {cfg}/plugins")
                    if not dry_run:
                        os.symlink(os.path.join(ag_config_dir, "plugins"), link_path)
                elif os.path.isdir(link_path) and not os.path.islink(link_path):
                    sub_link = os.path.join(link_path, "codegraph")
                    if not os.path.lexists(sub_link):
                        note(f"Link codegraph plugin into T3 Code provider: {sub_link}")
                        if not dry_run:
                            os.symlink(plugin_dir, sub_link)

# Marker-fenced instruction file agents (Claude Code, Codex, OpenCode, Pi)
for base_dir, rel_target in [
    ("~/.claude", "~/.claude/CLAUDE.md"),
    ("~/.codex", "~/.codex/AGENTS.md"),
    ("~/.config/opencode", "~/.config/opencode/AGENTS.md"),
    ("~/.pi/agent", "~/.pi/agent/AGENTS.md"),
]:
    if os.path.isdir(H(base_dir)):
        target = H(rel_target)
        note(f"Update instructions: {rel_target}")
        if not dry_run:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if os.path.exists(target):
                s = open(target, "r", encoding="utf-8").read()
                if "<!-- CODEGRAPH_START -->" in s:
                    s = re.sub(r"<!-- CODEGRAPH_START -->.*?<!-- CODEGRAPH_END -->", fenced, s, flags=re.S)
                else:
                    s = fenced + "\n\n" + s
            else:
                s = fenced + "\n"
            with open(target, "w", encoding="utf-8") as f:
                f.write(s)

if clean_mcp:
    for rel, top_key in [
        ("~/.gemini/config/mcp_config.json", "mcpServers"),
        ("~/.claude.json", "mcpServers"),
        ("~/.cursor/mcp.json", "mcpServers"),
        ("~/.pi/agent/mcp.json", "mcpServers"),
        ("~/.config/opencode/opencode.json", "mcp"),
    ]:
        p = H(rel)
        if os.path.exists(p):
            d = json.load(open(p, "r", encoding="utf-8"))
            if isinstance(d.get(top_key), dict) and "codegraph" in d[top_key]:
                note(f"Remove codegraph MCP from {rel}")
                if not dry_run:
                    d[top_key].pop("codegraph")
                    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)

    p = H("~/.claude/settings.json")
    if os.path.exists(p):
        d = json.load(open(p, "r", encoding="utf-8"))
        changed = False
        allow = d.get("permissions", {}).get("allow")
        if isinstance(allow, list) and "mcp__codegraph__*" in allow:
            allow.remove("mcp__codegraph__*")
            changed = True
        hooks = d.get("hooks")
        if isinstance(hooks, dict) and isinstance(hooks.get("UserPromptSubmit"), list):
            new_ups = []
            for entry in hooks["UserPromptSubmit"]:
                hs = [h for h in entry.get("hooks", []) if "codegraph prompt-hook" not in str(h.get("command", ""))]
                if len(hs) != len(entry.get("hooks", [])):
                    changed = True
                if hs:
                    entry["hooks"] = hs
                    new_ups.append(entry)
            if new_ups:
                hooks["UserPromptSubmit"] = new_ups
            else:
                hooks.pop("UserPromptSubmit", None)
            if not hooks:
                d.pop("hooks", None)
        if changed:
            note("Remove codegraph prompt-hook & MCP permission from ~/.claude/settings.json")
            if not dry_run:
                json.dump(d, open(p, "w", encoding="utf-8"), indent=2)

    for rel in ["~/.codex/config.toml", "~/.grok/config.toml"]:
        p = H(rel)
        if os.path.exists(p) and "[mcp_servers.codegraph]" in open(p, "r", encoding="utf-8").read():
            note(f"Remove codegraph MCP from {rel}")
            if not dry_run:
                s = open(p, "r", encoding="utf-8").read()
                s2 = re.sub(r"\n*\[mcp_servers\.codegraph\][^\[]*", "\n", s).strip()
                if s2:
                    open(p, "w", encoding="utf-8").write(s2 + "\n")
                else:
                    os.unlink(p)

    p = H("~/.codex/hooks.json")
    if os.path.exists(p) and "codegraph prompt-hook" in open(p, "r", encoding="utf-8").read():
        note("Remove codegraph prompt-hook from ~/.codex/hooks.json")
        if not dry_run:
            os.unlink(p)
PYEOF

log "Done! Ensure ${BIN_DIR} is on your PATH, then run 'codegraph init --yes --local-only' inside each repo."

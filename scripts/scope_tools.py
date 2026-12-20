#!/usr/bin/env python3
"""Keep a project from inheriting every plugin, skill and connector from your global Claude Code setup.

Everything enabled globally adds its skill names and descriptions (and connector instructions) to EVERY request in
EVERY session, including each session the pipeline starts. This script switches off, for this project only, what
the project doesn't need. It never touches ~/.claude/settings.json.

  python3 scripts/scope_tools.py inventory
      List enabled plugins, personal skills and MCP servers, so you can decide what this project needs.

  python3 scripts/scope_tools.py apply --plugins-off kling-ai@synced,design@synced \
        --skills-off pdf,docx --skills-name-only xlsx --no-claudeai-connectors --deny-mcp server-a [--shared] [--dry-run]
      Write the overrides to .claude/settings.local.json (just you, not committed) or, with --shared,
      .claude/settings.json (everyone who clones). --dry-run shows the change without writing it.

  python3 scripts/scope_tools.py undo [--shared]
      Remove exactly the entries this script added.

How each kind is switched off (Claude Code settings, project scope overrides user scope):
  - Plugins, including ones synced from claude.ai: "enabledPlugins": {"name@marketplace": false}
  - Skills NOT installed from a plugin marketplace (personal ~/.claude/skills, synced skills, bundled):
    "skillOverrides": {"name": "off" | "name-only"}   ("name-only" keeps it listed by name, without its description)
    Skills that come from a marketplace plugin ignore skillOverrides: switch off the plugin instead.
  - All claude.ai connectors: "disableClaudeAiConnectors": true
  - One connector or MCP server: "deniedMcpServers": [{"serverName": "..."}]; a connector's display name works,
    e.g. --deny-mcp "claude.ai Gmail". (For a server you added yourself, toggling it off in /mcp also works per project.)
Check the result in a NEW session with /context (Skills and MCP rows) and /usage.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORD = ROOT / ".sdlc" / "tools-scope.json"


def settings_path(shared: bool) -> Path:
    return ROOT / ".claude" / ("settings.json" if shared else "settings.local.json")


def run(cmd: list[str]) -> str:
    if not shutil.which(cmd[0]):
        return f"({cmd[0]} not found)"
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return (p.stdout + p.stderr).strip()


def inventory() -> None:
    print("== Plugins (claude plugin list)")
    print(run(["claude", "plugin", "list"]))
    print("\n== MCP servers (claude mcp list)")
    print(run(["claude", "mcp", "list"]))
    for label, base in (("Personal skills (~/.claude/skills)", Path.home() / ".claude" / "skills"),
                        ("Project skills (.claude/skills)", ROOT / ".claude" / "skills")):
        names = sorted(p.parent.name for p in base.glob("*/SKILL.md")) if base.exists() else []
        print(f"\n== {label}: {len(names)}")
        print("  " + ", ".join(names) if names else "  (none)")
    print("\nSkills synced from claude.ai and bundled skills aren't listed here: run /skills or /context in a session.")
    print("Pipeline skills (plan-feature, build-task, …) are user-invoked only, so they already cost nothing per request.")


def load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        sys.exit(f"{path} is not valid JSON; fix it first.")


def split(value: str | None) -> list[str]:
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def apply(args) -> None:
    path = settings_path(args.shared)
    data = load(path)
    added: dict = {"file": str(path.relative_to(ROOT)), "enabledPlugins": [], "skillOverrides": [],
                   "deniedMcpServers": [], "disableClaudeAiConnectors": False}
    changes = []

    plugins = data.setdefault("enabledPlugins", {})
    for p in split(args.plugins_off):
        if "@" not in p:
            sys.exit(f"plugin '{p}' needs its marketplace: name@marketplace (synced ones are name@synced)")
        if plugins.get(p) is not False:
            plugins[p] = False
            added["enabledPlugins"].append(p)
            changes.append(f'enabledPlugins."{p}": false')

    overrides = data.setdefault("skillOverrides", {})
    for state, names in (("off", split(args.skills_off)), ("name-only", split(args.skills_name_only))):
        for n in names:
            if overrides.get(n) != state:
                overrides[n] = state
                added["skillOverrides"].append(n)
                changes.append(f'skillOverrides."{n}": "{state}"')

    if args.no_claudeai_connectors and data.get("disableClaudeAiConnectors") is not True:
        data["disableClaudeAiConnectors"] = True
        added["disableClaudeAiConnectors"] = True
        changes.append("disableClaudeAiConnectors: true")

    denied = data.setdefault("deniedMcpServers", [])
    for name in split(args.deny_mcp):
        entry = {"serverName": name}
        if entry not in denied:
            denied.append(entry)
            added["deniedMcpServers"].append(name)
            changes.append(f'deniedMcpServers += {{"serverName": "{name}"}}')

    for key in ("enabledPlugins", "skillOverrides", "deniedMcpServers"):
        if not data.get(key):
            data.pop(key, None)

    if not changes:
        print("Nothing to change: everything requested is already set.")
        return
    print(f"{'Would change' if args.dry_run else 'Changing'} {path.relative_to(ROOT)}:")
    for c in changes:
        print(f"  + {c}")
    if args.dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    history = json.loads(RECORD.read_text()) if RECORD.exists() else []
    history.append(added)
    RECORD.write_text(json.dumps(history, indent=2) + "\n")
    print("Done. Start a NEW session and run /context to confirm the Skills and MCP rows shrank.")


def undo(args) -> None:
    if not RECORD.exists():
        sys.exit("Nothing to undo.")
    path = settings_path(args.shared)
    rel = str(path.relative_to(ROOT))
    history = json.loads(RECORD.read_text())
    mine = [h for h in history if h["file"] == rel]
    if not mine:
        sys.exit(f"This script made no changes to {rel}.")
    data = load(path)
    for h in mine:
        for p in h["enabledPlugins"]:
            data.get("enabledPlugins", {}).pop(p, None)
        for n in h["skillOverrides"]:
            data.get("skillOverrides", {}).pop(n, None)
        data["deniedMcpServers"] = [d for d in data.get("deniedMcpServers", [])
                                    if d.get("serverName") not in h["deniedMcpServers"]]
        if h["disableClaudeAiConnectors"]:
            data.pop("disableClaudeAiConnectors", None)
    for key in ("enabledPlugins", "skillOverrides", "deniedMcpServers"):
        if not data.get(key):
            data.pop(key, None)
    path.write_text(json.dumps(data, indent=2) + "\n")
    RECORD.write_text(json.dumps([h for h in history if h["file"] != rel], indent=2) + "\n")
    print(f"Removed this script's entries from {rel}.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("inventory")
    a = sub.add_parser("apply")
    a.add_argument("--plugins-off")
    a.add_argument("--skills-off")
    a.add_argument("--skills-name-only")
    a.add_argument("--no-claudeai-connectors", action="store_true")
    a.add_argument("--deny-mcp")
    a.add_argument("--shared", action="store_true")
    a.add_argument("--dry-run", action="store_true")
    u = sub.add_parser("undo")
    u.add_argument("--shared", action="store_true")
    args = ap.parse_args()
    {"inventory": lambda: inventory(), "apply": lambda: apply(args), "undo": lambda: undo(args)}[args.cmd]()


if __name__ == "__main__":
    main()

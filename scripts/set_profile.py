#!/usr/bin/env python3
"""Switch the agent team between cost profiles. Rewrites the model/effort of each agent and the pipeline skills,
and the cost-related keys in .sdlc/config. Safe to run again at any time.

  python3 scripts/set_profile.py lean       # Pro plan: no Opus anywhere, fewest agent runs per task
  python3 scripts/set_profile.py standard   # Max 5x: Opus plans and leads, Sonnet reviews
  python3 scripts/set_profile.py thorough   # Max 20x / API budget: every check on, higher effort

Opus uses up a subscription's limits much faster than Sonnet, and every agent run reloads its instructions,
so the cheapest wins are: no Opus, lower effort, fewer runs per small task.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / ".claude" / "agents"
SKILLS = ROOT / ".claude" / "skills"
CONFIG = ROOT / ".sdlc" / "config"

# agent: (model, effort) ; effort None = omit (Haiku ignores effort levels)
PROFILES = {
    "lean": {
        "agents": {
            "sdlc-planner": ("sonnet", "high"),
            "sdlc-team-lead": ("sonnet", "medium"),
            "sdlc-test-author": ("sonnet", "low"),
            "sdlc-coder": ("haiku", None),
            "sdlc-coder-senior": ("sonnet", "medium"),
            "sdlc-verifier": ("sonnet", "medium"),
            "sdlc-advisor": ("opus", "high"),
        },
        "orchestrator": ("sonnet", "low"),
        "config": {"holdout_tests": "off", "second_opinion": "off", "checkpoint_every": "3",
                   "verify_trivial": "false", "advisor": "on", "advisor_max_per_feature": "2"},
    },
    "standard": {
        "agents": {
            "sdlc-planner": ("opus", "high"),
            "sdlc-team-lead": ("opus", "medium"),
            "sdlc-test-author": ("sonnet", "medium"),
            "sdlc-coder": ("haiku", None),
            "sdlc-coder-senior": ("sonnet", "medium"),
            "sdlc-verifier": ("sonnet", "medium"),
            "sdlc-advisor": ("opus", "high"),
        },
        "orchestrator": ("sonnet", "low"),
        "config": {"holdout_tests": "complex", "second_opinion": "off", "checkpoint_every": "1",
                   "verify_trivial": "false", "advisor": "on", "advisor_max_per_feature": "3"},
    },
    "thorough": {
        "agents": {
            "sdlc-planner": ("opus", "high"),
            "sdlc-team-lead": ("opus", "high"),
            "sdlc-test-author": ("sonnet", "medium"),
            "sdlc-coder": ("haiku", None),
            "sdlc-coder-senior": ("sonnet", "high"),
            "sdlc-verifier": ("sonnet", "high"),
            "sdlc-advisor": ("opus", "high"),
        },
        "orchestrator": ("sonnet", "medium"),
        "config": {"holdout_tests": "all", "second_opinion": "complex", "checkpoint_every": "1",
                   "verify_trivial": "true", "advisor": "on", "advisor_max_per_feature": "5"},
    },
}
PIPELINE_SKILLS = ["plan-feature", "build-task", "review-feature", "lead-triage", "advise", "sdlc"]


def set_front(path: Path, model: str, effort: str | None) -> None:
    text = path.read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        print(f"  skipped {path.relative_to(ROOT)} (no frontmatter)")
        return
    lines = [l for l in m.group(1).splitlines() if not l.startswith(("model:", "effort:"))]
    lines.append(f"model: {model}")
    if effort:
        lines.append(f"effort: {effort}")
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + text[m.end():])


def set_config(values: dict, profile: str) -> None:
    text = CONFIG.read_text() if CONFIG.exists() else ""
    values = {"profile": profile, **values}
    for key, val in values.items():
        if re.search(rf"^{key}:.*$", text, re.M):
            text = re.sub(rf"^{key}:.*$", f"{key}: {val}", text, flags=re.M)
        else:
            text = text.rstrip() + f"\n{key}: {val}\n"
    CONFIG.write_text(text)


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in PROFILES:
        sys.exit(f"usage: set_profile.py {'|'.join(PROFILES)}")
    name = sys.argv[1]
    prof = PROFILES[name]
    for agent, (model, effort) in prof["agents"].items():
        path = AGENTS / f"{agent}.md"
        if path.exists():
            set_front(path, model, effort)
            print(f"  {agent:18} {model}{' / ' + effort if effort else ''}")
    om, oe = prof["orchestrator"]
    for skill in PIPELINE_SKILLS:
        path = SKILLS / skill / "SKILL.md"
        if path.exists():
            set_front(path, om, oe)
    print(f"  {'orchestrator':18} {om} / {oe}  (pipeline skills)")
    set_config(prof["config"], name)
    print(f"  config: " + ", ".join(f"{k}={v}" for k, v in prof["config"].items()))
    print(f"Profile '{name}' applied.")


if __name__ == "__main__":
    main()

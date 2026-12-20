#!/usr/bin/env python3
"""SubagentStop hook for the coder agents.

When a coder tries to finish, run `make check` (tests + types + lint). If it fails,
block the stop and hand the coder the tail of the output, so it fixes the problem
inside the same context instead of costing a full review round.

To avoid an endless loop, it blocks at most MAX_BLOCKS times per coder agent;
after that it lets the coder stop and the orchestrator's own gate takes over.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

MAX_BLOCKS = 3
TAIL_LINES = 60

data = json.load(sys.stdin)
agent_id = data.get("agent_id", "unknown")
project = Path(os.environ.get("CLAUDE_PROJECT_DIR", data.get("cwd", ".")))
counter = project / ".sdlc" / ".gate_counts" / f"{agent_id}.txt"
counter.parent.mkdir(parents=True, exist_ok=True)

blocks = int(counter.read_text()) if counter.exists() else 0
if blocks >= MAX_BLOCKS:
    sys.exit(0)  # let it stop; the orchestrator will see the failing gate

result = subprocess.run(
    ["make", "check"], cwd=project, capture_output=True, text=True, timeout=900
)
if result.returncode == 0:
    counter.unlink(missing_ok=True)
    sys.exit(0)

counter.write_text(str(blocks + 1))
output = (result.stdout + result.stderr).splitlines()
tail = "\n".join(output[-TAIL_LINES:])
print(json.dumps({
    "decision": "block",
    "reason": (
        f"`make check` failed (attempt {blocks + 1}/{MAX_BLOCKS}). "
        f"Fix it without editing any test file. Last {TAIL_LINES} lines:\n{tail}"
    ),
}))
sys.exit(0)

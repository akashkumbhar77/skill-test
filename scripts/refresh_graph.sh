#!/usr/bin/env bash
# Refresh the Graphify code graph, if this project uses one. Code-only, LLM backends off: costs no tokens.
# Never fails the caller: a stale graph is reported, not fatal.
set -u
cd "$(dirname "$0")/.." || exit 0
[ -f .sdlc/graph.enabled ] || exit 0
if ! command -v graphify >/dev/null 2>&1; then
  echo "graph: graphify not installed; graph not refreshed"
  exit 0
fi
if GRAPHIFY_BACKEND=none graphify extract . --code-only >/tmp/graphify-refresh.log 2>&1; then
  echo "graph: refreshed"
else
  echo "graph: refresh failed (see /tmp/graphify-refresh.log); agents should trust the code over the graph"
fi
exit 0

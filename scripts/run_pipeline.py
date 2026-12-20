#!/usr/bin/env python3
"""Drive the whole build like a team lead would: plan features, build tasks, unblock what gets stuck,
review each finished feature as a whole, and take stock before moving on.

Every step runs in a FRESH headless Claude Code session, so no context piles up, and the loop itself is plain
code: it costs no tokens and never drifts.

  build task ──► blocked? ──► /lead-triage (team lead: retry, split, fix test, route to senior, re-plan, or ask human)
       │
       └─► feature's last task done? ──► /review-feature (team lead reviews the whole feature)
                                              ├─ FAIL ──► fix-up tasks go back into the loop
                                              └─ PASS ──► /lead-triage checkpoint ──► next feature

Usage:
  python3 scripts/run_pipeline.py plan F-01 F-02 F-03     # plan these features
  python3 scripts/run_pipeline.py go                      # the whole roadmap: plan → build → review each feature in
                                                          # INDEX.md order, hands-free until something needs you
  python3 scripts/run_pipeline.py go --wait-on-limit       # …and when a usage limit hits, wait for the reset and go on
  python3 scripts/run_pipeline.py build                   # build everything that's ready
  python3 scripts/run_pipeline.py build --only F-02        # one feature
  python3 scripts/run_pipeline.py build --max-tasks 3      # stop after 3 tasks (keeps a Pro usage window safe)
  python3 scripts/run_pipeline.py usage                   # estimated cost per step, from .sdlc/USAGE.tsv
  python3 scripts/run_pipeline.py watch                   # live view of what every agent is doing (2nd terminal)
  python3 scripts/run_pipeline.py build --watch-pane       # inside tmux: open that live view in a split pane
  python3 scripts/run_pipeline.py status                  # where things stand
  python3 scripts/run_pipeline.py approve F-02-T03          # you reviewed a gated task: mark it done
  python3 scripts/run_pipeline.py reject F-02-T03 "why"     # send it back; the team lead turns your feedback into a fix
  python3 scripts/run_pipeline.py resolve F-02-T04          # you answered its question (in the task file): retry it

Tasks waiting on you (awaiting_review, or a question in .sdlc/HUMAN.md) never stop the run: the pipeline keeps
building everything that doesn't depend on them, and lists them for you at the end.
"""
import argparse
import datetime
import json
import os
import shutil
import time
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDLC = ROOT / ".sdlc"
TASKS = SDLC / "tasks"
FEATURES = SDLC / "features"

MAX_TRIAGES_PER_TASK = 2      # then a human decides
WAIT_ON_LIMIT = False         # set by --wait-on-limit: sleep through usage-limit resets instead of stopping
LIMIT_RETRY_MINUTES = float(os.environ.get("SDLC_LIMIT_RETRY_MINUTES", "20"))
LIMIT_MAX_WAIT_HOURS = 8
MAX_FEATURE_REVIEWS = 3       # first review + 2 rounds of fix-ups, then a human decides
NO_REVIEW_FEATURES = {"F-00"}  # maintenance tasks from checkpoints have no design to review against
FINISHED = {"done", "superseded"}


def config(key: str, default: str) -> str:
    path = SDLC / "config"
    if path.exists():
        m = re.search(rf"^{key}:\s*(\S+)", path.read_text(), re.M)
        if m:
            return m.group(1)
    return default


def log_usage(prompt: str, data: dict) -> None:
    """Append one line per run to .sdlc/USAGE.tsv: when, step, turns, estimated cost, cost per model."""
    path = SDLC / "USAGE.tsv"
    if not path.exists():
        path.write_text("time\tstep\tturns\test_cost_usd\tby_model\n")
    models = data.get("modelUsage") or {}
    by_model = ",".join(f"{m}={v.get('costUSD', 0):.3f}" for m, v in models.items() if isinstance(v, dict))
    with path.open("a") as f:
        f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}\t{prompt}\t{data.get('num_turns', '')}\t"
                f"{data.get('total_cost_usd', 0):.3f}\t{by_model}\n")


LOGS = SDLC / "logs"
LIVE = LOGS / "live.log"


def short(value, n: int = 110) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def describe_tool(name: str, inp: dict) -> str:
    """One readable line for a tool call."""
    if name in ("Agent", "Task"):
        return f"→ starts {inp.get('subagent_type') or inp.get('description') or 'subagent'}: {short(inp.get('prompt', ''), 80)}"
    if name in ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit"):
        return f"{name} {inp.get('file_path') or inp.get('notebook_path', '')}"
    if name == "Bash":
        return f"$ {short(inp.get('command', ''), 100)}"
    if name in ("Grep", "Glob"):
        return f"{name} {short(inp.get('pattern', ''), 60)} {inp.get('path', '')}".rstrip()
    if name == "Skill":
        return f"skill {inp.get('skill', '')} {inp.get('args', '')}".rstrip()
    if name == "LSP":
        return f"LSP {inp.get('operation', '')} {inp.get('filePath', inp.get('file_path', ''))}".rstrip()
    return f"{name} {short(json.dumps(inp), 80)}"


class LiveLog:
    """Turns Claude Code's stream-json events into readable lines, tagged with the agent that produced them."""

    def __init__(self, step: str):
        LOGS.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.step_file = (LOGS / f"{stamp}-{re.sub(r'[^A-Za-z0-9-]+', '_', step).strip('_')}.log").open("a")
        self.live = LIVE.open("a")
        self.agents: dict[str, str] = {}   # tool_use_id of an Agent call -> agent name
        self.write("orchestrator", f"══ {step} ══")

    def write(self, who: str, line: str) -> None:
        text = f"{datetime.datetime.now():%H:%M:%S} [{who}] {line}\n"
        for f in (self.step_file, self.live):
            f.write(text)
            f.flush()

    def event(self, ev: dict) -> None:
        if ev.get("type") not in ("assistant", "user"):
            return
        who = self.agents.get(ev.get("parent_tool_use_id") or "", "orchestrator")
        content = (ev.get("message") or {}).get("content") or []
        if isinstance(content, str):
            return
        for block in content:
            kind = block.get("type")
            if kind == "tool_use":
                name, inp = block.get("name", "?"), block.get("input") or {}
                if name in ("Agent", "Task"):
                    self.agents[block.get("id", "")] = inp.get("subagent_type") or inp.get("description") or "subagent"
                self.write(who, describe_tool(name, inp))
            elif kind == "text" and ev.get("type") == "assistant" and block.get("text", "").strip():
                self.write(who, "💬 " + short(block["text"], 140))
            elif kind == "tool_result" and block.get("tool_use_id") in self.agents:
                name = self.agents[block["tool_use_id"]]
                body = block.get("content")
                body = " ".join(b.get("text", "") for b in body if isinstance(b, dict)) if isinstance(body, list) else body
                self.write(name, "✔ done: " + short(body or "", 120))

    def close(self, result: dict) -> None:
        self.write("orchestrator", f"══ result: {short(result.get('result', ''), 120)} "
                                   f"(est. ${result.get('total_cost_usd', 0):.2f}) ══")
        self.step_file.close()
        self.live.close()


def claude(prompt: str) -> str:
    """Run a step; with --wait-on-limit, retry it after the usage window resets instead of stopping."""
    waited = 0.0
    while True:
        try:
            return _claude_once(prompt)
        except UsageLimit as hit:
            if not WAIT_ON_LIMIT or waited >= LIMIT_MAX_WAIT_HOURS * 60:
                sys.exit(f"\nUsage limit reached during {prompt!r}. Progress is saved; run the same command again "
                         f"after the reset (or add --wait-on-limit).\n{hit}")
            print(f"  usage limit: {short(str(hit), 90)} — retrying in {LIMIT_RETRY_MINUTES} min "
                  f"(waited {waited / 60:.1f} h so far)")
            time.sleep(LIMIT_RETRY_MINUTES * 60)
            waited += LIMIT_RETRY_MINUTES


class UsageLimit(Exception):
    pass


def _claude_once(prompt: str) -> str:
    """Run one headless Claude Code session on the orchestrator model, streaming what every agent does to
    .sdlc/logs/ (watch it with `run_pipeline.py watch`); log usage; return the final reply's last line."""
    cmd = ["claude", "-p", prompt, "--model", config("orchestrator_model", "sonnet"),
           "--permission-mode", config("permission_mode", "auto"), "--output-format", "stream-json", "--verbose",
           "--forward-subagent-text"]
    live = LiveLog(prompt)
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    data: dict = {}
    for raw in proc.stdout:
        try:
            ev = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            data = ev
        else:
            live.event(ev)
    stderr = proc.stderr.read()
    proc.wait()
    live.close(data)
    if not data:
        data = {"is_error": True, "result": stderr}
    if proc.returncode != 0 or data.get("is_error"):
        msg = (data.get("result") or proc.stderr or "").strip()
        if "limit" in msg.lower() and ("hit" in msg.lower() or "reset" in msg.lower() or "usage" in msg.lower()):
            raise UsageLimit(msg)
        sys.exit(f"claude failed on {prompt!r}:\n{msg or stderr}")
    log_usage(prompt, data)
    out = str(data.get("result", "")).strip()
    return out.splitlines()[-1] if out else ""


def read_front(path: Path) -> dict:
    m = re.match(r"---\n(.*?)\n---", path.read_text(), re.S)
    meta = {}
    for line in (m.group(1).splitlines() if m else []):
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    deps = meta.get("depends_on", "[]").strip("[]")
    meta["depends_on"] = [d.strip() for d in deps.split(",") if d.strip()]
    return meta


def load_tasks(only: str | None = None) -> dict:
    tasks = {}
    for p in sorted(TASKS.glob("F-*-T*.md")):
        meta = read_front(p)
        if "id" not in meta or (only and meta.get("feature") != only):
            continue
        tasks[meta["id"]] = meta
    return tasks


def next_ready(tasks: dict) -> str | None:
    for tid, meta in tasks.items():
        if meta.get("status") != "todo":
            continue
        if all(tasks.get(d, {"status": "done"}).get("status") in FINISHED for d in meta["depends_on"]):
            return tid
    return None


def counter(path: Path, bump: bool = False) -> int:
    n = int(path.read_text()) if path.exists() else 0
    if bump:
        path.write_text(str(n + 1))
    return n


def feature_reviews(fid: str) -> list[Path]:
    return sorted(FEATURES.glob(f"{fid}.review-*.json"),
                  key=lambda p: int(re.search(r"review-(\d+)", p.name).group(1)))


def feature_passed(fid: str) -> bool:
    reviews = feature_reviews(fid)
    if not reviews:
        return False
    try:
        return json.loads(reviews[-1].read_text()).get("verdict") == "PASS"
    except json.JSONDecodeError:
        return False


def feature_complete(fid: str, tasks: dict) -> bool:
    mine = [m for m in tasks.values() if m.get("feature") == fid]
    return bool(mine) and all(m.get("status") in FINISHED for m in mine)


def stop_for_human(reason: str) -> bool:
    print(f"\nSTOP — needs you: {reason}")
    human = SDLC / "HUMAN.md"
    if human.exists():
        print(f"See {human.relative_to(ROOT)}:\n" + human.read_text()[-1500:])
    return False


def waits_on_human(tid: str) -> bool:
    return (TASKS / f"{tid}.human").exists()


def park_for_human(tid: str, why: str) -> None:
    (TASKS / f"{tid}.human").write_text(why + "\n")
    print(f"  parked for you: {tid} — {why}")


PLAN_ADVICE_AFTER_CLARIFICATIONS = 3


def maybe_advise_plan(fid: str) -> None:
    """If coders keep asking the planner questions in this feature, the plan is weak: ask the Opus advisor once."""
    if not fid or config("advisor", "off") != "on":
        return
    marker = SDLC / "advice" / f"{fid}-plan.requested"
    log = SDLC / "LOG.md"
    if marker.exists() or not log.exists():
        return
    total = sum(int(m.group(1)) for line in log.read_text().splitlines() if line.startswith(f"{fid}-")
                for m in [re.search(r"clarifications=(\d+)", line)] if m)
    if total >= PLAN_ADVICE_AFTER_CLARIFICATIONS:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(f"{total} clarifications\n")
        print(f"→ advisor: plan for {fid} ({total} clarification questions so far)")
        print("  advisor: " + claude(f"/advise PLAN {fid}"))


def handle_blocked(tid: str) -> bool:
    """Ask the team lead to unblock a task. Parks it for a human instead of stopping the run."""
    count_file = TASKS / f"{tid}.triages"
    if counter(count_file) >= MAX_TRIAGES_PER_TASK:
        park_for_human(tid, f"still blocked after {MAX_TRIAGES_PER_TASK} triages; read its reviews and Lead notes")
        return True
    counter(count_file, bump=True)
    reply = claude(f"/lead-triage {tid}")
    print(f"  lead: {reply}")
    if reply.startswith("HUMAN"):
        park_for_human(tid, "the team lead needs a decision (see .sdlc/HUMAN.md)")
    return True


def review_feature(fid: str) -> bool:
    """Ask the team lead to review a finished feature. Returns False if the run must stop."""
    if len(feature_reviews(fid)) >= MAX_FEATURE_REVIEWS:
        return stop_for_human(f"{fid} still fails feature review after {MAX_FEATURE_REVIEWS} reviews. "
                              f"See .sdlc/features/{fid}.review-*.json.")
    print(f"→ feature review {fid}")
    reply = claude(f"/review-feature {fid}")
    print(f"  lead: {reply}")
    if feature_passed(fid):
        every = max(1, int(config("checkpoint_every", "1")))
        passed = len([f for f in {m.get("feature") for m in load_tasks().values()} if f and feature_passed(f)])
        if passed % every == 0:
            print("→ lead checkpoint")
            print("  lead: " + claude("/lead-triage checkpoint"))
    return True


def build(only: str | None, max_tasks: int | None = None) -> tuple[str, int]:
    """Build until done or stuck. Returns (why it stopped: done|max|waiting|stopped, tasks built)."""
    built = 0
    while True:
        tasks = load_tasks(only)

        # 1. A finished feature that hasn't passed review comes first, before the next feature builds on it.
        pending_review = [f for f in dict.fromkeys(m.get("feature") for m in tasks.values())
                          if f and f not in NO_REVIEW_FEATURES
                          and feature_complete(f, tasks) and not feature_passed(f)]
        if pending_review:
            if not review_feature(pending_review[0]):
                return "stopped", built
            continue

        # 2. Build the next ready task.
        tid = next_ready(tasks)
        if tid and max_tasks is not None and built >= max_tasks:
            print(f"\nStopped after {built} task(s) (--max-tasks). Run the same command again to continue. See `usage`.")
            return "max", built
        if tid:
            built += 1
            print(f"→ {tid}")
            print(f"  {claude(f'/build-task {tid}')}")
            maybe_advise_plan(tasks[tid].get("feature", ""))
            if load_tasks(only).get(tid, {}).get("status") == "blocked" and not handle_blocked(tid):
                return "stopped", built
            continue

        # 3. Nothing ready: unblock what's stuck, or finish.
        blocked = [t for t, m in tasks.items() if m.get("status") == "blocked" and not waits_on_human(t)]
        if blocked:
            if not handle_blocked(blocked[0]):
                return "stopped", built
            continue

        review = [t for t, m in tasks.items() if m.get("status") == "awaiting_review"]
        parked = [t for t, m in tasks.items() if m.get("status") == "blocked" and waits_on_human(t)]
        waiting = [t for t, m in tasks.items() if m.get("status") == "todo"]
        if review or parked:
            print("\nPaused — everything else that could be built is done. Waiting on you:")
            for t in review:
                print(f"  review   {t}  (see .sdlc/REVIEW_QUEUE.md; then: approve {t}  or  reject {t} \"why\")")
            for t in parked:
                print(f"  decide   {t}  ({(TASKS / f'{t}.human').read_text().strip()}; then: resolve {t})")
            if waiting:
                print(f"  blocked behind those: {' '.join(waiting)}")
            return "waiting", built
        if waiting:
            stop_for_human(f"tasks {waiting} wait on dependencies that will never finish. Check depends_on.")
            return "stopped", built
        if not only:
            print("\nAll done. Every task is finished and every feature passed its review.")
        return "done", built


def roadmap() -> list[str]:
    """Feature IDs in build order, from the table in docs/prd/INDEX.md."""
    index = ROOT / "docs" / "prd" / "INDEX.md"
    if not index.exists():
        sys.exit("docs/prd/INDEX.md not found: list the features there (| F-01 | title | sections |) first.")
    ids = re.findall(r"^\|\s*(F-\d+)\s*\|", index.read_text(), re.M)
    return list(dict.fromkeys(ids))


def go(start: str | None, max_tasks: int | None) -> None:
    """The whole roadmap, hands-free: plan each feature just before building it, build it, review it, move on.
    Stops only when something needs you (a review, a decision), a task limit is reached, or the roadmap is done."""
    features = roadmap()
    if start:
        if start not in features:
            sys.exit(f"{start} isn't in docs/prd/INDEX.md")
        features = features[features.index(start):]
    built_total = 0
    for fid in features:
        if feature_passed(fid):
            continue
        if not any(m.get("feature") == fid for m in load_tasks().values()):
            print(f"→ planning {fid}")
            print("  " + claude(f"/plan-feature {fid}"))
            if not any(m.get("feature") == fid for m in load_tasks().values()):
                stop_for_human(f"planning {fid} produced no tasks; check .sdlc/features/{fid}.md and .sdlc/HUMAN.md.")
                return
        remaining = None if max_tasks is None else max_tasks - built_total
        why, built = build(fid, remaining)
        built_total += built
        if why != "done" or not feature_passed(fid):
            if why == "done":
                stop_for_human(f"{fid} finished building but hasn't passed its feature review.")
            print(f"\nStopped in {fid}. Fix what's listed above, then run `go` again: it picks up where it left off.")
            return
        print(f"✓ {fid} complete\n")
    print("\nRoadmap complete: every feature in docs/prd/INDEX.md is built and passed review.")


def status() -> None:
    tasks = load_tasks()
    by_status: dict[str, list[str]] = {}
    for t, m in tasks.items():
        by_status.setdefault(m.get("status", "?"), []).append(t)
    for s, ids in sorted(by_status.items()):
        print(f"{s:11} {len(ids):3}  {' '.join(ids[:12])}{' …' if len(ids) > 12 else ''}")
    for f in sorted({m.get('feature') for m in tasks.values() if m.get('feature')}):
        state = ("passed review" if feature_passed(f) else
                 "awaiting review" if feature_complete(f, tasks) else "building")
        print(f"{f}: {state}")


def set_status(tid: str, status: str, extra: str = "") -> Path:
    path = TASKS / f"{tid}.md"
    if not path.exists():
        sys.exit(f"no such task: {tid}")
    text = re.sub(r"^status: .*$", f"status: {status}", path.read_text(), count=1, flags=re.M)
    if extra:
        text = text.rstrip() + "\n\n" + extra + "\n"
    path.write_text(text)
    return path


def approve(tid: str) -> None:
    if load_tasks().get(tid, {}).get("status") != "awaiting_review":
        sys.exit(f"{tid} is not awaiting review")
    set_status(tid, "done")
    with (SDLC / "LOG.md").open("a") as f:
        f.write(f"{tid} | human review | APPROVED\n")
    print(f"{tid} approved. Run `go` (or `build`) to continue.")


def reject(tid: str, why: str) -> None:
    if load_tasks().get(tid, {}).get("status") != "awaiting_review":
        sys.exit(f"{tid} is not awaiting review")
    set_status(tid, "blocked", f"## Review feedback\n{why}")
    (TASKS / f"{tid}.triages").unlink(missing_ok=True)
    with (SDLC / "LOG.md").open("a") as f:
        f.write(f"{tid} | human review | REJECTED: {why}\n")
    print(f"{tid} sent back. The team lead will turn your feedback into a fix on the next `go` or `build`.")


def resolve(tid: str) -> None:
    path = set_status(tid, "todo")
    text = re.sub(r"^blocked_reason: .*\n", "", path.read_text(), flags=re.M)
    path.write_text(text)
    (TASKS / f"{tid}.human").unlink(missing_ok=True)
    (TASKS / f"{tid}.triages").unlink(missing_ok=True)
    print(f"{tid} is back in the queue. Make sure your answer is in its task file (Notes / decisions). Run `go` or `build`.")


def usage() -> None:
    path = SDLC / "USAGE.tsv"
    if not path.exists():
        print("No usage logged yet.")
        return
    rows = [l.split("\t") for l in path.read_text().splitlines()[1:] if l.strip()]
    by_kind: dict[str, list[float]] = {}
    for r in rows:
        kind = r[1].split()[0]
        by_kind.setdefault(kind, []).append(float(r[3] or 0))
    total = sum(sum(v) for v in by_kind.values())
    print(f"{'step':16} {'runs':>5} {'est. $':>8} {'avg $':>7} {'share':>6}")
    for kind, costs in sorted(by_kind.items(), key=lambda kv: -sum(kv[1])):
        print(f"{kind:16} {len(costs):5} {sum(costs):8.2f} {sum(costs)/len(costs):7.2f} {sum(costs)/total*100 if total else 0:5.0f}%")
    print(f"{'total':16} {len(rows):5} {total:8.2f}")
    print("Estimates at API list price; on a subscription they show relative cost, not a bill.")


def watch() -> None:
    """Follow .sdlc/logs/live.log: every agent's tool calls and messages, as they happen."""
    LOGS.mkdir(parents=True, exist_ok=True)
    LIVE.touch()
    print(f"Watching {LIVE.relative_to(ROOT)} (Ctrl+C to stop). Each step's full log is in .sdlc/logs/.\n")
    with LIVE.open() as f:
        f.seek(0, os.SEEK_END)
        try:
            while True:
                line = f.readline()
                if line:
                    print(line, end="", flush=True)
                else:
                    time.sleep(0.3)
        except KeyboardInterrupt:
            pass


def open_watch_pane() -> None:
    cmd = f"cd {ROOT} && python3 scripts/run_pipeline.py watch"
    if os.environ.get("TMUX") and shutil.which("tmux"):
        subprocess.run(["tmux", "split-window", "-h", cmd])
    else:
        print("Not inside tmux. To watch live, open a second terminal in this project and run:\n"
              "  python3 scripts/run_pipeline.py watch\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("features", nargs="+")
    b = sub.add_parser("build")
    b.add_argument("--only")
    b.add_argument("--max-tasks", type=int)
    b.add_argument("--watch-pane", action="store_true")
    b.add_argument("--wait-on-limit", action="store_true")
    g = sub.add_parser("go")
    g.add_argument("--from", dest="start")
    g.add_argument("--max-tasks", type=int)
    g.add_argument("--watch-pane", action="store_true")
    g.add_argument("--wait-on-limit", action="store_true")
    sub.add_parser("status")
    sub.add_parser("usage")
    sub.add_parser("watch")
    for name in ("approve", "resolve"):
        sub.add_parser(name).add_argument("task")
    r = sub.add_parser("reject")
    r.add_argument("task")
    r.add_argument("why")
    args = ap.parse_args()

    if args.cmd == "plan":
        for f in args.features:
            print(f"→ planning {f}")
            print("  " + claude(f"/plan-feature {f}"))
    elif args.cmd == "status":
        status()
    elif args.cmd == "usage":
        usage()
    elif args.cmd == "watch":
        watch()
    elif args.cmd == "approve":
        approve(args.task)
    elif args.cmd == "reject":
        reject(args.task, args.why)
    elif args.cmd == "resolve":
        resolve(args.task)
    else:
        global WAIT_ON_LIMIT
        WAIT_ON_LIMIT = args.wait_on_limit
        if args.watch_pane:
            open_watch_pane()
        if args.cmd == "go":
            go(args.start, args.max_tasks)
        else:
            build(args.only, args.max_tasks)


if __name__ == "__main__":
    main()

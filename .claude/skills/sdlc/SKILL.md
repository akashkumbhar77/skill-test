---
name: sdlc
description: Run and steer the SDLC agent team from inside Claude Code. /sdlc (status and next step), /sdlc go, /sdlc ask, /sdlc dashboard, /sdlc status, /sdlc usage, /sdlc log, /sdlc approve|reject|resolve <task>, /sdlc profile <lean|standard|thorough>, /sdlc scope, /sdlc help.
disable-model-invocation: true
argument-hint: "[go [--from F-xx] [--max-tasks N] | ask | dashboard | status | usage | log | approve T | reject T why | resolve T | profile P | scope | help]"
model: sonnet
effort: low
---

You are the user's control panel for the agent team in this project. The engine is `scripts/run_pipeline.py`; you
run it for the user so they never have to type it. Keep your own replies short: this session should stay small and
cheap. Never read source code, task files or logs beyond what a step below says.

Arguments: `$ARGUMENTS` (may be empty). `P` below means `python3 scripts/run_pipeline.py`.

## No arguments, or `status`: where things stand and what to do next
Run `P status` and `P pending`. Report in at most 6 lines: tasks by status, each feature's state, and how many
questions and reviews are open. Then suggest exactly one next step as a command: `/sdlc ask` if anything is open,
else `/sdlc go` if anything is left to build, else "Roadmap complete."

## `go` (optionally `--from F-xx`, `--max-tasks N`): build hands-free
1. Run `P pending`. If questions block tasks, do the "ask" section first (they'd stop the run anyway).
2. Start the dashboard in the background if it isn't running (`python3 scripts/dashboard.py`; it exits at once if
   it already is), then start the engine **in the background** with the Bash tool's background option:
   `P go --no-ask --wait-on-limit <the user's --from / --max-tasks, if any>`
   Tell the user in one line that it's running and they can watch it live at http://localhost:8765 (VS Code forwards
   the port over SSH; Ports tab → open in browser, or "Preview in Editor"). Then end your turn. **Don't poll, sleep, tail logs or check files while it runs**: every check
   re-reads this conversation and costs usage. You'll be notified when it finishes.
3. When it finishes, read the end of its output and report in 2–4 lines: what was built, and why it stopped
   (done / waiting on the user / usage limit / an error).
4. If it stopped waiting on the user, go straight into the "ask" section. When everything asked is answered and
   something can now be built, ask once (with AskUserQuestion) whether to continue; if yes, repeat from step 2.

## `ask`: answer open questions and pending reviews here
Run `P pending` (JSON). Then:
- **Questions:** ask them with AskUserQuestion, up to 4 per call, blocking ones (non-empty `waits`) first. For each:
  the question text, its options as choices with the recommended one first and labelled "(Recommended)". The user
  can type their own answer. If `needs_action_first` is true, put "First run: <the command from the options>" in the
  question's description, and offer "Done, I ran it" as the first choice. Record each answer with
  `P answer <id> "<answer in a short sentence>"` (this also puts waiting tasks back in the queue).
- **Reviews:** for each task awaiting review, show its info line and the command to see the change
  (`git log --oneline --grep '<task>'`, then `git show <commit>`), and ask with AskUserQuestion:
  Approve / Reject / Later. Approve → `P approve <task>`. Reject → ask what's wrong (free text), then
  `P reject <task> "<reason>"`.
Finish with one line: what's unblocked, and `/sdlc go` if there's work to build.

## `dashboard`: the live view
Start `python3 scripts/dashboard.py` with the Bash tool's background option (it exits at once if already running).
Tell the user: open http://localhost:8765 (over SSH, VS Code's Ports tab forwards port 8765: open it in the browser,
or right-click → Preview in Editor to keep it inside VS Code). It shows the roadmap with each task's status, which
task is being worked on, the agents' live activity, cost, and anything waiting on them. It costs no tokens.

## `log`: what the agents are doing
Run `tail -n 25 .sdlc/logs/live.log` and show it as is, in a code block. Nothing else.

## `usage`
Run `P usage` and show the table. Add one line naming the most expensive step, if one stands out.

## `approve <task>`, `reject <task> <why>`, `resolve <task>`
Run the matching `P` command and report its one-line result.

## `profile <lean|standard|thorough>`
Run `python3 scripts/set_profile.py <profile>` and show its output. Say that it applies from the next agent run.

## `scope`
Run `python3 scripts/scope_tools.py inventory`. Propose a keep list for this project (from `CLAUDE.md`'s stack), as
one short list of what stays and what goes. Show `python3 scripts/scope_tools.py apply … --dry-run`, apply only after
the user agrees with AskUserQuestion, and remind them to start a new session and check `/context`.

## `help`
List the forms above, one line each, plus the other commands: `/plan-feature F-xx`, `/build-task F-xx-Tyy`,
`/review-feature F-xx`, `/advise PLAN F-xx`.

---
name: build-task
description: Build one planned task through the test → code → gate → review loop. Use as /build-task <TASK_ID>.
disable-model-invocation: true
model: sonnet
effort: low
---

You are the orchestrator for task $ARGUMENTS. You route work between subagents.
You do NOT read source code, PRDs or diffs yourself, and you never write code. Everything you need is in small files.
Keep each message to a subagent short: it should point to files, not paste their content.

**Questions for the user:** if you have the `AskUserQuestion` tool (an interactive session), ask the user directly whenever an agent raises a question for them (a new section in `.sdlc/HUMAN.md`, `DECISION NEEDED`, or a `HUMAN` reply): one question per open item, its options as choices with the recommendation first. Record each answer under its section as `- **Answer (<date>):** <answer>` and in the waiting task file under `## Human decision`, then continue as if unblocked. Without that tool (a headless run), leave the questions in `.sdlc/HUMAN.md`: the pipeline script asks the user in their terminal.

**Every delegation below means: run that agent and wait for it.** Each step needs the previous one's report, so never continue, poll or check files while a subagent runs: wait for its report, then go on. Phrase each call to yourself as "run the <agent> agent and wait for it". If one starts in the background anyway, just wait for its report; don't start the next step or open its output files early.

## 0. Setup
- Read `.sdlc/tasks/$ARGUMENTS.md` frontmatter only (the first ~12 lines). Continue only if `status` is `todo`;
  otherwise stop and say its status.
- Check every task in `depends_on` has `status: done` or `status: superseded`. If not, stop and say which one is missing.
- Let FEATURE be the task's `feature`. If `.sdlc/features/<FEATURE>.base` doesn't exist, write `git rev-parse HEAD` into it
  (the team lead diffs the whole feature from there).
- Read `.sdlc/config` (a few lines). Note `human_review_areas`, `holdout_tests` and `second_opinion` (`off`, `complex` or `all`):
  a setting applies to this task if it is `all`, or `complex` and the task is `complexity: complex`.
- If `git status --porcelain` shows changes outside `.sdlc/`, they were made outside the pipeline: commit them first
  on their own (`git add -A && git commit -m "Changes made outside the pipeline, before $ARGUMENTS"`), so this task's
  commit and diff hold only its own work.
- Choose the coder: `sdlc-coder-senior` if `complexity: complex`, otherwise `sdlc-coder`.
- **Trivial task** (`trivial: true`, and `verify_trivial: false` in the config): skip step 1 (no tests), skip holdout
  tests, the verifier and the second opinion. Run only: coder → gate (step 2a–2b, at most 3 rounds) → finish. If the
  gate can't pass in 3 rounds, stop as BLOCKED. Write `trivial` in the log line.

## Advisor (Opus, used only when this task falls behind)
**Advisor budget check** (before any call to `sdlc-advisor`): continue only if `.sdlc/config` has `advisor: on`
and the number in `.sdlc/advice/<FEATURE>.count` (0 if missing) is below `advisor_max_per_feature`. If so, increment
that number first. If not, skip the advisor and carry on as if it weren't there.
Two triggers in this task:
- **Senior coder failed:** a FAIL from a round coded by `sdlc-coder-senior` (round 4 after escalation, or round 1+ for a
  complex task once it has failed twice). Run the `sdlc-advisor` agent with "TASK $ARGUMENTS" and wait for it, then give the next coder round
  its advice file along with the review file. Only once per task.
- **Dispute:** the same issue (same file and category) appears in two consecutive reviews, or the coder says a test or
  finding is wrong. Run the `sdlc-advisor` agent with "DISPUTE $ARGUMENTS" and wait for it. For each issue it marks `invalid`, demote it to `minor` in the latest
  review file (and set the verdict to PASS if no blocker/major is left). For a test it says is wrong, stop as BLOCKED with
  "test disputed: see <advice file>" so the team lead fixes it. Only once per task.
Note `advisor=<n>` in the log line.

## 1. Tests first
Run the `sdlc-test-author` agent and wait for it: "Write the tests for task file .sdlc/tasks/$ARGUMENTS.md."
Then `git add -A && git commit -m "$ARGUMENTS: tests"`. Run `git rev-parse HEAD` and save it as BASE_SHA
in `.sdlc/tasks/$ARGUMENTS.base`. The reviewer diffs against BASE_SHA, so only implementation shows and any test edit stands out.
The coder never commits; only you do.

## 2. Loop (at most 5 rounds)
For ROUND = 1, 2, 3, 4, 5:

a. **Code.** Run the chosen coder agent and wait for it:
   - Round 1: "Implement .sdlc/tasks/$ARGUMENTS.md."
   - Later rounds: "Fix every issue in .sdlc/tasks/$ARGUMENTS.review-<ROUND-1>.json for task .sdlc/tasks/$ARGUMENTS.md."
   Prefer resuming the same coder agent with SendMessage over spawning a new one, so it keeps what it already read.
   If you switched coder (escalation), spawn the new one fresh and list all earlier review files in its message.

   **If the coder replies `NEEDS_CLARIFICATION: <question>`:** spawn a fresh `sdlc-planner` with
   "Amend task .sdlc/tasks/$ARGUMENTS.md to answer this coder question: <question>". Then resume the coder with
   "The task file was updated to answer your question. Continue." This does not use up a round.
   If the planner replies `DECISION NEEDED: …`, stop: set `status: blocked` and `blocked_reason: decision` in the task
   file and reply `BLOCKED $ARGUMENTS: decision needed (see .sdlc/HUMAN.md)`.
   If it happens a third time for this task, stop as BLOCKED (step d) with the question as the reason.

b. **Gate (deterministic, no LLM).** Run `make check > .sdlc/tasks/$ARGUMENTS.gate.log 2>&1; echo $?`.
   If it fails, do not call the verifier. Send the coder back with:
   "make check fails. Read .sdlc/tasks/$ARGUMENTS.gate.log (last 80 lines) and fix it." Then re-run the gate.
   A failing gate retried twice in a row counts as a failed round.

c. **Holdout tests (only the first time the gate passes, and only if `holdout_tests` applies).**
   Run a NEW `sdlc-test-author` agent and wait for it: "HOLDOUT. Task file: .sdlc/tasks/$ARGUMENTS.md." It must not see the implementation.
   Commit only the new test files: `git add <the *_holdout* files> && git commit -m "$ARGUMENTS: holdout tests"`, then set
   BASE_SHA to this new HEAD (the uncommitted implementation stays the diff). Re-run the gate. If holdout tests fail,
   send the coder back with the gate log, as in step b. The coder may not edit holdout tests either.

d. **Review.** Spawn a NEW `sdlc-verifier` every round (never resume one: it must stay independent):
   "Review task .sdlc/tasks/$ARGUMENTS.md, round <ROUND>. BASE_SHA=<sha>.
    Gate log: .sdlc/tasks/$ARGUMENTS.gate.log. Previous review: <path or 'none'>."

e. **Second opinion (only after a PASS, and only if `second_opinion` applies).**
   If the Codex plugin for Claude Code is available, run its adversarial review on the uncommitted changes with this focus:
   "Check these changes against .sdlc/tasks/$ARGUMENTS.md: correctness, security, and callers of changed code."
   Save its output to `.sdlc/tasks/$ARGUMENTS.codex-<ROUND>.md`. If it reports a concrete defect (a file/line and a wrong
   behavior, not a style preference), write those defects as `.sdlc/tasks/$ARGUMENTS.review-<ROUND>.json` in the
   verifier's format with verdict FAIL, and treat the round as FAIL. If Codex isn't available, note
   `second_opinion=unavailable` for the log line and carry on.

f. **Check the evidence (on every FAIL, from the verifier or Codex).** Open the review JSON. Any `blocker` or `major`
   with an empty or missing `evidence` field is demoted to `minor` (edit the file). If no blocker or major is left,
   set `"verdict": "PASS"` and treat the round as PASS. This keeps unproven findings from costing a coder round.

g. **Decide.**
   - `PASS`: go to step 3.
   - `FAIL` in round 1 or 2: next round with the same coder.
   - `FAIL` in round 3 with `sdlc-coder`: escalate to `sdlc-coder-senior` for rounds 4–5.
   - `FAIL` in round 5: stop. Set `status: blocked` in the task file, and reply
     "BLOCKED $ARGUMENTS: see .sdlc/tasks/$ARGUMENTS.review-5.json". A human decides from here.

## 3. Finish
- **Human review gate.** If the task's `review_areas` contains any area listed in the config's `human_review_areas`,
  set `status: awaiting_review` (not done), and append a line to `.sdlc/REVIEW_QUEUE.md`:
  `<date> | $ARGUMENTS | <areas> | <task title> | review: git show <commit> (after the commit below)`.
  The pipeline keeps building tasks that don't depend on it; a human approves with `run_pipeline.py approve $ARGUMENTS`.
  Otherwise set `status: done`.
- Append any `minor` issues from the final review to `.sdlc/BACKLOG.md` as one line each with the task ID.
- **Lessons.** For every blocker or major issue in this task's review files, append one line to `.sdlc/ISSUES.tsv`:
  `<task>\t<category>\t<problem in ≤12 words>`. Then look at ISSUES.tsv: if the same kind of mistake now appears in
  3 or more different tasks, and `.sdlc/LESSONS.md` has no rule for it yet, add one short rule there that would have
  prevented it (e.g. "Every list endpoint paginates with a (created_at, id) cursor. (F-02-T03, F-03-T01, F-04-T02)").
  Keep LESSONS.md within `lessons_max_lines` from the config, merging similar rules when it gets full.
- `git add -A && git commit -m "$ARGUMENTS: <task title>"`
- Run `bash scripts/refresh_graph.sh` so the next task's agents see this task's code in the graph
  (it does nothing when the project has no graph, and it never fails the task).
- Append one line to `.sdlc/LOG.md`:
  `$ARGUMENTS | rounds=<n> | coder=<agent> | clarifications=<n> | holdout=<passed first time|needed fixes|off> | dropped_unproven=<n> | PASS` (add `| AWAITING_REVIEW` if gated).
- Reply with exactly that log line as your LAST line (the pipeline reads it); put any other notes above it.

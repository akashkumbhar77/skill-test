---
name: lead-triage
description: Have the team lead unblock a blocked task, or take stock between features. Use as /lead-triage <TASK_ID> or /lead-triage checkpoint.
disable-model-invocation: true
model: sonnet
effort: low
---

**Questions for the user:** if you have the `AskUserQuestion` tool (an interactive session), ask the user directly whenever an agent raises a question for them (a new section in `.sdlc/HUMAN.md`, `DECISION NEEDED`, or a `HUMAN` reply): one question per open item, its options as choices with the recommendation first. Record each answer under its section as `- **Answer (<date>):** <answer>` and in the waiting task file under `## Human decision`, then continue as if unblocked. Without that tool (a headless run), leave the questions in `.sdlc/HUMAN.md`: the pipeline script asks the user in their terminal.

**Every delegation below means: run that agent and wait for it.** Each step needs the previous one's report, so never continue, poll or check files while a subagent runs: wait for its report, then go on. Phrase each call to yourself as "run the <agent> agent and wait for it". If one starts in the background anyway, just wait for its report; don't start the next step or open its output files early.

If $ARGUMENTS is `checkpoint`:
1. Run the `sdlc-team-lead` agent and wait for it with exactly: "CHECKPOINT".
2. Commit: `git add -A && git commit -m "lead checkpoint"`. Reply with its one-line reply, unchanged.

Otherwise $ARGUMENTS is a blocked task ID.
**Advisor budget check** (before any call to `sdlc-advisor`): continue only if `.sdlc/config` has `advisor: on`
and the number in `.sdlc/advice/<FEATURE>.count` (0 if missing) is below `advisor_max_per_feature`. If so, increment
that number first. If not, skip the advisor and carry on as if it weren't there.
0. If `.sdlc/tasks/$ARGUMENTS.triages` holds 2 or more (the team lead's first fix didn't work), and the task has no
   `blocked_reason` (a decision or environment problem that only the user can fix, and no model can), run the
   `sdlc-advisor` agent with "TRIAGE $ARGUMENTS" and wait for it first (budget check above), and pass its advice file to the team lead below.
1. Run the `sdlc-team-lead` agent and wait for it with exactly: "TRIAGE $ARGUMENTS" (add "Advice: <file>" if you have one).
2. If it replied `REPLAN <FEATURE_ID>: <reason>`, first run the `sdlc-advisor` agent with "PLAN <FEATURE_ID>" and wait for it (budget check
   above): a re-plan means the plan itself went wrong. Then run the `sdlc-planner` agent and wait for it, adding its advice file:
   "Re-plan feature <FEATURE_ID>. Reason: <reason>. Keep tasks with status done. For every task with status todo or
   blocked that your new plan replaces, set status: superseded. Write new tasks with the next free numbers."
   Then reply `REPLANNED <FEATURE_ID>: <the planner's task list>`.
3. Otherwise append `$ARGUMENTS | triage | <its reply>` to `.sdlc/LOG.md`.
4. Commit: `git add -A && git commit -m "$ARGUMENTS: lead triage"`. Your reply's LAST line must be the team lead's
   (or planner's) one-line reply, unchanged: the pipeline reads it. Put any other notes above it.

Do not read the task, code or reviews yourself.

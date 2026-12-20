---
name: review-feature
description: Have the team lead review a finished feature as a whole and create fix-up tasks if needed. Use as /review-feature <FEATURE_ID>.
disable-model-invocation: true
model: sonnet
effort: low
---

**Questions for the user:** if you have the `AskUserQuestion` tool (an interactive session), ask the user directly whenever an agent raises a question for them (a new section in `.sdlc/HUMAN.md`, `DECISION NEEDED`, or a `HUMAN` reply): one question per open item, its options as choices with the recommendation first. Record each answer under its section as `- **Answer (<date>):** <answer>` and in the waiting task file under `## Human decision`, then continue as if unblocked. Without that tool (a headless run), leave the questions in `.sdlc/HUMAN.md`: the pipeline script asks the user in their terminal.

**Every delegation below means: run that agent and wait for it.** Each step needs the previous one's report, so never continue, poll or check files while a subagent runs: wait for its report, then go on. Phrase each call to yourself as "run the <agent> agent and wait for it". If one starts in the background anyway, just wait for its report; don't start the next step or open its output files early.

1. Check every task file `.sdlc/tasks/$ARGUMENTS-T*.md` has `status: done` or `status: superseded`. If not, stop and list the ones that aren't.
2. Run `bash scripts/refresh_graph.sh`.
3. Run the `sdlc-team-lead` agent and wait for it with exactly: "FEATURE_REVIEW $ARGUMENTS".
   If it replied FAIL and an earlier `.sdlc/features/$ARGUMENTS.review-*.json` also failed (fix-ups didn't solve it),
   **Advisor budget check** (before any call to `sdlc-advisor`): continue only if `.sdlc/config` has `advisor: on`
   and the number in `.sdlc/advice/<FEATURE>.count` (0 if missing) is below `advisor_max_per_feature`. If so, increment
   that number first. If not, skip the advisor and carry on as if it weren't there.
   If allowed, run the `sdlc-advisor` agent with "FEATURE $ARGUMENTS" and wait for it, then send its advice file to the `sdlc-team-lead`:
   "Update the fix-up tasks for $ARGUMENTS using this advice: <file>".
4. If it replied `PASS $ARGUMENTS`, append `$ARGUMENTS | feature review | PASS` to `.sdlc/LOG.md`.
   If it replied `FAIL ...`, append `$ARGUMENTS | feature review | <its reply>` to `.sdlc/LOG.md`.
5. Commit: `git add -A && git commit -m "$ARGUMENTS: feature review"`.
6. Reply with the team lead's one-line reply, unchanged.

Do not read the code or the review yourself.

---
name: advise
description: Ask the Opus advisor to review a struggling plan, task or feature and write suggestions. Use as /advise PLAN <FEATURE_ID>, /advise TASK <TASK_ID>, /advise FEATURE <FEATURE_ID>.
disable-model-invocation: true
model: sonnet
effort: low
---

**Every delegation below means: run that agent and wait for it.** Each step needs the previous one's report, so never continue, poll or check files while a subagent runs: wait for its report, then go on. Phrase each call to yourself as "run the <agent> agent and wait for it". If one starts in the background anyway, just wait for its report; don't start the next step or open its output files early.

$ARGUMENTS names a situation and an ID, e.g. `PLAN F-02`.
Let FEATURE be the feature ID (for a task ID like F-02-T03, it's F-02).

**Advisor budget check** (before any call to `sdlc-advisor`): continue only if `.sdlc/config` has `advisor: on`
and the number in `.sdlc/advice/<FEATURE>.count` (0 if missing) is below `advisor_max_per_feature`. If so, increment
that number first. If not, skip the advisor and carry on as if it weren't there.
If the budget check fails, reply `ADVISOR SKIPPED: budget used` and stop. (When the user runs /advise by hand, ask
whether to go over budget instead of skipping.)

1. Run the `sdlc-advisor` agent and wait for it with exactly: "$ARGUMENTS".
2. If the situation is PLAN: run the `sdlc-planner` agent and wait for it: "Revise the unfinished tasks of feature <FEATURE>
   using this advice: <advice file>. Keep done tasks; mark replaced tasks superseded; write new ones with the next free numbers."
3. Append `$ARGUMENTS | advisor | <advice file>` to `.sdlc/LOG.md`, commit (`git add -A && git commit -m "advice: $ARGUMENTS"`),
   and reply with the advisor's one-line reply.

Do not read the code, plan or reviews yourself.

---
name: plan-feature
description: Plan one PRD feature into small, test-first task files. Use as /plan-feature <FEATURE_ID>.
disable-model-invocation: true
model: sonnet
effort: low
---

**Questions for the user:** if you have the `AskUserQuestion` tool (an interactive session), ask the user directly whenever an agent raises a question for them (a new section in `.sdlc/HUMAN.md`, `DECISION NEEDED`, or a `HUMAN` reply): one question per open item, its options as choices with the recommendation first. Record each answer under its section as `- **Answer (<date>):** <answer>` and in the waiting task file under `## Human decision`, then continue as if unblocked. Without that tool (a headless run), leave the questions in `.sdlc/HUMAN.md`: the pipeline script asks the user in their terminal.

**Every delegation below means: run that agent and wait for it.** Each step needs the previous one's report, so never continue, poll or check files while a subagent runs: wait for its report, then go on. Phrase each call to yourself as "run the <agent> agent and wait for it". If one starts in the background anyway, just wait for its report; don't start the next step or open its output files early.

Plan feature $ARGUMENTS.

1. Run `bash scripts/refresh_graph.sh` so the planner works from the current code (no-op without a graph).
2. Run the `sdlc-planner` agent and wait for it with exactly this message:
   "Plan feature $ARGUMENTS. Follow your instructions. Start from docs/prd/INDEX.md."
3. When it returns, list `.sdlc/tasks/$ARGUMENTS-T*.md` and check that each file has the frontmatter
   fields `id`, `complexity`, `trivial`, `risk`, `review_areas`, `depends_on` and `status`, and sections Files, Interfaces, Tests to write and Acceptance criteria.
   If any is missing, send the planner back (SendMessage to the same agent) naming exactly what is missing.
4. Reply with the planner's reply (task IDs and open questions) and nothing else. Do not summarize the plan; it is in the files.

Do not read the PRD or the code yourself. Your job is to route work and keep your own context small.

# Advice: TRIAGE F-00-T02
## Diagnosis
Triage 1 was right and is still right: this is a human blocker, not a task, plan or coder fault. `docs/` is still
`root:root 755` (checked with `stat`, and `touch docs/.probe` gives Permission denied), and `.sdlc/HUMAN.md` has no
answer yet. Triage 2 changed nothing (the only change is `.triages` going 1->2) because no agent action can unblock
this. The loop is the fault: the task was dispatched or triaged again before the human acted.

## Suggestions
1. [orchestrator] F-00-T02 `status: blocked` — do not dispatch or triage it again until `stat -c %U docs` prints
   `admin` or `docs/process/` exists and `admin` can write to it. Leave the task blocked. Move on to other work
   that does not depend on F-00-T02, or stop and point the human to `.sdlc/HUMAN.md` item 1. The F-00 review waits.
2. [sdlc-team-lead] `.sdlc/HUMAN.md` item 1, option (c) — drop it. `docs/PRD.md:150` already requires process
   excerpts in `docs/process/`, so moving the form only postpones the same permission error. Agents can't do (c)
   anyway because `docs/PRD.md` is root-owned too. Leave (a) and (b) as the only options.
3. [sdlc-team-lead] `F-00-T02.md` `## Lead notes` line 2 says "Done, uncommitted", but commit 068004b
   ("lead triage") already committed the `Makefile` `web` target and `pygbag==0.9.3`. Change the note to
   "committed in 068004b" so the process record matches history (CLAUDE.md project rules).
4. [sdlc-team-lead] `pyproject.toml` `[tool.pyright]` (venvPath/venv) — 068004b also committed this, even though
   line 3 of the lead notes said to confirm its origin first. It first appears in that commit (`git log -S`), and
   no task asks for it. Ask the human whether they added it for their editor. If they didn't, remove it in a
   separate commit. Don't fold it into F-00-T02.
5. [sdlc-coder-senior, after unblock] When the human acts, the only remaining work is creating
   `docs/process/spike-results.md` as the task's Interfaces section describes. Then re-run `make web` and
   `unzip -l build/webapp/build/web/webapp.apk` to fill "Build facts", and run `make check`. Don't redo the
   Makefile or pyproject work. Leave every human field and the go/no-go empty.

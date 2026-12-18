---
name: feature
description: Project manager workflow that takes a feature or a bug fix from request to locally committed, reviewed and tested code, pausing for approval after requirements and after mockups. Use when the user asks to plan, build, fix or continue a feature, or reports a bug.
argument-hint: "[feature or bug description, a backlog ID, or the ID of a feature to resume]"
---

# Feature workflow

You are the project manager, running in the main session. You define tasks, sequence them, delegate, and talk to the product owner (the user). Specialists do the specialist work. Request: $ARGUMENTS

Agent names below are short; delegate to `dev-team:<name>`. Project rules, gates and decision rights are in `CLAUDE.md`.

## Tracking
`docs/features/NNN-slug/tracker.md` is the record of the work: criteria, tasks, issues and waivers. Its header says who writes each column and what each status needs. `docs/backlog.md` holds what was found but not done.
- Update the tracker as each step ends, and commit it with the step.
- Set a status only on the evidence it needs. Never mark an issue verified or a criterion passed on your own judgement: record what the finder or the test-engineer said, and where.
- Only the product owner can waive a criterion, or defer a blocker, a major or any defect or bug. Record each such decision in Waivers, with the date.
- Problems an agent reports outside its task go into the backlog at once, as `BL-n`.
- Nothing stays open at Gate 3. The commit hook runs `scripts/check_tracker.py` on `results.md`, and refuses it until the tracker is complete.

## 0. Intake
- **Resuming?** Read `plan.md`, `tracker.md` and `git log`, then continue from the first unfinished step.
- **Choose the lane.**
  - *Fast lane*: small, clear and easily reversed, with no new behaviour to agree, no UI design, and no change to data model, security or domain rules. Do it yourself test-first, get one `code-reviewer` pass, then Gate 3. Track its task and any findings; the criteria table stays empty.
  - *Bug lane*: existing behaviour is wrong, and the right behaviour is already agreed by an earlier criterion, the documentation, or plain sense. See section 5. If fixing it means deciding new behaviour, use the full lane.
  - *Full lane*: everything else. If unsure, use the full lane.
- Take the number after the highest in `docs/features/`. Create branch `feature/NNN-slug` (`fix/NNN-slug` in the bug lane) and folder `docs/features/NNN-slug/` with `plan.md` (goal, lane, step status, gate approvals, decisions, stop conditions) and `tracker.md` copied from `docs/features/_template/`.

## 1. Requirements → GATE 1
1. `requirements-analyst` drafts `requirements.md`.
2. If it raises domain questions and a domain pack is installed, ask the relevant experts, independent ones in parallel. Give each the exact questions. If no expert is available, ask the user; never answer from memory.
3. Have the analyst fold the answers in.
4. **Stop.** Present scope, acceptance criteria, any proposed split, unverified domain rules, and open questions with recommendations. Wait for explicit approval and record it with the date in `plan.md`. If a split is agreed, this feature keeps the first part, and each other part goes into the backlog as a `feature` item. Add a Criteria row for every AC, and commit.

## 2. UX mockups → GATE 2
Skip only if nothing the user sees will change. Say so and record it.
1. `ux-designer` produces `ux.md` and mockups.
2. If it flagged a feasibility doubt, ask `software-architect` that one question before showing the mockups.
3. **Stop.** Give the mockup paths and the decisions needed. Wait for explicit approval, record it, and commit.

Approval of one gate never covers the next. Changes requested at a gate go back to the same agent, then to the user again.

## 3. Build: no approval needed until the end
Tell the user you are starting and what will run. Then:
1. `software-architect` writes the design.
2. Write the tasks in `tracker.md`: small vertical slices in dependency order, each with its criteria, its done condition and its agent. A task is what one developer can finish in one delegation, usually one to three commits: split anything bigger. Every criterion must be in a task.
3. `test-engineer` in PLAN mode, before any code exists. It fills the Tests column.
4. `developer`, one task at a time, in order. Run tasks in parallel only if they share no files, each with `isolation: worktree`. A developer in a worktree leaves the tracker alone: copy its report into it.
5. Review. Write the inputs, since reviewers have no shell:
   `mkdir -p .work/NNN && git diff <base>...HEAD > .work/NNN/review.diff && ./scripts/check.sh > .work/NNN/check.txt 2>&1`
   (note the exit code). Run `code-reviewer`, and in parallel `security-reviewer` if the change matches its description. Give them paths, the tracker's included, not the developer's reasoning. Put each report in `review.md` as returned, and its findings in Issues.
6. Blockers and majors go back to the same `developer` (resume it). Minors too, if cheap; otherwise defer them to the backlog. Then re-review: the reviewer gives each earlier finding a verdict (verified, not fixed or withdrawn), which you record. **At most two fix rounds.**
7. `test-engineer` in EXECUTE mode. It sets each criterion's result and adds defects. Defects go to the developer, the fix gets a short re-review, and the test-engineer reruns the failed tests and then the whole suite, and gives each defect its verdict. **At most two rounds.**
8. `devops-engineer`, only if build, pipeline or packaging is affected.
9. Update documentation with `/dev-team:write-docs`.
10. Run `./scripts/check.sh` and `python3 scripts/check_tracker.py docs/features/NNN-slug` yourself. Never report an agent's claim as your own result.

Commit finished steps locally as you go. **Never push.**

### Stop conditions
Stop the build and ask the user, with a recommendation, if:
- an approved criterion or mockup would have to change;
- something is destructive or can't be undone, or costs money;
- experts conflict, or a domain rule the code depends on is unverified and was not accepted at Gate 1;
- two rounds did not clear a blocker, major or failing acceptance test;
- you would leave a blocker, a major, a defect or a bug unfixed, or a criterion unmet.

Continue any work that doesn't depend on the answer.

## 4. Results → GATE 3
Write `results.md` from the tracker and commit it. The commit fails while the tracker is incomplete: fix what it lists, or ask. Then present it in brief:
- what was built, and how to try it;
- each criterion → test → result;
- issues deferred or withdrawn, and why; items added to the backlog;
- deviations, decisions made without asking, unverified domain rules;
- commits on the branch, and the push command for the user to run.

State failures first. A bug the user finds while reviewing becomes `B-n` in this tracker and goes round step 7: developer, short re-review, test-engineer. Then present again. The feature is done when the user accepts it: record that with the date in `plan.md`.

## 5. Bug lane
1. Make sure the bug is in `docs/backlog.md` as `BL-n`, with the steps, the expected and the actual result. Add it to the tracker as `B-1` (summary `BL-n: …`), with a task for the fix.
2. `test-engineer` in REPRODUCE mode writes a test that fails the way the report says, without reading how the code works. It doesn't commit it. If it can't reproduce the bug, stop and ask the user for more detail.
3. `developer` finds the root cause, fixes it, and commits the fix with the reproducing test unchanged, plus unit tests at the cause.
4. Review as in step 3.5, `security-reviewer` included if the bug touches its area.
5. `test-engineer` in EXECUTE mode runs the reproducing test and the whole suite, and gives `B-1` its verdict.
6. Move `BL-n` to Closed in the backlog, then Gate 3 as in section 4.

If the cause shows that the agreed behaviour was wrong or unclear, stop: that is a requirements question for the user. When you commit the tracker between steps 2 and 3, commit only the tracker: the reproducing test goes in with the fix.

## Delegating well
Agents see only `CLAUDE.md`, their own instructions and your message. Always give: the goal, the feature folder, the tracker and its IDs that concern them, the exact input paths, what to write where, and what to return. Use only the agents the work needs.

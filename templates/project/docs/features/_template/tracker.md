# Tracker: NNN-slug

<!--
The record of what this feature must do and whether it was done. scripts/check_tracker.py reads
it, and the commit hook won't accept this feature's results.md until it is complete. Keep the
headings and columns as they are, one row per item. Write IDs bare here (AC-1, T-2, R-1). Outside
this folder, in commit messages and the backlog, add the feature number: 012/R-1.

Who writes what
- Criteria: the project manager adds a row for every AC in requirements.md; the test-engineer
  fills Tests (PLAN) and Result and Evidence (EXECUTE).
- Tasks: the project manager adds them; the developer sets Status and Commits.
- Issues: the test-engineer adds D rows. The project manager adds R and S rows from the reviewers'
  reports, B rows for bugs the product owner reports, and the reviewers' verdicts. The developer
  sets fixed, Fix and Test.
- Waivers: the project manager, naming who decided.

Values
- Result: pending, pass, fail, waived. pass needs Tests, Evidence and a finished task.
- Task status: todo, doing, done, dropped. done needs Commits on this branch.
- Issue ID: R-n code review, S-n security review, D-n defect found in testing, B-n bug reported
  by the product owner. Severity: blocker, major, minor.
- Issue status: open → fixed → verified, or deferred, or withdrawn. Nothing stays open or fixed.
  - fixed: Fix (commit hash) and Test (the regression test, or "n/a: reason").
  - verified: Verified starts with whoever must confirm it, then how they did:
    code-reviewer (R), security-reviewer (S), test-engineer (D, B), or product-owner.
  - deferred: the item is in docs/backlog.md as NNN/ID. A D, a B, a blocker or a major also needs
    a waiver by product-owner.
  - withdrawn: not a defect after all; needs a waiver by whoever found it, or product-owner.
- Waivers: a waived criterion needs product-owner; a dropped task needs a row, by anyone.
-->

## Criteria

| ID | Criterion | Tests | Result | Evidence |
|---|---|---|---|---|

## Tasks

| ID | Task | Done when | Criteria | Agent | Status | Commits |
|---|---|---|---|---|---|---|

## Issues

| ID | Severity | Summary | Status | Fix | Test | Verified |
|---|---|---|---|---|---|---|

## Waivers

| ID | Decision | By | Date |
|---|---|---|---|

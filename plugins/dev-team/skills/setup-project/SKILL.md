---
name: setup-project
description: Fills in a new project's CLAUDE.md, checks script and starting documents after the template files have been copied in.
disable-model-invocation: true
---

# Set up the project

The template files were copied in by `new-project.sh`. Turn them into this project's real configuration.

1. Read `CLAUDE.md`, `scripts/check.sh`, everything in `.claude/rules/`, and whatever the repository already contains. If `CLAUDE.md` has no `{{placeholders}}` left, say so and ask what to change.
2. Find out what you can from the code. Ask the user only for what you can't, in one or two rounds, each question with a suggested default: what the product does and for whom · stack and target platforms · data sensitivity and user locations · CI system · constraints such as licences, budget, deadlines.
3. Replace every placeholder in `CLAUDE.md`. Delete lines that don't apply. Keep it under 200 lines, and leave out anything that can be learned by reading the code.
4. Configure `scripts/check.sh` with the project's real format, analysis and test commands, quickest first. Run it. If there is no code yet, leave it unconfigured and say that the first code commit will be refused until it is set.
5. Fill in any starting documents a pack added under `docs/domain/`. Never record the user's own personal, tax or financial details: describe a typical user.
6. Confirm the safeguards: `git config core.hooksPath` prints `.githooks`, and `python3 .claude/hooks/guard_git.py --self-test` and `python3 scripts/check_tracker.py --self-test` both pass. `docs/backlog.md` and `docs/features/_template/tracker.md` must exist; if the project was set up before they were added, run `new-project.sh` on it again, which copies only missing files.
7. Show the user the finished `CLAUDE.md` and what is still undecided. Do not commit until they approve it.

Suggest a small, real first feature for `/dev-team:feature`, so the workflow is tried before it matters.

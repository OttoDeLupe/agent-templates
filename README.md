# Agent templates

A reusable software team for Claude Code. A core team works in any project; packs add knowledge of a stack or a domain.

## Start a project

```bash
~/workspaces/agent-templates/new-project.sh ~/workspaces/my-app --pack flutter --pack expat-finance
cd ~/workspaces/my-app && claude
```

Then, in Claude Code:

1. `/dev-team:setup-project` fills in `CLAUDE.md` and `scripts/check.sh` with you.
2. `/dev-team:feature <what you want>` runs a feature, or fixes a bug.

The script registers this folder as a plugin marketplace in your user settings, and installs the plugins **for that project only**. It overwrites nothing, so it can be used on an existing project: merge the files it lists as "already there" yourself. `--no-install` copies files only.

## How a feature runs

```
idea → requirements → [you approve] → mockups → [you approve]
     → design → test plan → code → review → acceptance tests → docs   (local commits, no questions)
     → results → [you review, then push]
```

Small, clear changes take a fast lane without the gates. A bug in behaviour already agreed takes the bug lane: reproduced by a failing test, fixed at the root cause, reviewed, verified, then results. A request holding several separate outcomes is split at Gate 1, and the rest goes into the backlog. `CLAUDE.md` in each project has the full hand-over table and decision rights.

## How work is tracked

Each feature folder has a `tracker.md` with four tables:

| Table | Holds | Closed when |
|---|---|---|
| Criteria | every `AC-n` in `requirements.md` | it passes a test, in a finished task, or the product owner waives it |
| Tasks | the slices the work is built in | done, with commits on the branch, or dropped with a reason |
| Issues | review findings `R-n` / `S-n`, test defects `D-n`, bugs the product owner reports `B-n` | verified by whoever found it, deferred to the backlog, or withdrawn |
| Waivers | who closed what early, and why | |

`docs/backlog.md` holds what was found but not done, across features. `scripts/check_tracker.py` reads both. The pre-commit hook runs it on any `results.md`, so Gate 3 can't be reached with anything open, unproven or closed by the wrong person. It also confirms that every commit the tracker cites is on the branch.

## What's here

| Path | Contents |
|---|---|
| `plugins/dev-team/agents/` | requirements-analyst, ux-designer, software-architect, developer, code-reviewer, security-reviewer, test-engineer, devops-engineer |
| `plugins/dev-team/skills/` | `feature` (the project manager), `setup-project`, `write-docs` |
| `plugins/flutter/` | UX and engineering skills, loaded by the core agents |
| `plugins/expat-finance/` | portugal-tax-, us-tax-, retirement-planning- and investment-advisor, and their shared `sme-protocol` |
| `templates/project/` | Copied into every project: `CLAUDE.md`, settings, git guard, commit check, tracker template and checker, backlog |
| `templates/packs/` | Extra project files for each pack |

## What is enforced, and what is only asked

| Rule | How |
|---|---|
| Reviewers can't change code | Enforced: they have no edit or shell tools |
| No push, pull request or release by Claude | Enforced for commands as normally written: deny rules and `guard_git.py` |
| No commits to `main`, no skipped checks | Enforced the same way |
| Checks pass before a code commit | Enforced: git `pre-commit` hook, for you as well |
| Nothing open at Gate 3; fixes verified by whoever found the issue; only you waive or defer what matters | Enforced on what the tracker records: `check_tracker.py`, run by the `pre-commit` hook when `results.md` is committed |
| The tracker tells the truth | Asked. The check confirms the commits it cites exist, but not that a verdict it records was really given. `review.md` and `test-report.md` keep the agents' own words to compare |
| Gates, roles, decision rights, citing sources | Asked: `CLAUDE.md` and the agent files |

The guard isn't a security boundary. Protect `main` on the server too.

## Your own git rules

Deny rules in `~/.claude/settings.json` apply to every project and **override a project's allow rules**. If yours deny `git add` or `git commit`, the agents can't commit between Gate 2 and Gate 3. To allow it here and keep it blocked elsewhere, move those two rules from the user file into `.claude/settings.local.json` of each project that should keep them. Leave the `git push` rules where they are. The workflow creates branches with `git switch`, so rules on `git branch` and `git checkout` don't get in its way.

## Maintaining it

- Agent and skill changes reach installed projects at their next session, as the marketplace is a local folder. Files under `templates/` are copied once; existing projects don't get later changes. Running `new-project.sh` on an existing project copies files it lacks, but changed files such as `CLAUDE.md` and `.githooks/pre-commit` must be merged by hand.
- After editing, run `claude plugin validate .`, `python3 templates/project/.claude/hooks/guard_git.py --self-test` and `python3 templates/project/scripts/check_tracker.py --self-test`.
- The tracker's columns and statuses are defined in three places that must agree: the header of `templates/project/docs/features/_template/tracker.md`, `check_tracker.py`, and the `feature` skill.
- **New pack:** add `plugins/<name>/`, list it in `.claude-plugin/marketplace.json`, and put its project files in `templates/packs/<name>/` (required, even if it only holds a rule file).
- **Cost:** agents use the session's model unless their file sets `model:`. To spend less, try `model: sonnet` on `developer`, `test-engineer` and `devops-engineer` first, and keep the strongest model for the architect, reviewers and advisors.
- Improve an agent when it fails at something real, and prefer removing a line to adding one.

## Limits of the domain experts

They advise the team building a product. They are not a substitute for licensed advice, and their rules need confirming by US and Portuguese professionals before users rely on them.

#!/usr/bin/env python3
"""Gate 3 check: a feature's tracker must show every criterion met, every task finished
and every issue closed, on evidence the tracker records.

Usage:
  python3 scripts/check_tracker.py docs/features/NNN-slug [--index]
  python3 scripts/check_tracker.py --self-test

--index reads the files as staged for commit. The pre-commit hook uses it whenever a
feature's results.md is committed, so Gate 3 can't be reached with the tracker incomplete.
The rules are written out in the header of docs/features/_template/tracker.md.
"""
import os
import re
import subprocess
import sys

RESULTS = {"pending", "pass", "fail", "waived"}
TASK_STATES = {"todo", "doing", "done", "dropped"}
ISSUE_STATES = {"open", "fixed", "verified", "deferred", "withdrawn"}
SEVERITIES = {"blocker", "major", "minor"}
FINDER = {"R": "code-reviewer", "S": "security-reviewer", "D": "test-engineer", "B": "test-engineer"}
OWNER = "product-owner"
COLUMNS = {
    "criteria": ["id", "criterion", "tests", "result", "evidence"],
    "tasks": ["id", "task", "done when", "criteria", "agent", "status", "commits"],
    "issues": ["id", "severity", "summary", "status", "fix", "test", "verified"],
    "waivers": ["id", "decision", "by", "date"],
}
HASH = re.compile(r"^[0-9a-f]{7,40}$")
COMMENT = re.compile(r"<!--.*?-->", re.S)
CELL_SPLIT = re.compile(r"(?<!\\)\|")


class Project:
    """Reads project files from the working tree, or as staged for commit."""

    def __init__(self, root, index):
        self.root, self.index = root, index

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, *args], capture_output=True, text=True)

    def read(self, rel):
        if self.index:
            shown = self.git("show", ":" + rel)
            return shown.stdout if shown.returncode == 0 else None
        path = os.path.join(self.root, rel)
        if not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8") as file:
            return file.read()

    def on_branch(self, commit):
        return self.git("merge-base", "--is-ancestor", commit, "HEAD").returncode == 0


def tables(text):
    """Map each '## Heading' (lower case) to (columns, rows) of the first table under it."""
    found, name, lines = {}, None, []
    for line in COMMENT.sub("", text).splitlines() + ["## "]:
        if line.startswith("## "):
            if name:
                found[name] = parse_table(lines)
            name, lines = line[3:].strip().lower(), []
        elif name:
            lines.append(line)
    return found


def parse_table(lines):
    rows, started = [], False
    for line in lines:
        line = line.strip()
        if line.startswith("|"):
            started = True
            rows.append([cell.strip() for cell in CELL_SPLIT.split(line.strip("|"))])
        elif started:
            break
    if not rows:
        return None
    columns = [column.lower() for column in rows[0]]
    records = []
    for row in rows[2:]:  # rows[1] is the |---| line
        if any(row):
            records.append({column: (row[i] if i < len(row) else "") for i, column in enumerate(columns)})
    return columns, records


def plain(value):
    return value.replace("`", "").replace("*", "").strip()


def word(value):
    return plain(value).lower()


def ident(value):
    return plain(value).upper()


def by_number(item):
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", item)]


def toplevel(directory):
    found = subprocess.run(["git", "-C", directory, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return os.path.realpath(found.stdout.strip()) if found.returncode == 0 else None


def check(feature_dir, index=False):
    """Return the reasons the feature is not complete; an empty list means it is."""
    feature_dir = os.path.realpath(feature_dir)
    root = toplevel(feature_dir) if os.path.isdir(feature_dir) else None
    if not root:
        return [f"{feature_dir} is not a folder in a git repository"]
    project = Project(root, index)
    rel = os.path.relpath(feature_dir, root).replace(os.sep, "/")
    number = re.match(r"\d+", os.path.basename(rel))
    number = number.group(0) if number else os.path.basename(rel)
    tracker = project.read(rel + "/tracker.md")
    if tracker is None:
        return [f"{rel}/tracker.md is missing"]

    errors = []
    found = tables(tracker)
    for name, needed in COLUMNS.items():
        if not found.get(name):
            errors.append(f"tracker.md has no '## {name.capitalize()}' table")
            continue
        missing = [c for c in needed if c not in found[name][0]]
        if missing:
            errors.append(f"the {name.capitalize()} table has no {', '.join(repr(c) for c in missing)} column")
    if errors:
        return errors
    criteria, tasks, issues, waivers = (found[name][1] for name in COLUMNS)

    seen = set()
    for row in criteria + tasks + issues:
        item = ident(row["id"])
        if item in seen:
            errors.append(f"{item} appears twice")
        seen.add(item)

    def waived(item, allowed=None):
        return any(ident(w["id"]) == item and (allowed is None or word(w["by"]) in allowed) for w in waivers)

    def commits(row, item, column):
        listed = [t for t in re.split(r"[,\s]+", plain(row[column])) if t]
        for token in listed:
            if not HASH.match(token):
                errors.append(f"'{token}' in the {column.capitalize()} of {item} is not a commit hash")
            elif not project.on_branch(token):
                errors.append(f"commit {token} given for {item} is not on this branch")
        return listed

    # Tasks
    if not tasks:
        errors.append("no tasks are recorded")
    covered = set()
    for row in tasks:
        item, status = ident(row["id"]), word(row["status"])
        if status not in TASK_STATES:
            errors.append(f"{item} has an unknown status '{status}'")
        elif status in ("todo", "doing"):
            errors.append(f"{item} is still {status}")
        elif status == "done":
            if not commits(row, item, "commits"):
                errors.append(f"{item} is done but lists no commits")
            covered.update(re.findall(r"\bAC-\d+\b", row["criteria"].upper()))
        elif not waived(item):
            errors.append(f"{item} is dropped without a waiver")

    # Criteria
    requirements = project.read(rel + "/requirements.md")
    tracked = {ident(row["id"]) for row in criteria}
    if requirements is not None:
        agreed = set(re.findall(r"\bAC-\d+\b", COMMENT.sub("", requirements)))
        errors += [f"{ac} is in requirements.md but not in the tracker" for ac in sorted(agreed - tracked, key=by_number)]
        errors += [f"{ac} is in the tracker but not in requirements.md" for ac in sorted(tracked - agreed, key=by_number)]
    for row in criteria:
        item, result = ident(row["id"]), word(row["result"])
        if result not in RESULTS:
            errors.append(f"{item} has an unknown result '{result}'")
        elif result == "waived":
            if not waived(item, {OWNER}):
                errors.append(f"{item} is waived without a product-owner waiver")
        else:
            if result != "pass":
                errors.append(f"{item} result is '{result}', not pass")
            elif not plain(row["tests"]) or not plain(row["evidence"]):
                errors.append(f"{item} passes with no tests or evidence recorded")
            if item not in covered:
                errors.append(f"{item} is in no finished task")

    # Issues
    backlog_text = project.read("docs/backlog.md")
    backlog = tables(backlog_text) if backlog_text is not None else {}
    open_items = {ident(r["id"]) for r in (backlog.get("open") or ([], []))[1]}
    closed_items = {ident(r["id"]) for r in (backlog.get("closed") or ([], []))[1]}
    for row in issues:
        item, status, severity = ident(row["id"]), word(row["status"]), word(row["severity"])
        kind = re.match(r"([A-Z]+)-\d+$", item)
        kind = kind.group(1) if kind else ""
        if kind not in FINDER:
            errors.append(f"{item} is not an issue ID: use R-n, S-n, D-n or B-n")
            continue
        if severity not in SEVERITIES:
            errors.append(f"{item} has an unknown severity '{severity}'")
        if status not in ISSUE_STATES:
            errors.append(f"{item} has an unknown status '{status}'")
        elif status in ("open", "fixed"):
            errors.append(f"{item} is still {status}")
        elif status == "verified":
            if not commits(row, item, "fix"):
                errors.append(f"{item} is verified but no fix commit is given")
            if not plain(row["test"]):
                errors.append(f"{item} is verified but no test is given (write 'n/a: reason' if none can show it)")
            verifier = re.split(r"[:\s]", word(row["verified"]) + " ")[0]
            if verifier not in (FINDER[kind], OWNER):
                errors.append(f"{item} must be verified by {FINDER[kind]} or the product owner, not '{verifier or 'nobody'}'")
            for reference in re.findall(r"\bBL-\d+\b", row["summary"].upper()):
                if reference in open_items or reference not in closed_items:
                    errors.append(f"{reference} is still open in docs/backlog.md: move it to Closed")
        elif status == "deferred":
            reference = f"{number}/{item}"
            if reference not in open_items | closed_items:
                errors.append(f"{item} is deferred but {reference} is not in docs/backlog.md")
            if (kind in ("D", "B") or severity != "minor") and not waived(item, {OWNER}):
                errors.append(f"{item} is deferred without a product-owner waiver")
        elif not waived(item, {FINDER[kind], OWNER}):
            errors.append(f"{item} is withdrawn without a waiver by {FINDER[kind]} or the product owner")
    return errors


def self_test():
    import tempfile

    feature = "docs/features/007-demo"
    good = {
        f"{feature}/requirements.md": "AC-1 Totals add up.\nAC-2 An empty list shows a hint.\n<!-- AC-9 is only an example -->\n",
        f"{feature}/tracker.md": """# Tracker: 007-demo
<!-- | AC-9 | example | | pending | | -->

## Criteria

| ID | Criterion | Tests | Result | Evidence |
|---|---|---|---|---|
| AC-1 | Totals add up | TC-1 | pass | test-report.md TC-1 |
| AC-2 | Empty list shows a hint | TC-2 | waived | |

## Tasks

| ID | Task | Done when | Criteria | Agent | Status | Commits |
|---|---|---|---|---|---|---|
| T-1 | Sum the totals | TC-1 passes | AC-1 | developer | done | {c} |
| T-2 | Empty hint | TC-2 passes | AC-2 | developer | dropped | |

## Issues

| ID | Severity | Summary | Status | Fix | Test | Verified |
|---|---|---|---|---|---|---|
| R-1 | major | Rounds half down | verified | {c} | test/total_test.dart | code-reviewer: re-review 2 |
| S-1 | minor | Logs the amount | deferred | | | |
| D-1 | blocker | Total wrong for one row | withdrawn | | | |
| B-1 | major | BL-1: crash on an empty file | verified | `{c}` | TC-3 | test-engineer: TC-3 and full suite |

## Waivers

| ID | Decision | By | Date |
|---|---|---|---|
| AC-2 | Hint moved to a later feature | product-owner | 2026-12-18 |
| T-2 | Not needed once AC-2 was waived | project-manager | 2026-12-18 |
| D-1 | The test expected the wrong figure | test-engineer | 2026-12-18 |
""",
        "docs/backlog.md": """# Backlog

## Open

| ID | Kind | Severity | Summary | From | Since |
|---|---|---|---|---|---|
| 007/S-1 | deferred | minor | Logs the amount | 007 | 2026-12-18 |

## Closed

| ID | Summary | Closed by | Date |
|---|---|---|---|
| BL-1 | Crash on an empty file | 007-demo | 2026-12-18 |
""",
    }
    tracker, backlog = f"{feature}/tracker.md", "docs/backlog.md"

    def edit(path, old, new):
        def apply(files):
            assert old in files[path], f"self-test fixture lacks {old!r}"
            files[path] = files[path].replace(old, new)
        return apply

    def remove(path):
        return lambda files: files.pop(path)

    cases = [
        ("pending result", edit(tracker, "| TC-1 | pass |", "| TC-1 | pending |"), "AC-1 result is 'pending'"),
        ("criterion left out", edit(tracker, "| AC-1 | Totals add up | TC-1 | pass | test-report.md TC-1 |\n", ""), "AC-1 is in requirements.md but not in the tracker"),
        ("criterion not agreed", edit(tracker, "| AC-2 | Empty", "| AC-3 | Empty"), "AC-3 is in the tracker but not in requirements.md"),
        ("pass without evidence", edit(tracker, "| pass | test-report.md TC-1 |", "| pass | |"), "AC-1 passes with no tests or evidence"),
        ("unfinished task", edit(tracker, "| developer | done |", "| developer | doing |"), "T-1 is still doing"),
        ("criterion in no finished task", edit(tracker, "| TC-1 passes | AC-1 |", "| TC-1 passes | |"), "AC-1 is in no finished task"),
        ("invented commit", edit(tracker, "| done | {c} |", "| done | deadbeef |"), "commit deadbeef given for T-1 is not on this branch"),
        ("not a hash", edit(tracker, "| done | {c} |", "| done | see log |"), "'see' in the Commits of T-1 is not a commit hash"),
        ("done without commits", edit(tracker, "| done | {c} |", "| done | |"), "T-1 is done but lists no commits"),
        ("dropped without waiver", edit(tracker, "| T-2 | Not needed", "| T-9 | Not needed"), "T-2 is dropped without a waiver"),
        ("open issue", edit(tracker, "| Rounds half down | verified |", "| Rounds half down | open |"), "R-1 is still open"),
        ("fixed but unverified", edit(tracker, "| Rounds half down | verified |", "| Rounds half down | fixed |"), "R-1 is still fixed"),
        ("verified by the developer", edit(tracker, "| code-reviewer: re-review 2 |", "| developer: looks fine |"), "R-1 must be verified by code-reviewer"),
        ("verified by nobody", edit(tracker, "| code-reviewer: re-review 2 |", "| |"), "not 'nobody'"),
        ("verified without a test", edit(tracker, "| test/total_test.dart |", "| |"), "R-1 is verified but no test is given"),
        ("deferred outside the backlog", edit(backlog, "| 007/S-1 |", "| 008/S-1 |"), "007/S-1 is not in docs/backlog.md"),
        ("major deferred by the manager", edit(tracker, "| S-1 | minor |", "| S-1 | major |"), "S-1 is deferred without a product-owner waiver"),
        ("withdrawn without a waiver", edit(tracker, "| D-1 | The test", "| D-9 | The test"), "D-1 is withdrawn without a waiver"),
        ("withdrawn by the wrong agent", edit(tracker, "wrong figure | test-engineer |", "wrong figure | developer |"), "D-1 is withdrawn without a waiver"),
        ("waived by the manager", edit(tracker, "later feature | product-owner |", "later feature | project-manager |"), "AC-2 is waived without a product-owner waiver"),
        ("bug fixed, backlog still open", edit(backlog, "|---|---|---|---|---|---|\n", "|---|---|---|---|---|---|\n| BL-1 | bug | major | Crash | user | 2026-12-01 |\n"), "BL-1 is still open"),
        ("unknown issue kind", edit(tracker, "| S-1 | minor |", "| X-1 | minor |"), "X-1 is not an issue ID"),
        ("unknown status", edit(tracker, "| Logs the amount | deferred |", "| Logs the amount | later |"), "S-1 has an unknown status 'later'"),
        ("duplicate ID", edit(tracker, "| T-2 | Empty hint |", "| T-1 | Empty hint |"), "T-1 appears twice"),
        ("missing table", edit(tracker, "## Waivers", "## Notes"), "no '## Waivers' table"),
        ("missing column", edit(tracker, "| Fix | Test |", "| Fix | Tests |"), "no 'test' column"),
        ("no tracker", remove(tracker), "tracker.md is missing"),
    ]

    failures = []
    with tempfile.TemporaryDirectory() as directory:
        directory = os.path.realpath(directory)

        def git(*args):
            subprocess.run(["git", "-C", directory, "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                           check=True, capture_output=True)

        def write(files):
            for path in list(good) + list(files):
                full = os.path.join(directory, path)
                if os.path.exists(full):
                    os.remove(full)
            for path, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(directory, path)), exist_ok=True)
                with open(os.path.join(directory, path), "w", encoding="utf-8") as file:
                    file.write(text)

        git("init")
        with open(os.path.join(directory, "code.txt"), "w") as file:
            file.write("code\n")
        git("add", "code.txt")
        git("-c", "core.hooksPath=/dev/null", "commit", "-m", "code")
        commit = subprocess.run(["git", "-C", directory, "rev-parse", "--short=10", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
        complete = {path: text.replace("{c}", commit) for path, text in good.items()}
        target = os.path.join(directory, feature)

        write(complete)
        result = check(target)
        if result:
            failures.append(f"complete tracker refused: {result}")
        for name, change, expected in cases:
            files = dict(good)
            change(files)
            write({path: text.replace("{c}", commit) for path, text in files.items()})
            result = check(target)
            if not any(expected in reason for reason in result):
                failures.append(f"{name}: expected {expected!r}, got {result}")

        write(complete)
        git("add", "docs")
        edit(tracker, "| TC-1 | pass |", "| TC-1 | pending |")(complete)
        write(complete)
        if check(target, index=True):
            failures.append(f"--index read the working tree: {check(target, index=True)}")
        if not check(target):
            failures.append("the working tree was not checked without --index")

    print("\n".join(failures) or f"check_tracker self-test passed ({len(cases) + 3} cases)")
    return 1 if failures else 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    folders = [a for a in argv if not a.startswith("-")]
    if len(folders) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    errors = check(folders[0], index="--index" in argv)
    if errors:
        print(f"{folders[0]}: the tracker is not complete, so Gate 3 can't be reached:", file=sys.stderr)
        print("\n".join(f"  - {e}" for e in errors), file=sys.stderr)
        return 1
    print(f"{folders[0]}: tracker complete")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

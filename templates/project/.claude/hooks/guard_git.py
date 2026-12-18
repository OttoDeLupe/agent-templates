#!/usr/bin/env python3
"""Claude Code PreToolUse hook: keeps work local until the product owner has seen it.

Blocks pushing and publishing, skipping commit checks, and changing the default branch.
It catches the ways these commands are normally written. It is not a security boundary:
protect the default branch on the server as well.

Self-test: python3 guard_git.py --self-test
"""
import json
import os
import re
import shlex
import subprocess
import sys

PROTECTED = {"main", "master"}
KEYWORDS = {"then", "do", "else", "elif", "if", "while", "until", "!", "{", "}"}
WRAPPERS = {"env", "command", "builtin", "nohup", "time", "nice", "timeout", "sudo", "exec", "xargs", "stdbuf"}
SHELLS = {"bash", "sh", "zsh", "dash", "eval"}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
CHANGES_BRANCH = {"commit", "merge", "rebase", "cherry-pick", "revert", "am"}
ASSIGNMENT = re.compile(r"^[A-Za-z_]\w*=")
FALLBACK_PUSH = re.compile(r"(?m)(?:^|[;&|(])\s*git\b[^;&|\n]*?\s(?:push|send-pack)\b")

NO_PUSH = "Pushing and publishing are reserved for the product owner after Gate 3. Leave the command in results.md for them to run."
NO_SKIP = "Commit checks can't be skipped. Fix what ./scripts/check.sh reports."


def split_commands(text):
    """Yield each simple command in a shell line as a list of words."""
    lexer = shlex.shlex(text.replace("\\\n", " "), posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words, skip_next = [], False
    for token in lexer:
        if token and set(token) <= set(";&|()<>\n"):
            if set(token) & set("<>") and not set(token) & set("()\n;"):
                skip_next = True  # a redirection: its target is not part of the command
                continue
            if words:
                yield words
            words, skip_next = [], False
        elif skip_next:
            skip_next = False
        else:
            words.append(token)
    if words:
        yield words


def strip_prefix(words):
    """Drop assignments, shell keywords and wrappers such as `env` or `timeout 30`."""
    i, wrapped = 0, False
    known = {"git", "gh", "cd"} | SHELLS
    while i < len(words):
        name = os.path.basename(words[i])
        if ASSIGNMENT.match(words[i]) or name in KEYWORDS:
            i += 1
        elif name in WRAPPERS:
            wrapped = True
            i += 1
        elif wrapped and name not in known and i + 1 < len(words):
            i += 1
        else:
            break
    return words[i:]


def current_branch(directory):
    """The checked-out branch, or None when detached, unborn or not a repository."""
    def git(*args):
        return subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True, timeout=5)
    try:
        if git("rev-parse", "--verify", "-q", "HEAD").returncode != 0:
            return None  # no commits yet: the first commit has to go on the default branch
        result = git("symbolic-ref", "--short", "-q", "HEAD")
        return result.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def skips_hooks(args):
    for arg in args:
        if arg == "--":
            return False
        if arg.startswith("--no-veri"):
            return True
        if re.match(r"^-[A-Za-z]", arg):
            for letter in arg[1:]:
                if letter == "n":
                    return True
                if letter in "mFCctSu":
                    break  # the rest of the word is this option's value
    return False


def check_git(words, directory, branch):
    """Return (reason or None, branch after this command)."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        option = words[i]
        value = words[i + 1] if option in GIT_VALUE_OPTIONS and i + 1 < len(words) else option
        if option == "-C":
            directory, branch = os.path.join(directory, value), None
        if re.search(r"(^|=|-c)alias\.", value) or "core.hookspath" in value.lower():
            return "Git aliases and hook paths can't be overridden on the command line.", branch
        i += 2 if option in GIT_VALUE_OPTIONS else 1
    if i >= len(words):
        return None, branch
    command, args = words[i], words[i + 1:]

    if command in {"push", "send-pack"} or (command in {"subtree", "lfs"} and "push" in args):
        return NO_PUSH, branch
    if command == "config" and any("core.hookspath" in a.lower() for a in args):
        reading = "--get" in args or "get" in args or len(args) == 1
        if not reading and ".githooks" not in args:
            return NO_SKIP, branch
    if command in {"commit", "merge"} and "--no-verify" in args or command == "commit" and skips_hooks(args):
        return NO_SKIP, branch
    if command in {"switch", "checkout"}:
        for flag in ("-c", "-C", "-b", "-B", "--create"):
            if flag in args and args.index(flag) + 1 < len(args):
                return None, args[args.index(flag) + 1]
        names = [a for a in args if not a.startswith("-")]
        return None, names[0] if len(names) == 1 else branch
    if command in CHANGES_BRANCH and not {"--abort", "--quit"} & set(args):
        on = branch or current_branch(directory)
        if on in PROTECTED:
            return f"'{on}' only changes after the product owner has reviewed the work. Create a feature branch first: git switch -c feature/NNN-slug", branch
    return None, branch


def check(text, directory, depth=0):
    """Return the reason to block this shell command, or None."""
    try:
        commands = list(split_commands(text))
    except ValueError:  # unbalanced quotes: fall back to a plain search
        return NO_PUSH if FALLBACK_PUSH.search(text) else None
    branch = None
    for words in commands:
        words = strip_prefix(words)
        if not words:
            continue
        name = os.path.basename(words[0])
        reason = None
        if name == "cd" and len(words) > 1:
            directory, branch = os.path.join(directory, os.path.expanduser(words[1])), None
        elif name == "git":
            reason, branch = check_git(words, directory, branch)
        elif name == "gh":
            names = [w for w in words[1:] if not w.startswith("-")][:2]
            if names[:1] == ["release"] and names[1:] not in (["list"], ["view"]) or names in (["pr", "create"], ["pr", "merge"], ["workflow", "run"]):
                reason = NO_PUSH
        elif name in SHELLS and depth < 3:
            script = " ".join(words[1:]) if name == "eval" else next(
                (words[k + 1] for k in range(1, len(words) - 1) if re.match(r"^-[a-z]*c$", words[k])), "")
            reason = check(script, directory, depth + 1)
        if reason:
            return reason
    return None


def self_test():
    import tempfile
    blocked = [
        "git push", "git push origin main", "git -C . push", "git -c push.default=current push",
        "/usr/bin/git push", "cd . && git push", "git status; git push", "git status\ngit push",
        "bash -c 'git push origin x'", "eval git push", "FOO=1 git push", "timeout 30 git push",
        "env A=b git push", "echo ok | xargs git push", "(git push)", "git push > log.txt",
        "if true; then git push; fi", "git -c alias.p=push p", "gh pr create --fill",
        "gh pr merge 3", "gh release create v1", "git switch -c f && git commit --no-verify -m x",
        "git switch -c f && git commit -nm x", "git switch -c f && git commit -anm x",
        "git -c core.hooksPath=/dev/null commit -m x", "git config core.hooksPath /dev/null",
        "git commit -m x", "git merge feature/a", "git switch main && git commit -m x",
        "git switch -c f && git switch main && git commit -m x",
        'echo "unbalanced\ngit push',
    ]
    allowed = [
        "git status", "git log --oneline", "git fetch origin", "git add -A", "git diff main...HEAD > .work/1/r.diff",
        "git switch -c feature/1-x && git commit -m 'Add x'", "git checkout -b f && git commit -am 'never git push'",
        "git switch -c f && git commit -m 'a; git push later'", "git switch -c f && git commit -mnew",
        "git switch -c f\ngit commit -F msg.txt", "grep -rn 'git push' docs", "echo git push",
        "git config core.hooksPath .githooks", "git config --get core.hooksPath", "git config core.hooksPath",
        "gh pr view 3", "gh release list", "git stash push -m wip", "git merge --abort",
    ]
    failures = []
    with tempfile.TemporaryDirectory() as repo:
        def git(*args):
            subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                           check=True, capture_output=True)
        git("init")
        git("symbolic-ref", "HEAD", "refs/heads/main")
        if check("git commit -m first", repo):
            failures.append("first commit in an empty repository was blocked")
        git("-c", "core.hooksPath=/dev/null", "commit", "--allow-empty", "-m", "first")
        failures += [f"not blocked: {c!r}" for c in blocked if not check(c, repo)]
        failures += [f"wrongly blocked: {c!r}: {check(c, repo)}" for c in allowed if check(c, repo)]
        git("switch", "-c", "feature/1-x")
        if check("git commit -m x", repo):
            failures.append("commit on a feature branch was blocked")
    print("\n".join(failures) or f"guard_git self-test passed ({len(blocked) + len(allowed) + 2} cases)")
    return 1 if failures else 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    event = json.load(sys.stdin)
    reason = check(event.get("tool_input", {}).get("command", ""), event.get("cwd") or os.getcwd())
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

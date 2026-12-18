---
name: write-docs
description: Updates user and maintainer documentation to match a finished change. Use at the end of a feature or when documentation has drifted from the product.
argument-hint: "[feature folder or topic]"
---

# Write documentation

Scope: $ARGUMENTS

1. Find every document the change makes wrong: README, user guide, `docs/`, changelog, in-app help, and `CLAUDE.md`. Fix those before adding anything new.
2. Choose the form by need: tutorial (learning), how-to (doing a task), reference (looking up), explanation (understanding). Don't mix them in one section.
3. User documentation: start from the task, use the labels exactly as they appear on screen, and say what to do when it goes wrong. No internal names.
4. Maintainer documentation: record why, constraints and traps. Don't restate the code.
5. Run every command and follow every procedure you document. Mark any you could not check.
6. Changelog: one line per user-visible change, in the user's words.
7. `CLAUDE.md`: add a line only for something a future session would get wrong without it. Remove lines that are no longer true, and keep it under 200 lines.

Invented sample data only. Never include secrets or personal data.

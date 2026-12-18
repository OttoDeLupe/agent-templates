#!/bin/sh
# The one quality gate. Developers, the pre-commit hook and CI all run this file.
# Order the steps from quickest to slowest and keep the total to a few minutes;
# long performance runs belong in their own script.
set -eu
cd "$(dirname "$0")/.."

# Replace everything below with the project's real commands, for example:
#   dart format --output=none --set-exit-if-changed .
#   flutter analyze
#   flutter test
echo "scripts/check.sh is not configured yet: add this project's format, analysis and test commands." >&2
exit 1

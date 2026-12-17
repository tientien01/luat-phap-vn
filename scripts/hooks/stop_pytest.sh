#!/usr/bin/env sh
# Claude Code Stop hook: run the tests when a .py file differs from HEAD
# (tracked or untracked). Exit 2 blocks the stop and hands the failure to
# Claude. A second stop in a row only reports, so an unfixable failure cannot
# loop forever.
input=$(cat)
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
changed=$( { git diff --name-only HEAD -- '*.py'; git ls-files --others --exclude-standard -- '*.py'; } 2>/dev/null)
[ -n "$changed" ] || exit 0

out=$(uv run pytest -q -x </dev/null 2>&1) && exit 0
tail=$(printf '%s\n' "$out" | tail -n 30)
if printf '%s' "$input" | grep -q '"stop_hook_active": *true'; then
  printf 'pytest still fails after one fix attempt:\n%s\n' "$tail" >&2
  exit 0
fi
printf 'pytest fails; fix it before finishing:\n%s\n' "$tail" >&2
exit 2

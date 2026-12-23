#!/usr/bin/env sh
# Claude Code Stop hook: run the tests when a .py file differs from HEAD
# (tracked or untracked). Exit 2 blocks the stop and hands the failure to
# Claude. A second stop in a row only reports, so an unfixable failure cannot
# loop forever. A green run stores a fingerprint of the .py state (HEAD, diff,
# untracked .py contents) in .git; a stop with the same fingerprint skips the
# run, so a turn that changed no code does not rerun the suite.
input=$(cat)
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
changed=$( { git diff --name-only HEAD -- '*.py'; git ls-files --others --exclude-standard -- '*.py'; } 2>/dev/null)
[ -n "$changed" ] || exit 0

stamp=$(git rev-parse --git-path stop_pytest.ok 2>/dev/null)
print=$( {
  git rev-parse HEAD
  git diff HEAD -- '*.py'
  git ls-files --others --exclude-standard -- '*.py' | while IFS= read -r f; do
    printf '%s\n' "$f"
    cat "$f"
  done
} 2>/dev/null | git hash-object --stdin)
if [ -n "$stamp" ] && [ -n "$print" ] && [ "$(cat "$stamp" 2>/dev/null)" = "$print" ]; then
  exit 0
fi

if out=$(uv run pytest -q -x </dev/null 2>&1); then
  [ -n "$stamp" ] && [ -n "$print" ] && printf '%s\n' "$print" > "$stamp"
  exit 0
fi
tail=$(printf '%s\n' "$out" | tail -n 30)
if printf '%s' "$input" | grep -q '"stop_hook_active": *true'; then
  printf 'pytest still fails after one fix attempt:\n%s\n' "$tail" >&2
  exit 0
fi
printf 'pytest fails; fix it before finishing:\n%s\n' "$tail" >&2
exit 2

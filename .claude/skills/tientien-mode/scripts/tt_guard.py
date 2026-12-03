"""tt_guard: check that a role changed only what its permission level allows.

Works for any vendor, because it looks at git, not at the agent:

  tt_guard.py snapshot > before.json         before starting the role
  tt_guard.py check <role> before.json       after it finishes
      [--allow GLOB]... [--protect GLOB]...

Touched files = files whose content differs from the snapshot, plus files
changed by commits made since. Levels (roles/<role>.md `tools`):
read-only and run-only may touch nothing; tests-only only the profile's
`tests` globs plus any `--allow` globs; write-own-scope only `--allow` globs
(any when none given).
`--protect` globs are never allowed (e.g. the Test-author's tests).
Reports only and never reverts, so no work is lost: the Lead decides.
Exit 1 on a violation.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

import yaml
from gen_roles import parse_role

DEFAULT_TESTS = ["tests/*"]


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout


def toplevel(cwd: Path) -> Path:
    return Path(git(cwd, "rev-parse", "--show-toplevel").strip()).resolve()


def snapshot(cwd: Path) -> dict[str, object]:
    """HEAD plus a hash of every modified, staged or untracked file."""
    top = toplevel(cwd)
    entries = git(top, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    files: dict[str, str] = {}
    parts = iter(entries.split("\0"))
    for entry in parts:
        if not entry:
            continue
        path = entry[3:]
        if entry[0] in "RC":
            next(parts, None)  # rename/copy: the next field is the old path
        target = top / path
        files[path] = (
            hashlib.sha256(target.read_bytes()).hexdigest()
            if target.is_file()
            else "missing"
        )
    return {"head": git(top, "rev-parse", "HEAD").strip(), "files": files}


def touched(cwd: Path, before: dict[str, object]) -> set[str]:
    after = snapshot(cwd)
    old, new = before["files"], after["files"]
    assert isinstance(old, dict) and isinstance(new, dict)
    paths = {p for p in old.keys() | new.keys() if old.get(p) != new.get(p)}
    if after["head"] != before["head"]:
        diff = git(
            toplevel(cwd), "diff", "-z", "--name-only", str(before["head"]), "HEAD"
        )
        paths |= {p for p in diff.split("\0") if p}
    return paths


def violations(
    level: str, paths: set[str], allow: list[str], protect: list[str]
) -> list[str]:
    bad = []
    for path in sorted(paths):
        if any(fnmatch(path, glob) for glob in protect):
            bad.append(f"{path}: protected")
        elif level in ("read-only", "run-only"):
            bad.append(f"{path}: a {level} role may not change files")
        elif allow and not any(fnmatch(path, glob) for glob in allow):
            bad.append(f"{path}: outside the allowed scope {allow}")
    return bad


def role_rules(
    root: Path, skill: Path, role: str, allow: list[str]
) -> tuple[str, list[str]]:
    """Permission level and the allow globs that apply to it."""
    level = parse_role(skill / "roles" / f"{role}.md")[0]["tools"]
    if level == "tests-only":
        profile_path = root / ".tientien" / "profile.yaml"
        profile = (
            yaml.safe_load(profile_path.read_text(encoding="utf-8"))
            if profile_path.is_file()
            else None
        ) or {}
        allow = [*(profile.get("tests") or DEFAULT_TESTS), *allow]
    return level, allow


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a role's file changes.")
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--skill", type=Path, default=Path(__file__).parents[1])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("snapshot")
    check = sub.add_parser("check")
    check.add_argument("role")
    check.add_argument("before", type=Path)
    check.add_argument("--allow", action="append", default=[])
    check.add_argument("--protect", action="append", default=[])
    args = parser.parse_args()

    if args.command == "snapshot":
        print(json.dumps(snapshot(args.cwd)))
        return 0
    level, allow = role_rules(
        toplevel(args.cwd), args.skill.resolve(), args.role, args.allow
    )
    before = json.loads(args.before.read_text(encoding="utf-8"))
    paths = touched(args.cwd, before)
    bad = violations(level, paths, allow, args.protect)
    for line in bad:
        print(f"tt-guard: {line}")
    if not bad:
        print(f"tt-guard: ok ({args.role}, {len(paths)} files touched)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

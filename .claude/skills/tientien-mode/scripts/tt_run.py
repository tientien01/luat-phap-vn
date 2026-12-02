"""tt_run: run one tientien-mode role on Codex with a sandbox fit for its level.

Codex agent files cannot set a sandbox, so the launch does:

  read-only        codex exec -s read-only, in --cwd (default: repo root)
  run-only         a throwaway detached worktree at HEAD, -s workspace-write,
                   removed afterwards (commands run, writes are discarded)
  tests-only       -s workspace-write in --cwd, which must be a linked
  write-own-scope  worktree (git worktree add), never the main working tree

Model and effort come from the profile's `roles` (`codex:<model>@<effort>`).
After the run, tt_guard checks what the role touched; exit 1 on a violation.

Usage: tt_run.py <role> <task-card.md> [--cwd DIR] [--allow GLOB]...
                 [--protect GLOB]... [--dry-run]
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from gen_roles import parse_role, role_text, runtime
from tt_guard import git, role_rules, snapshot, toplevel, touched, violations


def main_worktree(cwd: Path) -> Path:
    first = git(cwd, "worktree", "list", "--porcelain").splitlines()[0]
    return Path(first.removeprefix("worktree ")).resolve()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a role on Codex, sandboxed.")
    parser.add_argument("role")
    parser.add_argument("card", type=Path)
    parser.add_argument("--cwd", type=Path)
    parser.add_argument("--skill", type=Path, default=Path(__file__).parents[1])
    parser.add_argument("--allow", action="append", default=[])
    parser.add_argument("--protect", action="append", default=[])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = toplevel(args.cwd or Path.cwd())
    skill = args.skill.resolve()
    meta, body = parse_role(skill / "roles" / f"{args.role}.md")
    level, allow = role_rules(root, skill, args.role, args.allow)
    profile = yaml.safe_load(
        (root / ".tientien" / "profile.yaml").read_text(encoding="utf-8")
    )
    entry = (profile.get("roles") or {}).get(args.role)
    model, effort = runtime(entry, "codex") or (None, None)

    temp: Path | None = None
    workdir = root
    if level == "run-only":
        temp = Path(tempfile.mkdtemp(prefix="tt-run-")) / "worktree"
        workdir = temp
    elif level != "read-only" and (args.cwd is None or root == main_worktree(root)):
        print(
            f"tt-run: a {level} role runs in a linked worktree, not the main "
            "working tree; create one (git worktree add <dir> -b <branch>) "
            "and pass --cwd <dir>",
            file=sys.stderr,
        )
        return 2
    sandbox = "read-only" if level == "read-only" else "workspace-write"
    cmd = [shutil.which("codex") or "codex", "exec", "-s", sandbox, "-C", str(workdir)]
    cmd += ["-m", model] if model else []
    cmd += ["-c", f"model_reasoning_effort={json.dumps(effort)}"] if effort else []
    cmd.append("-")  # prompt on stdin
    prompt = (
        # paths relative to the skill's repo hold in every worktree of it
        role_text(toplevel(skill), skill, meta, body)
        + "\n## Task card\n\n"
        + args.card.read_text(encoding="utf-8")
    )
    if args.dry_run:
        print(json.dumps({"level": level, "cmd": cmd}))
        if temp:
            shutil.rmtree(temp.parent, ignore_errors=True)
        return 0

    try:
        if temp:
            git(root, "worktree", "add", "--detach", str(temp), "HEAD")
        before = snapshot(workdir)
        run = subprocess.run(
            cmd, input=prompt, text=True, encoding="utf-8", check=False
        )
        bad = violations(level, touched(workdir, before), allow, args.protect)
    finally:
        if temp:
            if temp.exists():
                git(root, "worktree", "remove", "--force", str(temp))
            shutil.rmtree(temp.parent, ignore_errors=True)
    for line in bad:
        print(f"tt-guard: {line}")
    if not bad:
        print(f"tt-guard: ok ({args.role})")
    return run.returncode or (1 if bad else 0)


if __name__ == "__main__":
    sys.exit(main())

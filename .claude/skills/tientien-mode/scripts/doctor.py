"""tt-doctor: check tientien-mode's invariants for one project.

1. The router SKILL.md stays <= 100 lines.
2. Every path the tientien-mode files name in backticks exists.
3. The profile has its required keys and its paths exist.
4. Portable files (router, worker, core, skills, roles, references,
   playbooks) name no project term, no brick name and no host term from
   catalog/bricks.yaml: those live in the profile, the catalog or adapters/.
5. Hook commands in .claude/settings.json point at existing scripts.
6. Every `cap:<id>` the files name is a capability in the catalog, and
   every catalog candidate names a declared brick.

Usage: doctor.py [repo_root] [--skill DIR]. Exit 1 and list problems on failure.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ROUTER_MAX_LINES = 100
SKILL_REF = re.compile(
    r"`((?:core|playbooks|references|skills|hooks|scripts|adapters|catalog)"
    r"/[\w./-]+\.(?:md|py|yaml))`"
)
CAP_REF = re.compile(r"`cap:([\w-]+)`")
ROOT_REF = re.compile(r"`(\.tientien/[\w./-]+)`")
PROJECT_DIR = r"\$\{?CLAUDE_PROJECT_DIR\}?/"
# quoted path (may hold spaces) or bare path; both `$VAR` and `${VAR}` forms
HOOK_PATH = re.compile(rf'"{PROJECT_DIR}([^"]+)"|{PROJECT_DIR}(\S+)')
HOOK_UNREADABLE = re.compile(r"[\s#'\"]")  # session_state.py's regex stops at these
# workflow and templates back the router's fallback rows (no route fit, large work)
REQUIRED = (
    "done",
    "authority",
    "plans",
    "language",
    "bricks",
    "project_terms",
    "workflow",
    "templates",
)


def portable_files(skill: Path) -> list[Path]:
    return [
        skill / "SKILL.md",
        skill / "worker.md",
        *sorted((skill / "core").glob("*.md")),
        *sorted((skill / "skills").glob("*/SKILL.md")),
        *sorted((skill / "roles").glob("*.md")),
        *sorted((skill / "references").glob("*.md")),
        *sorted((skill / "playbooks").glob("*.md")),
    ]


def catalog_problems(skill: Path) -> list[str]:
    """Engine and host names stay in catalog/ and adapters/ (checks 4 and 6)."""
    path = skill / "catalog" / "bricks.yaml"
    catalog = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}
    bricks: dict[str, dict[str, object]] = catalog.get("bricks") or {}
    hosts: dict[str, list[str]] = catalog.get("hosts") or {}
    caps: dict[str, list[dict[str, str]]] = catalog.get("capabilities") or {}
    problems = [
        f"catalog: `{cap}` names unknown brick `{c.get('brick')}`"
        for cap, candidates in caps.items()
        for c in candidates or []
        if c.get("brick") not in bricks
    ]
    names = [str(n) for b in bricks.values() for n in list(b.get("names") or [])]
    terms = [t for ts in hosts.values() for t in ts]
    for doc in portable_files(skill):
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8")
        name = doc.relative_to(skill).as_posix()
        problems += [
            f"{name}: brick name `{n}` in a portable file (use `cap:<id>`)"
            for n in names
            if n in text
        ]
        problems += [
            f"{name}: host term `{t}` in a portable file (move it to adapters/)"
            for t in terms
            if t in text
        ]
    for doc in sorted(skill.rglob("*.md")):
        name = doc.relative_to(skill).as_posix()
        problems += [
            f"{name}: unknown capability `{cap}`"
            for cap in CAP_REF.findall(doc.read_text(encoding="utf-8"))
            if cap not in caps
        ]
    return problems


def check(root: Path, skill: Path) -> list[str]:
    problems: list[str] = []
    router = skill / "SKILL.md"
    if not router.is_file():
        return [f"missing router {router}"]
    lines = len(router.read_text(encoding="utf-8").splitlines())
    if lines > ROUTER_MAX_LINES:
        problems.append(f"SKILL.md has {lines} lines > {ROUTER_MAX_LINES}")

    for doc in sorted(skill.rglob("*.md")):
        text = doc.read_text(encoding="utf-8")
        name = doc.relative_to(skill).as_posix()
        for ref in SKILL_REF.findall(text):
            if not (skill / ref).exists():
                problems.append(f"{name}: names missing `{ref}`")
        for ref in ROOT_REF.findall(text):
            if not (root / ref).exists():
                problems.append(f"{name}: names missing `{ref}`")

    profile_path = root / ".tientien" / "profile.yaml"
    if not profile_path.is_file():
        return [*problems, "missing .tientien/profile.yaml"]
    profile = yaml.safe_load(profile_path.read_text(encoding="utf-8")) or {}
    problems += [f"profile: missing `{key}`" for key in REQUIRED if key not in profile]
    for key, kind in (
        ("authority", list),
        ("project_terms", list),
        ("templates", dict),
    ):
        if key in profile and not isinstance(profile[key], kind):
            problems.append(f"profile: `{key}` must be a {kind.__name__}")
            profile[key] = kind()
    templates = profile.get("templates", {})
    if "templates" in profile and "plan" not in templates:
        problems.append("profile: missing `templates.plan`")
    language = profile.get("language")
    if "language" in profile and not (
        isinstance(language, dict) and language.get("chat") and language.get("files")
    ):
        problems.append("profile: `language` needs `chat` and `files`")
    plans = str(profile.get("plans", ""))
    if HOOK_UNREADABLE.search(plans):
        problems.append(f"profile: session hook cannot read `plans: {plans}`")
    elif plans and (root / plans).is_file():
        problems.append("profile: `plans` must be a directory")
    paths = [*profile.get("authority", []), *templates.values()]
    paths += [profile[k] for k in ("plans", "decisions", "workflow") if k in profile]
    problems += [
        f"profile: path not found `{p}`" for p in paths if not (root / p).exists()
    ]

    problems += catalog_problems(skill)
    if not (skill / "worker.md").is_file():
        problems.append("missing `worker.md` (every subagent kickoff reads it)")
    for doc in portable_files(skill):
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8")
        for term in profile.get("project_terms", []):
            if term in text:
                name = doc.relative_to(skill).as_posix()
                problems.append(f"{name}: project term `{term}` in a portable file")

    settings = root / ".claude" / "settings.json"
    if settings.is_file():
        try:
            config = json.loads(settings.read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            return [*problems, f"settings.json: invalid JSON ({err})"]
        commands = [
            hook.get("command", "")
            for groups in config.get("hooks", {}).values()
            for group in groups
            for hook in group.get("hooks", [])
        ]
        refs = [a or b for a, b in HOOK_PATH.findall("\n".join(commands))]
        for ref in refs:
            if not (root / ref).is_file():
                problems.append(f"settings.json: hook script not found `{ref}`")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Check tientien-mode invariants.")
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--skill", type=Path, default=Path(__file__).parents[1])
    args = parser.parse_args()
    problems = check(args.root.resolve(), args.skill.resolve())
    for problem in problems:
        print(f"tt-doctor: {problem}")
    if not problems:
        print("tt-doctor: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

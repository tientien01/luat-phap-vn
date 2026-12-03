# Adapter: Claude Code (host)

Host specifics the portable files leave out. Read with
`references/agents.md` when starting agents on this host.

- Subagents: the Agent tool. A parallel writer gets
  `isolation: "worktree"`. When that is refused (on Windows git can resolve
  the worktree to another drive-letter case, `d:` vs `D:`), create the
  worktree with `git worktree add <dir> -b <branch>` and give the agent its
  absolute path in the kickoff.
- Auto mode refuses `git checkout <file>`; to drop an uncommitted edit to
  one file, undo it with Edit.
- Background work: a Bash call with `run_in_background: true`; the harness
  notifies when it exits, so never poll it.
- Role files: `scripts/gen_roles.py` writes `.claude/agents/tt-<role>.md`
  with the model from the profile's `roles`.
- Built-in agents when no brick offers the capability: `Explore` for
  `cap:explore`, `web-fetch` for web pages.
- Hooks: `.claude/settings.json` runs this skill's hook scripts through
  `$CLAUDE_PROJECT_DIR`; tt-doctor checks that the paths exist.
- Transcripts for `playbooks/harness-improvement.md`:
  `~/.claude/projects/<project>/*.jsonl`.

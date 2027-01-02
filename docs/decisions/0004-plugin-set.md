# 0004 One router and a smaller plugin set

Date: 2026-12-17

## Status

Accepted. Codex came back for two roles in [0006](0006-codex-roles.md).

## Context

A rescan of installed Claude Code plugins found 12 enabled. Three of them
(tientien-mode, pstack, ponytail) inject routing or style text at
SessionStart, and pstack's asks to start `pstack:poteto-mode` for any
multi-file task, which competes with the tientien-mode router. The codex
plugin was still enabled although its subscription lapsed (profile note,
2026-12-07); the github MCP server failed to connect (no token); harness-kit
had already generated `.harness-core/`. Phases debug, clarify, explain and
finish had no installed brick and ran on fallbacks.

## Decision

- tientien-mode is the only router (rule in `AGENTS.md`). Other plugins
  serve as tools named by the profile or the user.
- Keep: tientien-mode, ecc (brick; the RAG route uses
  `ecc:rag-pipeline-reviewer` and `ecc:eval-harness`), pstack,
  mattpocock-skills, pyright-lsp, context7, code-review, frontend-design.
- Disable (user scope, done by the user): codex, github, harness-kit,
  ponytail. Ponytail's minimal-change role is covered by pstack's
  laziness principle and `pstack:deslop`; its `routes` row is removed.
- Profile `overrides`: debug → `mattpocock-skills:diagnosing-bugs`,
  clarify → `mattpocock-skills:grilling`, explain → `pstack:teach`,
  finish → `pstack:make-pr-easy-to-review`.

## Alternatives Considered

1. Drop ecc too: the RAG route, review, plan and verify phases would need
   remapping; not worth it now.
2. Keep every plugin: three SessionStart instruction sets and conflicting
   routing each session.

## Consequences

Positive:

- One routing authority; less injected context per session.
- Debug, clarify, explain and finish now run a tool, not a fallback.

Tradeoffs:

- pstack's SessionStart hook still runs (plugin hooks cannot be turned off
  one by one); the `AGENTS.md` rule decides the conflict.
- Re-enabling codex needs a new subscription and the brick back in
  `bricks`.

## Follow-Up

- Revisit ecc after M9 if its gateguard friction outweighs its routes.

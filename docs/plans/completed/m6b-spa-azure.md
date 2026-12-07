# Execution Plan: M6b React SPA and Azure deploy

Date: 2026-12-05

## Status

Completed 2026-12-07 (PR #26, squash commit ec8a977, tag `m6`). The first
deploy-api/deploy-web runs on `main` failed at the Azure login
(AADSTS700213: GitHub's OIDC subject now carries immutable owner/repo
ids); fixed in Bicep on `fix/oidc-subject`, and on Azure by the user's
`az identity federated-credential update` (see infra/README.md).

## Remaining work (2026-12-07)

| # | Work | Who | Gate |
|---|---|---|---|
| 1G | Load corpus from the local machine (rule `tmp-load` already open), then delete the rule | agent | user OK (writes the production DB) |
| 1H | `/api/health`, `/api/ask` on Azure; warm p50/p95, cold start ≥ 5 runs | agent | - |
| 4a | Acceptance tests from §10 and US-01..08 (Vitest + one Playwright US-06) before code | Test-author (Sonnet) | - |
| 4b | SPA build from v2 + `DESIGN.md`, `/playground`, visual loop | Builder (Opus) | commit per section |
| 4c | Review of the SPA diff | Reviewer (Sonnet) | - |
| 5 | SWA Bicep + `deploy-web.yml`, CORS, web CI job, E2E and a11y on the public URL | agent; security review | user OK (new Azure resource) |
| 6 | README, branch review (Sonnet Skeptic, "not cross-vendor checked"), PR, `m6` tag | agent | HALT: push, PR, merge, tag |

## Outcome

The second half of SPEC §13 M6, closing M6's "Done when":

- A public Azure Static Web Apps URL serves the Vite + React SPA (§10),
  calling the API on Azure Container Apps (scale to zero) backed by
  Azure Database for PostgreSQL + pgvector.
- Budget alerts at $10 / $25 / $50 are active.
- Cold start (first response after scale-to-zero) and warm p50/p95 are
  measured on Azure against the §1.5 targets (≤ 60 s, ≤ 8 s).
- Everything is reproducible from Bicep (`infra/`) and GitHub Actions
  (`deploy-api.yml`, `deploy-web.yml`; OIDC, no stored Azure secrets).
- Tag `m6` after the PR is merged (decision 0001).

## Context

- Roadmap: `docs/roadmap.md` §13 (M6), risks §14.
- UI content: `docs/product/api-ui.md` §9–10; stories US-01..08
  (`docs/product/user-stories.md`), US-06 AC1 is the Playwright E2E.
- Stack, deploy, budget, CI: `docs/architecture/stack-deployment.md`
  §8.2–8.5; layout `docs/architecture/repo-layout.md` §12 (`web/`,
  `infra/`, workflows).
- Targets: SPEC §1.5 (latency, cold start, cost, accessibility).
- M6a plan: `docs/plans/completed/m6a-backend.md` (M6b proposal, carried
  Needs your input, Result → Limits and Debt).
- Backend: `src/luatgt/api/main.py` (CORS via `LUATGT_CORS_ORIGINS`,
  rate limit, SSE `token`/`retry`/`done`), `Dockerfile` (copies
  gitignored `models/onnx/*/int8`, ~1.1 GB), `docker-compose.yml`,
  `src/luatgt/db/load.py`, `.github/workflows/ci.yml`.

## Scope

In scope:

- `web/`: Vite + React + TS SPA per §8.2/§10, dev-only `/playground` with
  every component state, Vitest + one Playwright E2E (US-06).
- `DESIGN.md` (look only; SPEC §10 decides content, SPEC wins a conflict).
- `infra/`: Bicep for Container Apps (env + app), Postgres Flexible B1ms
  (`vector` extension), Static Web Apps Free, budget alerts, identity.
- Workflows: `ci.yml` gains a web job (eslint, Vitest);
  `deploy-api.yml` (image → GHCR → Container Apps); `deploy-web.yml`.
- Corpus loaded into Azure Postgres; secrets as Container Apps secrets.
- Cold start and latency measured on Azure; README deploy section.

Out of scope:

- CI smoke eval (§8.5, ~20 questions): needs Azure OpenAI calls in CI;
  M7 with the full eval set.
- M7: full eval set, colloquial slice, vehicle-filter fix, HF release.
- M6a debt (in-memory limiter, reload, ONNX fingerprint): triggers not
  met (one replica).
- Custom domain, Key Vault (§8.3 marks it optional), Storybook,
  custom illustrations.

## Approach

Deploy the existing API first: it does not depend on the parked UI
answers, and its unknowns (student-subscription policy, OIDC, model
files in the image, Azure latency) are the largest risk.

1. **Backend on Azure.**
   - Bicep in `infra/`: resource group tags `project=luatgt`,
     `env=prod`; region Southeast Asia or the closest allowed; Container
     Apps env + app (~2 vCPU / 4 GiB, `minReplicas=0`, ingress port
     8000, health probe `/api/health`); Postgres Flexible B1ms with
     `azure.extensions=VECTOR`; budget alerts $10/$25/$50 to the user's
     email (parameter, not committed); user-assigned managed identity
     with a GitHub federated credential (works without Entra app
     registration rights, which student tenants often lack).
   - `deploy-api.yml` on `main`: get the int8 models (Needs your input
     #3), build, push to GHCR, `az containerapp update` via OIDC.
   - Load the corpus with `luatgt.db.load` from the local machine
     (temporary firewall rule for the user's IP, removed after).
   - Prove: `/api/ask` 200 from the public API URL; cold start measured
     (≥ 5 runs after scale-to-zero); warm p50/p95 over the dev questions.
2. **Design inputs and DESIGN.md.** Needs your input #1 answered; font
   checked on real Vietnamese text; negative list from the M6a proposal.
3. **Mockups and taste gate.** Blind mockups (Claude; Codex with the
   user's OK, `cap:arena-build`) using real M5/M6a `/api/ask` answers
   (red light, helmet, divorce refusal); the user picks or merges.
4. **SPA build.** Vite + React + TS, Tailwind + shadcn/ui, TanStack
   Query, `openapi-typescript` types from the FastAPI schema, fetch +
   ReadableStream SSE parser, `react-markdown` citations `[n]` → sources
   panel, shell from mockup v2 (sidebar "Hỏi đáp mới" + browser-only
   "Gần đây", thread of independent answers, no date picker: "Áp dụng
   tại ngày" per answer, §10), penalty card, timeline, feedback,
   disclaimer banner, waking-up state (3 s / 60 s, US-08). Dev and
   fixtures use live local `/api/ask` answers (reachable since
   2026-12-07). `/playground` shows every state: loading, streaming,
   empty, error, waking-up, refusal, low confidence, out-of-range date,
   success, hover, focus. Visual loop per
   section: screenshot → fresh-context review → one fix round, at most
   two rounds.
5. **SPA on Azure.** Static Web Apps via Bicep + `deploy-web.yml`; API
   `LUATGT_CORS_ORIGINS` = the SWA origin only; `ci.yml` web job.
   Prove: Playwright E2E (US-06 AC1) against the public URL; axe or
   Lighthouse with no serious issue (keyboard flow, WCAG 2.2 AA).
6. **Ship.** README (live URL, deploy steps, measured cold start and
   latency), branch review, PR (`playbooks/milestone-ship.md`); `m6` tag
   after merge with the user's OK.

Team mode roles (profile, revised 2026-12-07): Lead and Builder Claude
Opus; Test-author Claude Sonnet writes Vitest/Playwright acceptance tests
from §10 and US-01..08 before step 4; Reviewer and Skeptic Claude Sonnet
(findings labelled "not cross-vendor checked"). Step 1 and 5 diffs get a security
review (secrets, CORS, OIDC scope, firewall).

## Risks And Recovery

- Student subscription blocks a region, resource type or role
  assignment: found in step 1 before any UI work; fall back to an
  allowed region (§8.3), record it in Decisions.
- Azure creates cost: every resource is in one resource group; budget
  alerts are deployed first in step 1; `minReplicas=0` always;
  `az group delete` removes everything, Bicep recreates it.
- Model files (~1.1 GB, gitignored) are not in CI: Needs your input #3;
  until answered, step 1 can deploy an image built and pushed locally
  (still OIDC for the update).
- Warm latency misses §1.5 (local M6a sample: 13.8 s for one ask, two
  chat calls plus CPU rerank): measured and reported, not tuned in M6b
  unless the user asks; tuning options go to Follow-up.
- Cold start > 60 s with a ~1.5 GB image: measured; options (smaller
  image, model on Azure Files) go to Follow-up, the UI waking-up state
  covers the wait.
- Public endpoint abuse runs up Azure OpenAI cost: the M6a per-IP limit
  (10/min, 100/day) stays on; budget alerts catch the rest.
- Recovery: one commit per step on `feat/m6b-spa-azure`; Azure state is
  recreated from Bicep.

## Progress

- [x] 0. Plan approved by the user (gate 1), 2026-12-05.
- [x] 1. Backend on Azure: Bicep, budget alerts, identity, deploy-api,
  corpus loaded, cold start and latency measured.
  - [x] Code (eae024f): `infra/main.bicep`, `infra/app.bicep`,
    `infra/README.md` (runbook), `.github/workflows/deploy-api.yml`,
    `models/int8-assets.sha256`, `eval/bench_api.py` (+3 tests). Codex
    security review: 3 high, 7 medium, 2 low; all fixed except the
    Postgres exposure (accepted, Decisions). Not compiled: no Azure CLI
    or Bicep on this machine yet (binary download refused by auto mode).
  - [x] `az bicep build infra/main.bicep`: exit 0, no lint warning.
  - [x] Parts D–F done by the agent (user request): models image
    `luat-phap-vn-models@sha256:ba572db4…`, API image
    `luat-phap-vn-api:44afd397…` (both public, Actions access set);
    deployment `luatgt-ea` in eastasia Succeeded (RG `rg-luatgt-prod`,
    budget `luatgt-monthly`, `psql-luatgt-2awms6s4oo4ns`, env
    `cae-luatgt-2awms6s4oo4ns`, app `ca-luatgt-api` min 0, identity
    client id `7cee654f-…`); API URL
    https://ca-luatgt-api.calmbush-cacc709a.eastasia.azurecontainerapps.io;
    GitHub environment `production` (main only) and 4 repo variables set.
  - [x] G done 2026-12-07: `luatgt.db.load` from the local machine →
    documents 12, provisions 8974, versions 9975, references 1976,
    violations 2295, chunks 5266; rule `tmp-load` deleted (only
    `AllowAzureServices` left). Azure `/api/health` 200 (37 s cold);
    `/api/ask` 200 for fine, past-date, off-domain (refused, no
    citations) and compare questions (8.4–11.7 s warm). Answer quality
    gaps seen (wrong point cited, unrelated `structured` records): M7.
  - Old G notes (2026-12-07, kept for the fallback): The user's new network reaches Postgres once its IP
    has a rule: firewall rule `tmp-load` (1.52.173.87) created, TCP 5432
    `True` (measured). Next, after the user's OK: `database-url` from
    `ca-luatgt-api` straight into `DATABASE_URL` of one command (never
    printed), `uv run python -m luatgt.db.load`, then
    `az postgres flexible-server firewall-rule delete -g rg-luatgt-prod
    -s psql-luatgt-2awms6s4oo4ns -n tmp-load --yes`. The in-Azure loader
    below is the fallback if the network changes again.
  - Superseded 2026-12-07 (fallback only): the old network could not reach the Postgres IP (65.52.161.4, TCP 5432 timeout
    even with a firewall rule), so the load must run inside Azure. Jobs
    are refused ("express" environment). Next: a temporary container app
    `ca-luatgt-load` from the loader image
    `luat-phap-vn-api@sha256:a3da54e2…` (API image + `data/processed`
    consolidated, violations.jsonl, `data/sources.yaml`, `data/processed/e`
    *.npy; CMD `python -m luatgt.db.load && echo LOAD_OK || echo
    LOAD_FAILED; sleep 3600`), created with `--min-replicas 1
    --max-replicas 1 --cpu 2 --memory 4Gi`, secret `database-url` copied
    in-process from `ca-luatgt-api` (never printed), env
    `DATABASE_URL=secretref:database-url`; poll `az containerapp logs show
    --type console` for LOAD_OK; **always delete the app after** (it costs
    while running). Stopped 2026-12-05 before its first run; the app was
    deleted, nothing is running. Then: delete the `loader-44afd39` tag
    from GHCR, `/api/health` and `/api/ask` on Azure (answers whether
    Azure reaches the OpenAI resource), bench warm and cold.
  - The DB admin password is only in the app secret `database-url`
    (rotated by redeploying `infra/main.bicep`); it is not stored
    elsewhere.
  - Network (measured 2026-12-05, TCP 443 from the user's home network):
    timeouts to 20.194.72.197 (Korea Central AI gateway, which every
    name of the Azure OpenAI resource resolves to), 20.191.161.227 (Japan
    East) and 20.205.243.161 (`uploads.github.com`, its only IP); reachable:
    Southeast Asia and East Asia gateways, `ghcr.io`, `management.azure.com`.
    So local `/api/ask` and the model release upload fail from this
    network (two `gh release create` runs died on the second asset);
    the resource itself is fine (user checked Portal).
  - [x] Health, warm p50/p95, cold start (≥ 5 runs) on Azure (see Result).
- [x] 2. Design inputs answered; `DESIGN.md` (da36849: tokens with
  computed WCAG contrast, Vietnamese-first fonts, references, negative
  list). Font rendering checked in the step 3 screenshot.
- [x] 3. Mockups; user picks (v2 approved 2026-12-05).
  - [x] Claude mockup `docs/design/mockups/claude.html` (real records and
    provision text: red light 168/2024 D7.K7.c, timeline 46 → 100 →
    100+123 → 168; states strip). Screenshot at 1280 px: all Vietnamese
    diacritics render in both fonts. Found: native date input shows
    `MM/dd/yyyy`; the SPA needs a `dd/MM/yyyy` picker.
  - [x] Codex blind mockup `docs/design/mockups/codex.html`.
  - [x] User: both too dense; new shell from `docs/UI/reference.svg`;
    mockup `docs/design/mockups/v2.html` approved 2026-12-05 (taste gate
    passed). Step 4 builds from v2 + `DESIGN.md`.
  - Live answers not used: the local API got `ConnectTimeout` to the Azure
    OpenAI endpoint (DNS ok, TCP 443 timeout, 2026-12-05).
- [x] 4. SPA build with playground, Vitest, visual loop (8b525cd).
  Test-author (Sonnet) wrote 45 Vitest + 3 Playwright tests from §10 and
  US-01..08 first; all pass. Playwright against the dev server proxied to
  the Azure API: E2E US-06, axe (no serious/critical) and keyboard flow
  pass. Screenshots 1280 px and 390 px checked; fixes: duplicate timeline
  rows, mobile menu. Reviewer (Sonnet, not cross-vendor checked): 0 high,
  4 medium, 6 low, all fixed (chip markers bounded, no images, safe
  localStorage write, focus into the panel, sticky disclaimer, 429-only
  rate message, abort on new chat, reader cancel, aria-live answer).
- [x] 5. SPA on Azure: SWA, CORS, web CI job, Playwright E2E, a11y check.
  - [x] `infra/web.bicep` (+ module in `main.bicep`, `az bicep build`
    clean), `deploy-web.yml` (OIDC, token read at run time),
    `staticwebapp.config.json` (SPA fallback, CSP), `ci.yml` web job,
    runbook part H.
  - [x] Part H run by the agent after the user's OK: SWA
    https://lively-mushroom-0601bd800.8.azurestaticapps.net (eastasia,
    Free), API `LUATGT_CORS_ORIGINS` = that origin only, repo variable
    `API_URL`, first deploy with the SWA CLI. Public URL: Playwright E2E
    US-06, axe (wcag2a/aa, 21aa, 22aa: no serious/critical) and the
    keyboard flow pass (3/3); CSP header served; `/playground` falls back
    to `index.html` (not in the build).
  - [x] Cold start ≥ 5 runs, after a void first try (the
    UI and E2E work kept a replica up), then step 6.
- [x] 6. README, branch review, PR; `m6` tag after merge.
  - [x] README live demo + measured numbers; branch review (Skeptic) fixed
    in 9bf20f3.
  - [x] PR #26 merged (ec8a977); tag `m6` pushed.

## Decisions

- 2026-12-04 (user, M6a): M6 split into M6a and M6b, one branch and one
  PR each; the M6b proposal in the M6a plan is agreed; team mode.
- 2026-12-04 (auto, M6a): tag `m6` after M6b meets M6's "Done when".
- 2026-12-05 (auto): backend deploy moves before the UI work (the M6a
  proposal had it last) — it does not wait on Needs your input #1 and
  carries the largest unknowns.
- 2026-12-05 (auto): user-assigned managed identity for GitHub OIDC
  instead of an Entra app registration — needs only resource-group
  rights.
- 2026-12-05 (auto): CI smoke eval stays out of M6b (needs LLM calls in
  CI; M7).
- 2026-12-05 (user): plan approved; do not start step 1 until the user
  says so.
- 2026-12-05 (user, #1): UI direction as recommended — audience
  portfolio/CV first; a legal-lookup page, one question per result page
  (no multi-turn chat: the API answers each question alone); formal mood,
  light theme, one muted main color (navy or deep green); citation panel
  on the right on desktop, below on mobile.
- 2026-12-05 (user): main color navy blue. Reference sites and the trait
  to learn from each (look and flow only; SPEC §10 still decides what the
  UI holds, a feature seen there is not in scope by default):
  Harvey AI (overall style), Perplexity (AI Q&A layout), NotebookLM
  (layout and source checking), Legora (organizing AI tools), Vincent AI
  (legal answer presentation), Legislation.gov.uk (timeline, provision
  versions), iThong (traffic fine lookup), LawMate (Vietnamese UX).
- 2026-12-05 (user, #3): (a) the int8 models go to GitHub Release assets
  once; `deploy-api.yml` downloads them and checks a committed sha256.
- 2026-12-05 (user, #4): the agent writes Bicep and workflows and prints
  each Azure command; the user runs `az login`, deployments, OIDC repo
  variables, secrets and the alert email. Region `southeastasia`
  (Singapore); a policy refusal is reported, not silently swapped.

- 2026-12-05 (auto): the first API image is built and pushed from the
  user's machine; `deploy-api.yml` is first proven on the M6b merge to
  `main` — GitHub runs `workflow_dispatch` only for workflows already on
  the default branch, and the app needs an image before it can start.
- 2026-12-05 (auto): budget at subscription scope (covers Azure OpenAI,
  which is outside the resource group), monthly, $50 with alerts at
  20/50/100 % = $10/$25/$50; the app module waits for it.
- 2026-12-05 (auto): OIDC subject `environment:production`; the
  environment admits `main` only and the job also checks the ref. The
  identity is Contributor on the container app and Reader on the group.
- 2026-12-05 (auto): accepted risk (Codex review medium) — Postgres admits
  Azure-hosted clients of any tenant and the app uses the admin login; the
  data is public law text reloadable with `luatgt.db.load`. Revisit with a
  VNet and an app role if private data is ever stored.
- 2026-12-05 (auto): actions in `deploy-api.yml` pinned by commit (latest
  majors: checkout v7, login-action v4, build-push v7, azure/login v3).
- 2026-12-05 (auto): fonts Be Vietnam Pro (UI) + Noto Serif (verbatim
  legal text), self-hosted via @fontsource; navy `#1F3A5F`.

- 2026-12-05 (user): both first mockups too dense; new shell from the
  user's sketch `docs/UI/reference.svg` (sidebar, thread, sources panel),
  references updated (Thư Viện Pháp Luật replaces LawMate). Choices:
  no date picker — date from the question, "Áp dụng tại ngày" on each
  answer (SPEC v0.13: §10, US-02 AC2, §8.2); a thread of independent
  answers with a browser-only "Gần đây"; sidebar = "Hỏi đáp mới" + "Gần
  đây" only (fine lookup, compare and library tools not in M6b); navy
  stays. `DESIGN.md` and mockup `docs/design/mockups/v2.html` follow.
- 2026-12-05 (user): the agent runs runbook parts D–G itself (overrides
  the #4 split for these): image build and push, deployment, GitHub
  settings, corpus load. Secrets go from `.env` or a generated password
  straight into `az` through the environment, never printed or read.

- 2026-12-05 (auto, revises user #3a): the int8 models ship as a data-only
  GHCR image (`models/Dockerfile`) that the API `Dockerfile` copies from,
  pinned by digest (sha256:ba572db4…) — same integrity as the hash-pinned
  Release, but the user's network cannot reach `uploads.github.com` (its
  only IP times out) while `ghcr.io` works. `models/int8-assets.sha256`
  removed; no Release exists.
- 2026-12-05 (user): region `eastasia` (Hong Kong). The subscription
  policy "Allowed resource deployment regions" refused `southeastasia`
  (RequestDisallowedByAzure; allowed: eastasia, koreacentral,
  centralindia, japanwest, indonesiacentral); eastasia is the closest and
  reachable from the user's network. Nothing was created by the refused
  deployment.

- 2026-12-07 (user): Codex subscription lapsed; team roles are Claude
  only (profile: Builder Opus, Test-author, Reviewer, Skeptic Sonnet).
- 2026-12-07 (auto): corpus load runs from the local machine through a
  temporary firewall rule (the original step 1 approach) — the new
  network reaches Postgres 5432 and the Azure OpenAI gateway (measured);
  the in-Azure loader app is kept as the fallback.

- 2026-12-07 (auto): oxlint (Vite template) instead of eslint for the web
  lint job — same role, no extra config; `openapi-typescript` runs via
  `npx` (`npm run gen:api`) because it pins TypeScript 5 and the app uses
  TypeScript 7.
- 2026-12-07 (auto): the API cites in words, not `[n]`; the SPA puts chip
  `[n]` after the first mention of each cited document number and appends
  unplaced ones (`web/src/lib/citations.ts`).
- 2026-12-07 (auto): penalty cards and the timeline show only records a
  citation backs (US-01 AC4); the API's `structured` holds unrelated
  records today.
- 2026-12-07 (auto): SWA in its own `infra/web.bicep` so it deploys
  without the stack's secure parameters; `deploy-web.yml` reads the SWA
  deployment token through OIDC at run time (no stored secret).

- 2026-12-07 (user, B1): shadcn/ui optional, plain bottom sheet kept;
  SPEC v0.14 updates §8.2.
- 2026-12-07 (user, B2): warm latency p50 14.2 s / p95 15.8 s over 20 dev
  questions misses §1.5 (≤ 8 s; baseline: local M6a 13.8 s for one ask);
  reported, not tuned in M6b → Follow-up.
- 2026-12-07 (user, B3): ship M6b with the known answer-quality gaps
  (e.g. motorbike red light cites D7.K4.c, 800k–1M, instead of D7.K7.c);
  fix in M7 (vehicle filter). The empty-page examples are three questions
  whose answers match the cited provision text on Azure (car red light
  today 18–20M / March 2021 3–5M, helmet 400–600k).
- 2026-12-07 (user): tag `m6` after the merge even though warm latency
  misses §1.5; the PR and README state it as a known limitation (follows
  B2). Branch review (Sonnet Skeptic, not cross-vendor checked): CORS kept
  on Bicep re-runs, deployer comment, SWA CLI and checkout pinned
  (9bf20f3); global cost cap, health wake-ups, CSP/API URL coupling, data
  date, E2E outside CI go to Follow-up.

## Needs your input

- [x] 2026-12-07 — **#5 (answered: a) Citation panel without shadcn/ui.** SPEC §8.2
  lists "Tailwind CSS + shadcn/ui (Sheet for the citation panel on small
  screens)". The SPA uses Tailwind only: below 1024 px the panel is a
  plain fixed bottom sheet. Keyboard and axe checks pass. shadcn would
  add Radix, cva, clsx, tailwind-merge and a components.json for one
  panel. Options: (a) keep it, and update §8.2 to say "Tailwind; shadcn/ui
  optional"; (b) switch the panel to shadcn Sheet, which gives a focus trap
  on mobile, at the cost of ~5 dependencies. Recommend (a): smaller, and
  it already passes the checks. Blocks: nothing.
- [x] 2026-12-07 — **#6 (answered: agent runs part H) Azure actions refused to the agent.** The
  auto-mode classifier refused `az deployment group create` for
  `web.bicep`. Run runbook part H yourself, or allow it. Blocks: step 5
  and the E2E on the public URL.

- [x] 2026-12-04 — **#1 UI direction (answered, see Decisions) (carried from M6a).** SPEC §10 fixes
  what the UI holds; how it looks is yours. Answer: (1) style — minimal
  chat or legal-lookup page; light/dark; (2) mood and main color —
  formal or modern/friendly; (3) layout — multi-turn chat or one question
  per result page; citation panel right or below; (4) 2–3 reference
  sites, each with the trait to learn; (5) audience first —
  portfolio/CV or real users. Blocks: steps 2–4 (step 1 goes ahead).
- [x] 2026-12-04 — **#2 Tooling (closed 2026-12-07: shadcn MCP tools are
  available to Claude; the Codex half no longer applies).** Claude: `pnpm dlx shadcn@latest mcp init --client claude`,
  then `/mcp`. Codex: `[mcp_servers.shadcn]` (`command = "npx"`,
  `args = ["shadcn@latest", "mcp"]`) in `~/.codex/config.toml`; OpenAI
  `frontend-skill` (check its name in `openai/skills` first). Recommend
  both. Blocks: nothing.
- [x] 2026-12-05 — **#3 (answered: a) How the deploy image gets the ONNX int8 models.**
  They are ~1.1 GB, gitignored, built locally by `models/export_onnx.py`;
  CI cannot rebuild them cheaply (torch, ~6 GB). Options: (a) upload the
  two int8 folders once as GitHub Release assets; `deploy-api.yml`
  downloads them and checks a sha256 committed in the repo; (b) push
  them to a Hugging Face model repo (fits M7's HF release; needs an HF
  token as a GitHub secret); (c) build and push the image from your
  machine only, CI just updates the app. Recommend (a): no new account
  or secret, hash-pinned, CI stays the single deploy path (§8.5).
  Blocks: `deploy-api.yml` from CI (step 1 can use (c) meanwhile).
- [x] 2026-12-05 — **#4 (answered, see Decisions) Azure actions only you can do (HALT points).**
  The agent writes Bicep and workflows; you run or approve: `az login`
  and the first `az deployment` (creates billed resources), the GitHub
  repo variables for OIDC (client id, tenant, subscription — not
  secrets), Container Apps secrets (Azure OpenAI, Langfuse, DB password)
  entered by you, never read by the agent, and the budget-alert email.
  Recommend: the agent prints each exact command; you run it. Blocks:
  step 1 deploy (Bicep can be written and validated with
  `az bicep build` first).

## Validation

- Focused proof: `az bicep build` clean; Vitest + Test-author suites;
  done command (`bash scripts/check.sh`) plus web lint and tests.
- Integration or end-to-end proof: `/api/ask` on the public API URL;
  Playwright E2E against the public SWA URL; axe/Lighthouse report;
  cold start (≥ 5 runs) and warm p50/p95 with their limits stated.
- Repository-required checks: `bash scripts/check.sh`; CI green on the
  PR.

## Result

Verified 2026-12-07 (PR pending):

- Public SPA https://lively-mushroom-0601bd800.8.azurestaticapps.net (SWA
  Free) calls the API on Container Apps (`minReplicas` 0) backed by
  Postgres B1ms + pgvector (corpus: 12 documents, 8974 provisions, 2295
  violations, 5266 chunks). Budget alerts $10/$25/$50 active.
- Playwright on the public URL: E2E US-06, axe (no serious/critical),
  keyboard flow — 3/3 pass. Vitest 51/51; `bash scripts/check.sh` green.
- Cold start, 5 runs after 15 min idle: wake p50 31.6 s / max 32.1 s,
  first ask after wake p50 10.5 s / max 11.7 s → first answer ≈ 42–44 s,
  meets §1.5 (≤ 60 s).
- Warm, 20 dev questions, non-streamed: p50 14.2 s, p95 15.8 s → misses
  §1.5 (≤ 8 s); baseline local M6a 13.8 s. Accepted as a known limit
  (user B2, tag decision).
- Reproducible from Bicep + Actions, with one-time hand steps listed in
  `infra/README.md` (GitHub environment and variables, models image, first
  API image, corpus load, first SPA deploy).

Limitations: warm latency; answer quality gaps (wrong point cited, unrelated
`structured` records) — M7; reviews were same-vendor (Sonnet), not
cross-vendor checked.

Follow-up: latency (one chat call, smaller or GPU reranker, streaming time
to first token as the UX measure); global daily ask cap for cost; health
pings wake the replica; CSP `connect-src` and `API_URL` kept in step by
hand; `VITE_DATA_DATE` from the corpus load; Playwright in CI; Postgres
behind a VNet with an app role if private data is stored.

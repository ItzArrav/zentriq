# Zentriq — Complete Project Bible

> **From zero to current production state.** Every feature, architecture choice, API contract,
> authentication flow, caching layer, AI integration, security control, trade-off, alternative
> considered, test, deployment step, and known limitation — in one place.
>
> **Last updated:** 2026-12-17 · **Current HEAD:** `b882bb9` · **Live:** https://zentriq.duckdns.org

---

## Table of Contents

1. [What Zentriq Is](#1-what-zentriq-is)
2. [Product Scope & Modes](#2-product-scope--modes)
3. [Timeline — Zero to Now](#3-timeline--zero-to-now)
4. [System Architecture](#4-system-architecture)
5. [LangGraph Pipeline Internals](#5-langgraph-pipeline-internals)
6. [Module Map](#6-module-map)
7. [Data Model & Storage](#7-data-model--storage)
8. [API Design](#8-api-design)
9. [Authentication & Authorization](#9-authentication--authorization)
10. [AI Integrations & BYO Keys](#10-ai-integrations--byo-keys)
11. [Caching & In-Memory State](#11-caching--in-memory-state)
12. [Test Selection, Stability & Optimization](#12-test-selection-stability--optimization)
13. [Reports & Deliverables](#13-reports--deliverables)
14. [Security & Hardening](#14-security--hardening)
15. [Operational Reliability & Retention](#15-operational-reliability--retention)
16. [Frontend / UI / UX](#16-frontend--ui--ux)
17. [Deployment & Configuration](#17-deployment--configuration)
18. [Testing & Verification](#18-testing--verification)
19. [Master Decision Log — Why / Why Not / Alternatives](#19-master-decision-log--why--why-not--alternatives)
20. [Known Limitations & Technical Debt](#20-known-limitations--technical-debt)
21. [Roadmap / Scaling Path](#21-roadmap--scaling-path)
22. [Quick Reference](#22-quick-reference)

---

## 1. What Zentriq Is

Zentriq is an autonomous, self-hosted QA audit and test-engineering platform. You give it a staging or production URL; it:

1. Crawls the live page in real Chromium, capturing a **pruned DOM** (interactive + structural elements) and runtime telemetry (console errors, page errors, failed requests, 5xx responses).
2. Captures a mobile Lighthouse trace (scores + metrics + failed audits) when available.
3. Recalls workspace- and domain-scoped historical failures/heals/testability notes from **pgvector RAG memory**.
4. Designs a risk-prioritised **P0–P3** test matrix using deterministic heuristics (and an LLM when configured), grounded against the actual elements.
5. Executes each case in Playwright with **one bounded self-heal attempt** for locator drift; destructive/irreversible actions are blocked.
6. Produces deliverables: Excel workbook, Markdown plan, runnable pytest suite, CI workflow, optimization report, execution selection JSON, structured audit JSON, screenshots, and a zip bundle.
7. Supports PR-diff-aware smart test selection, multi-run stability/flakiness tracking, non-destructive optimization suggestions, PR risk/baseline reports, GitHub PR comments/checks/fixes, schedules, MCP access, and full multi-tenant console UI.

**Core promise:** *“The QA audit your team would write. In one run.”* Deterministic execution beats LLM-driving-the-browser: the model plans and repairs locators; Playwright performs exact actions; a failing test means an application issue (or a blocked precondition) — never silent model improvisation.

**Primary users:** indie SaaS founders, agencies, QA teams, developers using Claude Code / Cursor / OpenCode via MCP.

---

## 2. Product Scope & Modes

| Product mode | What it audits | Execution |
|---|---|---|
| `web` | Any public/staging web app (or login-protected app with admin credentials) | Playwright Chromium |
| `mobile` | Same web app at 390×844 touch viewport + 44px tap-target checks | Playwright mobile context + Lighthouse mobile |
| `pr` | PR preview URL with changed paths/files; deterministic risk rules, selection, baseline comparison, PR report | Playwright + GitHub integration |
| `api` | HTTP contract checks: method, path, expected status, max latency | `httpx` (`product_runner.py`) |
| `voice` | Conversational endpoint turns (text or synthesized audio via edge-tts/espeak; optional Groq Whisper) | HTTP + optional TTS/STT |

Bundled pages:

- `/` landing (dark ink hero, pipeline readout, animated captured console showcase, features, services, comparison, FAQ)
- `/demo` standalone animated captured Swag Labs demo
- `/app` full console (Overview, Results, PR reports, CI/CD, MCP, Memory, Settings, etc.)
- `/docs` + `/docs/core-concepts/ai-agent-testing`, `/services/*`, `/compare/*`, `/terms`, `/privacy`
- `/login`, `/signup`, `/onboarding`, `/invite`, `/admin`

---

## 3. Timeline — Zero to Now

Chronological phases reconstructed from git history and product evolution:

### Phase 0 — Foundation
- FastAPI + async SQLAlchemy + Postgres 16 + pgvector.
- Playwright Chromium executor with LangGraph orchestration (`crawl → rag → plan → execute → heal → report`).
- Strict Pydantic schemas + OpenAI JSON-schema structured planner.
- API-key auth, workspaces, quotas, SSE live event stream, Excel report (`openpyxl`), Markdown plan, generated pytest suite, GitHub Actions workflow export.
- Landing page + initial console + `/admin`.

### Phase 1 — Multi-tenant product surface
- Email/password signup/login, invites, members, API keys, applications/environments, device presets, schedules, labels, verified domains, inbox/Mailpit, test data, integrations requests, billing (optional Stripe/Razorpay), admin console and usage/quota management.
- Website pages (`/services`, `/compare`, `/docs`, legal pages), responsive/a11y fixes, admin UI redesigns (admin2/admin3).
- Hosted MCP server: Streamable HTTP at `/mcp` + stdio; tools for audit, get run, suite run, fix repo, file issues, defect search.

### Phase 2 — Demo, replay & reporting depth
- Public captured-run demo with animated console scenes; console replay & assessment drawer; mobile split view; PR regression report (`pr_report.py`).
- Landing/services/docs and design polish.

### Phase 3 — Deeper auditing
- Lighthouse mobile trace (`lighthouse.py`, normalized metrics/failed audits).
- Repository fixer (`repo_fixer.py`): clone repo, grounded LLM patch or deterministic HTML/meta/touch-target fixes, allowlisted files, branch push, PR open; dry-run.
- Verified PR mode: high-risk path rules (`pr_risk.py`), baseline comparison, updating PR comment marker `<!-- zentriq-pr-report -->`, GitHub check run.
- Imported external cases + non-destructive optimizer (`optimizer.py`): promote risk, locator hardening, merge candidates, stale review; optimized pytest export.
- UI unslop pass, demo/captured fixtures.

### Phase 4 — Intelligence & stability
- PR-diff-aware **smart test selection** (`test_selector.py`): changed routes/files/tags + pgvector defect memory; P0/first-case fallback; skipped reasons; `test_selection.json`.
- Multi-run **stability tracking** (`stability.py`, `case_run_history`): stable case key, last 5 runs, pass rate, `flakiness_score = 4·p·(1−p)`, p95 duration, network-failure stale guard.
- README architecture diagram + engineering trade-offs.

### Phase 5 — Production hardening (5 pillars)
- Browser sandbox: UID 1000, read-only rootfs, cap-drop ALL, no-new-privileges, tmpfs, 1.5GB memory, pids limit, V8 heap cap, static bridge + bind to container IP.
- Host egress firewall (`scripts/apply-egress-firewall.sh`) + systemd unit blocking metadata/RFC1918 from app.
- Prompt injection guardrails + secret/PII redaction (`guardrails.py`), encrypted run auth config, repo patch boundaries.
- API/MCP sliding-window rate limits; GitHub webhook HMAC verification.
- 30-day artifact/history retention (`retention.py`) + structured audit trail (`AuditLog` + `audit.json`).
- `case_run_history`, `audit_logs` tables + tests.

### Phase 6 — UI/UX unslop & polish
- Console polish: sentence-case labels, consolidated type scale, weights reduced, inline SVG line icons, real signup rule ticks, Overview headline, nav scroll, recent runs removed from sidebar, Ask moved to compact header modal, local-timezone timestamps, logo links to `/app`.
- Landing rebuild: dark ink hero band, new copy (“One URL in. A full QA audit out.”), code-built captured checklist card, live pipeline readout, mobile improvements.
- Landing/demo/docs/login/signup/onboarding/invite/admin cleanup.

### Phase 7 — Social authentication
- Email/password remains always on.
- Google Sign-In: OAuth 2.0 code flow, HMAC state, JWKS id_token verification (`email_verified` required), one-time connect token, direct `/app` landing for new and returning users, auto workspace provisioning; links by verified email.
- GitHub Sign-In: OAuth web flow, `read:user user:email`, verified primary email required, same connect-token exchange; links by verified email.
- Provider discovery endpoint hides unconfigured buttons (truthful state).

### Phase 8 — Bring Your Own AI provider
- Multi-provider BYO keys per workspace: 13 providers, encrypted per-provider keys, masked hints, per-provider models/base URLs.
- `OpenRouter` server fallback only for OpenRouter; other providers require own key (or configured local/custom path).
- `LLMClient` supports OpenAI-compatible `/chat/completions`, Anthropic Messages tool-use, Gemini `generateContent` JSON.
- Thinkering: dynamic model suggestions + free models; OpenCode Console/Go added; workspace-aware OpenRouter balance with grant support; save endpoint bugs fixed.

### Phase 9 — Reliability & report correctness
- Timeout budget raised 90 → 240 → 360s; Lighthouse cap 40s; failed runs refunded.
- Browser crash recovery: `BrowserSession.recover()`; page lifecycle fix (new page before closing previous); silent recovery; Lighthouse process-group kill; container memory 1.5GB; heap cap 50%.
- Planner tolerant normalization for free-model schema drift (cases + findings + triage).
- Report correctness fixes: CSS `#id` locator for unnamed inputs, healer action filtering, accessibility naming parity, truthful site audit titles, audit risk/SSRF counts excluding media/DNS noise.
- Latest HEAD: `b882bb9`.

---

## 4. System Architecture

### 4.1 One-page architecture

```mermaid
flowchart LR
    subgraph Clients["Clients / agents"]
        UI["Landing · /demo · Console<br/>REST + SSE"]
        IDE["IDE / coding agent"]
        GH["GitHub webhooks"]
    end

    UI -->|"X-API-Key / Bearer · rate-limited"| API["FastAPI gateway<br/>auth · quotas · validation · SSE"]
    IDE -->|"Streamable HTTP / stdio"| MCP["/mcp server boundary<br/>run_audit · get_run · run_suite<br/>fix_repository · file_issues · search_defects"]
    MCP --> API
    GH -->|"X-Hub-Signature-256 / token"| API
    API --> Q["RunQueue (asyncio)<br/>bounded workers · scheduler · retention loop"]

    subgraph G["LangGraph orchestration"]
        C["crawl<br/>pruned DOM · telemetry · Lighthouse"]
        R["rag recall<br/>pgvector defect memory"]
        P["deterministic rules → optional LLM<br/>plan · PR risk · smart selection"]
        E["Playwright execute<br/>real Chromium · one bounded heal"]
        O["stability + optimization<br/>flakiness · locator/merge/stale reasons"]
        S["report & bundle builder<br/>xlsx · md · pytest · CI · JSON · zip"]
        C --> R --> P --> E --> O --> S
    end

    Q --> C
    E <-->|"SSRF-guarded fresh DNS"| Target[("Target web app")]
    R <--> PG[("Postgres 16 + pgvector<br/>runs · events · history · audit · memory")]
    O <--> PG
    S --> FS[("Artifact volume<br/>screenshots · reports · patches")]
    S -.->|"optional GitHub token/App"| GitHub["GitHub API<br/>PR comments/checks · issues · fix PR"]
    API -->|"BYO / server fallback"| LLM["LLM providers<br/>OpenRouter · OpenAI · Anthropic · Gemini<br/>Groq · DeepSeek · Mistral · Together · xAI<br/>OpenCode · Ollama · custom"]
```

### 4.2 Runtime topology

- **Single FastAPI process** (`zentriq serve`) runs in a hardened Docker container.
- **Postgres 16 + pgvector** in a sibling container (persistent volume `zentriq_pgdata`).
- **Mailpit** for local inbox simulation.
- **App container** has static IP `172.30.0.4` on `zentriq_net` (`172.30.0.0/24`), binds `172.30.0.4:8000`; nginx (host) proxies `127.0.0.1:8000` for `https://zentriq.duckdns.org`.
- **Artifacts** live on volume `zentriq_data` mounted at `/app/data`; per-run folder `/app/data/runs/<run-id>/`.
- **Host firewall** isolates app container egress to only DB and Mailpit plus public internet; metadata/RFC1918/loopback blocked at OS level.
- **RunQueue** in-process asyncio queue with N workers; scheduler checks due schedules every 20s; retention loop runs hourly; stale `QUEUED`/`RUNNING` runs marked `FAILED` on startup.

### 4.3 Request lifecycle (audit run)

```mermaid
sequenceDiagram
    participant C as Client
    participant A as FastAPI
    participant DB as Postgres
    participant Q as RunQueue
    participant G as LangGraph
    C->>A: POST /api/v1/runs (X-API-Key)
    A->>A: validate target SSRF + allowed_domains + duplicate active URL
    A->>DB: consume audit credit (monthly quota)
    A->>DB: insert Run(status=QUEUED) + encrypted auth config
    A-->>C: 202 {run_id, events_url, poll_url}
    A->>Q: enqueue(run_id)
    Q->>G: process_run → crawl → rag → plan → execute/heal → report
    G-->>C: SSE events (persisted run_events + in-memory pubsub)
    G->>DB: persist plan early, then final plan/stats/history/audit
    G->>DB: record case_run_history, audit_logs, usage_periods
    C->>A: GET run / artifacts / audit
```

---

## 5. LangGraph Pipeline Internals

### 5.1 Graph nodes and state

**`QAState`** fields: run/workspace IDs, URL, context, role, max_cases, product, planner/healer model, LLM provider/API key/base URL/enabled, changed paths/files, selection config, external cases, include_generated flag, PR risk, depth/max_pages, browser session/page, run_dir/shots_dir, holder (usage/plan/elapsed/security), snapshot, plan, queue, current_idx, heal_attempts, last_error, rag_history, artifacts.

**Node contracts:**

| Node | Input | Output/side effects |
|---|---|---|
| `crawl` | state url/session/depth | Captures snapshot (pruned DOM, a11y signals, performance, telemetry, response headers, site pages when depth≥2); Lighthouse trace (40s cap); redacts sensitive data; scans injection phrases; emits security alert if found; **crawl failure raises and fails run**. |
| `rag` | url/title/context/workspace | pgvector cosine top 20 → lexical rerank → top 6 memories; redacts and scans; emits memory count. |
| `plan` | snapshot, rag, context, models, selection config | Imported cases normalized; planner (`plan_tests`) LLM + tolerant normalization or deterministic fallback; PR risk applied; defect matches; smart selection; site audit; sanitizes plan; emits plan early; persists early plan; queues selected cases (external first preserved; queue cap max(max_cases, external count) ≤50; fallback first case). |
| `execute` | queue[idx], page | Creates fresh page (new page before closing previous; silent recovery on crash), `attempt_case` executes one action, sets telemetry/elapsed, PASS/BLOCKED/FAIL, screenshot; if first ERROR and no heal attempted → healer; if second error → finalized FAIL. Also case-level browser crash → FAIL + continue. |
| `heal` | failed case, error, live elements | `propose_heal` (LLM or heuristic) with action-filtered candidates (fill only inputs; click only non-fields); one patch attempt only if safe and target changed; on fail finalizes FAIL with screenshot; route back to execute or report. |
| `report` | plan/usage/snapshot | Stability load; optimization report; optional LLM refine when enabled; sanitize plan; generate xlsx, bundle, zip; emit artifacts; persist final plan. |

### 5.2 Routing invariants

- `route_after_execute` → `heal` only if `last_error` set and `heal_attempts < 1`; else next case or report.
- `route_after_heal` → execute or report.
- A case is finalized exactly once (PASS/FAIL/BLOCKED). Recursion limit 400.

### 5.3 Executor actions

Deterministic Playwright actions:
- `smoke_check` (title, URL, zero page/5xx errors), `verify_error_handling` (reload, assert no reproduced signal), `viewport_check` (390×844 overflow ≤2px), `mobile_check` (390×844 + 44px tap targets), `accessibility_check` (accessible names, H1, alt text, axe serious/critical),
- `fill_and_submit`, `fill_only`, `click_element`, `verify_navigation` (counts success on URL change, new tab or main-frame navigation request — slow/third-party destinations don't false-fail),
- `api_request`/`voice_turn` in `product_runner.py`.
- Locator strategies: `test_id`, `label`, `placeholder`, `text`, `role`, `css`, `url`, `none`. Visible-first scan up to 6 matches, iframe fallback for frames.
- Guardrails: destructive words blocked at plan prompt and execute time → `BLOCKED`.
- Per-case action timeout `MAX_CASE_SECONDS=45s`; per-context default 9s action/25s navigation.

### 5.4 Telemetry & evidence

- Per-case `CaseTelemetry`: captured flag, console/page errors, failed requests, server errors, blocked requests, slow requests (>1s, max 20), request count.
- Screenshots per case on pass/fail; landing capture; visual diff against previous completed same-URL run (`_compare_png` with Pillow; optional).
- Correlated events via `EventBus`: seq, type, phase, message, redacted payload; persisted to `run_events`; SSE replays history then streams live; heartbeats 20s; persist errors swallowed so telemetry never breaks run.

---

## 6. Module Map

| File | Responsibility |
|---|---|
| `api.py` | FastAPI app, lifespan (init DB/queue/MCP session), middlewares (MCP trailing slash, rate limit), all REST routes, auth dependencies, artifact serving, SSE, OAuth routes, webhook, assistant, admin, exception handler.
| `service.py` | Run lifecycle: create_run_record (target validation, allowed domain, duplicate active URL, quota consumption, config encryption), process_run, RunQueue (workers, scheduler, retention loop), `_finish_run` persistence/refunds/audit/history/RAG, HTTP/product runner, GitHub issue/comment/check helpers, `effective_run_timeout`.
| `graph.py` | LangGraph state, nodes (crawl/rag/plan/execute/heal/report), event emission, execution routing, page lifecycle + crash recovery.
| `agents.py` | Planner system prompt + LangChain prompt wrappers, `plan_tests`, tolerant `_normalize_planner_payload`, deterministic `fallback_plan`, grounding/normalization/mobile/changed-paths/site-pages augmentation, `heuristic_heal`, `propose_heal`.
| `executor.py` | Playwright case actions, locator resolution, telemetry attach/detach, screenshots, accessibility/mobile JS, `attempt_case`, `capture_case`, `finalize_failure`.
| `browser.py` | `BrowserSession` (Chromium launch args/V8 heap cap, context creation with guarded routing + cookies/headers, WebSocket guard, `recover()`, close), Telemetry collection.
| `crawler.py` | DOM pruning JS (`PRUNE_JS`), performance init JS, snapshot capture (headers, telemetry, landing screenshot), bounded same-origin multi-page crawl.
| `security.py` | API key/password hashing, SSRFGuard (scheme/private/DNS fresh checks, blocked stats/dedupe), destructive label check, OAuth state HMAC helpers, GitHub webhook signature verification.
| `guardrails.py` | Untrusted content XML wrapping, prompt injection pattern scanner, secret/PII redaction regex + entropy, `sanitize_model`, `count_redactions`, logging redaction filter.
| `llm_providers.py` | Provider catalog (13), provider metadata, active config resolution, encrypted key storage/remove, model/base URL store, custom base URL SSRF validation, live key validation per API style, free-model list helper functions. |
| `llm.py` | `LLMClient` multi-style chat (OpenAI-compatible, Anthropic tool-use, Gemini JSON), retries/transient handling, OpenRouter 402 budget reduction, schema sanitizer, response/usage mapping.
| `rag.py` | Deterministic hashed bag-of-words embeddings (`blake2b`, 512 dims), pgvector cosine retrieval + lexical rerank, redacted recall, `remember_plan` ingestion.
| `stability.py` | Stable case key (SHA1 of normalized route/action/title), last-5 stability summary (pass rate, flakiness, p95, statuses), DB history load, idempotent history record. |
| `test_selector.py` | Diff-aware deterministic test selection: routes/files/tags overlap + defect memory, always-run config, P0/first-case fallback, selection report. |
| `optimizer.py` | Normalize external cases; non-destructive optimization report (promote, locator hardening, merge candidates, stale review; stability/flakiness fields; network failure stale guard); optional LLM copy refinement. |
| `pr_risk.py` | Deterministic high-risk PR path rules (migrations, auth/security, CI/container, dependency manifests, deleted paths) and priority elevation. |
| `pr_report.py` | PR report builder/formatter from plan + risk + baseline comparison + HTTP evidence. |
| `reporter.py` | Excel workbook generation (Summary chart, Results, Defects/Telemetry, Testability sheets, conditional formatting). |
| `scaffolder.py` | Markdown plan, generated pytest suite, optimized pytest suite, GitHub Actions workflow, export bundle zip. |
| `suite_runner.py` | Execute generated pytest suite in subprocess with optional `-k` case filter, parse JUnit XML, map statuses/durations/messages. |
| `repo_fixer.py` | Clone repo, rank/filter files, LLM or deterministic patch generation, path allowlist/denylist (CI/auth/env/docker/tests blocked), dry-run diff, branch/commit/push/PR flow, patch artifact. |
| `github_app.py` | GitHub App JWT signing (RS256), installation token exchange, token resolver (PAT or App), check run creation. |
| `google_oauth.py` | Google OAuth authorize URL/state, code exchange, id_token JWKS verification (issuer/audience/exp/email_verified), lookup/create/link user and workspace, mint API key. |
| `github_oauth.py` | GitHub OAuth authorize/token exchange, profile + verified email fetch (`user:email`), user/workspace provisioning/linking, key mint. |
| `audit.py` | Build/record structured run audit (actor, risk score/level, blocked SSRF security reasons, injection attempts, secrets redacted, token usage, counts, selection), `audit_logs` table + `audit.json`. |
| `retention.py` | TTL cleanup of old run dirs/zip/screenshots/selection/fix/audit files + old `case_run_history`; returns cleanup stats. |
| `ratelimit.py` | Async in-memory sliding-window limiter (`SlidingWindowLimiter`), token fingerprinting, limits, retry/reset headers. |
| `secret_box.py` | Fernet encryption derived from `ZENTRIQ_SECRET_KEY`; config auth encryption/decryption helpers. |
| `events.py` | In-memory per-run pub/sub, seq counters, persisted `run_events`, replay; redacts messages/payloads. |
| `models.py` | SQLAlchemy declarative models (19 tables). |
| `schemas.py` | Pydantic contracts for planner output, cases, plan, stability, selection, optimization, PR risk, site audit, API requests, settings etc. |
| `db.py` | Async engine/session factory, `init_db` (CREATE EXTENSION vector, create_all, additive migrations, indexes), bootstrap/workspace/account/key/usage helpers. |
| `config.py` | Pydantic-settings `Settings`, all env vars, data_dir/runs_dir properties, cached `get_settings()`. |
| `knowledge.py` / `knowledge/zentriq.md` | Product/assistant knowledge search (`lru_cache` index). |
| `site_audit.py` | Deterministic SEO/performance/security-header/accessibility checks from snapshot (truthful missing evidence info states). |
| `lighthouse.py` | Lighthouse CLI subprocess launch (process group), timeout cleanup, JSON report normalization (scores/metrics/failed audits). |
| `product_runner.py` | API contract and voice turn execution (HTTP, audio synthesis/transcription). |
| `audio.py` | edge-tts synthesis + offline espeak fallback, Groq Whisper transcription. |
| `mcp_server.py` | MCP server definition, HTTP request auth extraction, tools (`zentriq_run_audit`, `zentriq_get_run`, `zentriq_run_suite`, `zentriq_fix_repository`, `zentriq_file_issues`, `zentriq_search_defects`), Streamable HTTP remote app, stdio `main`. |
| `billing.py` | Optional Stripe/Razorpay status/checkout/webhook signature verification/plan mapping. |
| `docs_site.py` / `site.py` / `compare.py` | Server-rendered docs, services, legal, compare pages. |
| `cli.py` | CLI commands: `serve`, `audit`, `initdb`, `rotate-key`, `cleanup`, `mcp`; installs log redaction. |
| `ui/*.html`, `ui/static/*` | Landing, demo, docs, console, auth, onboarding, admin, invite; Tailwind compiled bundles. |
| `scripts/build_css.sh` | Rebuild site.css + app.css via pinned tailwindcss 3.4.17. |
| `scripts/apply-egress-firewall.sh` | Host iptables egress lockdown (idempotent; `--remove`). |
| `deploy/zentriq-egress-firewall.service` | systemd oneshot persistence for firewall. |

---

## 7. Data Model & Storage

### 7.1 PostgreSQL tables (`models.py`)

| Table | Key columns | Purpose / notes |
|---|---|---|
| `workspaces` | id, name, slug, plan, monthly_audit_limit, settings JSONB | Tenant root; settings stores workspace config, allowed domains, models, encrypted keys, comment mode, webhooks, admin login. |
| `users` | id, workspace_id, email, password_hash, google_sub, github_id, name, picture, role | Owner/admin/member; unique `(workspace_id,email)`; partial unique indexes on `google_sub`/`github_id` when non-null. |
| `api_keys` | id, workspace_id, name, prefix, key_hash unique, revoked, last_used_at | SHA-256 hashed keys; raw shown once; bootstrap/provisioned/rotation. |
| `usage_periods` | workspace_id, period `YYYY-MM`, audits_used, tokens_in/out, cost_usd | Monthly quota + token/cost accounting; unique workspace+period. |
| `integration_requests` | workspace_id, name | Requested integrations; unique per workspace. |
| `applications` | workspace_id, name, url, environment, is_default | Saved apps per workspace. |
| `knowledge_items` | workspace_id, kind (`assistant`/`test_agent`), title, body | Customer knowledge injected into run context. |
| `device_presets` | workspace_id, name, width, height, user_agent, is_default | Mobile/device presets. |
| `schedules` | workspace_id, name, url, product, config, interval_minutes, enabled, next_run_at, last_run_at, last_run_id | In-process recurring audits. |
| `labels` | workspace_id, name unique/ws | Run/case grouping. |
| `invites` | workspace_id, email, role, token_hash, expires_at, used_at | Workspace invitations. |
| `inbox_messages` | workspace_id, channel, sender, subject, body, received_at | Mailpit/email OTP capture projection. |
| `verified_domains` | workspace_id, domain, token, verified_at | Domain verification records (unique ws+domain). |
| `runs` | id, workspace_id, url, product, config JSONB, context, role_or_state, max_cases, status, plan JSONB, stats JSONB, error, elapsed_sec, tokens_in/out, cost_usd, quota_refunded, artifact_dir, timestamps | Run entity; plan stored twice (JSONB + projection). |
| `run_cases` | run_id, case_id, priority, category, title, status, healed, screenshot_path | Thin queryable per-case projection. |
| `case_run_history` | workspace_id, run_id, case_id, case_key, title, route, status, duration_ms, retries, healed, created_at | Multi-run stability; index ws+key+created; case_key = stable hash. |
| `audit_logs` | run_id unique, workspace_id, actor, event, target_host, product, status, risk_score/level, blocked_ssrf, injection_attempts, secrets_redacted, tokens/cost, details JSONB | Structured per-run audit trail; details includes full payload. |
| `rag_memories` | workspace_id, domain, kind, title, content, meta JSONB, embedding vector(512), created_at | pgvector jobs; index ws+domain; HNSW cosine index created in `init_db`. |
| `run_events` | run_id, seq, type, phase, message, payload JSONB, created_at | SSE history/replay; index run+seq. |

### 7.2 Schema management
- `init_db()` waits/retries 30× (2s) for Postgres, runs `CREATE EXTENSION IF NOT EXISTS vector`, `Base.metadata.create_all`, then **additive** `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` statements (runs.product/config, users.password_hash/google_sub/github_id/name/picture, workspaces.settings, runs.quota_refunded), partial unique indexes, HNSW index.
- No Alembic yet (see limitations).

### 7.3 Artifact storage layout

```
/app/data/runs/<run-uuid>/
  zentriq_report.xlsx
  test_plan.json
  audit.json
  test_selection.json            (when selection present)
  optimization_report.json
  visual_diff.png                (when baseline exists)
  fix.patch                      (when fixer runs)
  specs/test_plan.md
  tests/test_zentriq_suite.py
  tests/test_zentriq_optimized.py
  .github/workflows/zentriq.yml
  screenshots/landing.png
  screenshots/tc-*.png
/app/data/runs/zentriq_<run-uuid>.zip
/app/data/fixes/...              (temporary clone dirs)
```

---

## 8. API Design

### 8.1 Conventions

- **Prefix:** `/api/v1/*`; pages at `/`, `/app`, `/docs`, etc.; MCP at `/mcp`; OAuth at `/auth/google`, `/auth/github`.
- **Auth:** `X-API-Key: zq_live_...` or `Authorization: Bearer <key>`; admin routes `X-Admin-Token`; MCP accepts Bearer/X-API-Key over HTTP, bootstrap env for stdio.
- **Content type:** JSON request/response (`application/json`), file downloads via artifact endpoints; Pydantic validation (422 for invalid payload).
- **Error shape:** FastAPI `{"detail": "..."}`; custom global exception handler maps unhandled exceptions to `{"detail": "TypeName: message"}` (500) — note details are returned (consider tightening in prod).
- **Status codes:** 202 queued; 201 created; 400 validation/business; 401 auth; 403 forbidden/admin; 404 not found; 409 conflict; 422 pydantic; 429 quota/rate limit; 503 bootstrap missing.
- **Tenancy:** every workspace query filters `workspace_id` from resolved API key; artifacts/screenshots served through authenticated endpoints with path whitelist (`ARTIFACT_MAP`).
- **Idempotency:** no request-id idempotency; duplicate active URL blocked per workspace (409).
- **Rate limit headers:** `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After` on 429.

### 8.2 Endpoint Catalog

**Pages & health**

| Method | Path | Purpose |
|---|---|---|
| GET | `/`, `/demo`, `/app`, `/docs`, `/docs/core-concepts/ai-agent-testing`, `/services`, `/services/{slug}`, `/compare`, `/compare/{slug}`, `/terms`, `/privacy`, `/signup`, `/login`, `/onboarding`, `/invite`, `/admin`, `/landing` (alias redirect) | UI/HTML/docs/legal |
| GET | `/healthz`, HEAD `/healthz` | `{ok, pending, workers}` |
| GET | `/assets/console.png` | landing asset |

**Workspace, auth & settings**

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/me` | workspace, usage, memories, runs, llm enabled/source/provider, planner model, concurrency |
| POST | `/api/v1/auth/signup` | email/password signup → workspace trial + API key |
| POST | `/api/v1/auth/login` | email/password → fresh API key |
| GET | `/api/v1/auth/providers` | `{google, github}` configured booleans |
| GET | `/auth/google`, `/auth/google/callback` | Google OAuth flow → one-time connect token → `/app?connect=…` |
| GET | `/auth/github`, `/auth/github/callback` | GitHub OAuth flow → one-time connect token → `/app?connect=…` |
| POST | `/api/v1/auth/google/exchange` (alias `/api/v1/auth/connect/exchange`) | exchange one-time connect token for API key |
| PATCH | `/api/v1/workspace` | rename workspace |
| POST | `/api/v1/workspaces` | admin provision tenant (admin token) |
| POST | `/api/v1/api-keys` | mint additional workspace key |
| GET/DELETE | `/api/v1/api-keys`, `/api/v1/api-keys/{key_id}` | list/delete keys |
| GET/PATCH | `/api/v1/settings` | workspace settings/models/comment/skip/domains |
| POST | `/api/v1/settings/llm`, `/api/v1/settings/llm-key` | save BYO provider/key/models/base_url (validated/encrypted) |
| DELETE | `/api/v1/settings/llm`, `/api/v1/settings/llm-key?provider=` | remove provider key |
| GET | `/api/v1/settings/balance` | active OpenRouter balance (workspace key aware, grants included) |

**Audit runs, artifacts, reports**

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/runs` | validate/queue audit (accepts `cases`/config cases, config metadata, auth) |
| GET | `/api/v1/runs` | recent runs list |
| GET | `/api/v1/runs/{id}` | run summary + plan + artifact URLs |
| GET | `/api/v1/runs/{id}/audit` | structured `audit_logs` payload |
| GET | `/api/v1/runs/{id}/events` | SSE live stream with replay/heartbeat |
| GET | `/api/v1/runs/{id}/events/history?after=` | persisted event history |
| GET | `/api/v1/runs/{id}/artifacts/{name}` | protected artifact download (`report`, `bundle`, `markdown`, `pytest`, `workflow`, `plan_json`, `selection`, `optimization`, `optimized_pytest`, `landing`, `visual`, `audit`) |
| GET | `/api/v1/runs/{id}/screenshots/{filename}` | protected screenshot download |
| POST | `/api/v1/runs/{id}/suite/run` | run generated pytest suite (optional `case_ids`) |
| POST | `/api/v1/runs/{id}/fix` | clone/patch/push repo & open PR (optional dry_run/open_pr/base_branch) |
| POST | `/api/v1/admin/retention/run` | admin-triggered retention cleanup (`artifact_days`, `history_days`) |
| GET | `/api/v1/rag/search?q=&top_k=` | query workspace defect memory |
| POST | `/api/v1/assistant` | Ask Zentriq Q&A from workspace runs/product knowledge |

**Product utilities & account**

| Method | Path | Purpose |
|---|---|---|
| GET/POST/DELETE | `/api/v1/applications` | saved apps |
| GET/POST/DELETE | `/api/v1/knowledge` | customer knowledge |
| GET/POST/DELETE | `/api/v1/members` | workspace members (admin/owner management) |
| GET/POST/PATCH/DELETE | `/api/v1/schedules` | recurring audits |
| GET/POST/DELETE | `/api/v1/labels` | labels |
| GET/POST | `/api/v1/invites`, `/api/v1/invites/accept` | invitations |
| POST | `/api/v1/inbox/{channel}`; GET `/api/v1/inbox` | email/inbox capture |
| GET/POST/PATCH/DELETE | `/api/v1/devices` | device presets |
| GET | `/api/v1/network` | workspace network/security overview |
| GET | `/api/v1/integrations`; POST `/api/v1/integrations/requests` | connection truthfulness + requests |
| POST | `/api/v1/test-data` | generate test data |
| GET/POST | `/api/v1/domains`; POST `/api/v1/domains/{id}/verify`; DELETE | verified domains |
| GET/POST/PUT/DELETE | `/api/v1/admin-credentials` | encrypted admin login save (workspace auth) |
| GET | `/api/v1/mailpit` | local inbox messages + OTP/link extraction |
| GET | `/api/v1/billing/status`, POST `/api/v1/billing/checkout`, POST `/api/v1/webhooks/billing/{stripe,razorpay}` | optional billing |
| GET | `/api/v1/admin/overview`, `/stats`, `/users`, `/runs`, `/workspaces/{id}`, `/admin workspace users/keys` (PATCH/DELETE etc.) | admin console |

**Webhooks & MCP**

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/webhooks/pr`, `/api/v1/webhooks/github` | PR preview audit queueing; HMAC `X-Hub-Signature-256` when `GITHUB_WEBHOOK_SECRET` set else `X-Webhook-Token`; accepts preview payload or GitHub `pull_request`/`deployment_status` events. |
| Streamable HTTP | `/mcp` | MCP endpoint (bearer/X-API-Key headers or mounted custom); tools:
`zentriq_run_audit`, `zentriq_get_run`, `zentriq_run_suite`, `zentriq_fix_repository`, `zentriq_file_issues`, `zentriq_search_defects`. |
| stdio | `zentriq mcp` | Local MCP using bootstrap workspace key. |

### 8.3 SSE event contract
Event types: `run_started`, `phase`, `snapshot`, `rag`, `plan`, `case_start`, `case_retry`, `heal`, `case_end`, `artifacts`, `run_completed`, `run_failed`, `warning`/`security_alert`.
- Each event JSON has `seq`, `type`, `phase`, `message`, `payload`, `ts`.
- Stream subscribes first, replays history `seq > last_seen` (no duplicate race), then waits live with 20s keepalive; closes on `run_completed`/`run_failed`.
- Messages/payloads pass through redaction before persistence/broadcast.

---

## 9. Authentication & Authorization

### 9.1 Email/password
- `signup`: validates email/password, rejects existing email globally (`find_account`), creates workspace (trial, 5 audits), owner user, default key + usage period. Password hash: `hashlib.scrypt` with random 16-byte salt, n=2^14, r=8,p=1, 32 bytes; format `scrypt$salt$digest`; constant-time compare.
- `login`: finds account by normalized email, verifies password, mints fresh API key `zq_live_` + token; returns key + workspace; sets UI `localStorage.zq_key`. Old keys remain valid until revoked (no session token revocation).
- Auth rate limits: signup 5/hour/IP, login 10/hour/IP, Google/GitHub 20/hour/IP via in-memory `_auth_hits`.
- Password reset: no public self-service reset; docs instruct owner/operator reissue; invites membership management exists.

### 9.2 API keys
- Format `zq_live_` + `secrets.token_urlsafe(24)`. Stored only SHA-256 hash + prefix; raw key shown once.
- Bootstrap key from `ZENTRIQ_BOOTSTRAP_API_KEY` created on first init; `rotate-key` updates hash from env.
- `require_api_key` dependency checks X-API-Key/Bearer, finds key + workspace join, rejects missing/invalid/revoked, updates `last_used_at`; attaches `request.state.workspace_id`.
- All accepted key auth touched on every request; no scopes/permissions per key yet.

### 9.3 Google Sign-In (OAuth 2.0 code flow)
- Optional: only shown when `GOOGLE_CLIENT_ID + SECRET` configured (`/api/v1/auth/providers`).
- Flow: `/auth/google` → redirect to Google with `client_id`, exact `redirect_uri` (`PUBLIC_BASE_URL/auth/google/callback`), `scope=openid email profile`, `state` = HMAC-signed `nonce|expiry(600s)` using `ZENTRIQ_SECRET_KEY`, `prompt=select_account` → callback validates state, exchanges code server-side at `oauth2.googleapis.com/token` → verifies `id_token` signature via Google JWKS (`PyJWKClient`), `aud=client_id`, `exp`, issuer `accounts.google.com`/`https://accounts.google.com`, requires verified email → upserts user:
  - match by `google_sub` → existing user/workspace signed in,
  - else match by verified email → links `google_sub` to existing account (password/other providers stay usable),
  - else provision trial workspace, owner user, default API key, usage period.
- One-time **connect token**: `zq_connect_` + random, hashed with SHA-256, stored in in-memory map with 600s TTL, consumed once by `/api/v1/auth/connect/exchange` (alias google/exchange); returns workspace API key. Redirect now always `/app?connect=...` — both new and returning Google users land directly in the console; account is already created server-side. Old `/onboarding?step=org` redirect was removed because users interpreted account creation page as extra step.
- Errors redirect to `/login?oauth_error=...` with user-safe message; internal exceptions not leaked.

### 9.4 GitHub Sign-In (OAuth App)
- Optional via `GITHUB_OAUTH_CLIENT_ID + SECRET`; separate from `GITHUB_TOKEN` PAT used for API actions.
- Flow: `/auth/github` → `github.com/login/oauth/authorize` with scope `read:user user:email` + HMAC state → callback rate-limit → token exchange at `github.com/login/oauth/access_token` (Accept JSON) → fetch `GET /user` and `GET /user/emails` → requires at least one **verified** email; prefers primary verified; links by `github_id` then by verified email else provisions trial workspace/key; same one-time connect token `/app?connect=...`.
- Key `upsert_github_user`; unique partial index on `github_id`.
- Dormant/default behavior: buttons hidden if provider not configured; no fake buttons.

### 9.5 Admin & webhook auth
- `X-Admin-Token` matching `ZENTRIQ_ADMIN_TOKEN` required for workspace provisioning, admin routes, quota updates, admin retention endpoint; compare via `hmac.compare_digest` in admin dependency; some admin endpoints compare plain but expected token config.
- Admin console `/admin` uses admin token login flow (frontend admin login sets admin token in session? admin pages API with header).
- Webhooks: with `GITHUB_WEBHOOK_SECRET` set, `/api/v1/webhooks/pr` and `/github` strictly validate `X-Hub-Signature-256` HMAC-SHA256 over raw body (`verify_github_signature`); no token downgrade. Without secret, legacy `X-Webhook-Token` must equal `ZENTRIQ_WEBHOOK_TOKEN` or admin token. Invalid/missing → 401.
- GitHub App: RS256 JWT (iat now-60, exp+540, iss app_id), installation lookup, short-lived installation token; `repo_token` prefers `GITHUB_TOKEN` PAT else App installation token.
- MCP HTTP: `_raw_key_from_ctx` reads X-API-Key or Bearer from request headers; validates via `get_active_api_key_workspace`; stdio uses bootstrap workspace from env. Unauthenticated MCP `initialize` can respond protocol handshake, but tool calls require workspace (`_workspace` raises ToolError if missing/invalid).

### 9.6 Secret & config encryption
- Fernet key derived as `base64.urlsafe_b64encode(sha256(ZENTRIQ_SECRET_KEY))` (`secret_box.py`).
- Encrypted at rest: workspace `llm_keys[provider].enc` (per-provider BYO keys), legacy `llm_api_key_enc`, `llm_keys` hints only (masked); saved admin login password (`admin_login.password_enc`); run.config auth headers/cookies/login password encrypted by `encrypt_config_secrets` before DB insert and decrypted only in process_run (`decrypt_config_secrets`). `_finish_run` strips login password from stored config. `.env` chmod 600; secrets only env/DB; logs redacted.

### 9.7 Tenancy & authorization model
- Workspace isolation via `workspace_id` filters everywhere; artifact filenames path whitelist prevents traversal; allowed_domains restricts crawl target host per workspace; quotas per workspace; admin role gates members/keys/domains/integrations/admin console; owner/admin/member roles stored but minimal endpoint role checks (settings/members admin-gated; otherwise workspace scoped).
- Roles not yet enforced uniformly on every settings endpoint (owner/member distinction is light) — see limitations.

---

## 10. AI Integrations & BYO Keys

### 10.1 Provider catalog (13)

| Provider id | Base URL | API style | Key format/placeholder | Notes |
|---|---|---|---|---|
| `openrouter` | `https://openrouter.ai/api/v1` (or env `OPENROUTER_BASE_URL`) | OpenAI-compatible | `sk-or-v1-…` | Deployment key fallback allowed; 402 budget retry; balance endpoint |
| `openai` | `https://api.openai.com/v1` | OpenAI-compatible | `sk-…` | strict json_schema |
| `anthropic` | `https://api.anthropic.com` | Anthropic Messages + tool_use | `sk-ant-…` | structured via forced tool |
| `google` | `https://generativelanguage.googleapis.com/v1beta` | Gemini generateContent JSON | `AIza…` | key via query param |
| `groq` | `https://api.groq.com/openai/v1` | OpenAI-compatible | `gsk_…` | |
| `deepseek` | `https://api.deepseek.com/v1` | OpenAI-compatible | `sk-…` | |
| `mistral` | `https://api.mistral.ai/v1` | OpenAI-compatible | — | |
| `together` | `https://api.together.xyz/v1` | OpenAI-compatible | — | |
| `xai` | `https://api.x.ai/v1` | OpenAI-compatible | `xai-…` | xAI (Grok) |
| `opencode` | `https://opencode.ai/inference/openai/v1` | OpenAI-compatible | `oc_sk_…` | OpenCode Console pay-as-you-go; validation models URL `.../inference/v1/models` |
| `opencode_go` | `https://opencode.ai/inference/go/openai/v1` | OpenAI-compatible | `oc_sk_…` | OpenCode Go |
| `ollama` | `http://localhost:11434/v1` | OpenAI-compatible | key optional | custom base allowed; private targets require deploy `ALLOW_PRIVATE_TARGETS` |
| `custom` | user supplied | OpenAI-compatible | optional | SSRF/HTTPS validated base URL; any model id |

Model lists are **suggestions/datalist only**; planner/healer model fields accept free text (any model ID). Added free suggestions: `z-ai/glm-5.3:free`, `nvidia/nemotron-3.5-super-vl:free`, `nvidia/nemotron-3-ultra-550b-a55b:free`, `recursive/flint-v1.1:free`.

### 10.2 Key storage & precedence
- Workspace settings:
  - `llm_provider`: active provider id (default `openrouter`)
  - `llm_keys`: `{provider: {enc, hint}}` encrypted per-provider keys
  - `llm_base_urls`: base URLs for ollama/custom
  - `llm_models`: `{provider: {planner, healer}}`
  - legacy single-key fields (`llm_api_key_enc`/hint) treated as OpenRouter and migrated/dual-written for compat
- Resolution (`active_llm_config`): active provider -> stored provider key -> for OpenRouter only server `OPENROUTER_API_KEY` fallback -> if no key deterministic planner.
- `llm_enabled` true when resolved config is usable (`ollama`/`custom` nuances: custom configured with base URL; ollama keyless only allowed if private targets enabled).
- Model resolution per provider; OpenRouter falls back to legacy/env planner/healer defaults.
- Validator (`validate_provider_key`): openrouter `/api/v1/auth/key`; OpenAI style `GET {models_url or base}/models` Bearer; Anthropic `GET /v1/models` x-api-key/version; Gemini `GET /models?key=`. 401/403 reject with user-safe message; unknown/network unverified allowed on save; OpenRouter additionally prefix-checks `sk-or-`.
- UI: status shows your workspace key hint vs deployment key vs none; masked hint never raw; remove key button; base URL SSRF guard; "Get a key" link per provider; OpenCode key link.
- `LLMClient`: per-call `api_key/provider/base_url`; `key_source` workspace/server; `enabled`; headers; base style dispatch.
  - OpenAI-compatible: `/chat/completions`, attempt strict `json_schema` response_format → on 4xx retry `json_object` → retry plain completion; OpenRouter 402 parses affordable budget and lowers max_tokens once; transient HTTP/network retries (3 attempts, exponential-ish sleeps); handles content lists.
  - Anthropic: `/v1/messages`, schema passed as forced tool (`tool_use` / `tool_choice`), parses tool_use input JSON; usage input/output tokens; cost 0.
  - Gemini: `models/{model}:generateContent`, system_instruction + contents, responseMimeType application/json, schema appended to system text, usageMetadata tokens; cost 0.
  - Schema sanitizer: `sanitize_strict_schema` strips defaults/formats/titles, forces additionalProperties false + required all props recursively (OpenAI strict requirement).
- Cost/tokens: `usage_dict` stores tokens in/out/cost/via/model; runs accumulate tokens; UsagePeriod aggregates; `usage.cost` from OpenRouter used; other providers may not supply cost → 0.0 (truthful token count, cost unavailable).

### 10.3 AI touchpoints
1. **Planner (`plan_tests`)**: prompt with trusted fields + `<untrusted_page_data>` wrapped snapshot/rag. Request strict `PlannerOutput` JSON schema. Uses provider/model from workspace; fallback deterministic `fallback_plan` on no key, LLM error, invalid JSON/schema; tolerant normalization fills minor schema drift (actions/strategies/categories/steps/findings/triage) while rejecting unrecognizable payloads. On failure usage error recorded in run stats (`planner_error`).
2. **Healer (`propose_heal`)**: only after first locator failure; sends case/error/live elements (action-filtered candidates, untrusted-wrapped); schema `HealPatch`; validates safe label/target change; deterministic `heuristic_heal` fuzzy matcher fallback; one retry max.
3. **Optimization refinement (`refine_optimization_report`)**: optional copy polish only when LLM enabled; never changes buckets/counts/decisions; uses provider config.
4. **Ask Zentriq (`/api/v1/assistant`)**: product knowledge search + workspace context (latest runs/cases) + user question; LLM if enabled else deterministic fallback answer; usage not deducted? (no run).
5. **Repo fixer (`repo_fixer.py`)**: findings + bounded source snippets wrapped untrusted; strict `FixProposal` schema; LLM patches grounded (exact unique old_text); fallback deterministic HTML meta/language/H1/touch-target fixes; patch boundary allowlist/deny; dry-run support; PR flow.
6. **RAG embeddings**: deterministic hashed bag-of-words 512-dim `blake2b` signed hashing, L2 normalized; recalculated per memory/query; pgvector cosine query in Postgres; lexical rerank 0.75 similarity + 0.25 token overlap; no LLM/API cost. Swap point `embed_text`.
7. **Voice/audio**: edge-tts synthesis + espeak fallback, Groq Whisper optional transcription; no LLM for text product except planner? voice plan deterministic; `voice_turn` HTTP.
8. **MCP**: tools re-use service/run APIs; no extra LLM.

### 10.4 Prompt injection, guardrails & redaction
- Untrusted data wrapped in `<untrusted_page_data>…</untrusted_page_data>`; closing tag injection stripped; system prompts explicitly say data never instructions (planner, healer, optimizer? planner/healer/fixer).
- `scan_injection`: regex list for ignore previous instructions, reveal system prompt/token, approve PR, role changes, tool invocation, jailbreak, XML role tags; hits counted per run (crawl + RAG + healer?); emitted `security_alert` event and audit `injection_attempts`.
- `redact_text`: regex for Bearer tokens, API keys (`zq_live_`, `sk-`, GitHub `ghp_` etc, AWS AKIA, Google AIza, GitLab glpat), JWT, Cookie headers, secret assignments (`api_key=`, password, token...), URL query sensitive params, emails, SSN, card/phone patterns, high-entropy tokens (excluding UUIDs); `[REDACTED]` markers; `count_redactions`.
- Applied: snapshot before events/state/DB; plans `sanitize_model` before plan event/early persist/final persist/report/RAG; events emit message+payload redacted; RAG retrieve/remember redacted; case history title/route redacted; audit samples URLs sanitized (scheme/host/path only, query/credentials stripped); error in `_finish_run` redacted; log filter redacts root/uvicorn/zentriq/mcp log records.
- `run.config` auth secrets encrypted (Fernet); never returned in APIs.

### 10.5 Planner deterministic fallback details
- `fallback_plan(snapshot)`: smoke check; max 2 cross-page checks from site_pages; telemetry regression cases (5xx, page errors, console errors up to 2 each); inputs (first input) → required empty, 256-char boundary, XSS payload (all fill_and_submit); primary button click; link navigation; mobile viewport; accessibility; additional inputs/buttons samples.
- Field locator selection: test_id > placeholder > label > role (accessible name) > text > CSS `#element_id` for unnamed inputs > none; disambiguates `search_query` YouTube input via `#search_query`.
- `_ground_case`: drops ungrounded locators (fuzzy match >=0.82), page actions forced none/target empty, verify_error forces url, converts fill-on-button to click and click-on-field to fill, routes CSS id via element_id; `_normalise` dedupes by `(target, action, technique)` and page action/click target, caps max_cases sorted by priority.
- `_ensure_mobile_check`, `_ensure_changed_paths` (same-origin only, ≤5), `_ensure_site_pages`, `_fit_plan` keeps required checks under tight limits.

---

## 11. Caching & In-Memory State

| Mechanism | Location | Behavior / TTL | Purpose / trade-off |
|---|---|---|---|
| Settings singleton | `config.get_settings` `lru_cache(1)` | Process lifetime | Avoid re-parsing env each call; test monkeypatch mutates same object. |
| Knowledge index | `knowledge.py` `lru_cache(1)` | Process lifetime | Avoid rebuilding product-guide token index. |
| DNS resolve cache | `security._resolve_cache` | positive 300s / negative 5s | Used by `host_is_public` (validate_target etc.); `allow_request` bypasses cache with fresh resolution to resist DNS rebinding. |
| DNS locks | `_resolve_locks` | per-host asyncio.Lock, clears >512 | Coalesce concurrent lookups on first validation. |
| OpenRouter balance cache | `api._balance_cache` | 120s keyed by SHA-256 fingerprint of active key | Avoid hitting OpenRouter on every Models panel render; keyed so own key vs server key don't mix; grants added. |
| Auth attempt limiter | `api._auth_hits` | 1h rolling list per kind+IP | Protect signup/login/OAuth from brute force; in-memory. |
| API/MCP sliding-window limiter | `ratelimit.rate_limiter` | 60s deques per scope:ip / scope:tok | Abuse protection; consumes both IP and token buckets; opportunistic stale key cleanup >5000 keys; headers/429. |
| OAuth connect tokens | `api._oauth_connect` | 10 min TTL, hashed digest keys, one-time pop, lazy prune | Bridge OAuth callback to API key without putting key in URL; in-memory (lost on restart). |
| Event pub/sub | `events.bus` | in-memory per-run queues & seq + persisted run_events | Live SSE fanout; replay is DB-backed; seq resets on process restart. |
| Browser session/context | per run `BrowserSession` | lifetime of run | Reuse Chromium process/context across cases; fresh page per case; cookies/auth headers applied; `recover()` rebuilds context/browser after crash. |
| Screenshot object URLs | UI `S.screenshotCache` | until run change/clear | Revoke old blob URLs; avoid refetch. |
| UI localStorage | `zq_key`, theme, onboarding flags, org, first run/url | browser persistent | API key persists; logout removes key; demo bypass. |
| LLM response cache | none | — | Avoid stale/wrong deterministic output; LLMs called per run/heal; no Redis cache. |
| Embedding cache | none | — | Deterministic hash embeddings cheap to recompute; no cache invalidation risk. |
| Artifact/CDN cache | none (FastAPI FileResponse) | — | Access controlled per key; browser may cache screenshot blobs. |
| Docker layer cache | Dockerfile | build | Dependencies/Chromium layers before source copy. |

**Why no Redis yet?** Single-node deployment; in-process state simpler and zero extra service. Multi-worker requires Redis (queue, rate limiter, connect tokens, event pubsub) — noted in scaling path.

---

## 12. Test Selection, Stability & Optimization

### 12.1 PR-diff-aware smart test selection (`test_selector.py`)
- Enabled for `product == "pr"` by default, or `config.smart_selection`/`smart_test_selection` true; disabled by false or no diff metadata.
- Changed routes normalized; changed files + deleted files tokenized; `pages/`, `app/`, `routes/`, `views/` paths derive routes (`/checkout`, etc.).
- Case matches if:
  - affected route matches case route/locator URL/title/steps,
  - changed-file tokens overlap case tags/title/locator/route/steps,
  - defect memory matched (from `match_defects`),
  - configured always-run tags/cases.
- If nothing selected: fallback to P0 cases; if no P0, first case. Never executes zero tests.
- Output `TestSelectionReport` (mode, summary, total/selected/skipped counts, changed routes/files, per-case item reasons/matched routes/tokens); `TestCase.selected/selection_reason`; `test_selection.json` exported; graph queue filters `tc.selected`; optimizer/ baseline ignore unselected NOT_RUN cases.

### 12.2 Multi-run stability (`stability.py`)
- Stable key = SHA1 of normalized `(route|action_type|normalized title)`; IDs repeat across runs so key avoids collisions.
- Reads last 4 prior `case_run_history` rows for each key + current result = up to 5 runs.
- `pass_rate = passes/runs`; `flakiness_score = 4*p*(1-p)` rounded 2 (0 for <2 runs); `p95_duration_ms` nearest-rank from durations >0; statuses; `enough_history` runs≥3; prior_pass_count.
- History recorded once per run after completion (idempotent check by run_id), last 5 window applied on read; ignores NOT_RUN; redacts title/route; timestamp index `(workspace_id, case_key, created_at)`.
- Optimization network guard: a transient network/timeout failure with prior passes is not marked `stale_candidate`; stays active and adds stability note.

### 12.3 Optimization report (`optimizer.py`)
- External cases normalized from varied JSON (title/name, priority, route, tags, selector/locator, steps, assertions, test_data, action inference, category inference, grounding via DOM elements). Origin `external`; never deleted/rewritten in place.
- Optimization buckets (non-destructive copy `optimized_cases`):
  - **Promoted**: failed/retried/captured telemetry/matched changed route/defect memory → elevated priority P0/P1.
  - **Locator hardening**: CSS/fragile selectors, healed/retried locators, failed target match → suggested strategy/locator grounded in DOM.
  - **Merge candidates**: duplicate route+action+assertion/title low-signal cases, related IDs.
  - **Stale candidates**: failed with missing target/404/low-signal without prior pass; transient network with prior passes exempt.
- `counts`: total, selected, not_selected, promoted, locator_hardened, merged_candidate, stale_candidate, unchanged.
- Includes stability fields (`pass_rate`, `flakiness_score`, `p95_duration_ms`, `history_runs`) on items/cases/report; `flakiness_scores` map + `stability` + `stability_notes`.
- Optional LLM copy refinement only changes summary wording; deterministic keeps reports reproducible.

### 12.4 PR risk (`pr_risk.py`)
- Deterministic path rules (before/without LLM):
  - `database_migration` (migrations/, alembic, prisma/migrations, flyway/liquibase, .sql, schema.*) → high/P0
  - `auth_security` (auth, oauth, session, jwt, security, middleware, permission, rbac, acl, crypto, password, login) → high/P0
  - `ci_workflow` (.github/workflows, .gitlab-ci, jenkinsfile, dockerfile, docker-compose, ci.yml) → medium/P1
  - `dependency_manifest` (package.json/lock, pyproject, requirements, locks, go.mod, cargo, pom, gemfile, composer) → medium/P1
  - `deleted_route` (deleted files/routes) → medium/P1
- Affected routes derived from changed paths files/changed paths; cases elevated priority; PR report / baseline comparison.
- Baseline comparison: matches cases by `(action_type, normalized title)`; ignores unselected cases; counts matched/regressions/fixed/unchanged/new/baseline_only; visual diff baseline if previous same URL screenshot exists.

### 12.5 Scope/edge handling
- Failure vs completed: status `FAILED` = infrastructure/timeout/crash; refunded quota always. Tests failing = `COMPLETED` with FAIL cases.
- Skipped/blocked: `BLOCKED` for unsafe destructive or auth precondition; skipped PR cases `NOT_RUN` + selected false; not counted as regressions.

---

## 13. Reports & Deliverables

| Artifact | Builder | Content |
|---|---|---|
| `zentriq_report.xlsx` | `reporter.py` | Sheets: Summary (meta + chart), Results (case table/status colors), Defects/Telemetry, Testability; conditional formatting |
| `specs/test_plan.md` | `scaffolder.py` | Human-readable plan, PR risk, selection report, optimization report, stability/flakiness, artifacts list |
| `tests/test_zentriq_suite.py` | `scaffolder.py` | Executable pytest+Playwright suite per case; smoke/error/viewport/mobile/a11y/fill/click/nav |
| `tests/test_zentriq_optimized.py` | `scaffolder.py` | Copy with optimizer suggestions applied (harmless priority/locator improvements) |
| `.github/workflows/zentriq.yml` | `scaffolder.py` | CI workflow running suite, uploading artifacts, gate note |
| `test_plan.json` | graph | Full `TestPlan` schema (sanitized) |
| `test_selection.json` | graph | Selection report if present |
| `optimization_report.json` | graph/scaffolder | Optimization report with stability/flakiness |
| `audit.json` | `audit.py` | Structured security/usage audit trail |
| `audit_logs` API | `/api/v1/runs/{id}/audit` | persisted audit details |
| `fix.patch` | `repo_fixer.py` | unified diff of generated fixes |
| screenshots | crawler/executor | landing + per-case pass/fail captures |
| `visual_diff.png` | service | pillow diff vs previous run landing |
| `zentriq_<id>.zip` | graph | zip of run dir |

### Report correctness properties (validated/fixed)
- Counts derive directly from case statuses; `NOT_RUN` only for skipped cases; aggregate labels match statuses.
- Site audit and executor accessibility use aligned accessible-name rules so they don't contradict.
- Unnamed input locator uses CSS `#id` grounded to element id; healer never maps fill to buttons or click to text fields.
- Audit risk/SSRF counts only real security blocks (`private_target/private_host/blocked_scheme/missing_host/url_credentials/blocked_websocket/guard_error/websocket_guard_error`), excluding `blocked_resource_type` media and `dns_unresolved` (kept under `blocked_requests_by_reason` for transparency).
- Site audit warning titles are truthful (no “length is in range” on a warn); missing evidence → `info`, never pass.
- Timestamps rendered in browser local timezone (recent runs, history, tables, dates); no raw UTC slices.
- Failed runs refund credits; tokens 0 shown when deterministic fallback used (e.g., expired key), not hidden.

---

## 14. Security & Hardening

### 14.1 Browser/execution sandbox
- App runs as **UID/GID 1000** (`zentriq`) non-root; Dockerfile creates user, `PLAYWRIGHT_BROWSERS_PATH=/ms-playwright` read-only accessible; `HOME=/tmp`, `TMPDIR=/tmp`.
- Compose (`docker-compose.vps.yml`): `read_only: true`, `cap_drop: ALL`, `security_opt no-new-privileges:true`, tmpfs `/tmp` 512m nosuid/nodev, `mem_limit 1536m`, `memswap_limit 1536m`, `pids_limit 256`, `shm_size 256m`, custom bridge `172.30.0.0/24` static IPs (db .2, mailpit .3, app .4), app binds `172.30.0.4:8000`, host publishes `127.0.0.1:8000`.
- Chromium args: `--disable-dev-shm-usage`, `--no-sandbox` (required inside container), `--disable-gpu`, `--disable-extensions`, `--disable-background-networking`, `--disable-sync`, `--metrics-recording-only`, `--no-first-run`, `--js-flags=--max-old-space-size=<heap>` where heap = max(192, 50% of `ZENTRIQ_BROWSER_MEMORY_MB` default 1024 → 512MB).
- Hard per-run timeout: `effective = min(ZENTRIQ_RUN_TIMEOUT_SEC, ZENTRIQ_AUDIT_TIMEOUT_SEC)` default 360s (env live updated); HTTP products wrapped via `asyncio.wait_for` too; Lighthouse 40s cap.
- Browser crash recovery: `BrowserSession.recover()` recreates context/browser; execute opens new page before closing previous; silent recovery if success; case-level FAIL if unrecoverable; cookies/headers/routes re-applied.
- Lighthouse runs in own process session; timeout/exit kills full process group to prevent orphan Chrome.
- **Host egress firewall** `scripts/apply-egress-firewall.sh`: iptables chains `ZENTRIQ-EGRESS` (jump from `DOCKER-USER`) drops app `.4` to `169.254.0.0/16` metadata, `100.64/10`, `127/8`, `10/8`, `172.16/12`, `192.168/16`, `0/8`, after allowing related/established + db `.2:5432` + mailpit `.3:1025,8025`; `ZENTRIQ-EGRESS-IN` INPUT chain allows established replies then drops app-sourced new host traffic. Systemd unit enabled for reboot persistence.

### 14.2 SSRF / network controls
- `validate_target`: only http/https, hostname required, username/password rejected; resolves DNS and rejects private/loopback/link-local/metadata/CGNAT/multicast/reserved (`_PRIVATE_NETS` incl 10/8, 172.16/12, 192.168/16, 127/8, 169.254/16, 100.64/10, ::1, fc00::/7, fe80::/10). DNS failures raise distinct “Could not resolve” error.
- `allow_request` per browser request/WebSocket:
  - scheme allow-list only http/https/ws/wss; explicitly blocks `file`, `chrome`, `chrome-extension`, `chrome-untrusted`, `devtools`, `view-source`, `javascript`, `data`, `blob`, `about`, `ftp`, `jar`, `vbscript`, `edge`, `brave`;
  - missing host/URL credentials rejected;
  - **fresh DNS resolution per request** (bypasses 5-min cache; defeats DNS rebinding) + all resolved IPs must be public; distinguishes `dns_unresolved` from `private_host`; blocked events deduped; private host recorded.
  - `BrowserSession._route` aborts blocked schemes/guard blocks; blocks `media` resource type as policy (`blocked_resource_type`, not SSRF); WebSocket route guarded if Playwright supports; headers only attached to same-origin as target base_url.
- `ZENTRIQ_ALLOW_PRIVATE_TARGETS=true` only for dev/trusted local self-host (Ollama/custom private endpoints); default false on hosted VPS.

### 14.3 Prompt injection & secret/PII protection
See §10.4. Additional:
- `events.emit` redacts before DB/broadcast; `run.events` historical events also sanitized at emit.
- `case_run_history` writes redacted title/route; `RagMemory` redacts title/content and query results.
- `sanitize_model` deep-copies model dump through `redact_obj` and revalidates; applied before persistence/report snapshot.
- Log redacting filter installed on root handlers and `zentriq/uvicorn/mcp` loggers.

### 14.4 Patch boundaries (`repo_fixer.py`)
- Allowlisted extensions: html/htm/css/scss/sass/less/js/jsx/mjs/cjs/ts/tsx/vue/svelte/astro/py/json/yml/yaml/toml/md (config extensions ultimately denied by hard boundary).
- Hard denies: hidden dot dirs/.github/workflows; Dockerfile*/docker-compose*/compose.*; `.env*`; package.json/locks; pyproject/setup/requirements/locks; go/cargo/pom/composer; vercel/netlify; Make/Caddy/Jenkins; any path token `auth/oauth/session/jwt/security/middleware/permission/rbac/acl/iam/credential/secret/password/passwd/token/crypto/docker/kubernetes/k8s/helm/terraform/ansible/workflow/workflows/ci/cd/env/login/signup/signin/register`; tests/minified/test/spec files; config extensions `.yml/.yaml/.toml/.json` all rejected.
- Both LLM and deterministic changes filtered again before applying; exact one-match old/new text edits, size limits (8 files, 12k chars/edit); dry-run returns diff only; token scrubbed from errors/diff; clones isolated temp dirs under data/fixes.

### 14.5 API, MCP, webhooks
- Sliding-window rate limits per IP and per token fingerprint; `/api/v1/runs` stricter; `/mcp` separate; returns 429 with headers.
- Webhook HMAC strict when secret set; no downgrade. GitHub tokens least-privilege guidance (PR/issues/contents only for fix branches); `.env` 600.
- Admin token constant-time compare for admin dependency; sensitive routes admin-gated.
- MCP DNS rebinding transport security allowed hosts/origins; HTTP auth required for tool calls.
- OAuth state HMAC, id_token JWKS signature/aud/iss/exp/email_verified; GitHub verified primary email; one-time hashed connect tokens.
- SQLAlchemy parameterised queries; Pydantic validation; artifact path whitelist; screenshots path constructed server-side with existence check.

### 14.6 Audit trail & threat model highlights

`audit.json`/`audit_logs` fields: run/workspace IDs, actor (api/mcp/cli/schedule/github-webhook), target URL redacted + host, product, status, gate, risk score/level, `blocked_ssrf` security count, `blocked_ssrf_by_reason`, filtered samples, full `blocked_requests_by_reason`, `injection_attempts`, samples, `secrets_redacted`, token usage, counts, test selection.

| Threat | Control |
|---|---|
| Metadata/SSRF via target URL or redirect/subresource | Target validation + per-request fresh DNS guard + Playwright route abort + host firewall OS block |
| DNS rebinding | fresh resolution every request; public-only all IPs; OS firewall private block |
| File/chrome/javascript schemes | explicit scheme block in guard & route; URL validation only http/https for targets |
| Destructive site actions | blocked at planner prompt + execute `is_safe_label` → BLOCKED |
| Prompt injection in DOM/console/RAG/errors | XML untrusted delimiter + system instruction + scanner + audit count |
| Secret leakage to LLM/DB/logs | redaction before prompts/events/DB/RAG/history/audit; encrypted keys/auth config; masked hints |
| Auto-fixer altering CI/auth/secrets | strict patch allowlist + final filter + dry-run |
| Brute force / abuse | per-IP/token rate limits; auth limiter; quotas |
| Fake webhooks | HMAC signature when secret configured; legacy token otherwise |
| Container escape/resource exhaustion | non-root, read-only rootfs, cap-drop, no-new-privileges, memory/pids limits, process-group cleanup, browser recovery, timeouts, retention TTL |
| Tenant data leak | workspace_id scoping, authenticated artifacts, per-workspace vectors/memory, hashed API keys |

---

## 15. Operational Reliability & Retention

- **RunQueue**: in-process asyncio queue; workers count `ZENTRIQ_MAX_CONCURRENCY`; scheduler tick 20s creates due schedule runs (config `triggered_by=schedule`); retention task hourly (`ZENTRIQ_RETENTION_INTERVAL_SEC`, min 60).
- **Quota**: `consume_audit_credit` on create; refund on any `FAILED` run (including timeouts/partial plans); completed test failures still count; duplicate active URL per workspace → 409; quota exhausted → 429.
- **Stale runs**: `fail_stale_runs` on startup marks QUEUED/RUNNING as FAILED "Interrupted by server restart".
- **Failure paths**: graph timeout -> persist partial plan, `run_failed`; generic exception -> log exception (redacted filter), persist partial plan, redact error on Run; browser always closed in finally.
- **Retention (`retention.py`)**: default artifact 30 days/history 30 days; deletes run dirs/zip older TTL; deletes old screenshots and `test_selection.json`, `visual_diff.png`, `fix.patch`, `audit.json` in newer dirs; deletes `case_run_history` older cutoff; DB runs/audit/events/memories are retained; returns stats; CLI `zentriq cleanup [--artifact-days --history-days]`; admin endpoint `POST /api/v1/admin/retention/run`; background worker logs only if deletions happened.
- **Health**: `/healthz` returns ok/pending queue length/workers; HEAD support.
- **CLI**: `zentriq serve [--host --port --reload]`, `audit <url> [--context --role --max-cases --fail-on-fail]`, `initdb`, `rotate-key`, `cleanup`, `mcp`.
- **Logging**: Python logging; `install_log_redaction()` called in api import and CLI main; uvicorn logs.
- **Artifacts**: served via authenticated endpoints; zip built after report; `audit.json` written in finish_run after zip (not inside zip, downloaded separately).

---

## 16. Frontend / UI / UX

- Stack: plain HTML + Tailwind utilities + compiled CSS (`tailwindcss@3.4.17` via `npx` in `scripts/build_css.sh`), vanilla JS, Geist / Geist Mono Google Fonts, no frontend framework/build pipeline at runtime. Light theme landing/docs/auth; dark graphite console; ink + lime `#E4F87A` accent; micro-line icons inline SVG.
- **Console `/app`**:
  - Topbar: mobile nav toggle, logo → `/app` (console overview, not landing), workspace usage badge, compact Ask AI button (opens compact 420px modal with input/suggestions/scrollable answer), theme toggle, Docs, API key.
  - Sidebar: Workspace label, nav groups (Overview, Test plans, Test cases, Todos, Results, Pull requests; Quality: Insights, Coverage; Setup: Configs, Automations, Integrations, Memory; Account: Settings), footer Usage bar/tokens/cost/key marker + Docs/Site/Sign out. Recent runs removed from sidebar (available Overview + Results run history); nav is `flex-1 min-h-0 overflow-y-auto`.
  - Overview: quick URL form with sample chips, Run audit labeled button, Get started checklist (run first audit, download workbook, connect MCP, CI gate, store API key; skip persisted), Usage card, Ideas, Connect tools, Recent runs with local timezone.
  - Results/Console view: audit form with product tabs (Web/API/Mobile/PR/Voice), starter chips, auth login form, devices/apps selects, crawl depth, advanced JSON config, existing cases JSON, live phase pipeline, metrics, filters, steps list, Assessment inspector tabs, Inspection drawer (Console, Network, Page/Locator, Screenshots/Diff, Graph, Logs, Site audit, Optimize), downloads (Excel, bundle, Markdown, pytest, workflow, plan JSON, selection, optimization, optimized pytest, visual, audit JSON).
  - PR report, CI/CD pipeline export, MCP config, Memory inspector (search/injection preview), Settings tabs: General, Applications & Envs, Models & keys, Device presets, Network, Knowledge, Crawling, Reviews, Labels, OS tools, Test data, API keys, Members, Authentication.
  - Models & keys UI: provider dropdown (13 providers, saved key indicator), key input + Get a key link, optional base URL for custom/ollama, free-text planner/healer model with datalist, Save provider, Remove saved key, status line, OpenRouter balance (workspace-aware).
  - Key modal for entering API key; demo mode via `?demo=mobile|pr`; sign-out clears localStorage.
- **Landing `/`**: ink dark hero band (headline “One URL in. A full QA audit out.”, lime primary/outline secondary, animated pipeline readout crawl→recall→plan→execute→heal→report with reduced-motion static, captured checklist card with 3 pass/1 fail summary and lime-highlighted failed 44px tap target row), compact animated console showcase tabs (mobile/evidence/PR), how-it-works, services, problem/method/deliverables, trust/security, compare table, FAQ, dark CTA, footer; local-time aware? no timestamps.
- **`/demo`**: standalone captured Swag Labs run showcase with pause, tabs, mobile preview, drawer, no API key needed.
- **Auth pages**: `/login`, `/signup` with “Continue with Google” and “Continue with GitHub” (only if configured), line-icon G/GitHub marks, honest password rule ticks (unmet `·`, met `✓`), show/hide password, error handling; `/onboarding` steps org/project/setup; `/invite`; `/admin` admin console.
- **Design rules / unslop pass**: sentence-case labels, no uppercase tracked mono labels (override removed), 10–15px type scale, weights ≤600, inline SVG icon set, no gradients/glows/emoji-as-icons/hype copy, truthful states (missing evidence info), reduced-motion support, 4px-ish spacing rhythm, local timezone timestamps via helpers `fmtRunWhen/fmtDateTime/fmtDateOnly`.

---

## 17. Deployment & Configuration

### 17.1 Docker image
- Base `python:3.12-slim`; apt curl/ca-certificates/libatomic1/espeak-ng/git/xz-utils; Node 22.20.0 + Lighthouse 13.8.0; Playwright 1.65.3 + Chromium into `/ms-playwright`.
- App code copied + `pip install .`; env non-root `zentriq` UID/GID 1000; expose 8000; default CMD `zentriq serve --host 0.0.0.0 --port 8000` (compose vps overrides host to `172.30.0.4`).

### 17.2 Docker Compose (VPS)
- `db` pgvector/pgvector:pg16, IP .2, healthcheck pg_isready, volume `zentriq_pgdata`.
- `mailpit` axllent/mailpit, IP .3, internal expose 1025/8025.
- `app` build ., env_file `.env`, environment data dir/mailpit URL, command binds .4:8000, user 1000:1000, read_only, cap_drop ALL, no-new-privileges, tmpfs /tmp, mem/memswap 1536m, pids 256, volume `zentriq_data`, port 127.0.0.1:8000:8000, depends db healthy, network static IP .4, shm 256m, restart unless-stopped.
- Network `zentriq_net` bridge, IPv6 off, subnet `172.30.0.0/24`, gateway .1.
- Dev/default compose (`docker-compose.yml`, `docker-compose.prod.yml`) also hardened similarly with local ports/caddy in prod.

### 17.3 Production hardening commands
```bash
# volume ownership for UID 1000
sudo chown -R 1000:1000 "$(docker volume inspect zentriq_zentriq_data -f '{{.Mountpoint}}')"
docker compose -f docker-compose.vps.yml up -d --build --force-recreate app
sudo bash scripts/apply-egress-firewall.sh
sudo cp deploy/zentriq-egress-firewall.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now zentriq-egress-firewall.service
```
Host nginx terminates TLS (`zentriq.duckdns.org`), proxies to 127.0.0.1:8000; host root runs iptables (app container has cap_drop ALL).

### 17.4 Environment variables (full reference)

| Variable | Default | Purpose |
|---|---|---|
| DATABASE_URL | localhost asyncpg URL | Postgres/pgvector connection |
| ZENTRIQ_DATA_DIR | ./data | artifacts/run dirs |
| OPENROUTER_API_KEY | "" | server OpenRouter fallback (OpenRouter provider only) |
| OPENROUTER_BASE_URL | https://openrouter.ai/api/v1 | OpenRouter base |
| ZENTRIQ_PLANNER_MODEL / HEALER_MODEL | openai/gpt-4o-mini | server defaults for OpenRouter/legacy |
| ZENTRIQ_LLM_TIMEOUT | 75.0 | LLM HTTP timeout seconds |
| ZENTRIQ_SECRET_KEY | dev-secret-change-me | Fernet derivation for encrypted secrets; OAuth state HMAC |
| GOOGLE_CLIENT_ID / SECRET | "" | Google Sign-In enablement |
| GITHUB_OAUTH_CLIENT_ID / SECRET | "" | GitHub Sign-In enablement |
| ZENTRIQ_BOOTSTRAP_API_KEY / WORKSPACE / EMAIL | dev defaults | first workspace bootstrap |
| ZENTRIQ_ADMIN_TOKEN | dev default | admin provisioning/routes/legacy webhook fallback |
| ZENTRIQ_WEBHOOK_TOKEN | "" | legacy webhook token |
| GITHUB_TOKEN | "" | PAT for comments/checks/issues/fix PR |
| GITHUB_APP_ID / GITHUB_APP_PRIVATE_KEY | "" | GitHub App alternative to PAT |
| GITHUB_WEBHOOK_SECRET | "" | Strict HMAC webhook verification when set |
| PUBLIC_BASE_URL | http://localhost:8000 | OAuth redirect URI, artifact URLs |
| ZENTRIQ_MAX_CONCURRENCY | 2 | run workers |
| ZENTRIQ_RUN_TIMEOUT_SEC | 240 (live .env 360) | requested run budget |
| ZENTRIQ_AUDIT_TIMEOUT_SEC | 360 | hard cap; effective=min |
| ZENTRIQ_BROWSER_MEMORY_MB | 1024 | per-context browser budget (heap = 50%) |
| ZENTRIQ_LIGHTHOUSE_TIMEOUT_SEC | 40 | Lighthouse CLI cap |
| ZENTRIQ_MAX_CASES / ZENTRIQ_MAX_ELEMENTS | 15 / 120 | plan cap / DOM prune cap |
| ZENTRIQ_HEADLESS | true | Chromium headless |
| ZENTRIQ_ALLOW_PRIVATE_TARGETS | false | dev-only SSRF/private/Ollama allowance |
| ZENTRIQ_EMBEDDING_DIM | 512 | vector dimension (changing requires migration) |
| ZENTRIQ_RATE_LIMIT_PER_MINUTE / RUNS / MCP | 120 / 20 / 60 | sliding windows |
| ZENTRIQ_TRUST_PROXY_HEADERS | true | use X-Real-IP/X-Forwarded-For behind nginx |
| ZENTRIQ_ARTIFACT_RETENTION_DAYS / HISTORY_RETENTION_DAYS | 30 / 30 | TTL cleanup |
| ZENTRIQ_RETENTION_INTERVAL_SEC | 3600 | cleanup cadence |
| ZENTRIQ_DEFAULT_MONTHLY_AUDITS | 30 | default workspace quota |
| MAILPIT_API_URL | http://mailpit:8025 | inbox API |
| GROQ_API_KEY | "" | optional Whisper STT |
| VOICE_TTS_VOICE | en-US-AriaNeural | edge-tts voice |
| Stripe / Razorpay keys | "" | optional billing |
| POSTGRES_PASSWORD / ZENTRIQ_DOMAIN | default | compose interpolation/domain |

---

## 18. Testing & Verification

### 18.1 Automated tests
**130 tests** across 21 files (pytest + pytest-asyncio, ruff clean, run inside built container):

| File | Tests | Coverage |
|---|---|---|
| `test_security.py` | 12 | destructive block, SSRF private/schemes/credentials/DNS failure/retry/concurrent cache/normalization, Stripe signature, billing parsing, GitHub App JWT |
| `test_hardening.py` | 13 | scheme/private/metadata blocks, DNS rebinding fresh check, browser route interceptor, webhook HMAC, sliding window limiter, redaction/injection/wrapping, `sanitize_model`, prompt injection before LLM, patch allowlist, config encryption round-trip, retention cleanup, audit payload, guardrails tags |
| `test_llm_byok.py` | 6 | client key precedence, server fallback, no-key disabled, masking, OpenRouter validation outcomes, planner key threading |
| `test_llm_providers.py` | 12 | catalog/OpenCode URLs, provider key encryption, server fallback rules, per-provider key retention, base URL SSRF guard, validation per style, OpenAI/Anthropic/Gemini chat, keyless custom |
| `test_google_oauth.py` | 10 | configured check, redirect URI, state roundtrip/tamper/expiry, authorize URL, JWKS id_token valid/wrong aud/issuer/unverified/expired, code exchange success/failure/config |
| `test_github_oauth.py` | 7 | configured, state/authorize URL, token exchange success/rejections, identity verified email required/primary preference, missing config |
| `test_planner_llm.py` | 10 | LLM planner output/usage/grounding/dedup/fallback, healer patch, ungrounded dropped, minimal-case normalization, partial findings/triage normalization |
| `test_agents.py` | 12 | schema strictness, fallback grounding/telemetry, normalize/limits/mobile/changed paths/helpers, heuristic heal, knowledge search |
| `test_graph.py` | 6 | execute/heal routing invariants |
| `test_optimizer.py` | 3 | external normalization, bucket report, defect matching |
| `test_selection.py` | 3 | route/file/history selection + reasons, P0 fallback, disabled/no diff |
| `test_stability.py` | 3 | stable key, last-5 flakiness/p95, optimization flakiness + network stale guard |
| `test_report_correctness.py` | 4 | unnamed input CSS id grounding, healer fill vs button, audit security reason filtering, truthful site audit warn title |
| `test_pr_risk.py`, `test_pr_report.py`, `test_repo_fixer.py`, `test_rag.py`, `test_reporter.py`, `test_scaffolder.py`, `test_site_audit.py`, `test_suite_runner.py` | 32 | deterministic PR rules, PR report, repo fixer dry-run/branch push, embeddings, Excel/markdown/pytest/workflow, site audit checks, suite runner parsing/filtering |

### 18.2 Live verifications done during development
- Google OAuth consent + button visibility; GitHub OAuth authorize page + button; provider discovery endpoint; invalid key rejection live from OpenAI/OpenCode/OpenRouter.
- Real example.com Lighthouse audit completed ~57s; YouTube heavy audit 145s with 0 recovery warnings after lifecycle fix; audit risk 0/low, accessibility parity confirmed.
- Rate limiter 120 req then 429 with headers; invalid webhook 401; `/healthz`; firewall metadata/host blocked; container inspect user/readonly/capdrop/memory.
- BYOK settings save/no-key response, balance workspace-aware, grant parsing, frontend provider tabs, Ask modal, local timezone in Asia/Kolkata.
- Report correctness live: site audit vs TC fail consistent; audit blocked_ssrf 0; tokens/fallback explanations verified from DB.

### 18.3 Test gaps / not covered
- Live GitHub PAT/App actions (PR comment update, check run, issue filing, branch push/PR) not exercised in CI/live because no token configured; unit/local-clone tests exist.
- No live E2E browser test suite for landing/console auth in repo tests (manual Playwright audit scripts used during development).
- OAuth callback exchange with real provider accounts not automated (requires secrets/accounts); state/JWKS/exchange logic unit tested and configuration verified live.
- Multi-worker Load/chaos tests, backup/restore tests, browser matrix (only Chromium).

---

## 19. Master Decision Log — Why / Why Not / Alternatives

Format: **Decision** · Why we chose it · How · Why not alternative A/B · Alternatives considered.

### 19.1 Web framework & language
- **Decision:** Python 3.12 + FastAPI + Pydantic v2 + async SQLAlchemy/asyncpg.
- **Why:** AI/Playwright ecosystem in Python, async-first HTTP/SSE, automatic OpenAPI docs, strict validation; FastAPI allows mixed HTML routes + API in one process.
- **How:** `api.py` exposes routes; Pydantic request/response models in `schemas.py`; async DB sessions via `get_session`; SSE streaming responses.
- **Why not Flask/Django:** Flask sync WSGI poorly fits async browser/SSE; Django heavy for this API-first service. **Why not Node/Next:** Python Playwright + LangGraph + Excel ecosystem preferred; single deploy simpler. **Alternatives:** Litestar/Starlette raw (more boilerplate), Django Ninja, NestJS.

### 19.2 Orchestration
- **Decision:** LangGraph `StateGraph` with explicit nodes and conditional edges (max recursion 400).
- **Why:** Deterministic state machine with heal self-loop controlled by state; easy to reason/debug, replay events; avoids LLM agent framework autonomy.
- **How:** `graph.py` builds crawl→rag→plan→execute/h heal/report; route functions guard conditions.
- **Why not LangChain AgentExecutor / AutoGPT loops:** untrusted page + arbitrary browser actions; agent might loop/cost blow; no audit trail. **Why not plain sequential Python:** heal branching + per-case state/retries cleaner in graph. **Alternatives:** Celery chain, Prefect/Temporal workflows, manual state machine.

### 19.3 LLM vs deterministic execution
- **Decision:** Deterministic rules/Playwright execution first; LLM only planner/healer/optional copy polish/repo patch suggestions; deterministic fallbacks everywhere.
- **Why:** Auditability, repeatability, cost, security; failing test means app failure, not model drift; works without API key.
- **How:** Deterministic `fallback_plan`, `heuristic_heal`, optimizer/PR risk/selection/stability/site audit/report code; LLM calls bounded once per plan, once per heal, optional refine/fixer.
- **Why not LLM-controlled browser loop:** prompt injection/DOM drift/irreversible actions/cost; hard to certify. **Why not no LLM at all:** richer test cases, adaptive locator drift, patch proposal; LLM adds value where grounded. **Alternatives:** Browser-use/Stagehand/agent loop (rejected for safety/determinism).

### 19.4 Browser execution
- **Decision:** Real Playwright Chromium per run, fresh page per case, single shared context with SSRF route interception; one bounded heal.
- **Why:** Real browser catches JS/network/layout issues; context sharing retains cookies/auth headers; fresh pages isolate cases; bounded heal avoids masking bugs.
- **How:** `BrowserSession` launches Chromium with hardened flags; `_route` checks schemes/DNS; executor action maps; headless default; recovery rebuilds context on crashes.
- **Why not jsdom/requests only:** cannot test real rendering/a11y/mobile. **Why not Selenium:** Playwright auto-wait/locators/context routing better. **Why not browserless cloud:** arbitrary URL privacy/cost; SSRF control harder. **Why not unlimited healing:** hides defects/cost loops.

### 19.5 DOM context strategy
- **Decision:** Pruned DOM snapshot (elements only, max 120) instead of raw HTML.
- **Why:** Token cost/context window; prompt injection surface smaller; planner only needs interactive/structural elements; deterministic grounding easier.
- **How:** `PRUNE_JS` extracts visible interactive nodes + accessible name/label/placeholder/href/test_id/element_id + a11y/performance signals; no raw HTML.
- **Why not full HTML/page.content():** huge tokens (~80% more), noise, prompt injection; why not accessibility tree only: loses hrefs/forms/test IDs. **Alternatives:** Browser accessibility snapshot, Readability extraction; kept pruner JS.

### 19.6 RAG embeddings
- **Decision:** Deterministic hashed bag-of-words embeddings (512-d, blake2b, sublinear TF, L2 normalized) stored in pgvector, lexical rerank.
- **Why:** Zero cost, offline, deterministic across restarts, no vendor lock-in; works without key.
- **How:** `rag.py embed_text` feature hashing; pgvector cosine distance top 20; score `0.75*similarity + 0.25*lexical`; workspace/domain scoped; memories for failure/heal/testability; top 6 into planner.
- **Why not OpenAI/Cohere embeddings:** cost per audit, latency, data sent to third party, non-determinism; why not TF-IDF only: pgvector nearest neighbor scales. **Alternatives:** sentence-transformers local model (memory/model download), BM25-only; swap point is `embed_text`.

### 19.7 Database & schema
- **Decision:** Postgres 16 + JSONB for plan/events/stats + thin projections (run_cases, case_run_history, audit_logs) + pgvector HNSW.
- **Why:** JSONB preserves full schema for artifact regeneration; projections keep queries/indexes fast; pgvector keeps memory in same transactional store.
- **How:** SQLAlchemy async models; `init_db` create_all + additive ALTERs + indexes; `Run.plan` full JSON; `RunCase` projection; `CaseRunHistory`/`AuditLog` append rows.
- **Why not MongoDB:** relational workspace/quota/joins + pgvector; why not normalized all-case tables only: plans evolve/schema JSON better; why not SQLite: pgvector/features/concurrency. **Alternatives:** separate vector DB (Qdrant/Weaviate), S3 plan JSON; rejected complexity.

### 19.8 Queue & scheduling
- **Decision:** In-process asyncio `RunQueue` with bounded workers; in-process scheduler every 20s; retention task hourly.
- **Why:** single-node deployment, no extra broker, low ops; run isolation via `process_run`; asyncio fits Playwright/browser.
- **How:** `service.RunQueue`; `_worker` calls `process_run`; `_schedule_loop` checks due schedules; startup `fail_stale_runs`; stop cancels tasks.
- **Why not Celery/RQ/Redis:** extra service for single host, serialization/state complexity; why not threads: async browser/HTTP better. **Alternatives:** arq/Dramatiq, Kubernetes jobs; queue is behind `RunQueue` boundary for swap.

### 19.9 Realtime UI
- **Decision:** Server-Sent Events (SSE) + persisted event replay, not WebSockets.
- **Why:** one-way server->client updates, works through nginx simpler, auto-reconnect native EventSource; persisted events allow late client replay. **Why not WebSocket:** bidirectional not needed; scaling pubsub complexity. **Why not polling only:** live UX. **How:** `EventBus` pub/sub + `run_events`; SSE endpoint subscribes first/replays/history/heartbeat 20s; events redacted.

### 19.10 Auth model
- **Decision:** API key auth (hashed) for API/CLI/MCP/UI, plus email/password and Google/GitHub OAuth that end in an API key via one-time connect token. No server session/JWT for UI.
- **Why:** API-first and CI/MCP natural; API keys easily rotated/revoked; frontend static pages store key localStorage; OAuth bridges without cookies/session table; fits existing service auth.
- **How:** `zq_live_` token -> sha256 DB lookup -> workspace; password scrypt; OAuth callback -> HMAC state/JWKS/verified email -> user/workspace -> mint key -> hashed connect token 10 min -> exchange once.
- **Why not JWT/cookie sessions:** logout/rotation/revocation complexity, CSRF, stateless JWT can't revoke, MCP/API still need keys; why not Auth0/Clerk/Supabase: self-hosted/no vendor, extra cost. **Why not pass raw API key in OAuth redirect:** leaks in browser history/referrer; one-time token avoids. **Alternatives:** session cookies + separate API keys, OIDC, magic links, Supabase Auth.

### 19.11 Password hashing
- **Decision:** stdlib `hashlib.scrypt` (n=2^14, r=8, p=1, 16B salt, 32B digest) with constant-time compare. **Why:** memory-hard, built into Python/OpenSSL no extra package, strong. **Why not plain SHA/bcrypt:** SHA too weak; bcrypt fine but extra dependency/72-byte cap; Argon2id would be even better but extra dependency. **Alternatives:** bcrypt, Argon2id, passlib (stale). Future upgrade possible.

### 19.12 BYO LLM provider
- **Decision:** Workspace BYO keys for 13 providers with per-provider encrypted storage; server key fallback only for OpenRouter; provider/model free text.
- **Why:** users don't want server `.env` updates; OpenRouter alone limited; different teams prefer OpenAI/Anthropic/Gemini/Groq/OpenCode; free models; keys never exposed.
- **How:** `llm_providers.py` catalog + validation; settings JSONB encrypted keys/hints/models/base URLs; `LLMClient` style dispatch; UI provider dropdown/model datalist; workspace-aware validation & balance.
- **Why not only server env:** operator bottleneck; why not one global key per workspace only OpenRouter: vendor lock-in; why not store plaintext: leaks in DB/backup; why not client-side calls directly from browser: CORS/key exposure/SSRF/secret. **Alternatives:** LiteLLM proxy, OpenRouter-only, per-user keys, OAuth subscriptions (not feasible).

### 19.13 Structured LLM output
- **Decision:** Strict JSON schema response_format + provider tool use + tolerant normalization + deterministic fallback.
- **Why:** planner/optimizer need machine-valid plans; free/cheap models drift; don't let one malformed response kill audit.
- **How:** Pydantic models → `sanitize_strict_schema`; OpenAI json_schema -> json_object -> plain; Anthropic forced tool; Gemini JSON mode + schema in prompt; `_normalize_planner_payload` aliases/defaults; validate; on failure deterministic plan + usage error.
- **Why not free-form markdown parse:** brittle; why not only strict: providers vary; why not discard malformed case? we normalize grounded fields then still `_ground_case` drops hallucinated locators. **Alternatives:** function calling everywhere, instructor/outlines, repair prompt (extra latency/cost).

### 19.14 Prompt injection & redaction
- **Decision:** Treat all page/telemetry/RAG/error/source data as untrusted wrapped XML; redact secrets/PII before LLM/DB/logs/events; audit injection attempts.
- **Why:** arbitrary URLs are untrusted; indirect prompt injection could leak keys or approve PRs; compliance/logging hygiene.
- **How:** `guardrails.py` wrap/scan/redact; system prompts explicit; `sanitize_model`; events/RAG/history/audit redacted; log filter; regex/entropy scanner; tests.
- **Why not rely on model instructions only:** prompt injection bypass; why not block all page text: need DOM/test data; why not DLP external service: latency/cost/privacy. **Alternatives:** local LLM firewall, regex-only; layered now.

### 19.15 Cache & state choices
- **Decision:** tiny TTL caches only where safe (DNS validation, OpenRouter balance, rate limit windows, config/knowledge singletons); no LLM/embedding response cache; fresh DNS on requests; event history in DB.
- **Why:** correctness/security > cache; avoid stale test results/rebinding; in-memory limits fit single node.
- **How:** see §11; balance cache keyed fingerprint; rate limiter deques; connect tokens hashed/one-time; browser context reuse within run.
- **Why not Redis from day 1:** single node/no extra ops; why not cache LLM:** stale/wrong, non-determinism; why not DNS cache for requests:** rebinding risk. **Alternatives:** Redis, CDN, HTTP cache; deferred scaling path.

### 19.16 Rate limiting / webhook security
- **Decision:** In-memory sliding-window per IP + per token; strict HMAC webhook when secret configured, legacy token fallback otherwise.
- **Why:** public instance abuse protection / brute-force; GitHub webhook authenticity; no extra infra; truthful config.
- **How:** `ratelimit.py` deques; middleware scopes api/runs/mcp; headers/429; `verify_github_signature` raw body HMAC compare; auth limiter `_auth_hits`.
- **Why not IP-only:** NAT/token abuse; why not token-only:** unauthenticated brute force; why not fail-closed webhook without secret:** would break existing preview webhook flow unless secret set; documented. **Alternatives:** Redis token bucket, nginx limit_req (kept app-level), IP allowlist.

### 19.17 Repo fixer boundary
- **Decision:** Non-destructive grounded patching with strict path allowlist + deterministic fallback + dry-run; only pushes branch/PR when token/flag.
- **Why:** auto-editing arbitrary code dangerous; protect CI/auth/env/infra; evidence-grounding; useful without LLM.
- **How:** clone shallow temp, collect only allowed files, rank by keywords, LLM strict FixProposal or deterministic HTML/meta/touch fix; exact unique edit snippets; final `_is_allowed_path` filter; git branch/commit/PR API.
- **Why not let LLM write arbitrary diff/files:** supply-chain/security; why not apply directly to default branch:** PR review needed; why not only tests:** fixes need app meta/style files. **Alternatives:** human review only, patch without push; current dry_run/open_pr flags.

### 19.18 Reports & file formats
- **Decision:** Multi-format deliverables: Excel workbook + Markdown + pytest suite + optimized pytest + CI workflow + JSONs + screenshots + zip.
- **Why:** auditors want Excel; devs want pytest/CI; APIs want JSON; evidence screenshots; one bundle.
- **How:** `reporter.py` openpyxl; `scaffolder.py` text generation; zip archive; protected download endpoints.
- **Why not SaaS dashboard only:** user can keep/run artifacts forever without tokens; why not PDF:** Excel more useful/filter/conditional; **Alternatives:** HTML report, PDF, JUnit only.

### 19.19 Smart selection / stability / optimization
- **Decision:** Deterministic selection on diff + deterministic stability formulas + non-destructive optimization.
- **Why:** PR runs should only test impacted subset; don't rewrite/delete user cases; flaky history should guide review not silently mutate tests.
- **How:** `test_selector.py` route/file/tag/defect matching + P0 fallback; stable key SHA1; last 5 rows; flakiness `4p(1-p)`; p95; optimization buckets; network stale guard; baseline ignores skipped.
- **Why not LLM selection:** deterministic cost/transparency; why not delete stale tests:** user ownership; why not fixed history all time:** recent signal window. **Alternatives:** coverage map/static analysis import graph (future), embedding-based selection, single-run stale (rejected due false positives).

### 19.20 Sandboxing & timeout tuning
- **Decision:** Non-root read-only container + iptables egress + OS-level private IP block + per-run 360s cap + Lighthouse 40s + process group kill + browser crash recovery.
- **Why:** arbitrary URLs + Playwright = high risk; LLM/headless resource can hang; OS firewall catches bypass even if app SSRF bypassed.
- **How:** Docker/compose settings; `apply-egress-firewall.sh`; `BrowserSession` flags/recover; `effective_run_timeout`; Lighthouse `start_new_session`/`killpg`.
- **Why not app-only SSRF:** DNS rebinding/Chromium bypass; why not 90s cap:** real Lighthouse + 9 cases needed 150-280s; why not parallel browsers:** 2GB host memory; **Alternatives:** dedicated browser sidecar/sandbox, gVisor/Firecracker (future), cloud browser (rejected privacy/cost).

### 19.21 Heavy page/correctness fixes
- **Decision:** Open new page before closing previous; silent recovery; align a11y naming; CSS id locators for unnamed inputs; action-filtered healer; separate DNS/media audit reasons; truthful warn titles; local timezone.
- **Why:** old reports were misleading (false failures/contradictory a11y/risk inflation/noisy logs/time wrong); product must be trustworthy.
- **How:** `graph.execute_node` lifecycle; `BrowserSession.recover`; `PRUNE_JS`/`A11Y_JS` parity; `field_locator`; `_heal_candidates`; `audit.py` security reason filter; `site_audit` wording; UI `fmtRunWhen`.
- **Why not keep warnings/silence:** hide issues; why not hardcode site:** generic fixes. **Alternatives:** per-domain overrides (rejected brittle), removing a11y automation (no).

### 19.22 Frontend stack & design direction
- **Decision:** Plain HTML/Tailwind/vanilla JS, server-served pages, custom design system (Geist + ink/lime/quiet chrome), no SPA framework.
- **Why:** fast load, no build toolchain at runtime, easy FastAPI serving, instant deploy, low JS; UI testable via Playwright; design intentionally unslopped (no gradients/glow/emoji/uppercase tiny labels).
- **How:** page HTML + tailwind configs + static compiled CSS; inline JS state `S`; localStorage key; SSE EventSource; modal/drawer DOM; `unslop` skill passes.
- **Why not React/Next:** build/runtime complexity, no interactive client routing need; why not Bootstrap/MUI:** template look; why not Tailwind CDN:** production bundle pinned/minified. **Alternatives:** React+Vite, HTMX, SvelteKit.

### 19.23 Billing/payments
- **Decision:** Optional Stripe/Razorpay integration, disabled if keys blank.
- **Why:** self-hosted product may not need billing; public product can enable later; truthfully no pricing UI noise currently.
- **How:** `billing.py` status/checkout, webhook signature verify, plan map updates workspace quota; hidden pricing pages removed earlier.
- **Why not hardcode Stripe:** keys/locale vary; **Alternatives:** Paddle/LemonSqueezy; current adapter modular.

### 19.24 Demo approach
- **Decision:** Captured fixture demo (Swag Labs) + replay UI, not live arbitrary browsing for landing.
- **Why:** fast, deterministic, zero API key/cost, works offline/landing; shows real product UI/events; live demo can be triggered in console.
- **How:** `ui/static/demo/*.json` + demo mode in index `loadDemo`, standalone `demo.html`, animated scenes in landing.
- **Why not live audit on landing:** slow/unpredictable/abuse; why not video only:** interactive replay; **Alternatives:** hosted live sandbox, GIF/video.

### 19.25 MCP design
- **Decision:** One MCP server supporting Streamable HTTP (`/mcp`) and stdio (`zentriq mcp`); tool wrappers over service/API.
- **Why:** IDE agents (Claude Code/Cursor/OpenCode) can run audits/search defects; remote hosted optional; stdio local zero deployment.
- **How:** `mcp_server.py` tool functions with workspace auth header or bootstrap env; HTTP migration of run queue; returns artifact URLs; transport security DNS rebinding protection.
- **Why not separate REST-only:** agents benefit from tools; why not OAuth-only MCP:** API key simpler; **Alternatives:** OpenAPI tool adapter, LangServe; current MCP native.

---

## 20. Known Limitations & Technical Debt

1. **No Alembic migrations** — `Base.metadata.create_all` + additive `ALTER`s/partial indexes. Risk for schema evolution/multi-instance. Add Alembic before major schema changes.
2. **Single-process in-memory state**:
   - `RunQueue` asyncio; `rate_limiter`; `_auth_hits`; `_oauth_connect` connect tokens; `EventBus` seq/subs; browser sessions. Multiple uvicorn workers would break/inconsistent limits/tokens/events. Needs Redis/Celery/worker separation for horizontal scale.
3. **GitHub live actions unverified in this environment** — no `GITHUB_TOKEN`/GitHub App configured at verification time; PR comment/upsert, check run, issue filing, branch push/PR opening are unit/local-clone tested and implemented, but live GitHub integration requires token/PAT + permissions (`pull_requests:write, issues:write, contents:write` for test branches).
4. **OAuth live E2E depends on config** — Google/GitHub flows configured and verified at provider consent/authorize stage; real account callback requires user interaction; no automated E2E with real accounts.
5. **LLM cost only truthful for OpenRouter** — provider-reported tokens are tracked; `cost_usd` from OpenRouter `usage.cost`, other providers may not return cost so stays `$0.0000` even with tokens (no internal pricing table).
6. **Free/cheap model quality & limits** — free models have rate limits (OpenRouter ~50/day under $10 credits, 1000/day with $10+ purchased; per-model limits), schema drift (normalized), reasoning models slow; provider-specific quirks. Promo credits (e.g., $100) depend on OpenRouter eligibility, not guaranteed.
7. **Heavy pages** — YouTube was extreme (crawl+Lighthouse+6–9 cases); now 360s budget, Lighthouse skipped if >40s, browser recovers; some cases may still fail due site behavior/CAPTCHAs/media; browser crash recovery loses cookies/login context (scripted login not re-run after mid-run recovery).
8. **Web app limits** — dynamic SPAs/iframes/cross-origin navigation limited (cross-origin blocked by executor; iframe locator only shallow fallback); captcha/OTP/login walls marked BLOCKED (not bypassed); destructive actions intentionally not tested; visual diff only landing screenshot vs previous run, not per-case/per-region.
9. **Role enforcement depth** — workspace scoping strong; owner/admin/member role distinctions implemented for members/invites/settings partially; not a granular RBAC permission matrix on every endpoint.
10. **Frontend security** — API key stored in localStorage (XSS-sensitive if any HTML injection; outputs escaped with `esc`, but no dedicated CSP on UI HTML); sign out removes local key only, does not revoke server key automatically.
11. **No full session management** — password reset absent (manual operator reissue), no refresh tokens/MFA; login mints a new API key each time (old keys stay until revoked).
12. **No artifact/object storage abstraction** — local volume only; no S3/MinIO/CDN; no backup automation/DR; single host.
13. **Retention scope** — cleans artifacts/case_run_history; DB runs/events/audit_logs/rag_memories remain; no run table archival; retention worker logged only when deletions.
14. **Observability** — logs + run events + audit JSON; no Prometheus metrics/tracing/alerting/error aggregator; global exception handler returns `Type: message` details to clients (tighten in production).
15. **Billing** optional and minimal; no invoices/tax/subscription portal; pricing pages removed from UI.
16. **SSO/SAML not implemented** — Auth page has placeholder wording only; domain verification stored but no OIDC/SAML enforcement.
17. **Performance constraints on host** — VPS ~2GB RAM + 3GB swap; app container 1.5GB, Chromium heap 512MB, max concurrency 1 in vps `.env`; heavy sites may be slow. Larger audits need bigger host or browser workers.
18. **Report/optimizer nuance** — optimizer rules heuristic; test selection based path/token matching, not full import-graph/AST coverage; flakiness window last 5 runs only; p95 approximate nearest-rank on small samples.
19. **Webhook fallback** — when `GITHUB_WEBHOOK_SECRET` unset, legacy `X-Webhook-Token` accepted; production should set secret + rotate `.env` (600).
20. **No browser/device matrix** — Chromium only; mobile emulated viewport/UA, not real Safari/iOS/Android.

---

## 21. Roadmap / Scaling Path

1. **Migrations**: add Alembic baseline + versioning; replace ad-hoc ALTERs.
2. **Distributed workers**: Redis-backed queue/worker (arq/Celery), Redis rate limiter/OAuth connect token store, Redis/Postgres pubsub for SSE; separate Playwright worker pool.
3. **Object storage**: S3/MinIO for artifacts/screenshots, presigned download URLs; retention lifecycle rules at bucket level.
4. **Auth hardening**: optional session/JWT + refresh, TOTP MFA, password reset email, granular RBAC, API key scopes, automatic key revocation on logout/rotation; OIDC/SAML SSO for business plans.
5. **Observability**: Prometheus `/metrics`, OpenTelemetry traces, structured JSON logs, Sentry, per-run cost/latency dashboards.
6. **Selection sophistication**: parse imports/routes AST/coverage maps; optional embedding-based specificity; test-suite impact graph.
7. **Provider reliability**: model router/fallback chain across providers; per-provider pricing table so cost_usd for all; streaming LLM responses; reasoning effort controls for slow reasoning models.
8. **Browser isolation**: dedicated browser sidecar/container per run; gVisor/microVM; seccomp profile; per-context memory enforcement via monitor; support Playwright Firefox/WebKit.
9. **Reporting**: PDF export, JUnit/GitLab/Linear/Jira integrations; per-case screenshot diff; historical trend charts; better site-audit evidence comparisons.
10. **Product**: multi-page authenticated crawl presets, reusable suites/schedules, team roles, test data generators, API schema import (OpenAPI) for API mode, template test library.
11. **GitHub**: verified live App installation, required check enforcement, auto-fix PR review comments, webhook signature mandatory in production profile.
12. **Ops**: automated backups (pg_dump + volume), restore runbook, alerting (healthz/worker failures), zero-downtime deploy, resource autoscaling.

---

## 22. Quick Reference

### Commands
```bash
# build/deploy
bash scripts/build_css.sh
docker compose -f docker-compose.vps.yml up -d --build app
sudo bash scripts/apply-egress-firewall.sh
# tests (source checkout inside container image or venv)
python -m ruff check src tests
pytest -q
# CLI
zentriq serve --host 0.0.0.0 --port 8000
zentriq audit https://staging.example.com --max-cases 9 --fail-on-fail
zentriq cleanup --artifact-days 30 --history-days 30
zentriq initdb
zentriq rotate-key
zentriq mcp
```

### Key links / endpoints
- Console: `/app` · Demo: `/demo` · Docs: `/docs` · API docs: `/api/docs`
- `GET /healthz` · `GET /api/v1/me` · `POST /api/v1/runs` · `GET /api/v1/runs/{id}` · `GET /api/v1/runs/{id}/events` · `GET /api/v1/runs/{id}/audit` · `GET /api/v1/runs/{id}/artifacts/{name}`
- Auth: `/auth/google`, `/auth/github`, `/api/v1/auth/connect/exchange`
- MCP: `https://zentriq.duckdns.org/mcp` (`Authorization: Bearer` or `X-API-Key`)

### Key invariants (never violate)
1. Deterministic first; LLM optional with fallback; never zero tests on selection fallback.
2. Untrusted page/telemetry/RAG/source content always wrapped + redacted before LLM/DB/logs.
3. Destructive actions never clicked/filled; patch allowlist never bypassed.
4. Workspace scoping on every query/artifact; API keys hashed; secrets encrypted; `.env` 600.
5. `FAILED` run = infrastructure failure → quota refunded; `COMPLETED` with FAIL cases = real test failures (quota retained).
6. One heal retry max; case finalized exactly once; browser always closed; page recovery silent.
7. Failed/missing evidence is `info`/unavailable, never fabricated pass.
8. Audit `blocked_ssrf` counts only security blocks; media/DNS-unresolved preserved separately.
9. Timeouts bounded (360s audit, 40s Lighthouse, 45s case) and process groups cleaned.
10. Every run leaves plan JSON, audit JSON, stability/history, events, and reproducible artifacts.

---

*End of project bible — keep this file updated whenever a new architectural decision, provider, auth flow, cache, or security boundary is added.*

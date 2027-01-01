# Zentriq

**Autonomous AI QA & test engineering platform.** Point it at a staging URL: it crawls a pruned DOM,
recalls past defects from a pgvector memory, designs a risk-prioritised test matrix (P0–P3), executes it
in headless Chromium with a bounded self-healing retry, and hands back an auditor-grade Excel report plus
a runnable Playwright suite and a GitHub Actions gate.

```
crawl → RAG recall → plan (P0–P3) → execute → bounded heal → report
```

Built with FastAPI, LangGraph, LangChain, pgvector, Playwright, OpenPyXL and MCP.

**Live:** <https://zentriq.duckdns.org> - sign up, then open the console.
(Deployment notes: [`docs/DEPLOY-VPS.md`](docs/DEPLOY-VPS.md); HostPapa Ubuntu VPS behind nginx + Let's Encrypt.)

![Zentriq console](docs/live-console.png)

---

## What one run produces

| Deliverable | Content |
| --- | --- |
| `zentriq_report.xlsx` | Executive summary + chart, full test matrix with conditional formatting, defects & telemetry triage, testability audit |
| `specs/test_plan.md` | Human-readable plan for PRs / client hand-off |
| `tests/test_zentriq_suite.py` | Executable Playwright + pytest regression suite (one test per case, CI-ready) |
| `.github/workflows/zentriq.yml` | Drop-in CI gate that uploads artifacts and fails on regressions |
| `test_plan.json` | Machine-readable plan (stable schema) for your own tooling |
| `screenshots/*.png` | Landing capture + failure screenshots |
| `.zip` bundle | Everything above in one download |

---

## Features

- **10+ YoE QEA test design** — LLM planner emits strict JSON (OpenAI-style `json_schema`, `strict: true`)
  covering smoke, validation, BVA, ECP, negative/edge payloads, XSS probes, responsive and accessibility checks.
- **Deterministic execution, not vibes** — every case maps to a concrete `action_type` + `locator_strategy`
  (`test_id` → `label` → `role` → `placeholder` → `text`) + observable `expected_result`.
- **Bounded self-healing** — a LangGraph `execute → heal → execute` cycle fires once on locator drift only.
  A failed heal is recorded, screenshotted, and reported; HTTP 5xx / app crashes are never "healed over".
- **Visual regression** — the landing screenshot is diffed against the previous completed run of the
  same URL; the changed-pixel percentage and a diff image ship with the run.
- **Site audit + Lighthouse** — deterministic SEO, performance, security-header and accessibility checks plus a mobile **Lighthouse** trace (scores, FCP/LCP/TBT/CLS/TTI/TTFB, transfer weight, failed audits).
- **RAG defect memory** — failures, healed locators and testability findings are embedded into Postgres
  (pgvector) per workspace + domain, then recalled on later runs to add regression coverage.
- **Guardrails** — destructive controls (delete, logout, checkout, purchase, pay) are blocked at plan *and*
  execute time; SSRF protection validates the target and every browser subresource.
- **Multi-tenant SaaS core** — workspaces, users, hashed API keys, monthly audit quotas, per-workspace token
  & cost metering, run history, background job queue with concurrency limits, SSE live stream.
- **MCP server** — `zentriq_run_audit`, `zentriq_get_run`, `zentriq_search_defects`, `zentriq_run_suite`, `zentriq_fix_repository`, `zentriq_file_issues` exposed to IDE agents.
- **Bring your own tests** — pass existing JSON/structured cases on `POST /api/v1/runs` (`cases` or `config.cases`); they run first and get a non-destructive optimization report (promote risk, harden locators, merge candidates, stale review, last-5-run flakiness/p95 stability) plus exportable `optimization_report.json`, `test_selection.json` and optimized pytest suite.
- **PR-diff-aware smart test selection** — changed files/routes and past pgvector defect matches select the impacted subset of cases for PR runs (`config.smart_selection`, default on for PR) with P0 fallback and skipped-case reasons.
- **Verified PR mode** — deterministic high-risk file rules (migrations, auth/security, CI, dependency manifests, deleted paths), base-vs-PR case/visual comparison, and one updating PR comment marked `<!-- zentriq-pr-report -->`.
- **Fix + PR loop** — re-run the generated suite per case via API/MCP, then let Zentriq clone the target GitHub repo, ground a small patch in the audit evidence (LLM or deterministic HTML/meta/touch-target fallback), push a branch and open a PR. Requires `GITHUB_TOKEN` or a GitHub App with contents + pull-request write access.
- **Workspace console** — sidebar shell with Overview, Test plans, Test cases, Todos, Insights, Coverage, Integrations, Settings and a RAG memory inspector.
- **Integrations page** — real connection state for API, MCP, webhooks, GitHub Actions/comments, plus per-workspace integration requests stored in Postgres.
- **Ask Zentriq** — sidebar assistant answers questions from recent runs and the latest plan (LLM with a deterministic fallback).
- **Mailpit inbox** — local email capture with automatic OTP and magic-link extraction (self-hosted, no provider).
- **Audio voice tests** — edge-tts synthesis with an offline espeak fallback; optional Groq Whisper transcription.
- **Settings** — applications/environments, per-agent model selection (with default-model fallback when the chosen model cannot run), planner/test-agent knowledge, crawl allowlist and knowledge-graph reset, API-key inventory, members, and read-only usage.
- **Self-serve signup** — email/password accounts with a guided onboarding that starts the first audit; workspace quotas apply.
- **Works without an API key** — deterministic planner/healer fallback keeps the pipeline (and demos) alive.

---

## Architecture

```mermaid
flowchart LR
    subgraph Clients["Clients / agents"]
        UI["Landing · /demo · Console<br/>REST + SSE"]
        IDE["IDE / coding agent"]
    end

    UI -->|"REST + SSE (X-API-Key)"| API["FastAPI gateway<br/>auth · quotas · validation"]
    IDE -->|"Streamable HTTP / stdio"| MCP["/mcp server boundary<br/>run_audit · get_run · run_suite<br/>fix_repository · file_issues"]
    MCP --> API
    API --> Q["RunQueue<br/>bounded concurrency"]

    subgraph G["LangGraph orchestration"]
        C["crawl<br/>pruned DOM · telemetry · Lighthouse"]
        R["rag recall<br/>pgvector defect memory"]
        P["deterministic rules → optional LLM<br/>test plan · PR risk · smart selection"]
        E["Playwright execute<br/>real browser · one bounded self-heal"]
        O["stability tracker + optimization diff<br/>flakiness · locator/merge/stale reasons"]
        S["report & bundle builder<br/>xlsx · markdown · pytest · CI · JSON"]
        C --> R --> P --> E --> O --> S
    end

    Q --> C
    E <-->|"real Chromium"| Target[("Target web app")]
    R <--> PG[("Postgres + pgvector<br/>runs · events · case history · memory")]
    O <--> PG
    O -->|"selected / optimized evidence"| S
    S --> FS[("Artifact volume<br/>screenshots · reports · patches")]
    S -.->|"optional token"| GH["GitHub API<br/>PR comment/check · issues · fix PR"]
```

**One-page flow:** FastAPI owns auth/quotas and the `/mcp` boundary; LangGraph runs a bounded
crawl → recall → plan/risk/select → Playwright execute/heal → stability/optimization → report
pipeline. Postgres + pgvector keeps runs, event history, per-case stability history and defect
memory; artifacts live on the mounted volume. PR runs insert one pre-flight stage before the
graph: fetch the diff, deterministic chunking/redaction, specialist review stages with
line-anchored validation, then findings feed case promotion and the combined merge gate
(shadow mode until live evaluation earns enforcement).

### Engineering Trade-Offs

- **Deterministic rules before LLM generation.** PR high-risk file rules, smart test selection,
  optimization buckets, flakiness scores and accessibility guards run first. LLMs only polish
  phrasing or propose patches when configured; if the key is missing or credits fail, the
  deterministic path still produces grounded output.
- **Context-bloat avoidance.** The crawler sends a pruned interactive DOM (`zentriq_max_elements`,
  bounded element fields) and small snapshots to the planner instead of raw page HTML. The repo
  fixer sends only ranked, size-capped source snippets and exact search/replace edits, while the
  selector uses file/route tokens rather than dumping whole diffs into prompts.
- **Smart selection is fail-safe.** Changed routes/files map to route/tag/history matches; if
  nothing maps, the selector falls back to P0 cases instead of executing zero tests. Baseline
  comparisons ignore skipped cases.
- **Stability beats one-shot labels.** Optimization reads the last 5 runs per stable case key
  (route + action + title) from `case_run_history`; pass rate, flakiness `4·p·(1−p)` and p95
  duration are reported, and a single network-looking failure with prior passes is not marked
  stale.
- **Truthful evidence or explicit unavailability.** Missing screenshots, telemetry, Lighthouse
  traces or baselines are shown as unavailable/empty, never fabricated as passing.
- **Guardrails over convenience.** SSRF checks, destructive-action blocking and one bounded
  locator heal stay deterministic; LLM patches are allowlisted to small text source files and
  dry-run before pushing a branch.
- **The code-review gate stays in shadow until measurement earns enforcement.** LLM findings
  are validated against real diff lines before they can count, and enforcement flips only
  when live replay on real historical bugs meets recall/false-positive thresholds. Recorded
  eval numbers (1.0 on seeded fixtures) measure the pipeline, not model quality — the README
  says so wherever they're quoted.
- **AI-assisted development, human-verified.** Much of this codebase was drafted with coding
  agents; the discipline that keeps that honest is mechanical: strict schemas, deterministic
  validators, a 195-test suite, live browser verification of UI changes, and evaluation
  harnesses whose recorded-vs-live distinction is kept explicit. Agent output is treated
  like any other untrusted contribution — reviewed by tests before it ships.

### Production hardening

- **Browser sandbox isolation** — `docker-compose.vps.yml` runs the app as UID `1000`, with
  `read_only: true`, `cap_drop: ALL`, `no-new-privileges`, writable `/tmp` tmpfs only, a 1 GB
  memory cap and a 256 PID cap. Chromium matches an explicit V8 heap cap
  (`ZENTRIQ_BROWSER_MEMORY_MB`) and the audit graph is wrapped in a hard wall-clock timeout
  (`min(ZENTRIQ_RUN_TIMEOUT_SEC, ZENTRIQ_AUDIT_TIMEOUT_SEC)`).
- **Egress network policy** — Playwright intercepts every request/WebSocket, blocks
  `file://`, `chrome://`, `javascript:`, `data:`, `about:` and other non-HTTP schemes, rejects
  credentials in URLs, and re-resolves hosts through the SSRF guard on every request. On the
  Docker host, `sudo scripts/apply-egress-firewall.sh` installs an idempotent iptables
  `DOCKER-USER` chain that drops app-container traffic to `169.254.0.0/16` (cloud metadata),
  loopback, RFC1918 and other private ranges while allowing only Postgres and Mailpit.
- **Untrusted DOM + prompt-injection guardrails** — all crawled DOM, console/network telemetry,
  error strings, source snippets and RAG memories are wrapped in
  `<untrusted_page_data>...</untrusted_page_data>` with an explicit never-follow-instructions
  system rule. Injection-like phrases are detected and recorded as audit events.
- **Redaction before LLM and Postgres** — Bearer tokens, API keys, JWTs, cookies, password-like
  assignments, URL query secrets, emails, cards, phones and high-entropy tokens are redacted
  before prompts, events/SSE, plans, pgvector memories, `case_run_history`, reports and audit
  logs. Run auth headers/cookies/passwords are encrypted in `run.config` at rest.
- **Scoped patch boundaries** — the repo fixer rejects `.env*`, `Dockerfile*`, Docker/Compose,
  `.github`/workflows, CI/config/manifests, tests, and any auth/session/middleware/security/
  permission/token path segment; only allowlisted UI/source suffixes can be patched.
- **API, MCP and webhook protection** — sliding-window rate limits run per IP and per hashed API
  token across `/api/v1/*` and `/mcp` (stricter for `POST /api/v1/runs`). Configure
  `GITHUB_WEBHOOK_SECRET` and `/api/v1/webhooks/pr` (or `/github`) requires a valid
  `X-Hub-Signature-256` HMAC. Use a fine-grained GitHub App/PAT with least-privilege
  `pull_requests: write`, `issues: write`, and `contents: write` only for test branches, and keep
  `.env` at mode `600`.
- **Retention + structured audit trail** — a background retention worker removes run artifacts,
  screenshots, selection JSON and `case_run_history` rows older than 30 days (configurable; also
  `zentriq cleanup`). Every run writes a redacted `audit.json` artifact and `audit_logs` row with
  run/workspace IDs, actor, risk score, blocked egress/injection counts, secrets-redacted count
  and token usage.

```bash
# hardened VPS deployment
sudo chown -R 1000:1000 "$(docker volume inspect zentriq_zentriq_data -f '{{.Mountpoint}}')"
docker compose -f docker-compose.vps.yml up -d --build
sudo bash scripts/apply-egress-firewall.sh
# persist the egress policy across host reboots
sudo cp deploy/zentriq-egress-firewall.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now zentriq-egress-firewall.service
```

Detailed design and tradeoffs: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
Quantitative evaluation & benchmarks: [`docs/EVALUATION.md`](docs/EVALUATION.md).
Interview / demo walkthrough: [`docs/DEMO.md`](docs/DEMO.md).

---

## Quickstart — Docker (recommended)

```bash
cp .env.example .env          # set OPENROUTER_API_KEY (optional but recommended)
docker compose up -d --build
```

Open <http://localhost:8000> for the landing page, and <http://localhost:8000/app> for the console.
New accounts: `/signup` -> guided onboarding (organization -> first URL -> live setup) -> workspace.
The console asks for an API key: use `ZENTRIQ_BOOTSTRAP_API_KEY` from `.env`.
That is the first workspace (owner) key; every request is scoped to it.

## Quickstart — local dev (uv)

```bash
uv python install 3.12
uv sync --all-groups
uv run playwright install chromium
cp .env.example .env
docker compose up -d db       # Postgres + pgvector
uv run zentriq initdb         # schema + bootstrap workspace
uv run zentriq serve --reload    # landing: /   console: /app   docs: /docs
```

### CLI

```bash
uv run zentriq audit https://staging.yourapp.com --max-cases 15
uv run zentriq audit https://staging.yourapp.com --fail-on-fail   # CI gate: exit 1 on failures
uv run zentriq initdb
uv run zentriq cleanup        # apply artifact + case_run_history retention TTL
uv run zentriq mcp            # stdio MCP server
```

### API

```bash
# 1. start an audit
curl -X POST http://localhost:8000/api/v1/runs \
  -H "X-API-Key: $ZQ_KEY" -H "Content-Type: application/json" \
  -d '{"url":"https://staging.yourapp.com","context":"signup flow","role_or_state":"guest","max_cases":15}'

# 2. stream progress (SSE)
curl -N "http://localhost:8000/api/v1/runs/<run_id>/events?key=$ZQ_KEY"

# 3. fetch the result + artifact URLs
curl -H "X-API-Key: $ZQ_KEY" http://localhost:8000/api/v1/runs/<run_id>

# 4. download the Excel report
curl -H "X-API-Key: $ZQ_KEY" -o report.xlsx \
  http://localhost:8000/api/v1/runs/<run_id>/artifacts/report
```

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/me` | Workspace, quota, token spend, RAG size |
| `POST` | `/api/v1/runs` | Queue an audit (quota-checked); accepts `cases` to import existing test cases |
| `GET` | `/api/v1/runs` | Run history |
| `GET` | `/api/v1/runs/{id}` | Run + full plan + artifact links |
| `GET` | `/api/v1/runs/{id}/events` | SSE event stream (supports replay) |
| `POST` | `/api/v1/runs/{id}/suite/run` | Execute the generated pytest suite, optionally filtered by `case_ids` |
| `POST` | `/api/v1/runs/{id}/fix` | Patch the target GitHub repo from audit evidence, push a branch and open a PR |
| `GET` | `/api/v1/runs/{id}/artifacts/{report,bundle,markdown,pytest,workflow,plan_json,selection,optimization,audit}` | Protected downloads |
| `GET` | `/api/v1/runs/{id}/audit` | Structured audit trail (actor, risk, blocked attempts, tokens) |
| `GET` | `/api/v1/runs/{id}/screenshots/{file}` | Failure screenshots |
| `GET` | `/api/v1/rag/search?q=` | Query the defect memory |
| `GET` | `/api/v1/integrations` | Real connection state + requested integrations |
| `POST` | `/api/v1/integrations/requests` | Record a per-workspace integration request |
| `POST` | `/api/v1/webhooks/pr` | Queue a PR audit (`X-Hub-Signature-256` HMAC when `GITHUB_WEBHOOK_SECRET` is set, otherwise `X-Webhook-Token`); comments on GitHub when configured |
| `POST` | `/api/v1/workspaces` | Provision a tenant (`X-Admin-Token`), returns its key once |
| `POST` | `/api/v1/api-keys` | Mint an additional workspace key |

### MCP (Claude Code / Cursor / OpenCode)

Hosted Streamable HTTP endpoint: `https://zentriq.duckdns.org/mcp`
(authenticate with `Authorization: Bearer <workspace API key>` or `X-API-Key`).

```json
{
  "mcpServers": {
    "zentriq": {
      "url": "https://zentriq.duckdns.org/mcp",
      "headers": { "Authorization": "Bearer zq_live_..." }
    }
  }
}
```

Local stdio from the repository still works:

```json
{
  "mcpServers": {
    "zentriq": {
      "command": "zentriq",
      "args": ["mcp"],
      "env": { "ZENTRIQ_BOOTSTRAP_API_KEY": "zq_live_..." }
    }
  }
}
```

Tools: `zentriq_run_audit(url, context, role_or_state, max_cases)`, `zentriq_get_run(run_id)`,
`zentriq_search_defects(query, top_k)`. Hosted calls to `zentriq_run_audit` queue the run and
return a `run_id`; poll it with `zentriq_get_run`.

---

## Configuration

All settings live in `.env` (see `.env.example`).

| Variable | Default | Notes |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+asyncpg://zentriq:zentriq@localhost:5432/zentriq` | Postgres 16 + pgvector |
| `OPENROUTER_API_KEY` | empty | Empty ⇒ deterministic fallback planner/healer |
| `ZENTRIQ_PLANNER_MODEL` | `openai/gpt-4o-mini` | Any OpenRouter model with JSON support |
| `ZENTRIQ_HEALER_MODEL` | `openai/gpt-4o-mini` | Cheap model is fine |
| `ZENTRIQ_BOOTSTRAP_API_KEY` | dev key | First workspace key (also used by the UI) |
| `ZENTRIQ_ADMIN_TOKEN` | dev token | Required for tenant provisioning |
| `ZENTRIQ_MAX_CONCURRENCY` | `2` | Chromium instances are the cost driver |
| `ZENTRIQ_RUN_TIMEOUT_SEC` | `240` | Requested per-run budget |
| `ZENTRIQ_AUDIT_TIMEOUT_SEC` | `360` | Hard cap (effective timeout is the smaller of the two) |
| `ZENTRIQ_BROWSER_MEMORY_MB` | `1024` | Per-context Chromium V8 heap budget |
| `ZENTRIQ_RATE_LIMIT_PER_MINUTE` | `120` | API sliding window per IP/token |
| `ZENTRIQ_RATE_LIMIT_RUNS_PER_MINUTE` | `20` | Stricter window for `POST /api/v1/runs` |
| `ZENTRIQ_RATE_LIMIT_MCP_PER_MINUTE` | `60` | `/mcp` sliding window per IP/token |
| `GITHUB_WEBHOOK_SECRET` | empty | When set, requires valid `X-Hub-Signature-256` HMAC |
| `ZENTRIQ_ARTIFACT_RETENTION_DAYS` | `30` | Screenshots/artifacts TTL |
| `ZENTRIQ_HISTORY_RETENTION_DAYS` | `30` | `case_run_history` TTL |
| `ZENTRIQ_MAX_CASES` | `15` | Plan size ceiling |
| `ZENTRIQ_ALLOW_PRIVATE_TARGETS` | `false` | Never enable on a public host |
| `ZENTRIQ_EMBEDDING_DIM` | `512` | Changing requires a schema/migration change |

---

## Authentication

Accounts sign in with an email and password, or with **Google** when
`GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` are configured (Google Cloud Console
→ Credentials → OAuth client, redirect URI `https://your-domain/auth/google/callback`).
The flow is a standard authorization-code exchange: the callback verifies a
HMAC-signed `state`, exchanges the code server-side, verifies Google's `id_token`
against its JWKS (audience, issuer, expiry, `email_verified`) and hands the browser
a one-time, 10-minute connect token that the console exchanges once for a workspace
API key. A Google identity whose verified email matches an existing account links
to it instead of creating a duplicate; new identities get a trial workspace automatically and
land straight in the console. **GitHub** works the same way
(`GITHUB_OAUTH_CLIENT_ID` / `GITHUB_OAUTH_CLIENT_SECRET` from
github.com/settings/developers, callback `https://your-domain/auth/github/callback`,
scopes `read:user user:email`; a verified primary email is required). Social buttons are
hidden when their provider is not configured - no fake "coming soon" states.

## Bring your own model provider

Settings → **Models & keys** lets each workspace choose any supported provider — OpenRouter, OpenAI,
Anthropic, Google Gemini, Groq, DeepSeek, Mistral, Together, xAI, Ollama or a custom
OpenAI-compatible base URL — and any model ID for the planner and self-healer. Keys are validated
live when the provider is reachable, stored encrypted, and returned only as a masked hint. The
deployment's OpenRouter key is a fallback only for the OpenRouter provider; Ollama/custom endpoints
without a key must pass the deployment's SSRF checks (private/plain-HTTP hosts require
`ZENTRIQ_ALLOW_PRIVATE_TARGETS=true` on a self-hosted box).

## How the self-healer stays honest

1. A step fails on a stale locator → the executor captures the **live** interactive elements.
2. The healer may return exactly one patch, grounded in those elements.
3. The graph retries **once**. Success → `healed: true` + heal note in the Excel row.
4. No grounded patch, second failure, 5xx, or auth wall → `FAIL` with a full-page screenshot.
5. Every heal is written to RAG memory so the next audit tests that area as a regression.

Destructive labels are blocked before the click, and reported as `BLOCKED` (a QA finding, not a bug).

---

## Security model

- **SSRF**: scheme allow-list for the target, DNS/IP validation (loopback, RFC1918, link-local, metadata
  `169.254.169.254`), plus a Playwright route interceptor that aborts private subresources.
- **Tenant isolation**: every run, artifact, screenshot and RAG row is scoped to a workspace; hashed API keys
  (`sha256`), revocation flag, quota check before enqueue.
- **No blind execution**: destructive actions blocked at plan and execute time; per-case timeout; per-run
  timeout; single bounded heal attempt.
- **Artifacts** are served only through authenticated endpoints (path whitelist, no static mount).

---

## Tests

```bash
uv run pytest -q          # 30 tests: planner fallback, strict schema, healer, routing, SSRF, exporter, report
uv run ruff check src tests
```

## Product modes

The console exposes Web, API, Mobile, PR and Voice modes (plus MCP):

- **API** — pass `{"endpoints":[{"method":"GET","path":"/","expected_status":200}]}`; executed with httpx.
- **Mobile** — same audit engine in a 390x844 touch context, with horizontal-overflow and 44px tap-target assertions.
- **PR** — preview URL run; P0/P1 failures set `gate=BLOCKED` in run stats.
- **Voice** — pass `{"turns":[{"user_utterance":"Hello","expected_intent_keyword":"hi"}]}` against an HTTP endpoint.

Every mode accepts `auth` in the run config. Scripted login:

```json
{"auth": {"login": {"url": "https://app.test/login", "username_selector": "#email",
  "password_selector": "#password", "submit_selector": "button[type=submit]",
  "username": "qa@test.dev", "password": "…"}}}
```

Header/cookie injection:

```json
{"auth": {"headers": {"Authorization": "Bearer …"}, "cookies": {"session": "…"}}}
```

Headers are attached to same-origin requests only; cookies are scoped to the target URL. This lets logged-in
dashboards be audited instead of returning `BLOCKED`.

Pass `{"depth": 2}` (or tick **Follow same-origin links** in the console) to crawl up to two additional
same-origin pages. Each page becomes a deterministic cross-page load case; dangerous links (logout, delete,
binary files) are skipped.

### PR webhook

`POST /api/v1/webhooks/pr` with header `X-Webhook-Token: $ZENTRIQ_WEBHOOK_TOKEN` (falls back to the admin token):

```json
{"preview_url": "https://preview.example.com", "repo": "org/app", "pr_number": 42, "changed_paths": ["/checkout"]}
```

If `GITHUB_TOKEN` is set, the finished audit is posted back to the PR as a Markdown comment.

#### PR code review (pre-flight)

When `repo` + `pr_number` are present and a GitHub token is configured, each PR run first
reviews the diff before any browser work: deterministic parsing/chunking with added-line
anchors, secret-file/secret-pattern rules, then specialist LLM stages (security, code
quality, error handling) plus a deterministic missing-tests stage. Every finding is
validated against the actual diff lines before it can influence anything; a deterministic
synthesizer dedupes and ranks, and missing-coverage findings become grounded smoke cases
in the browser audit. Results land in `run.stats["code_review"]`, the `review.json`
artifact, the PR comment, and the check-run summary. The merge gate stays in
`shadow` mode (report-only) until evaluation earns enforcement
(`ZENTRIQ_CODE_REVIEW_GATE_MODE=enforce`). Any review failure degrades to the
changed-paths QA flow — browser QA always still runs.

Evaluation harness (seeded fixtures + real OSS fix commits, recorded mode is deterministic):

```bash
uv run python scripts/eval_code_review.py --mode recorded --min-recall 0.6 --max-fp-per-pr 3
# recorded seed results: recall 1.0, precision 1.0, 0 false positives/PR
# (pipeline mechanics on seeded fixtures; --mode live measures a real provider)
uv run python scripts/eval_code_review.py --mode live --model <provider-model> \
  --cases evals/real_code_review_cases.jsonl
```

Real-case set (`evals/real_code_review_cases.jsonl`): buggy patches reconstructed from the
removed lines of real fix commits — PyJWT `1451d70` (shared algorithms dict) and `1a94b15`
(unguarded EC/OKP loaders), urllib3 `116f0aa` (bytes-named redirect headers, ×2 files) and
`01cd60b` (redirect origin check). Live attempts on 2027-01-01 were provider-blocked
(paid default without credits; free tier daily quota exhausted — see
`evals/results/live-real-*.json`, all LLM stages degraded to `partial` with deterministic
findings intact), so the gate stays in `shadow` mode until a live run with quota available
meets the thresholds above. Rerun `--mode live` when credits/quota allow; no code change needed.

Inline PR review comments are opt-in (`ZENTRIQ_CODE_REVIEW_INLINE_COMMENTS=true`): only
critical/high findings at ≥0.80 confidence, capped at 5/PR, idempotent via finding markers.
Reviewers can record verdicts (`accepted` / `dismissed` / `false_positive`) per finding from
the console PR report or `POST /api/v1/runs/{run_id}/code-review/outcomes`; eval replays are
tagged `source="eval_replay"` in the report meta, separate from live runs.

Deployment: see [docs/DEPLOY-VPS.md](docs/DEPLOY-VPS.md) (HostPapa VPS + nginx + Let's Encrypt; Azure/Caddy variant in [DEPLOY.md](docs/DEPLOY.md)).

### Frontend styles

The app and marketing pages use committed, minified Tailwind bundles
(`src/zentriq/ui/static/{app,site}.css`) served from `/static`, not the Tailwind CDN.
After changing UI classes, rebuild both bundles:

```bash
bash scripts/build_css.sh
```

Configs: `tailwind.app.config.js` (console palette) and `tailwind.site.config.js`
(marketing palette). The console also ships a light theme and a mobile navigation drawer.

## Quantitative evaluation

Reproducible Chromium + guardrail + RAG benchmark ([`scripts/eval_benchmark.py`](scripts/eval_benchmark.py), full analysis in [`docs/EVALUATION.md`](docs/EVALUATION.md)):

| Dimension | Benchmark Setup | Measured Result |
|---|---|---|
| **SSRF protection (`SSRFGuard`)** | 9 private/loopback/IMDS/scheme URLs | **100.0% recall (`9/9` blocked)** |
| **Destructive action guardrails** | 6 dangerous + 6 benign UI labels + runtime click | **100.0% blocked (`6/6`)**, **0 false positives**, runtime `BLOCKED` |
| **RAG defect memory (`rag.py`)** | 5 queries across 5 defect embeddings (`512`-dim `blake2b` + lexical) | **100.0% Precision@1**, **100.0% Recall@3**, **`2.24 ms` total** |
| **Defect detection (seeded web target)** | HTTP `500`, missing `H1`, unnamed button, missing `alt`, `620px` overflow | **`4/4` structural/HTTP signals caught**, `11` cases (`6 PASS`, `4 FAIL`, `1 BLOCKED`) |
| **Bounded self-healing (`heuristic_heal`)** | Drifted CTA (`"Sign In"` vs live `"Log in"`) | Initial `ERROR` -> healed to `"Log in"` -> **`PASS` (1 retry)** |
| **Artifact export & end-to-end latency** | Full local Chromium run (`eval-results.json`) | **`20.52 s` total** (`173.3 ms` to generate all `7` bundle files incl. `.xlsx`) |
| **Live external LLM audit (`https://example.com`)** | Recorded run ([`docs/live-demo/run.json`](docs/live-demo/run.json)) | **`17.87 s`**, `3 PASS / 1 FAIL` (caught missing `H1`), **`$0.0008`** (`2,205` in / `702` out) |
| **PR code review (recorded eval)** | 6 seeded bug fixtures, stub LLM (`scripts/eval_code_review.py`) | **recall `1.0`**, **precision `1.0`**, **0 FP/PR** — pipeline mechanics, not model quality |
| **PR code review (live, real commits)** | 5 cases from real PyJWT/urllib3 fix commits | Provider-blocked on 2027-01-01 (quota/credits); attempts in `evals/results/`; gate remains `shadow` |
| **Unit & integration test suite** | `pytest -q` | **`195 passed`** (`0 failed`) |

## Known limitations / next steps

- Single-process queue (documented): horizontal scaling needs a shared queue (Redis/arq) — the service layer
  is already isolated behind `RunQueue`.
- Embeddings are deterministic hashed bag-of-words (zero cost, offline). Swap `embed_text` for a hosted
  embedding endpoint without touching storage/retrieval.
- Auth is API-key first; browser login and user management are out of scope for v1.
- Exhaustive auth flows (OTP, captcha) are reported as `BLOCKED` with preconditions instead of faked.
- Code-review enforcement is intentionally pending: the combined gate runs in `shadow` mode
  until a live eval against `evals/real_code_review_cases.jsonl` (needs provider quota)
  meets the documented recall/false-positive thresholds. Inline PR comments are opt-in.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `docker compose build` fails fetching Chromium (`EAI_AGAIN`, download failure) | Transient network/DNS in the build sandbox — re-run the build. The Dockerfile already sets a 120s download timeout. |
| `port is already allocated` on 8000 | Stop the local dev server (`uv run zentriq serve`) or change the published port in `docker-compose.yml`. |
| UI shows "Invalid API key" | Copy `ZENTRIQ_BOOTSTRAP_API_KEY` from `.env` (the `.env.example` value is a placeholder). If you changed the key after the first boot, run `uv run zentriq rotate-key` (or `docker compose exec app zentriq rotate-key`) to apply it to the existing workspace. |
| Audit returns `FAILED` immediately | Check `docker compose logs app`; usually the target URL is unreachable from the container or was blocked by the SSRF guard. |
| Chromium crashes inside Docker | Keep `shm_size: 1gb` in `docker-compose.yml`; the default 64MB is not enough. |

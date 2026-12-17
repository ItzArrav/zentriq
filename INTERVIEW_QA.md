# Zentriq — Interview Q&A Grind (Easy → Hard)

> Companion to [`PROJECT_BIBLE.md`](PROJECT_BIBLE.md). Every answer is grounded in this repo.
> Use it for job-switch prep: deep project mastery, fundamentals, hard security/architecture,
> real incident debugging, system design, and behavioral rounds.
>
> **How to drill:** cover the answer, say it out loud in 30–90 seconds, then check the key bullets.
> For hard questions, always structure: **context → decision → how implemented → trade-off → what I’d improve**.

---

## Table of Contents

1. [Pitch & Project Story](#1-pitch--project-story)
2. [Easy — Fundamentals & Product Basics](#2-easy--fundamentals--product-basics)
3. [Medium — Backend, DB, Auth, AI, Browser](#3-medium--backend-db-auth-ai-browser)
4. [Hard — Architecture & Deep Implementation](#4-hard--architecture--deep-implementation)
5. [Real Incidents We Debugged](#5-real-incidents-we-debugged)
6. [System Design / Scaling Questions](#6-system-design--scaling-questions)
7. [Deployment, DevOps & Operations](#7-deployment-devops--operations)
8. [Behavioral / STAR Answers](#8-behavioral--star-answers)
9. [Rapid Fire One-Liners](#9-rapid-fire-one-liners)
10. [Questions to Ask the Interviewer](#10-questions-to-ask-the-interviewer)
11. [Resume Bullets & Numbers](#11-resume-bullets--numbers)
12. [Red Flags / What Not To Say](#12-red-flags--what-not-to-say)

---

## 1. Pitch & Project Story

### Q1. Tell me about Zentriq in 30 seconds.
Zentriq is an autonomous QA audit platform I built with FastAPI, LangGraph, Playwright and Postgres/pgvector. You give it a staging URL; it crawls the page in real Chromium with a pruned DOM, recalls past defects from pgvector memory, plans a P0–P3 test matrix, executes it deterministically in Playwright with one bounded locator heal, and exports an Excel workbook, runnable pytest suite, GitHub Actions gate, screenshots, JSONs and a zip. It’s multi-tenant, hardened for arbitrary untrusted URLs, supports PR-diff-aware test selection and 13 BYO AI providers, and is live at zentriq.duckdns.org with 130 tests passing.

### Q2. What problem does it solve?
QA teams and indie developers need proof before a release: a test matrix, real browser execution, failure evidence, and code they can keep running in CI. Writing/maintaining Playwright tests is slow and brittle; letting an LLM drive browsing is non-deterministic and dangerous. Zentriq keeps the LLM for structured planning and locator repair, but execution is deterministic Playwright, guardrailed, and auditable.

### Q3. What’s the 2-minute architecture story?
Flow:
1. `POST /api/v1/runs` validates target SSRF/allowlist/quota, stores encrypted auth config, inserts Run and queues it in an in-process asyncio `RunQueue`.
2. LangGraph runs `crawl → rag → plan → execute ⟲ heal → report`.
3. `crawl` prunes DOM + telemetry + Lighthouse; `rag` retrieves workspace/domain defect memories from pgvector; `plan` builds P0–P3 cases (LLM strict JSON or deterministic fallback), applies PR risk and smart selection; `execute` runs Playwright actions with telemetry, fresh page per case, bounded heal; `report` builds stability/optimization and exports Excel/Markdown/pytest/CI/JSON/zip.
4. SSE streams persisted/live events to the console. Artifacts live on a volume and are served through authenticated endpoints. Postgres stores runs, plans, events, history, audit logs, RAG memory and tenant data.
5. On the VPS it runs hardened: UID 1000, read-only rootfs, cap-drop ALL, 1.5GB memory cap, static bridge, host iptables egress firewall blocking metadata/RFC1918, rate limits, HMAC webhooks, redaction, prompt-injection guardrails, 30-day retention, structured audit trail.

### Q4. What are you most proud of?
Two things:
- **Deterministic-first architecture with honest fallbacks:** it still completes audits without an LLM key, marks unsupported evidence as unavailable instead of faking pass, and restricts self-healing to one locator retry.
- **The security/reliability hardening:** SSRF + fresh DNS per request + OS firewall against rebinding, prompt-injection wrapping + secret redaction before LLM/DB/logs, encrypted BYO keys, and real incident fixes like browser crash recovery and Lighthouse process-group cleanup.

### Q5. What is the tech stack?
Python 3.12, FastAPI, Pydantic v2, async SQLAlchemy + asyncpg, PostgreSQL 16 + pgvector, LangGraph, LangChain core prompt wrappers, Playwright/Chromium, Lighthouse CLI (Node 22), openpyxl, Pillow, httpx, MCP server (`mcp`), PyJWT/cryptography (Fernet, RS256), pytest/pytest-asyncio, Ruff, Tailwind (compiled static CSS), vanilla HTML/JS.

### Q6. What are the main product modes?
`web` (desktop Playwright audit), `mobile` (390×844 + touch/44px checks), `pr` (PR diff metadata, risk rules, baseline/selection/PR report, GitHub integration), `api` (HTTP contract checks via httpx), and `voice` (text/audio turns with edge-tts/espeak + optional Groq Whisper).

### Q7. Why call it “autonomous” if execution is deterministic?
Autonomy is in the pipeline: it crawls, plans, executes, attempts bounded repair, writes evidence and artifacts without human steps. Determinism is in the executor: the model proposes grounded cases/locators, but the browser only performs exact listed action types and block destructive actions. “Deterministic rules first, LLM where it adds leverage” is the philosophy.

---

## 2. Easy — Fundamentals & Product Basics

### Q8. What is FastAPI and why did you choose it?
A modern Python async web framework built on Starlette/Pydantic, with dependency injection, automatic OpenAPI docs and validation. I chose it because the product is API-first + SSE + async browser/DB work, and Pydantic validation fits the strict-schema LLM planner workflow. Bonus: it also serves the HTML pages, so deployment is a single process.

### Q9. What is asynchronous programming in Python and why does it matter here?
Async lets one event loop interleave I/O-bound work (DB queries, httpx requests, Playwright browser calls, SSE streams) without blocking threads. In Zentriq a run can wait on browser navigation or an LLM HTTP call while the server handles API requests/other run events.

### Q10. What is Pydantic used for?
Typed request/response schemas, LLM output validation (`PlannerOutput`, `PlannedCase`, `HealPatch`, `FixProposal`), internal contracts (`TestPlan`, `TestCase`, `TestSelectionReport`, `OptimizationReport`), and settings. Pydantic validates/coerces JSON and drives JSON schema generation.

### Q11. Difference between `PlannedCase` and `TestCase`?
`PlannedCase` is the exact LLM output contract (id, priority, category, technique, role, title, preconditions, test_data, steps, action_type, locator_strategy, target_locator, expected_result, automation_notes). `TestCase` extends it with runtime-only fields: status, healed, heal_note, actual_result, screenshot_path, elapsed_ms, telemetry, mobile, origin, route, tags, retries, original_locator, defect_matches, optimization, selected/selection_reason, flakiness_score, pass_rate, p95_duration_ms, history_runs.

### Q12. What is REST and how does Zentriq follow it?
Resource-oriented HTTP endpoints under `/api/v1/*` with verbs: `GET /runs`, `POST /runs`, `GET /runs/{id}`, `DELETE /api-keys/{id}`, artifacts subresources. Responses use standard HTTP codes (201/202/400/401/403/404/409/422/429). Not purist REST everywhere: RPC-style actions like `/runs/{id}/fix`, `/suite/run`, `/assistant`, `/settings/llm`.

### Q13. Why use 202 Accepted for creating a run?
Audits execute asynchronously in the background queue. POST validates/queues and immediately returns `{run_id, status:"QUEUED", events_url, poll_url}` instead of blocking for minutes. The client polls or subscribes to SSE.

### Q14. What are common HTTP status codes used here?
- 202 run queued; 201 created resources; 204 deletes
- 400 business/validation; 401 missing/invalid/revoked key or OAuth/signature; 403 forbidden/admin; 404 not owned/not found
- 409 duplicate active URL or existing account; 422 Pydantic shape errors; 429 quota exhausted or rate limit; 503 bootstrap workspace missing.

### Q15. What is SSE and why not WebSockets?
SSE is server→client one-way streaming over HTTP (`text/event-stream`), auto-reconnect friendly, simple through nginx. Audit updates are one-way, so SSE suffices. WebSockets would add bidirectional handshake/proxy complexity with no benefit. SSE endpoint subscribes first, replays persisted `run_events` with seq > last_seen to avoid race/duplicates, sends 20s keepalive, ends on run completion/failure.

### Q16. What is PostgreSQL and why not MongoDB?
Relational integrity for multi-tenant workspaces/users/quotas/keys, joins and transactions, plus pgvector for embeddings, JSONB for evolving plans/stats. MongoDB would be fine for documents but weaker for relational tenancy/quota transaction patterns and adds separate vector infra.

### Q17. What is pgvector?
Postgres extension for vector columns and similarity indexes. Zentriq stores 512-d embeddings in `rag_memories.embedding`, uses cosine distance (`<=>`) and an HNSW index (`vector_cosine_ops`), scoped by `workspace_id` and `domain`. Recall happens on every audit; failures/heals/testability findings are embedded back.

### Q18. What is an embedding? How does RAG work in Zentriq?
An embedding maps text to a numeric vector so semantically related text is nearby. Zentriq RAG: `remember_plan` extracts failures/heals/testability findings, creates deterministic hashed bag-of-words 512-d vectors (blake2b signed feature hashing, L2 normalized), stores them in pgvector; retrieval does cosine top 20 then lexical rerank (0.75 similarity + 0.25 token overlap), returns top 6 into the planner prompt.

### Q19. What is LangGraph?
A framework to model agent workflows as stateful graphs: typed state, nodes (functions), conditional edges and cycles. I used `StateGraph(QAState)` with nodes crawl/rag/plan/execute/heal/report. Conditional edges bound healing: execute→heal only if `last_error` and `heal_attempts < 1`; recursion limit 400 to allow many cases.

### Q20. What is Playwright? Why not requests/BeautifulSoup?
Playwright drives real Chromium (JS, CSS, network, clicks, typing, screenshots, viewport/touch). Requests+BeautifulSoup can’t verify runtime errors, responsive layout, interactive forms, accessibility semantics or actual browser behavior. Playwright also gives route interception (SSRF enforcement per request) and locators with auto-waiting.

### Q21. What is a locator strategy in Zentriq?
Ordered ways to find an element: `test_id`, `label`, `placeholder`, `text`, `role`, `css` (usually grounded `#id`), `url`, `none` (page-level checks). Executor scans visible matches up to 6 and falls back to same-origin frames.

### Q22. Why is `none` used for smoke/viewport/accessibility?
Those are page-level checks not tied to a specific element; target empty avoids fake locators. `_ground_case` forces them to `none`.

### Q23. What is the self-healing policy?
At most one retry per case, locator drift only. If first execution returns locator ERROR, route to healer. Healer uses LLM or deterministic fuzzy matcher against live elements filtered by action (never maps fill to a button or click to a text field). If patch is safe and target changed, retry once; second failure finalizes FAIL with screenshot. Real app crashes/5xx/auth walls aren’t healed over; destructive controls are blocked.

### Q24. What is DOM pruning and why?
Rather than sending the entire HTML to the model, `PRUNE_JS` extracts only visible interactive/structural nodes (links/buttons/inputs/selects/textareas/headings) up to 120 elements, with tag, role, accessible name, label, placeholder, text, href, test_id, element_id, required/maxlength, plus a11y/performance/telemetry signals. This cuts tokens (~80% fewer than raw HTML), noise and prompt-injection surface.

### Q25. What is a P0–P3 test matrix?
Priority tiers: P0 page-load/smoke integrity, active errors, auth/search/core smoke; P1 core journeys, validation, navigation; P2 BVA/ECP, negative/boundary/XSS, responsive; P3 accessibility/locator hygiene/minor UI. Planner and fallback assign priority; report optimizations can promote risk.

### Q26. What are the deliverables of a run?
Excel workbook (`zentriq_report.xlsx`), Markdown plan, runnable pytest suite, optimized pytest suite, GitHub Actions workflow, `test_plan.json`, `test_selection.json` (PR runs), `optimization_report.json`, `audit.json`, `fix.patch` (fixer), screenshots/landing, visual diff if baseline, zip bundle.

### Q27. What is an API key and how is it stored?
Raw key `zq_live_...` returned once; DB stores SHA-256 hash + prefix. On request, `require_api_key` hashes incoming key, joins API keys/workspaces, rejects missing/invalid/revoked, updates last_used_at, attaches workspace. Raw key never stored.

### Q28. Hashing vs encryption — where is each used?
Hashing (one-way): API keys SHA-256, passwords scrypt, OAuth connect tokens SHA-256, GitHub App/JWT signatures. Encryption (reversible): workspace BYO LLM keys, encrypted admin login password, run auth config headers/cookies/login using Fernet derived from `ZENTRIQ_SECRET_KEY`. API key hashes never need decrypting; encrypted secrets are decrypted only at execution time.

### Q29. What is OAuth 2.0 in simple terms?
Authorization delegation: app redirects user to provider with client_id, redirect_uri, scope, state; user consents; provider redirects back with code; server exchanges code + client_secret server-side for tokens; app validates identity claims and signs user in. Zentriq implements authorization code flow for Google and GitHub, then issues workspace API key through one-time hashed connect token.

### Q30. What is an HMAC and where is it used?
Hash-based message authentication code using a shared secret; proves integrity/authenticity. Used for GitHub webhook `X-Hub-Signature-256` over raw body, for OAuth state signing (`nonce|expiry`), and GitHub App JWT RSA signing (JWT not HMAC). Constant-time `hmac.compare_digest` used.

### Q31. What is a rate limiter?
Controls requests per identity/window to prevent abuse/cost explosions. Zentriq has async sliding-window limiter (in-memory deques per scope:IP and scope:token; scopes api/runs/mcp; 120/20/60 per min), auth attempt limiter (signup/login/oauth per IP/hour), returns 429 with `Retry-After`/`X-RateLimit-*`.

### Q32. What is Docker and why containerize?
Packaging app + Chromium/Node/Lighthouse/deps into reproducible image, isolate filesystem/process/network/memory. Compose runs app + Postgres/pgvector + Mailpit on a private bridge network; app hardened (UID 1000, read-only rootfs, cap-drop ALL, tmpfs, mem/pids limits).

### Q33. What is the difference between a fresh page and fresh context?
A page is a tab/share context; a browser context is isolated cookies/cache/storage. Zentriq uses one context per run for auth/cookies reuse, but fresh page per case for isolation; on crashes `recover()` rebuilds context/browser (re-applying cookies/headers/routes).

### Q34. What is the default fallback when no LLM key exists?
Deterministic planner (`fallback_plan`) builds smoke, telemetry regressions, form validation/boundary/XSS, primary/secondary controls, navigation, viewport and accessibility cases from DOM snapshot; heuristic healer fuzzy matches locators; reports still generated. Run stats show `via: deterministic`, planner heuristic badge and planner error if LLM failed.

### Q35. What are the security headers/checks in the site audit?
HSTS, CSP, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, X-Frame-Options/CSP frame-ancestors, HTTPS/mixed content/external noopener, plus SEO (title/description/canonical/robots/OG), accessibility (lang/h1/names/alt/viewport/skip link), performance (TTFB/load/LCP/CLS/transfer weight). Missing evidence is `info`, never pass.

### Q36. What is the difference between `FAILED` run and a FAIL test case?
`FAILED` = infrastructure failure (timeout, exception, interrupted/browser failure) → run not completed, quota refunded, no deliverable guarantee. `COMPLETED` with FAIL cases = audit completed, real test failures found; quota retained, report shows failures.

### Q37. What does Claude/Grok/Gemini mean in your provider list?
Anthropic (Claude) via Anthropic Messages API with forced tool schema, Google Gemini via generateContent JSON mode, xAI (Grok) via OpenAI-compatible API, plus OpenCode Console/Go, OpenRouter, OpenAI, Groq, DeepSeek, Mistral, Together, Ollama and Custom OpenAI-compatible.

### Q38. What is an MCP server?
Model Context Protocol server exposing tools to IDE agents (Claude Code, Cursor, OpenCode). Zentriq exposes stdio (`zentriq mcp`) and Streamable HTTP at `/mcp` with tools: run audit, get run, run suite, fix repo, file issues, search defects. HTTP requires X-API-Key/Bearer; stdio uses bootstrap env.

---

## 3. Medium — Backend, DB, Auth, AI, Browser

### Q39. Walk me through `POST /api/v1/runs` internals.
- Rate-limit middleware (IP+token bucket) runs first.
- `require_api_key` resolves workspace.
- `create_run_record`: SSRF `validate_target(req.url)` (scheme/credentials/DNS public; SSRF error → 400; DNS timeout message), allowed_domains check, duplicate active URL check (QUEUED/RUNNING same workspace+url → 409 RunConflict), quota `consume_audit_credit` (exhausted → 429), config merge (cases, `triggered_by=api`), encrypt auth secrets, insert Run(status QUEUED), commit.
- Enqueue run_id in RunQueue; return 202.

### Q40. How does FastAPI dependency injection work in your auth?
`Depends(require_api_key)` is declared on endpoints; FastAPI calls dependency per request, raises `HTTPException(401)` on failure, returns the `Workspace` object; endpoint args get it. Admin endpoints use `Header` + `Depends(require_admin)`. SSE endpoint reads Request headers manually because StreamingResponse auth needs custom handling.

### Q41. Why did you use `async with get_session()` everywhere, and what’s the session pitfall?
SQLAlchemy async session per operation; context manager closes/rolls back if needed. Must avoid holding one session across long browser/LLM calls (locks/connection held), avoid lazy-loading after commit (`expire_on_commit=False` configured), avoid concurrent use of one AsyncSession across tasks; get fresh sessions for persistence/event writes. In Process_run we open short sessions per DB step; `_finish_run` uses one transaction at end.

### Q42. JSONB plan + normalized projection — why both?
Plan JSONB preserves exact schema/contract for regenerating reports and exports across schema changes; `run_cases` projection gives fast queryable fields for history/analytics; `case_run_history` gives stability; `audit_logs` structured. Trade-off: write duplication/consistency risk is handled by populating at same lifecycle points.

### Q43. How does pgvector retrieval work exactly?
`embed_text(query)` hashes tokens to 512 dimensions signed; SQL selects `RagMemory` and `embedding.cosine_distance(qvec)`, filters workspace and optional domain, orders by distance limit max(top_k*4,20); Python rescores `0.75*(1-distance)+0.25*lexical_overlap(query, title+content)` then returns top_k. Index HNSW cosine (`m=16` default, `ef_construction` default via pgvector) created in `init_db`. Workspace/domain filter preserves tenancy.

### Q44. What are limitations of hashed bag-of-words embeddings?
- No semantic understanding of synonyms/context, only token overlap/statistical proximity (sublinear TF normalizes).
- Hash collisions possible (512 dims) and long-doc noise.
- Not comparable to transformer embeddings; 512-dim chosen for offline cost.
Why chosen: zero cost, deterministic, works offline, easy swap via `embed_text`. If swapping to hosted model: update embed function + dimension migration + reindex memories.

### Q45. How does the planner schema survive different model providers?
`PlannerOutput` Pydantic model → `sanitize_strict_schema` removes defaults/formats/titles, sets `additionalProperties=false` and all properties `required` recursively. OpenAI-compatible providers get `response_format=json_schema`; if 4xx, retry `json_object`; if still 4xx, retry without response_format; Anthropic gets forced tool call with `input_schema`; Gemini gets JSON mime + schema text. Response validated; tolerant normalization fills minor drift; failures fallback deterministic with `planner_error` recorded.

### Q46. What exactly did normalization fix for free GLM?
GLM returned cases missing `action_type` / `locator_strategy` and findings missing `fix_recommendation`; validation failed and wasted a request. `_normalize_planner_payload`:
- accepts aliases (`action`/`strategy`/`expected`/etc.), infers grounded defaults from title/category/technique/target, maps steps string→list, validates categories/priorities, fills missing finding/triage fields, drops invalid entries, rejects unrecognizable payloads so garbage still falls back.
Then existing `_ground_case` still drops hallucinated DOM targets.

### Q47. How does LLM provider key precedence work?
Resolution: workspace's encrypted key for active provider → if provider is OpenRouter only, deployment `OPENROUTER_API_KEY` → otherwise no key/deterministic fallback. Other providers do NOT silently use server OpenRouter key (prevents wrong provider billing/confusion). Key source recorded (`workspace`/`server`/`none`) in `/me` and run stats. Custom/ollama can run keyless under SSRF/private-target rules.

### Q48. How did you store BYO keys securely?
Per provider in workspace settings `llm_keys[provider] = {enc: Fernet(key), hint: mask}`; hint first 10…last 4 only (never raw/encrypted blob in API responses). Validation occurs live on save before storing; 401/403 rejects with safe provider message; remove deletes key. Encryption key = base64.urlsafe_b64encode(sha256(ZENTRIQ_SECRET_KEY)); changing secret key makes old ciphertext undecryptable. Run config auth is separately encrypted and stripped at finish.

### Q49. Explain the Google OAuth flow in Zentriq.
`/auth/google` generates HMAC-signed state (`nonce|expiry 600s|sig`) → Google authorize with openid/email/profile → `/auth/google/callback`:
- rate limit, error/code/state checks;
- exchange code server-side at `oauth2.googleapis.com/token` using client id/secret/redirect;
- verify `id_token` against Google JWKS (`PyJWKClient`), audience=client_id, issuer accounts.google.com, exp, `sub`, email; require `email_verified`;
- upsert: match google_sub, else verified email (link existing user, keep password), else provision trial workspace+owner+API key+usage;
- create one-time hashed connect token (in-memory, 10min) and redirect `/app?connect=...`;
- frontend exchanges token at `/api/v1/auth/connect/exchange` exactly once for API key, stores localStorage, boots console.
Why connect token? We don't want to leak API key in URL/history/referrer. Why direct `/app`? Users considered onboarding `?step=org` an extra “account creation” step; workspace is already provisioned server-side.

### Q50. Explain GitHub OAuth flow and differences.
`/auth/github` → github.com/login/oauth/authorize with `read:user user:email` + HMAC state → callback exchanges code at `github.com/login/oauth/access_token` (JSON accept), fetches `/user` + `/user/emails`, requires at least one verified email, prefers primary verified; upserts by github_id then verified email else provisions workspace; same one-time connect token exchange. Separate config `GITHUB_OAUTH_CLIENT_ID/SECRET` from `GITHUB_TOKEN` used for API actions.

### Q51. What are OAuth security pitfalls and how are they handled?
- CSRF: signed expiring `state` checked; tampering/expiry fails safely.
- Code interception: client secret exchange server-side; redirect URI exact registered.
- Fake token: verify provider id_token signature/JWKS/aud/iss/exp; GitHub token used directly against GitHub API.
- Unverified email / account takeover: require email_verified/verified GitHub email; linking only on verified email or provider subject ID.
- Token leakage in URL: only one-time hashed connect token, short TTL, single use.
- Rate limiting callback, safe error messages, no internal exception leak.
Not implemented yet: PKCE for public clients (not needed server-side client with secret), nonce binding to browser session cookie (state is stateless HMAC; replay window 10min, one-time code exchange mitigates).

### Q52. How does webhook verification work?
`/api/v1/webhooks/pr` and `/github` accept `Request`, `X-Hub-Signature-256`, `X-GitHub-Event`, legacy token. When `GITHUB_WEBHOOK_SECRET` set: compute `sha256=` HMAC of raw body with secret, constant-time compare; invalid/missing → 401; legacy token path disabled when secret configured. When secret empty: compare `X-Webhook-Token` with `ZENTRIQ_WEBHOOK_TOKEN` or admin token. Payload normalized for preview payload or GitHub `pull_request`/`deployment_status` (repo, pr_number, head_sha, preview URL); queues PR run attached to bootstrap workspace with config triggered_by github-webhook. Improvement: replay protection timestamp/event id not yet implemented (GitHub retries); secrets rotation.

### Q53. Explain browser session lifecycle in a run.
Service starts `BrowserSession` before graph (after target validation/login handling); `start()` launches async_playwright + Chromium with args + creates one context (cookies auth applied, default timeouts, `route("**/*", _route)`, WebSocket guard if supported). Crawl opens/closes page per capture. For each case execute opens fresh page, closes previous after new page; on crash recovery rebuilds context/browser; on finish browser always closed in finally. Context reuse retains auth/cookies; fresh page isolates cases.

### Q54. Why did you have to handle browser page crash recovery?
YouTube/heavy pages can crash Chromium renderer (memory, OS limits); earlier `new_page()` failed and exception killed whole graph → run FAILED with remaining cases unexecuted. Added `BrowserSession.recover()` (close/recreate context, relaunch browser if disconnected, reapply cookies/headers/routes) and execute-node catch: new page before closing previous (avoids closing-last-page race), silent recovery on success, case-level FAIL if unrecoverable, run continues. Verified 0 warnings on YouTube run.

### Q55. How does Lighthouse run and how prevent it from stealing memory?
`lighthouse.py` launches Lighthouse CLI as subprocess with noise flags, `--output=json`, only-categories, `--max-wait-for-load=25000`, Chrome path from Playwright. Runs in own process group (`start_new_session=True`); on timeout (40s) or exit, `os.killpg(pgid, SIGKILL)` cleans lighthouse + child Chrome. Normalization handles scores/metrics/failed audits; any error returns `LighthouseAudit(available=False, error=...)` → truthful skipped status, never blocks audit.

### Q56. Why is one page per case slower, and why keep it?
Fresh page ensures clean DOM/route/telemetry per case and avoids leaked navigation/state; cost is navigation time on heavy sites (~6–30s/case). We kept isolation and raised budget to 360s; future optimization could reuse page for pure smoke/error checks or parallelize independent browsers per run (memory permitting).

### Q57. Explain per-case timeout and global timeout composition.
Executor wraps `_perform` in `asyncio.wait_for(MAX_CASE_SECONDS=45)`; Playwright navigation timeouts 25s/default 9s; whole graph invocation wrapped in `asyncio.wait_for(effective_run_timeout())` where `effective = min(ZENTRIQ_RUN_TIMEOUT_SEC, ZENTRIQ_AUDIT_TIMEOUT_SEC)` default 360s; timeout exception persists partial plan, marks FAILED, refunds quota, emits run_failed; browser closed finally. HTTP products also wrapped.

### Q58. How is SSE race between queue start and client connect solved?
SSE endpoint subscribes to bus queue first, then reads persisted `run_events` history, yields those with seq > last_seq, then reads live queue skipping events seq <= last_seq; keepalive timeout checks DB status to close if completed while away. EventBus increments seq under lock and persists/broadcasts redacted event. Thus no missed initial events, no duplicates, reconnect via EventSource works.

### Q59. What is the difference between `run_events` and in-memory EventBus?
EventBus is fast in-process pub/sub for live SSE; `run_events` is durable DB history for replay/reconnect/audit. EventBus `_seq` in memory is not synchronized across restarts/multiple workers; DB has seq per run. On restart, event seq could restart at 1 — single-worker deployment tolerated; for multi-worker use Redis/DB sequence.

### Q60. How does the RunQueue scheduler work?
`RunQueue.start`: `ensure_bootstrap`, mark stale QUEUED/RUNNING runs FAILED, create scheduler task, retention task, spawn N worker tasks pulling `asyncio.Queue`. Scheduler `_schedule_loop` every 20s queries due enabled schedules (`next_run_at <= now`), creates run for schedule workspace (triggered_by schedule), enqueues, sets next_run_at/last_run; on RunConflict delay 5min; on error retry next interval. Stop cancels tasks and awaits them.

### Q61. How is quota handled and why refunds?
`consume_audit_credit` inside create transaction checks current `UsagePeriod.audits_used < workspace.monthly_audit_limit` else PermissionError→429; increments audits_used. Any `FAILED` run (infra failure: timeout, crash, interrupted) gets quota refunded once (`quota_refunded` flag) and decrements audits_used; completed runs with failed test cases still count. Tokens/cost accumulated into UsagePeriod at finish. Rate/quota errors use 429.

### Q62. What is test selection and how does it decide?
`select_impacted_cases` runs in plan_node after plan generation/PR risk. For PR/diff metadata:
- changed_paths normalized routes; changed_files/deleted_files derive routes (pages/app/routes/views) + tokens
- case routes from `tc.route`/url target/steps/title; case tokens from title/route/target/steps/tags/expected/category/technique
- match affected route, token/tag overlap, defect_matches from `match_defects`, always_run_tags/cases
- if none selected → P0 cases; else first case; never zero.
Sets `tc.selected`/`selection_reason`; queue filters selected; `TestSelectionReport` with per-case reasons/matched routes/tokens; exported JSON; disabled via config or no diff => all selected.

### Q63. How is stability/flakiness computed?
Stable case key = SHA1(`normalized route | action_type | normalized title`) because TC IDs repeat across runs. Load last 4 rows from `case_run_history` for key + current result = last 5; pass_rate = passes/runs; `flakiness_score = round(4*p*(1-p),2)` if runs>=2 else 0; p95 nearest-rank of durations; statuses, prior_pass_count, enough_history runs>=3. Optimization uses it; network/timeout failure with prior passes is not stale. History recorded once/run idempotently.

### Q64. Why not use case ID as stability key?
Generated IDs are re-assigned `TC-001..` per plan based on sorting/dedupe; same ID can refer to different test across runs and same behavior can move IDs. Route/action/normalized title gives semantic stability. Trade-off: title changes create new history series.

### Q65. Explain optimization buckets and non-destructive guarantee.
Input user cases normalized (title/priority/route/tags/steps/assertions/selector/test data; origin external). Optimizer only copies cases; never deletes/mutates original arrays in place. Buckets:
- promoted: failed, retry/heal, telemetry slow/failed/server, PR changed route, defect memory matches → elevated priority
- locator_hardened: CSS/fragile/healed/failed target → recommended strategy/locator grounded from DOM via `_suggest_locator`
- merge_candidate: same route+action+expected/title low-signal duplicates → related IDs
- stale_candidate: failed with target not found/404/low-signal and no prior passes (network exceptions with prior passes exempt)
Counts + reasons + suggested priority; optional LLM only refines wording, not buckets/counts. Optimized pytest copy generated separately.

### Q66. How does PR risk work and how does baseline comparison fit?
PR risk deterministic rules run before/without LLM on changed/deleted paths: migrations/SQL→database_migration high P0; auth/session/jwt/security/middleware/permission/rbac/acl/crypto/password/login→auth_security high P0; CI/workflow/Dockerfile/compose→ci_workflow medium P1; dependency manifests→dependency_manifest medium P1; deleted paths→deleted_route medium P1. Affected routes extracted; cases elevated. Baseline comparison picks requested baseline_run_id or latest prior completed same URL; matches cases by `(action_type, normalized title)`, ignores unselected; counts regressions/fixed/unchanged/new/baseline_only; visual diff landing screenshot via Pillow.

### Q67. How does repo fixer avoid damaging a user repo?
- Shallow clone into isolated temp dir; only allowed text source extensions, size/path limits.
- Hard deny sensitive path segments/names: `.env*`, Dockerfile/compose, `.github`/workflows, CI/config/manifests/locks, tests, auth/session/security/middleware/token/credential/env/login, node_modules etc.
- LLM prompt wraps findings/source in untrusted delimiters, asks strict `FixProposal` path/rationale/edits[old_text,new_text]; edits must match exactly once and be within char caps; final `_is_allowed_path` filter drops anything not allowed.
- Deterministic fallback for HTML head meta/lang/H1/touch targets; dry-run returns diff only; branch/commit/push/PR only when enabled and token available; token scrubbed from diff/error.

### Q68. How does generated pytest suite run and map results?
`scaffolder.generate_pytest_suite` writes one Playwright sync test per case with helpers/locator strategies/A11Y_JS, skips BLOCKED cases; `suite_runner.run_generated_suite` runs subprocess `python -m pytest ... --junitxml`, optional `-k` filter from case_ids, timeout 180s/kill, parses JUnit XML mapping testcase names to case IDs, statuses passed/failed/error/skipped, durations/messages; counts; status passed/failed/timeout/missing/no_tests; output tail; API stores last_suite_run in run.stats.

### Q69. How does Excel report get built?
`reporter.py` uses openpyxl Workbook: Summary sheet (run metadata, counts, risk info, bar/line chart of results), Results sheet (table: id, priority, category, technique, role, title, steps, expected, actual, status, healed, elapsed, screenshot etc. with fills), Defects sheet (telemetry triage + failed cases), Testability sheet (findings + site audit details); conditional formatting; width/freeze. Metadata from `_finish_run` (model/via/elapsed/tokens/cost/generated/utilization/status).

### Q70. Why do `events.emit` failures not break runs?
Telemetry is best-effort; DB write in try/except pass; if Postgres transient issue or seq error, audit continues; live SSE subscribers still get event. Trade-off: some run events could be lost while core plan/results still persisted; acceptable for observability vs availability.

### Q71. How does the UI keep state and handle auth?
Console vanilla JS state object `S` (key, me, runId, plan, selected, es, runs, filter, logs, events, drawer tab, demo, etc.). Key loaded from localStorage `zq_key`; login/signup/OAuth exchange writes it; API helper injects `X-API-Key`; 401 opens key modal; sign out clears key; theme/skip flags localStorage. Fast DOM rendering via template strings with `esc()` escaping; SSE EventSource updates rows/metrics/drawer; request helpers use fetch with JSON; demo uses static fixtures with no key.

### Q72. What was done in the UI unslop pass?
Removed AI-slop signs: uppercase tracked mono labels → sentence-case 10.5px medium; 400 one-off sizes consolidated to 10–15px scale; weights reduced (700/800/900 → ≤600, 400–500 hierarchy); inline SVG icons one size/stroke; gradient/glow/hype copy removed; honest states (no fake badges); spacing rhythm; logo weights; signup password ticks real (unmet `·`, met `✓`, invalid h-4.5 class fixed); landing hero rebuilt as ink band with real checklist card + live pipeline; Ask AI moved to compact header modal; sidebar recent runs removed; times local timezone; console logo goes `/app`. Verified via Playwright across desktop/mobile (0 overflow, 0 JS errors).

### Q73. How does Ask Zentriq answer questions?
`POST /api/v1/assistant`: loads recent runs (6) + workspace usage + product knowledge (`knowledge_search` from `knowledge/zentriq.md`) + latest plan cases; deterministic fallback answer (summarizes latest completed audit/failures or knowledge); if LLM enabled for workspace/provider or server key, calls strict `ASSISTANT_SCHEMA` JSON `{answer}` with workspace active model/config; returns answer + model/run count. Doesn't consume audit quota (not in /runs), no dedicated per-assistant rate limit beyond API global.

### Q74. How does site audit handle missing evidence?
Every check derives from snapshot or response headers; missing values produce `status="info"` with “not captured” detail (e.g., missing LCP/CLS/TTFB, Lighthouse unavailable, no images); never marked pass. Lighthouse failure result includes error text and `available=False`; site audit inserts info check. This “truthful unavailable” principle is used in UI/report.

### Q75. Explain multi-tenancy in this app.
Workspace row is tenant boundary; `require_api_key` resolves workspace; every DB query filters workspace_id; artifacts/screenshots require key + workspace run ownership + server-built path; RAG memory filtered workspace+domain; quotas per workspace; allowed_domains configurable per workspace; users unique per workspace email but `find_account`/signup email global uniqueness for login (one account email global, workspace membership per workspace); provider keys per workspace; MCP stdio bootstrap workspace vs HTTP key workspace; admin routes use admin token.

### Q76. What is the purpose of `audit.py` and what does risk score mean?
Builds/records structured audit per run: actor (`api/mcp/cli/schedule/github-webhook` from config triggered_by), target redacted URL/host, product, status, gate, risk score/level, `blocked_ssrf` (only security block reasons), security samples, full `blocked_requests_by_reason` (transparency includes media/DNS), injection attempts/samples, secrets redacted, token usage, counts, selection; persisted to `audit_logs` and `audit.json`; endpoint `/api/v1/runs/{id}/audit`. Risk score: PR risk (low/medium/high base + signals + blocked) or non-PR security score (blocked/injection); YouTube media/DNS no longer inflate it.

### Q77. How does retention cleanup work?
`run_retention_cleanup`: artifact TTL default 30d, history 30d; iterates `/app/data/runs`: deletes zip files older TTL; deletes run dirs older TTL; in recent dirs deletes old screenshots and TTL files (`test_selection.json`, `visual_diff.png`, `fix.patch`, `audit.json`); then deletes `CaseRunHistory` rows older cutoff in Postgres; returns counts. Triggered hourly in background task, CLI `zentriq cleanup`, admin endpoint. Run/audit/rag/event DB rows are not deleted by this worker.

### Q78. Why did you add `test_selection.json` and selection reasons?
User/engineer trust: skipped tests must be explainable; selection report shows mode, counts, matched routes/files, per-case reasons; exported JSON; console/drawer shows skipped reasons; scheduler falls back to P0/first if nothing matched. This avoids “why didn’t it test my feature?” ambiguity and prevents zero-test runs.

### Q79. How does mobile mode differ from web?
`product == "mobile"` uses mobile viewport 390×844, mobile user agent, touch enabled; `_augment_plan` ensures mobile check (44px tap target + no overflow), `capture_case` resizes/screenshot mobile; mobile report includes MobileMetrics; Playwright context `is_mobile=True has_touch=True`; Lighthouse mobile trace runs regardless if enabled. On desktop, viewport checks still run at 390×844 via set_viewport_size.

### Q80. How does API product mode work?
`build_api_plan` creates `API-###` TestCase per endpoint spec (method/path/expected_status/max_ms/headers/body); `execute_api` uses httpx to send request, measures latency, checks status/expected/max_ms, sets PASS/FAIL and actual HTTP/status/latency/size; generated pytest HTTP suite; same report/optimizer/stability pipeline (no Playwright). Rate/quotas same.

### Q81. How does voice mode work?
`build_voice_plan` creates `VOC-###` turns from config turns (utterance/expected keyword/max_ms); `execute_voice` sends JSON `{message, channel:"voice"}` via httpx and checks status/keyword/latency; optional audio mode: synthesize with edge-tts (or espeak fallback), upload multipart audio, optionally transcribe with Groq Whisper, verify transcript/keyword; stores results in same plan/report. Uses httpx not browser.

### Q82. What is the difference between code-point caching and no caching in your AI pipeline?
We intentionally don't cache LLM or embedding results: deterministic fresh test generation, no stale/wrong outputs, no cross-tenant leakage, and cost is bounded by one planner call + at most one healer call per failing case. Caching applies only to safe metadata (DNS validation, OpenRouter balance, rate-limit windows, settings/knowledge singletons, browser context within a run).

### Q83. Explain why API key auth instead of JWT sessions.
API/MCP/CLI are primary clients; API keys work universally (CI, agents), are easily rotated/revoked, hash-stored, no server session/cookie/CSRF; frontend simply stores key in localStorage. OAuth flows bridge to same key auth via one-time connect token, so no parallel session system needed. Trade-off: browser UX lacks refresh/session expiry/MFA; can add session layer later.

### Q84. What happens if two API keys request same URL concurrently?
`create_run_record` inside session checks active Run for workspace_id+url+status in (QUEUED,RUNNING) → raises RunConflict→409 “An audit for this URL is already queued or running.” Different URLs can queue concurrently; workers bounded by `ZENTRIQ_MAX_CONCURRENCY`. There’s still a tiny race between check and insert without unique DB constraint; future unique partial index on active status/url could make it atomic. Quota consumption happens in same session after checks; if insertion fails? transaction rollback semantics should be verified.

### Q85. What happens on server restart mid-run?
On startup `RunQueue.start` calls `fail_stale_runs()` which marks QUEUED/RUNNING as FAILED with “Interrupted by server restart”; browser/process gone. Partial plan may exist in DB; failed run quota refunded; SSE clients see final state via polling/history. Scheduler/retention tasks restart.

### Q86. How is screenshot/v diff handled and whose baseline?
`_visual_regression` compares current landing screenshot to latest previous COMPLETED run same workspace+url (or requested baseline? visual uses previous completed same URL; baseline comparison uses requested/baseline_url) via Pillow converting RGB/resizing, diff grayscale threshold >16 changed px percentage, saves `visual_diff.png`; returns pct/changed_px/dimensions/baseline id; if missing baseline no diff, truthful. Report shows visual Δ% and baseline screenshot availability.

---

## 4. Hard — Architecture & Deep Implementation

### Q87. Explain SSRF protections end-to-end (layers).
1. **Input validation** `SSRFGuard.validate_target`: only http/https, hostname, no URL credentials; DNS resolve with retries; all IPs must be public (private/loopback/link-local/metadata/CGNAT/reserved/multicast/unspecified). DNS failure distinct error.
2. **Request interception** `BrowserSession._route`: only http/https/ws/wss; blocked schemes file/chrome/chrome-extension/devtools/view-source/javascript/data/blob/about/ftp/jar/vbscript/edge/brave; reject missing host/credentials; guard.allow_request re-resolves DNS fresh on every request (bypass cache) and checks all IPs public; block schemes/resource policy media; route.abort("blockedbyclient"); WebSocket guard similarly; headers only sent same-origin.
3. **Deep-link/nav** target route validates same; `goto` only http/https; executor cross-page same-origin check.
4. **Network isolation** Docker read-only/non-root/capdrop; host iptables DOCKER-USER chain drops app container `.4` to metadata `169.254/16`, `100.64/10`, loopback, `10/8`, `172.16/12`, `192.168/16`, `0/8` (allow established + db `.2:5432` + mailpit `.3:1025/8025`); INPUT chain blocks app-sourced new host access. Even if app guard bypassed/DNS rebinds, OS blocks private targets.
5. **Private override** `ZENTRIQ_ALLOW_PRIVATE_TARGETS=false` default; true only trusted/self-host (also enables Ollama/private custom endpoints with SSRF caveat).
Trade-offs: fresh DNS per subresource adds latency/DNS load; host firewall requires root/systemd at deploy; public internet allowed (targets).

### Q88. What is DNS rebinding and how does your code resist it?
DNS rebinding: attacker's domain resolves to public IP during validation, then (TTL/rebind) to 127.0.0.1/metadata when browser connects, bypassing naive one-time validation. Defenses:
- `allow_request` does **fresh resolution per request** (`host_is_public_fresh` bypasses `_resolve_cache`) and checks every resolved IP public.
- Dedicated Chromium request interception runs before connect; plus WebSocket guard.
- OS firewall drops container egress to private/metadata even if Chromium goes around.
- Cards still face TOCTOU between check and Chromium's own DNS resolution; OS firewall is the primary backstop; a stronger future option is local egress proxy pinning resolved IP / Chromium `--host-resolver-rules` for single host or network namespace policies. Our `validate_target` uses cached host_is_public for initial check (performance), but route guard is fresh.

### Q89. Why did you use `--no-sandbox` inside Docker? Is that safe?
Playwright Chromium in a hardened container without SysAdmin/userns often fails with sandbox disabled syscalls; `--no-sandbox` disables Chromium's own sandbox but container itself is non-root (UID1000), read-only rootfs, `cap_drop: ALL`, `no-new-privileges`, seccomp/default Docker profile, pids limit, and host egress firewall; risk is mitigated at container/host layer. Ideal future: dedicated browser sidecar with gVisor/Firecracker/user namespaces and Chromium sandbox enabled, seccomp profile. Trade-off: compatibility vs defense-in-depth; documented.

### Q90. How does the host firewall script work and why root/systemd?
Script `apply-egress-firewall.sh` creates iptables chain `ZENTRIQ-EGRESS` and inserts jump in `DOCKER-USER` (top), plus `ZENTRIQ-EGRESS-IN` in INPUT. Rules:
- allow RELATED/ESTABLISHED, app `.4`→db `.2:5432`, app→mailpit `.3:1025/8025` RETURN;
- drop app source to `169.254/16` metadata, `100.64/10`, `127/8`, `10/8`, `172.16/12`, `192.168/16`, `0/8`; app any else RETURN (public internet allowed).
- INPUT chain allows established replies first (otherwise published port/health checks timeout), then drops new app-sourced host traffic.
Idempotent (uses -N/-F/`-C` checks), `--remove` cleans. systemd unit oneshot `After=docker.service`, enabled to reapply after reboot. Needs root; app container has cap_drop ALL so cannot modify firewall itself (prevents compromise from disabling egress rules). Trade-off: static IPs must match compose; changes require update script/env.

### Q91. Why memory/timeout tuning mattered and how do you reason about it?
Initial 90s audit cap + Lighthouse 75s + container 1GB killed real runs: Taplink crawl+Lighthouse 73s + 9 cases × ~6s = >90s; YouTube page + Lighthouse caused Chromium `Target crashed` (renderer/Chrome under memory pressure). Reasoning:
- Separate budget: Lighthouse 40s (max-wait 25s) and audit 360s cap, effective min(requested,cap).
- Container 1.5GB; V8 heap cap = 50% of per-context budget (512MB) leaving headroom for browser process/Lighthouse Chrome; shm 256MB; `--disable-dev-shm-usage`; disabled background services.
- Lighthouse own process group killed on timeout/exit so dead trace doesn't orphan Chrome.
- Page lifecycle opens next blank page before closing previous; silent `recover()` rebuilds context/browser on crash; case-level fail if unrecoverable; never kill run.
- Remaining limitation: 2GB host RAM limits concurrency; heavy sites still slow; future browser sidecar/worker pool and larger host.

### Q92. How do you guarantee report correctness when tests are failing due to locators vs app bugs?
Root causes fixed:
- Deterministic planner for unnamed input now picks CSS `#id` grounded to snapshot element_id (YouTube `#search_query`), not `text search_query` which isn't visible.
- Healer candidates filtered by action: fill only input/textarea/select/textbox; click only non-fields or submit/button; prevents fuzzy match to Search button causing `.fill` error.
- Grounding `_ground_case` accepts CSS `#id` only if element id exists; still drops hallucinated selectors.
- Accessibility naming aligned between crawler PRUNE_JS and executor A11Y_JS: don't synthesize accessible name from id/name attributes; both now flag unnamed input.
- Site audit warn titles truthful; missing evidence info not pass.
- Audit risk counts only security relevant block reasons; media blocks and DNS-unresolved excluded from `blocked_ssrf` but kept in `blocked_requests_by_reason`.
- Distinguish failed run infra times out vs completed with FAIL cases; failed refunded; tests 130 cover report correctness regression.

### Q93. Explain async cancellation and resource cleanup in FastAPI/Python.
When client disconnects/fastapi request cancelled or `asyncio.wait_for` times out, `CancelledError` propagates; must close browser in `finally`, `try/finally` around context managers, kill subprocess/killpg, cancel background tasks in lifespan shutdown; don't swallow `CancelledError` in generic `except Exception`? In Python 3.8+ `CancelledError` inherits BaseException? Actually inherits BaseException since 3.8, so `except Exception` doesn't catch cancellation; good. `process_run` catches `TimeoutError` (from wait_for) and persists partial plan/fails; `finally` closes session. SSE generator unsubscribe in finally; EventBus queues bounded 500 drop if full. RunQueue stop cancels tasks and awaits them-ish.

### Q94. How would you make rate limiting/OAuth connect tokens/event bus distributed?
Replace in-memory `SlidingWindowLimiter` with Redis Lua sliding window / sorted set per key; OAuth connect tokens in Redis with `SETEX` + GETDEL for single-use (or hashed DB row with expiry); EventBus pub/sub in Redis Streams/pubsub or Postgres LISTEN/NOTIFY for cross-worker SSE, plus DB seq sequence to avoid collisions; RunQueue Redis queue (arq/Celery/RQ) with visibility timeout/ack; settings/cache Redis optional. Keep interfaces behind small classes (`RateLimiter`, `EventBus`, `RunQueue`) so swap is isolated. Trade-off: complexity/latency/ops; current single-node design simpler.

### Q95. Analyze the quota/refund race and how to harden.
`create_run_record` reads active run, consumes credit, inserts run in a single DB session transaction; concurrent requests from same workspace could both pass active check before commit; no unique partial constraint. Fix: unique partial index on `(workspace_id, url)` where status in ('QUEUED','RUNNING') (or advisory lock), SELECT ... FOR UPDATE on Workspace/UsagePeriod row to serialize quota consumption; make consume_audit_credit atomic UPDATE `audits_used = audits_used+1 WHERE ... < limit RETURNING`. Refund idempotent via `quota_refunded` boolean; ensure `_finish_run` runs once per run (queue single delivery now; distributed queue needs ack/idempotency lock). Tests could simulate concurrent requests.

### Q96. How would you add Alembic migrations with zero downtime?
Generate baseline Alembic revision from current models; replace `create_all`/ALTERs with `alembic upgrade head` at deploy/entrypoint (or migration job); for zero downtime use expand-contract: add nullable columns/tables/indexes concurrently (`CREATE INDEX CONCURRENTLY`), backfill in batches, switch reads/writes with dual-write/feature flag, drop old only after old app instances retire. For pgvector dimension changes: new column/index + backfill + swap. Current `create_all`+additive ALTERs works for single node but no downgrade/history ordering.

### Q97. Prompt injection defense: what does it cover, what are gaps?
Covers: untrusted DOM/telemetry/site pages/RAG/source snippets wrapped in XML with explicit system rule (data not instructions); regex/entropy scanner flags phrases (ignore instructions, reveal prompt/token, approve PR, role change, XML role tags, tool invocation); hits audited/events; secret/PII redaction before prompts/DB/logs; planner/healer/fixer all wrap untrusted; no tool-using agent loop; LLM doesn't directly click or access secrets; patch allowlist; browser guardrails.
Gaps: semantic/paraphrased injections beyond regex; multimodal/screenshot text not OCR'd? (we only send pruned DOM text, not page images to LLM, so screenshot injection not ingested); LLM could encode malicious data in plan fields but grounding/allowlist block effects; model can be socially engineered via benign-looking copy. Defense-in-depth is deterministic execution + allowlists, not prompt-only.

### Q98. Secret redaction: how do you avoid false positives/negatives and secrets in logs?
Patterns target known token formats (Bearer, API keys prefixes, JWT, cookies, secret assignments, URL query secret keys, emails, SSN/card/phone) + high-entropy tokens with alpha+digit and entropy threshold excluding UUIDs; applied to snapshot before events/DB/LLM, plans, RAG, history, audit; `RedactingFilter` on logs; `sanitize_model` revalidates after redaction. False positives possible on normal high-entropy IDs/hashes (redacts useful text) and false negatives on unusual secrets (e.g., raw passwords not key=value) — entropy/regex cannot be perfect; stronger future DLP/context-aware scanning or allowlist patterns. `.env` never logged; errors redacted; encrypted keys never displayed.

### Q99. Why is `sanitize_model` deep-copying + revalidating instead of mutating in place?
Plan/cases are Pydantic models; `redact_obj(plan.model_dump(mode='json'))` gives plain data redacted recursively, then `TestPlan.model_validate(...)` returns validated typed copy; avoids side effects on execution plan? We apply before persistence/events/report; execution retains raw imported test data until done; separate copy prevents redaction from breaking test data execution mid-run. Pydantic revalidation ensures redaction didn't corrupt types. Trade-off: two extra serialization passes per run negligible.

### Q100. Explain error handling in `_finish_run` and why partial plan persistence matters.
Process paths: completed → persist plan, final stats/usage/history/audit/RAG/webhook/GitHub; timeout → persist holder plan, status FAILED, elapsed, error “exceeded Xs budget”, refund, emit run_failed; generic exception → log exception, persist partial plan if exists, finish FAILED, sanitize error. `_finish_run` is central transaction for run status/stats/quota refund/usage/audit/history; outside session side effects webhook/RAG/GitHub wrapped in try/except logs so they never lose run. Partial plan lets user inspect what ran/why timeout; refund keeps fairness.

### Q101. Why is audit risk scoring split between PR risk and security events?
PR risk represents code-review risk (auth/migrations/CI changes) with human-readable signals and level; security audit represents runtime blocked attempts/injection. Mixing unrelated counts was misleading (media blocks inflated YouTube to high). Formula:
- if plan has `pr_risk`: `risk_score = min(100, RISK_BASE[level] + min(20, 4*signals) + min(10, security_blocked))`, level from PR risk.
- else: `score = min(60, 10*security_blocked + 10*injection_attempts)`; level low<20, medium<50, high otherwise.
`blocked_ssrf` only counts reasons in SECURITY_BLOCK_REASONS; full by-reason transparent. Gaps: risk score is heuristic not CVSS; future could weight reason severity/repeat OR.

### Q102. Explain cache coherence problems you consciously avoided.
- DNS cache for validation uses TTL 300s; request guard fresh resolution to avoid rebinding within TTL; cached negative 5s.
- OpenRouter balance cache keyed by SHA-256 key fingerprint so switching workspace key invalidates logically; TTL 120s bounds stale external balance; grant fields included.
- OAuth connect token map lazy-pruned and one-time pop; not shared across workers (documented).
- `get_settings` lru_cache means env changes need process restart; tests mutate same settings object; normal.
- LLM/embedding no cache prevents stale cross-tenant or non-deterministic reuse.
- Browser cache within run can reuse assets across pages; telemetry per page new listener; no global HTTP cache.
- Frontend screenshot object URLs revoked on run change to avoid memory leaks.

### Q103. How would you scale to 100 concurrent audits?
Bottlenecks: single process queue/event bus/rate limiter, single host 2GB RAM, browser processes CPU/RAM, Postgres connection pool (10+20), artifact local disk, SSE memory. Plan:
1. API stateless behind load balancer (Postgres shared); run queue → Redis/Celery/arq; worker fleet pools with concurrency per worker and separate Chromium containers/sidecars; schedules via leader election/cron.
2. Redis for rate limits/OAuth connect tokens/event pubsub/SSE; DB sequence or Redis stream for event seq.
3. Postgres scaling: PgBouncer/read replicas, connection pool tuning, JSONB/partitioning for runs/events, RLS/schema per tenant; pgvector HNSW tuning (ef_search/m) and per-workspace index strategy at large memory count.
4. Object storage S3/MinIO + CDN pre-signed; artifact cleanup via lifecycle; separate report worker if heavy.
5. Observability/metrics/tracing/alerting; backpressure/queue max; quotas enforced atomically; browser resource limits and per-run isolation; caching dashboards.
6. Security at scale: secrets manager, KMS key rotation, per-tenant IP/egress policy, audit log pipeline; SSO/RBAC.
Trade-offs: cost/complexity vs single-node simplicity; move incrementally.

### Q104. How do you test security features without real malicious infrastructure?
Unit tests with fakes/monkeypatches: SSRF guard schemes/private/metadata/IPv6/credentials/DNS failure/rebinding sequence; fake route object to assert browser abort; webhook HMAC computed locally and tampering; encryption roundtrip & plaintext absence; guardrails redaction/injection/wrapper; prompt content assertions with FakeLLM that captures system/user messages (proves token not sent and `<untrusted_page_data>` present); patch boundary `_is_allowed_path` matrix; rate limiter with fake clock; retention with tmp dirs + fake DB session; audit filtering. Live checks: firewall metadata timeout, container read-only/capdrop inspect, rate limit 429, invalid key 401, invalid webhook 401. Gap: no real pen-test/fuzzing/SAST in CI yet; add later.

### Q105. Why keep both `run_cases` and `case_run_history`?
`run_cases` per-run thin projection supports current run views/queries; `case_run_history` across runs with stable `case_key` powers stability/flakiness/p95 and optimization. `run_cases` IDs repeat per plan; cannot compute cross-run stability without semantic key. Both are written in lifecycle; retention cleans history older TTL; run_cases cascades with run.

### Q106. What are the hardest trade-offs in Zentriq?
- **Determinism vs intelligence:** fallback works offline/repeatable but weaker test design than LLM; single heal limits auto-repair but avoids hiding bugs.
- **Security vs compatibility:** `--no-sandbox`, blocking data/blob/about schemes, fresh DNS per request, resource media blocking, strict patch/path allowlists may break some sites/features; mitigated by container/firewall and explicit errors.
- **Cost vs recall:** hashed embeddings zero cost but weaker semantics than transformer embeddings.
- **Single-node simplicity vs scale:** in-memory queue/rate/events easy now but blocker for horizontal scaling; interfaces isolate swaps.
- **Feature breadth vs depth:** many modes/integrations (voice/API/PR/MCP/billing/admin) vs deep coverage; future focus on reliability and real integrations.

### Q107. How would you debug a run timing out only on one site?
Method: query `runs` stats/error + `run_events` timestamps per phase; compare crawl/Lighthouse/plan/case durations; inspect `planner_error`, `lighthouse.error`, console/browser logs; check container memory stats/cgroup events, host memory; rerun with `lighthouse:false`, fewer cases, direct target; inspect case locator/selector failures; check DNS/fresh guard blocked reasons; check new_page crash/recovery warnings. Recent real diagnosis used DB events (taplink crawl 73s + 9 cases; youtube Lighthouse 75s, browser crashes, memory 1GB); fixed by 360s cap, Lighthouse 40s + process group kill, 1.5GB memory, browser recovery, page lifecycle. Future: per-phase budget accounting / early skip Lighthouse if slow snapshot.

### Q108. How would you design reliable AI code patching with safety?
Already implemented approach + improvements: clone repo shallow isolated temp; collect only non-sensitive allowed source files; findings+source wrapped untrusted delimited; strict JSON edits (exact unique old/new) with char/file limits; deterministic fallback; final allowlist/deny path segments; never touch `.env`, workflows, Docker/infra, auth/middleware/security, tests, locks; dry-run diff artifact; branch/PR only when token+open_pr; token scrubbed logs. Future: SAST/lint/typecheck/test suite before PR; signed commits/least-privilege fine-grained App token; human approval; sandboxed patch application/container; rate/cost budgets; audit log.

### Q109. How would you handle multi-tenant data isolation more strongly?
Current workspace_id filters app-level; stronger: Postgres Row-Level Security with session variable `app.workspace_id` set per request/transaction, separate DB roles, per-tenant encryption keys/KMS, per-tenant artifact buckets/prefixes, separate vector memory namespaces, admin break-glass audit; test cross-tenant denial matrix. Also make API key scopes/roles for workspace members (owner/admin/member currently light).

### Q110. Explain how you’d implement idempotency keys for run creation.
Client sends `Idempotency-Key` header; server stores key hash + workspace + request fingerprint + response run_id/status with TTL (e.g., 24h) in Redis/Postgres unique index; on repeat return same 202/run; on payload mismatch 409; combined with active-run dedupe unique partial index; protects retries from double quota charges. Current code has duplicate active URL check but not request idempotency; add tests for concurrent retries.

### Q111. Explain OAuth connect-token vs refreshing API key trade-off.
OAuth callback mints a fresh API key every login (like password login) and returns via one-time connect token; simple, no session revocation table, but each login adds an ApiKey row and old keys remain valid until revoked/cleanup. Better future: create session token table with expiry/refresh, rotate/revoke old keys on logout, show sessions; or reuse a stable key per user/OAuth identity (encrypted) and only rotate on demand. Current trade-off favors CI/API simplicity; docs note old keys remain.

### Q112. How do you prevent the LLM from making the app click destructive controls?
Layered:
1. System prompt instructs never design destructive actions; destructive controls get non-destructive check/note.
2. `is_safe_label` blocks action execution at runtime for destructive vocabulary (delete, remove, destroy, deactivate, cancel subscription, checkout, purchase, pay now, place order, logout/log out/sign out) → `BLOCKED`.
3. Free-plan deterministic fallback never emits destructive actions; click selection picks non-logout links (crawler skips logout links).
4. Healer validates `is_safe_label(patch.target_locator)` and action-filtered candidates; blocked cases skipped in scaffolded pytest suite.
Gaps: synonyms/euphemisms not in word list; future semantic classifier/allowlist by attribute; report marks BLOCKED for manual execution.

### Q113. How do you handle auth-protected apps in audits?
User can provide `config.auth`: headers (Bearer etc.), cookies, login spec (url, username/password, selectors) or saved `use_admin` encrypted admin credentials. Process starts browser, applies headers only same-origin as base target, adds cookies scoped to URL, performs scripted login on page; auth headers/cookies/password encrypted in DB, decrypted only runtime; password stripped from stored config at finish. If missing creds/captcha/OTP → cases requiring auth marked BLOCKED/notes, never faked. Open question: recovery loses logged-in context; could re-login after recover in future.

### Q114. How would you improve retrieval quality beyond token-hash embeddings?
Options: local sentence-transformers (e.g., bge-small) for offline semantic; hybrid BM25 + dense + rerank cross-encoder; store multiple memory kinds/weights; chunk long findings; add metadata filters (priority/category/domain/date); HNSW tuning/ef_search; evaluation set of past failures/labeled recall precision. Migration requires dimension change/new column+reindex; current `embed_text` swap point makes it feasible. Cost: CPU/RAM vs API; privacy considerations.

### Q115. What is the difference between `heal_attempts` and `tc.retries`?
`tc.retries` increments when first execution fails before heal (per case, tracked in history); `state.heal_attempts` graph-level counter ensures only one heal cycle per case; reset to 0 after finalize/advance; route_after_execute checks `last_error` and attempts<1. `original_locator` records pre-heal locator; `healed` boolean/reason in report; stability history includes retries/healed flags.

### Q116. How would you test a browser automation product itself?
Unit tests for grounding/fallback/optimizer/selection/stability; schema/parser tests for LLM outputs; route/guard tests with fake requests; scaffolded pytest generation verified by running suite; local repo-fixer dry-run + push to bare git remote; container/live E2E smoke with Playwright over demo/console pages (0 console errors, responsive, a11y, interactions); live audits against example.com/YouTube and DB/report assertions; security checks firewall/rate limit; missing: full CI E2E matrix, visual regression snapshots, chaos tests, authenticated site fixtures. Add CI workflow running ruff/pytest against Postgres service and a Playwright E2E suite.

### Q117. Explain `append`/consistency behavior in `record_plan_history`.
`record_plan_history` checks existing row by run_id; if exists returns 0 (idempotent); loops plan cases with status PASS/FAIL/BLOCKED only (NOT_RUN skipped) and adds CaseRunHistory with stable key, redacted title/route, status/duration/retries/healed; session commit in `_finish_run` same transaction. Title/route length caps, index for queries. Future: batch insert/bulk upsert for large suites; partition by workspace/time for scale.

### Q118. How do you keep audit logs truthful without leaking secrets?
Samples sanitized with `sanitize_url_for_audit` (scheme/host/port/path only; query/credentials/fragments dropped), injection samples truncated/redacted, target URL redacted, error messages redacted before storing, secrets count is redaction events not plaintext, token usage only from provider response, missing model/cost null/0, risk only security reasons, selection summary counts truthful, full reason breakdown transparent. Audit `details` JSON is same as artifact; never includes API keys/raw auth config. Redaction can over-redact legitimate data (documented).

### Q119. How would you add multi-step workflows/agents while keeping safety?
If adding an agent loop: keep browser action allowlist deterministic; give LLM only read/plan tools; require structured action JSON validated/grounded against DOM; enforce max steps/tokens/time; separate execution worker sandbox; human approval for destructive/irreversible or repo writes; never expose raw secrets/tools in prompt; tool call audit trail; replayable transcripts. Current architecture intentionally keeps LLM out of direct tool execution in browser and repo patch path.

### Q120. Explain `asyncio.Queue` worker stop semantics and potential bugs.
`RunQueue._worker` loops awaiting queue.get; on stop sets `_stopping`, cancels worker tasks; catches CancelledError returns; `finally task_done()` only runs if get succeeded? In current loop try around process_run with finally after get; cancellation during get raises CancelledError outside try? Need check; general best: cancel workers, drain tasks, ensure browser/process cleanup via finally; current code catches CancelledError in worker and returns, finally task_done might be skipped if cancellation during get (queue unfinished tasks not important on shutdown). stop cancels scheduler/retention and awaits with suppress. For graceful shutdown, set stopping then await queue.join with timeout or cancel workers and run process_run finally cleanup; currently active runs cancelled by process shutdown anyway marked stale on restart. Mention improvement.

### Q121. What SQL indexes exist and why?
- workspace slug unique; users workspace/email unique; partial unique google_sub/github_id; api_keys key_hash unique, workspace index; usage workspace/period unique; rag_memories workspace/domain index + HNSW vector cosine; run_events (run_id, seq); case_run_history (workspace_id, case_key, created_at); runs workspace_id index, product index, status index; run_cases run_id; audit_logs run_id unique; invites token_hash unique, workspace index; verified domains unique ws+domain. Trade-off: write cost vs query speed; JSONB not indexed except specific fields in queries (stats->? no GIN yet; future expression/GIN indexes if analytics grow).

### Q122. How does `_fit_plan` guarantee required checks under tight max_cases?
`_normalise` dedupes/sorts priority cap; then `_augment_plan` adds mobile check or changed route cases AFTER normalize; `_fit_plan` normalizes to limit (which might truncate required), then re-adds mobile/changed paths, then if over limit keeps required list (`action_type=="mobile_check"` or title starts "Changed route") first up to limit, fills rest with remaining sorted priority, renumbers TC ids. This ensures product/PR guarantees survive cap; ids stable? renumber sequential may alter original ids but visual; tests verify.

### Q123. What are `route_after_execute` edge cases?
`route_after_execute`: if `last_error` and heal_attempts<1 → heal; elif current_idx>=len(queue) → report; else execute. On second failure execute_node finalizes FAIL, returns last_error="" so routes next/report. `route_after_heal`: if current_idx>=len(queue) → report; else execute. Potential bug: `last_error` lingering after heal? Heal returns heal_attempts=1,last_error="" routing execute; execute with same idx; good. Queue empty? plan_node fallback ensures at least one if plan.test_cases; if no cases? execute could index error; but fallback/plan always smoke case if elements? Could mention guard needed for zero-case plan (future edge).

### Q124. How does `attempt_case` map errors?
Try: `start_url` = base_url or same-origin route; if start_url goto; `_perform` inside wait_for 45s; returns AttemptResult PASS; TimeoutError → ERROR “Case timed out after 45s”; GuardrailBlocked → BLOCKED; Exception → ERROR `${Type}: ${msg}`. Finally detach telemetry. Page reuse across retry; new page per case ensured execute_node. `_perform` exceptions AssertionError/TargetNotFound etc bubble to ERROR, heal decides.

### Q125. How do you ensure generated tests don't include malicious code/injection?
Generated suite built from validated TestCase fields; strings embedded via `_py_str` repr; case/title sanitized? Test data may contain script strings but as string literals; playwright test code uses `page.fill` with literal/repr; filenames slug sanitized; BLOCKED/destructive cases skipped; target URLs validated http/https; cross-origin guarded. Risk: user-supplied test data huge/unexpected chars encoded via repr/truncated (300); generated Python file could still be large; no arbitrary code execution from case fields (no eval); suite runs in subprocess isolated cwd run_dir, still same container permissions (gap: run exported suite in sandbox if tests untrusted). Mention security improvement.

### Q126. How does `run_http_product` differ from graph path and what's missing?
`process_run` branches for product api/voice to `run_http_product`: builds plan (`build_voice_plan`/`build_api_plan`), executes via product_runner HTTP, emits plan/case_end/run_completed, persists plan, `_finish_run` (audit/history/usage), generates report/bundle, zip, artifacts. Missing compared to browser graph: no crawl/RAG/site audit/screenshot/Lighthouse/selection? (plan no selection), no healing, optimizer? `_finish_run` builds audit; reporter; no export `test_plan`? It does write test_plan.json; no `audit.json` externally? `_finish_run` writes audit via artifact_dir; okay. No RAG remember? `_finish_run` remember_plan for plan failures uses fields; maybe failure cases actual results; works. Selection configured PR only, not product api/voice. Timeout wrapper added for HTTP products in process_run.

### Q127. What security consideration is missing from API key storage/rotation?
Keys never expire automatically; many keys from logins accumulate; no scopes; localStorage XSS risk; logout only removes browser key; revocation UI yes. Improve: key created_at/last_used display + auto-expire/old-key cleanup on login; rotate on logout? scoped keys (read/report vs run/admin), key name/prefix UX, webhook/audit for key usage, rate limit per workspace not just key (key rotation could bypass token limit; IP limit still applies but distributed IPs need workspace-level limiter), MFA for admin; Argon2id for passwords.

---

## 5. Real Incidents We Debugged

> These are gold for interviews — they show debugging method and ownership.

### Incident 1 — Every real audit timed out at 90s
**Symptom:** new audit runs failed “Run exceeded 90s budget”, including Taplink/YouTube; tests/user saw failures but crawl was working.
**Debug:** queried `run_events` timestamps: Taplink crawl+Lighthouse 73s, then 9 cases ~6s each >90s; Lighthouse standalone timeout 75s; overall startup ~5s not counted in graph timeout.
**Root cause:** hard audit cap 90s set for safety too tight for Lighthouse + multi-case audits; timeout only wrapped graph; partial-plan failures still charged quota (refund condition required plan None).
**Fix:** effective budget min(run_timeout, audit_timeout) raised to 240 then 360; Lighthouse timeout 40s; all FAILED runs refunded (reconciled existing failed charges); `_finish_run` refund logic; verified example/YouTube runs complete.
**Lesson:** choose budgets from production traces, not guesses; include startup outside graph or wrap whole run; measure phase timings from DB events; make failure accounting fair.

### Incident 2 — Saved OpenRouter key showed “API key expired” and 0 tokens
**Symptom:** run logs showed `planner heuristic`, `0 tokens`, Usage still 3/5; balance $0.00; user thought their $100 credit wasn’t applied or UI bug.
**Debug:** queried latest run stats `planner_error` → `LLMError: OpenRouter 401 {"error":{"message":"API key expired"}}`; inspected workspace settings key hint/encrypted; server-side called OpenRouter `/api/v1/credits` with active key → `{total_credits:0,total_usage:0}` no grant fields; earlier runs tokens counted (7017 cumulative) proving key worked before.
**Root cause:** key expired/rotated on OpenRouter side; UI displayed `configured:true` based on stored key without runtime validity; OpenRouter promo $100 not on that account (grant fields absent); old runs consumed quota correctly, failed runs refunded.
**Fix/behavior:** honest status tells key source/balance; grant-aware balance code; explain tokens 0 = deterministic fallback; Settings save revalidates key; future improvement: runtime key health warning surface (`planner_error` in UI/log) and auto-clear invalid key? (not auto-delete without consent).
**Lesson:** validate external credentials at use time, surface provider errors in run log/UI, separate quota (platform) from BYO credits.

### Incident 3 — Browser `Target crashed` killed whole run on YouTube
**Symptom:** model showed TC-001 PASS then run FAILED `BrowserContext.new_page: Target crashed`; remaining 8 cases never ran; earlier logs showed repeated “browser page could not open; recovering browser” warnings each couple cases.
**Debug:** container memory limit 1GB, Chromium renderer + Lighthouse Chrome pushed memory; page lifecycle closed previous page before opening next causing Playwright context race; Lighthouse timeout `proc.kill()` left child Chrome orphan possibly; no `recover` and execute_node exception escaped graph.
**Fix:** container mem 1.5GB + V8 heap cap 50% (512MB); `BrowserSession.recover()` rebuilds context/browser with cookies/headers/routes; execute_node opens next page before closing previous, silent recovery on success, case-level fail if unrecoverable; Lighthouse `start_new_session`+`killpg`; verified YouTube run completed 145s with 0 recovery warnings, audit risk 0 low.
**Lesson:** process lifecycle and resource limits are part of correctness; test real heavy pages; kill process groups not just parent; avoid close-last-page race; graceful degradation at case level.

### Incident 4 — Report had false failures for YouTube search field
**Symptom:** TC-003/005/006 failed with `Locator.fill ... Element is not an <input>` after self-heal `text:search_query -> role:Search`; report blamed app.
**Debug:** inspected plan target: `search_query` was input `name/id`, not visible text; deterministic planner used name fallback for accessible name and strategy `text`; executor couldn’t find by text; healer fuzzy-matched `Search` button and tried to fill it; `_ground_case`/healer lacked action/tag constraints; snapshot JS treated id/name as accessible name whereas executor A11Y_JS didn’t → site audit said unnamed controls pass while TC-009 failed.
**Fix:** align accessible-name logic in PRUNE_JS to not use title/name/id as accessible name; deterministic field locator prefers test_id/placeholder/label/role/text then CSS `#element_id`; `_ground_case` accepts grounded CSS #id; healer candidates filtered by action (fill only fillable fields, click only non-fields); aligned site audit/TC result; tests added (report correctness).
**Lesson:** report correctness is product trust; grounding must mirror locator semantics; self-healing must respect action invariants; keep source-of-truth naming consistent across crawler/executor/site audit.

### Incident 5 — Audit risk 60/high and blocked_ssrf 23 on YouTube
**Symptom:** audit JSON showed risk 60 high, blocked_ssrf 23 with reasons `private_or_unresolved_host` 12 (googlevideo CDN) and `blocked_resource_type` 11 (media/audio).
**Debug:** checked `audit.json` samples; `dns_unresolved` for googlevideo host wasn’t SSRF; media blocks by resource policy; risk formula treated all blocked as SSRF; repeated identical blocks not deduped.
**Fix:** `allow_request` distinguishes `dns_unresolved` vs `private_host`; dedupe blocked URL+reason; audit `blocked_ssrf`/risk counts only real security reasons; keeps full `blocked_requests_by_reason`; live retest risk 0/low blocked_ssrf 0 with media 4; report a11y consistent too.
**Lesson:** categorize security telemetry honestly; don’t let policy blocks inflate risk; preserve raw counts for transparency.

### Incident 6 — Recent runs showing UTC 06:52 when local was 12:22 PM
**Symptom:** timestamps in recent runs/sidebar looked hours off; user reported “timing in recent runs needs fix”.
**Debug:** UI sliced ISO UTC string `created_at.slice(11,16)` directly; browser local timezone ignored.
**Fix:** helpers `asLocalDate/fmtRunWhen/fmtDateTime/fmtDateOnly` using `new Date(iso).toLocaleTimeString/String`; same-day HH:MM, other days local date+time; applied to recent runs, sidebar (later removed), CI tables, API key dates, invite expiry; verified with timezone Asia/Kolkata `01:35 PM`/`Dec 16, 11:35 PM`. **Lesson:** APIs return timezone-aware ISO; format in client local zone; test with non-UTC timezone.

### Incident 7 — Google OAuth new user landed on “account creation” onboarding then had to sign in again
**Symptom:** clicked Continue with Google, consented, saw onboarding/org page, then sign-in again.
**Root cause:** callback redirected new users to `/onboarding?step=org`; user perceived extra account creation/sign-in; workspace was already provisioned server-side.
**Fix:** redirect both new and returning users to `/app?connect=...`; exchange token there; account auto-created during callback; console Get started checklist serves as onboarding; docs/flow updated. **Lesson:** OAuth callback should complete auth/account in one step; don’t add perceived extra signup gates; direct users to product with progressive onboarding.

### Incident 8 — Settings Models UI: KeyError ‘hint’ on Save
**Symptom:** clicking Save provider showed `KeyError: 'hint'` in UI even though key saved in DB (commit before response failure).
**Debug:** endpoint response read `saved_cfg["hint"]` and `["source"]` but `active_llm_config` returns keys `key_hint`, `key_source`; KeyError after commit caused 500; no-key branch had same mismatch.
**Fix:** correct keys in response/note; verified live save returns 200 with hint/source/note; also made OpenRouter balance workspace-key-aware and cached by key fingerprint; updated wording to distinguish “Your key balance” vs “Deployment key balance”. **Lesson:** centralize config field names/use typed helper; commit before building response can leave partial state; test success path of save not only failure path.

### Incident 9 — Heavy-page timeout after free GLM returned partial schema
**Symptom:** YouTube run earlier timed out 240s and planner heuristic; logs showed `ValidationError: PlannerOutput` for missing action_type/locator_strategy, later missing `testability_findings.fix_recommendation`.
**Fix:** tolerant normalization of cases + nested findings/triage; reject unrecognizable payloads; Lighthouse 40s; budget 360s; tests; free model recommendations. **Lesson:** cheap/reasoning models drift; normalize safely at boundary but keep strict deterministic validation; log planner errors in run stats; test parser with realistic malformed payloads.

### Incident 10 — Sidebar Recent runs overlapped/competed with workspace options; Ask box bulky
**Symptom:** user saw recent runs in sidebar overlapping/cramping nav; Ask input/box noisy; recent runs had raw UUID header and timezone; logo redirected to landing after login.
**Fix:** removed sidebar recent runs (Overview + Results already have run history); nav `flex-1 min-h-0 overflow-y-auto`; removed raw UUID from header (host/product, UUID tooltip); clean URL query stripping; local time; logo href `/app`; Ask moved to compact header modal; sales signup ticks honest; full unslop pass. **Lesson:** remove duplicate UI rather than stacking; use overflow/scroll structure; test small viewport heights and mobile; consistency in navigation mental model.

### Incident 11 — Run showed “Run timed out after 90s” and Usage 1/5 after adding own key
**Symptom:** user thought own API key shouldn’t consume audits / shouldn’t timeout; saw 5 limit etc.
**Debug:** DB showed failed runs with plan/None; old failed timeout run not refunded because refund only when plan is None; 90s cap deployed; own key expired 401; 5 was trial workspace quota not LLM limit.
**Fix:** refund all FAILED runs; reconcile `<5` failed rows in usage_periods (Nooby 0/5); explain quota vs LLM billing; timeout 360; deploy verify; later runs completed 2/5. **Lesson:** distinguish platform quota vs AI provider billing; refund policy must consider partial plans; communicate failed vs completed-with-failures.

### Incident 12 — $100 OpenRouter promo expectation
**Symptom:** new OpenRouter key showed $0.00; user believed $100 free.
**Debug:** called `/api/v1/credits` server-side with active key: `{total_credits:0,total_usage:0}` no grant fields. OpenRouter promo $100 is targeted (e.g., custom-domain email) not universal; creating new API key doesn’t create account credits.
**Fix:** grant-aware balance (future promo grants), clearer UI messaging, free model IDs suggestions (`z-ai/glm-5.3:free`, etc.), guidance rate limits. **Lesson:** external promos are eligibility-bound; verify raw provider response and explain honestly instead of assuming UI bug.

---

## 6. System Design / Scaling Questions

### Q128. Design Zentriq for 10k audits/month, multi-region.
- Stateless API tier behind LB (FastAPI workers), session-less auth via API keys, rate limits Redis; workspace data Postgres primary + read replicas; queues per-region Redis/SQS; worker fleet with browser sidecar/microVM isolation; objects S3/MinIO + CDN; event stream Redis Streams/Kafka or Postgres logical replication; scheduler distributed lock; observability OpenTelemetry/Prometheus/Grafana/Loki; secrets KMS/Vault; per-tenant rate/quota; audit logs to WORM storage; retention lifecycle; disaster recovery (PITR backups, cross-region read replica, artifacts replicated). Trade-offs: cost/consistency/latency; start single-region, scale DB/workers first.

### Q129. How would you redesign the queue for reliability?
Outbox pattern: run creation + outbox event in DB transaction; CDC/relay pushes to queue; workers claim jobs with visibility timeout/ack; retries with backoff, dead-letter queue; idempotency key per run; heartbeats/lease renewal; stale job reclaim; exactly-once side effects via idempotent writes (status transitions with version/conditional updates); separate browser worker pool; graceful shutdown stops claiming and releases. Current in-process queue loses jobs on crash? Stale runs marked failed and user retries; outbox would auto-resume or requeue.

### Q130. Design a distributed rate limiter that supports workspace/token/IP.
Redis sorted set sliding window Lua script (ZREMRANGEBYSCORE + ZCARD + ZADD + EXPIRE, atomic) or token bucket with Lua; keys rate:{scope}:{token_hash} and rate:{scope}:{ip}; return limit/remaining/reset; fail-open vs fail-closed policy (choose fail-open for availability with local fallback or fail-closed for paid abuse); use hashed tokens; sync across API/MCP workers; per-plan config; metrics. Alternatives: nginx limit_req (IP only, not token), Envoy rate limit service, GCRA.

### Q131. Design the AI provider gateway at scale.
Per-provider adapters; key vault per workspace; model catalog/config; routing policy (provider/model preference, fallback chain, cost/latency/quality, rate limits); token budget and cost accounting via pricing table; request/response caching optional (careful tenant isolation); circuit breakers/retries with idempotency; streaming; schema validation/repair; observability tokens/latency/errors; PII redaction; provider quota tracking; secret rotation. Current code is a lean in-process version; extract gateway service when multi-provider high volume.

### Q132. Design RAG memory that scales to millions of memories.
Hybrid search: vector HNSW + lexical BM25 (Postgres full-text tsvector or OpenSearch) + metadata filters (workspace/domain/kind/date/priority); per-tenant filters/partitions; embeddings via local model/batch service; async ingestion queue; dedupe/compaction/retention; relevance eval set + feedback; chunking; re-ranking cross-encoder; versioned embedding dimension with backfill; access control at query level; caching only expensive query embeddings. Keep Postgres+pgvector initially; separate vector DB when >10–100M or QPS demands.

### Q133. Design artifact storage and delivery for large reports.
Stream artifacts to S3/MinIO during report writing (avoid local disk), content-addressed keys workspace/run/type; signed URLs TTL; strict content-type/size; retention lifecycle; cleanup DB references; zip built asynchronously; malware scan? generated by us but user data; dedupe screenshot assets; CDN for public? auth-protected so signed URLs; audit downloads. Current local volume is simple; swap `export_bundle`/artifact server paths behind storage interface.

### Q134. Design webhook ingestion for GitHub at scale.
Verify HMAC raw body first (constant time), check timestamp/replay cache event id, parse event types, enqueue idempotently (delivery id unique), return 202 fast, process async with retries; map repo → workspace/installation; rate limit per installation; store webhook audit; handle GitHub retries idempotently; secret rotation via multiple active secrets; least privilege App tokens. Current endpoint validates HMAC and queues one bootstrap workspace; future multi-tenant app install mapping.

### Q135. Design billing/metering for API/LLM usage.
Usage events table per workspace/run/provider/model/tokens/cost; monthly aggregation; Stripe/Razorpay subscriptions + webhooks idempotent; BYO key vs platform key pricing; quota enforcement atomic; alerts/soft/hard limits; invoices/audit; cost reconciliation with provider APIs; no blocking on billing outage; plan/feature gating. Current has basic UsagePeriod + optional Stripe/Razorpay upgrade webhooks; pricing pages removed; future full metering.

### Q136. Design CI/CD for this project.
GitHub Actions: lint (`ruff`), unit tests with Postgres+pgvector service, frontend CSS generation check, build Docker image, Trivy image scan, dependency audit, smoke tests with Playwright against ephemeral container, staging deploy (compose/ssh/registry), DB migration, blue-green/healthcheck, rollback, artifact retention; branch protection; CODEOWNERS; secrets via OIDC. Tests currently 130; add integration/E2E.

### Q137. How would you implement observability & alerting?
Structured JSON logging with request/run IDs; metrics: runs queued/running/completed/failed, run duration by phase, LLM latency/tokens/cost/provider, browser crashes/recoveries, Lighthouse timeout rate, DB pool, queue depth, rate-limit 429s, error rates; traces propagate run_id through API/graph/DB/LLM; dashboards + alerts (queue age, failure rate, disk usage, memory cgroup); audit log for security events; redact PII/secrets. Current logs+run_events+audit; future OpenTelemetry/Prometheus/Sentry.

---

## 7. Deployment, DevOps & Operations

### Q138. Explain Dockerfile layers/choices.
Base python:3.12-slim; apt minimal deps (curl, certs, libatomic, espeak-ng, git, xz) for Playwright/voice/git; Node 22 + Lighthouse installed globally early for layer cache; Playwright + Chromium installed before copying source so source edits don’t invalidate ~200MB browser layer; copy pyproject/README then src; pip install; copy .env.example; create non-root UID 1000 user, chown /app, chmod browsers readable, `/tmp` sticky; USER 1000. Trade-off: image larger (~browsers/Node) vs reproducible all-in-one worker. Multi-stage could trim build deps/future.

### Q139. Why static IPs and bind to container IP in compose?
Firewall rules need deterministic source/destination IPs; app binds `172.30.0.4:8000` (not 0.0.0.0) so even loopback inside container isn’t listening if Chromium bypassed SSRF to 127.0.0.1:8000; host publishes 127.0.0.1:8000→container; DB .2, mailpit .3; fixed subnet enables iptables DOCKER-USER/INPUT rules and avoids dynamic IP mismatch. Trade-off: static network config must match script env if changed; future network policy labels/CNI.

### Q140. How do you do zero/minimal-downtime deploy here?
`docker compose -f ... up -d --build app` builds new image then recreates app; brief 502 while app starts (~10–15s due startup/bootstrap/DB warm). nginx returns 502 during gap; user refresh needed. Improvements: blue-green with nginx upstream switch, healthcheck + `--wait`, pre-start init/migrations separate job, readiness probe, old container kept until new healthy. Current single instance/host acceptable for personal project; note brief downtime.

### Q141. What env/secrets issues must be handled before production?
Generate strong `ZENTRIQ_SECRET_KEY`, `ZENTRIQBOOTSTRAP_API_KEY`, admin token, DB password; rotate secrets after exposure; `.env` chmod 600 and not in git; never log secrets; OAuth keys stored secrets manager ideally; GitHub token least-privilege fine-grained (pull_requests/issues/contents only needed, or App installation tokens short-lived); backups of Postgres + artifact volume; TLS cert renewal; firewall apply + systemd enabled; monitoring/health alerts; set `PUBLIC_BASE_URL` exact HTTPS for OAuth/webhooks; disable private targets; consider removing/limiting admin endpoints via network.

### Q142. What backups/DR currently missing and how add?
No automated pg_dump/volume backup. Add daily `pg_dump` + WAL archiving/PITR; artifact volume snapshot/rsync to S3; encrypted backups; restore runbook and periodic restore test; store `.env` secrets in secret manager; infrastructure config in git; healthcheck/alert on backup failure; retention on backups.

### Q143. Troubleshooting: `/healthz` 502 after deploy.
Possible: app still initializing (init_db retries/queue start), app crashed/read-only permission, wrong network/port binding, DB not ready, firewall blocking nginx→app reply? We experienced replica app 502 transient during startup; waited/logs healthz returned; also earlier egress INPUT rule initially dropped replies causing timeout—fixed by allowing RELATED/ESTABLISHED before drop. Debug steps: `docker ps`, `docker logs zentriq-app-1`, `docker inspect` memory/readonly/user/net IP, `curl 127.0.0.1:8000/healthz`, DB health, iptables `-S DOCKER-USER/ZENTRIQ-EGRESS`, nginx error log.

### Q144. How is the frontend built/deployed?
Static HTML/JS in `src/zentriq/ui`, Tailwind input configs `tailwind.site.config.js`/`tailwind.app.config.js`, `scripts/build_css.sh` runs npx tailwindcss@3.4.17 generates minified `static/site.css` and `static/app.css`; FastAPI `_page()` reads HTML per request, static mount `/static`; no Node runtime needed except CSS build; browser caches static assets. Deploy copies source in Docker; rebuild CSS before commit/deploy.

### Q145. What is the current host resource profile and why choices?
VPS ~2GB RAM + ~3GB swap; container app mem_limit 1.5GB, DB/pgvector ~small, mailpit small; max concurrency live likely 1 (compose prod default) for predictable memory; Chromium V8 heap 512MB; Lighthouse separate Chrome cap 40s; host firewall. Heavy sites/parallel runs need bigger host or separate worker; swap (1.1–1.2GB used) indicates pressure; future optimize memory footprint/swap.

### Q146. Explain how scheduled audits work and failure cases.
Schedule rows with interval/next_run/last_run/config; scheduler loop every 20s queries due enabled; creates run via `create_run_record` using schedule workspace and config; if run conflict (same URL active) delays 5min; error sets next_run interval; enqueue; update last_run/last_run_id/next_run. Editor only in-process, if app down schedules missed; on restart next_run_at in past runs immediately (could catchup spam); future persistent cron/leader lock/backoff. Also schedule creator API validation? config product etc.

### Q147. Explain API pagination/limits and potential issues.
`GET /runs?limit=20` capped 1–100; admin runs likely limit; RAG search top_k 1–25; members/keys lists; no cursor/offset pagination for large datasets; run events replay entire history (could grow; SSE max queue 500 drop on overflow; DB events unbounded until retention? retention doesn't delete run_events). Future cursor pagination, event retention/partitioning, cap response sizes (plans can be large JSONB; `get_run` returns whole plan; could paginate/summary + artifact). Note as limitation.

### Q148. Explain CORS/CSP/headers and what's missing for UI.
Same-origin app and API so no CORS middleware needed; static UI loaded from FastAPI; API responses not adding CSP/HSTS except nginx TLS; frontend uses inline scripts/styles; no CSP nonce. Improve: nginx security headers (CSP allow self/fonts, frame-ancestors none), Referrer-Policy, Permissions-Policy, HSTS; add SRI for fonts or self-host fonts; cookies not used so CSRF low but XSS localStorage key risk → CSP/DOMPurify escape (already template `esc`). Mention trade-offs with inline JS/CSP.

---

## 8. Behavioral / STAR Answers

### Q149. Tell me about a challenging bug you solved.
STAR: **Situation:** YouTube audits were failing with `Target crashed` and noisy recovery warnings; earlier 90s budget also killed real runs. **Task:** make heavy-page audits complete reliably and reports trustworthy. **Action:** traced `run_events` phase timings and DB error logs; found Lighthouse timeout + memory cap + close-last-page race + orphan Chrome; raised container memory/heap tuning, Lighthouse limit/process-group kill, introduced page lifecycle ordering and `BrowserSession.recover()` with case-level isolation; added tests; verified live. **Result:** YouTube run completed 145s with 0 recovery warnings; later fixed search locator/a11y/risk correctness; 130 tests pass.

### Q150. Tell me about a security decision/trade-off.
STAR: **Situation:** arbitrary URLs + Playwright can reach metadata/internal network or leak prompt secrets. **Task:** harden without breaking normal audits. **Action:** layered SSRF (validation + fresh per-request DNS route interception + scheme block) + OS egress firewall in compose/systemd; XML untrusted wrapping + injection scanner + secret/PII redaction + encrypted config/keys; strict patch allowlist; rate limits + HMAC; audits. **Result:** metadata/internal blocked live; invalid keys/webhooks rejected; no secrets in DB/log samples; documented trade-offs (fresh DNS latency, no-sandbox container compensating controls). **Trade-off:** could break sites using data/about schemes and local Ollama unless explicitly allowed; chose safety default with override.

### Q151. Tell me about a time you had to say “this isn’t fully ready”.
Example: production had 130 tests passing but I listed honest limits: no Alembic, single-node in-memory state, GitHub live token actions unverified due no token, non-OpenRouter cost unavailable, heavy page limits. I didn’t claim enterprise-ready; I gave remaining verifications/roadmap. Shows judgment/ownership.

### Q152. How do you prioritize when many features/issues compete?
Framework: correctness/security first (report truth, crash/timeout recovery, auth/SSRF), then user-blocking UX (login direct, key save bug, timestamps/overlap), then breadth (providers, social auth), then polish (UI unslop). Evidence from live reports/DB/Playwright. Example: paused new UI features to fix report false failures and timeout/refund because trust in QA tool is non-negotiable.

### Q153. Give an example of disagreement or user feedback changing direction.
User said hero/background boring and copy weak; I audited, proposed direction (dark ink QA-lab world, new headline, code-built checklist vs generated image) and asked scope; then rebuilt hero and later fixed `run 4/4` ambiguous summary to `3 pass · 1 fail`. User asked “why still 5?”/“$100 promo?” → verified DB/provider API instead of guessing; corrected UI/balance/refund behavior. Shows user empathy + data-driven.

### Q154. How do you learn/debug unfamiliar problems quickly?
Reproduce → inspect data/logs (DB queries, run_events, container logs/memory/firewall) → minimize hypothesis set → add targeted test/fix → verify live → document lesson. Example fake `KeyError: hint` found by inspecting response helper vs config field; browser warnings traced via process/memory reasoning; OpenRouter promo verified via credits endpoint.

### Q155. How do you ensure code quality in a fast solo project?
Pydantic schemas at boundaries; deterministic modules; 130 tests + ruff; typed async; small module responsibilities; Make/CLI checks; live smoke with Playwright; commit messages; documenting tradeoffs/limitations. Weakness: no CI/E2E yet — next hire/CI setup.

---

## 9. Rapid Fire One-Liners

- **Default API port / internal bind:** 8000; VPS container binds `172.30.0.4:8000`, host publishes `127.0.0.1:8000`.
- **Auth header:** `X-API-Key` or `Authorization: Bearer`.
- **Bootstrap key prefix:** `zq_live_`.
- **OAuth connect token prefix/TTL:** `zq_connect_`, 600s in-memory, hashed, one-time.
- **Google scopes:** `openid email profile`; **GitHub scopes:** `read:user user:email`.
- **Webhook header:** `X-Hub-Signature-256` `sha256=<hex>`; legacy header `X-Webhook-Token`.
- **Password hash:** scrypt (n=16384, r=8, p=1, salt 16B, digest 32B).
- **API key storage:** SHA-256 hex + prefix.
- **Secret encryption:** Fernet key = url-safe base64 of SHA256(`ZENTRIQ_SECRET_KEY`).
- **Embedding dim:** 512; cosine; HNSW index; memory kinds failure/heal/testability.
- **Case statuses:** PASS/FAIL/BLOCKED/NOT_RUN; run statuses QUEUED/RUNNING/COMPLETED/FAILED.
- **Default model (server):** `openai/gpt-4o-mini` planner/healer; free suggestions `z-ai/glm-5.3:free`, `nvidia/nemotron-3.5-super-vl:free`, `recursive/flint-v1.1:free`.
- **Providers:** 13.
- **Max cases default/limit:** 15; queue cap ≤50.
- **Timeouts:** audit 360s cap; Lighthouse 40s (max wait 25s); per-case 45s; OAuth state 600s; connect token 600s; SSE keepalive 20s; queue scheduler 20s; retention hourly.
- **Rate limits/min:** API 120, runs POST 20, MCP 60; auth signup 5/h, login 10/h, OAuth 20/h.
- **Retention:** 30 days artifacts + history; hourly loop; CLI `cleanup`.
- **Flakiness formula:** `4 * p * (1-p)` for ≥2 runs.
- **Stability window:** last 4 prior + current = last 5.
- **Selection fallback:** P0 cases, else first case; never zero.
- **Default container memory:** 1.5GB, swap 1.5GB, pids 256, shm 256MB, V8 heap 512MB.
- **Health:** `GET/HEAD /healthz` → `{ok,pending,workers}`.
- **MCP tools (6):** run_audit, get_run, run_suite, fix_repository, file_issues, search_defects.
- **Artifacts (map):** report, bundle, markdown, pytest, workflow, plan_json, selection, optimization, optimized_pytest, landing, visual, audit.
- **Frontend deps:** none runtime; Tailwind compiled; Geist fonts; localStorage `zq_key`.
- **Tests:** 130 passing; Ruff clean.

---

## 10. Questions to Ask the Interviewer

- How do you balance LLM automation vs deterministic/auditable workflows on your team?
- What does "production-ready" mean here — SLOs, incident process, on-call, security review?
- How are AI provider costs/keys managed across teams and environments?
- What’s your CI/CD/testing maturity; how do you test browser/Playwright systems?
- How do you handle untrusted content/prompt injection in current AI features?
- What are the biggest scaling bottlenecks in your stack today?
- How is multi-tenant isolation enforced (RLS, separate schemas, app-level)?
- What does the on-call/observability setup look like?
- What would success in the first 90 days look like for this role?

---

## 11. Resume Bullets & Numbers

Use these numbers carefully (verify at interview time):
- Built and deployed **Zentriq**, autonomous multi-tenant QA platform (FastAPI, LangGraph, Playwright, PostgreSQL + pgvector), live at `zentriq.duckdns.org`; **130 automated tests**, Ruff clean.
- Designed **deterministic browser execution + bounded LLM self-healing**; grounded P0–P3 planning, strict JSON schemas, schema-drift normalization and deterministic fallbacks achieving useful audits with zero LLM key.
- Implemented **PR-risk rules, diff-aware smart test selection, multi-run flakiness/stability tracking (`4p(1−p)`, p95), non-destructive case optimization**, baseline comparison and report exports (Excel/Markdown/pytest/CI/JSON).
- Hardened execution for arbitrary URLs: **non-root read-only container, cap-drop ALL, 1.5GB memory cap, SSRF guard with fresh per-request DNS, OS egress firewall blocking metadata/RFC1918, prompt-injection wrapping + secret/PII redaction, patch allowlist, rate limits, HMAC webhooks, encrypted BYO secrets, 30-day retention, structured audit trail**.
- Built **13-provider BYO AI key system** (OpenRouter/OpenAI/Anthropic/Gemini/OpenCode/Groq/DeepSeek/Mistral/Together/xAI/Ollama/custom) with live validation, encrypted storage, provider-specific API styles (OpenAI-compatible/Anthropic tool/Gemini JSON), per-provider model config.
- Auth: email/password, **Google OAuth (JWKS id_token)** and **GitHub OAuth** account linking with one-time hashed connect tokens and direct console login.
- Infrastructure: Docker Compose on VPS (Postgres/pgvector, Mailpit, hardened app), static bridge + iptables + systemd egress firewall, SSE real-time UI, admin console, MCP server (`/mcp` + stdio), 19-table schema.
- Incident highlights: fixed 90s timeout/Lighthouse+heavy page failures, browser crash recovery, Lighthouse process-group cleanup, quota refunds, UTF-8? no; timezone, report correctness/a11y/risk, OAuth onboarding and BYO key UX.

---

## 12. Red Flags / What Not To Say

- ❌ Don’t claim “fully enterprise production-ready with no limitations” — say single-node self-hosted production-ready, with explicit limitations (Alembic, Redis scaling, live GitHub token verification, non-OpenRouter cost tracking).
- ❌ Don’t say “LLM controls the browser” — deterministic Playwright execution/grounding and one bounded heal.
- ❌ Don’t say “we hash passwords with SHA” — scrypt; API keys SHA-256 hashes; secrets encrypted Fernet.
- ❌ Don’t say “100% secure” — say layered controls with specific threat model and known gaps (no PKCE/nonce-binding, regex injection limitations, container `--no-sandbox` compensated by container/host isolation).
- ❌ Don’t hide real bugs; use incidents to show systematic debugging (DB events, logs, provider API verification, tests + live verify).
- ❌ Don’t quote “$100 free OpenRouter credits” as guaranteed; promo is targeted/eligibility-based.
- ❌ Don’t overstate token/cost tracking for all providers: OpenRouter provider cost returned; other providers tokens tracked but cost currently `0.0`.
- ❌ Don’t claim tests cover live GitHub/OAuth end-to-end; unit/local mocks + live partial verification, list gaps proactively.
- ✅ Always connect answer to **trust/security/cost/reliability trade-off** and what you’d improve next.

---

*End of interview grind. Re-read the incident section + decision log before every interview — those stories differentiate a builder from a tutorial follower.*

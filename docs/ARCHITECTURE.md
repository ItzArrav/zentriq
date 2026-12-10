# Zentriq architecture

## 1. Goals and non-goals

**Goal:** turn a staging URL into an auditable QA package — a risk-based test matrix, a real execution
record, failure evidence, and automation the customer can keep — without handing the browser to the LLM.

**Non-goals (v1):** billing, browser-based user management, distributed workers, exhaustive auth flows
(OTP/captcha), and "agent clicks whatever it wants" autonomy.

## 2. Pipeline

```mermaid
stateDiagram-v2
    [*] --> crawl
    crawl --> rag
    rag --> plan
    plan --> execute
    execute --> heal: locator failure (heal_attempts < 1)
    heal --> execute: patch grounded & safe
    heal --> execute: no patch (case finalised FAIL)
    execute --> execute: next case
    execute --> report: queue exhausted
    report --> [*]
```

`src/zentriq/graph.py` compiles this with LangGraph (`StateGraph` + conditional edges + a self-loop).
The recursion limit is raised to 400 so a 20-case suite with heals fits comfortably.

### Node contracts

| Node | Reads | Writes | Side effects |
| --- | --- | --- | --- |
| `crawl` | url, browser session | `snapshot` | Loads page, prunes DOM, captures console/page/4xx/5xx, landing screenshot |
| `rag` | url, title, context, workspace | `rag_history` | pgvector cosine search + lexical re-rank |
| `plan` | snapshot, rag_history, role/state, max_cases | `plan`, `queue` | LLM strict-JSON call, fallback, persists plan early |
| `execute` | queue[current_idx], page | results, `current_idx`, `last_error` | One Playwright attempt; finalises PASS/BLOCKED/FAIL |
| `heal` | failed case, error, live elements | patched locator or FAIL | One LLM/heuristic patch, screenshot on give-up |
| `report` | plan, usage, snapshot | `artifacts` | xlsx, markdown, pytest, CI yml, JSON, zip |

### Routing invariants

- `route_after_execute` → `heal` **only** when `last_error` is set and no heal has been attempted yet.
  A second failure is finalised *inside* `execute`, so the graph can never loop.
- `heal` never terminates the run; it always routes back to `execute`, which either retries (idx unchanged)
  or advances (idx + 1).
- A case is finalised exactly once: PASS, BLOCKED, or FAIL.

## 3. Execution semantics

One attempt = `attempt_case()` in `src/zentriq/executor.py`. It never raises; it returns
`{PASS | BLOCKED | ERROR}` plus an actual-result string.

- `smoke_check` — URL + title + zero page errors + zero 5xx.
- `verify_error_handling` — reload and assert the captured signal does not reproduce.
- `viewport_check` — 390×844, `scrollWidth - innerWidth <= 2`.
- `accessibility_check` — accessible names on controls, H1 present, alt text.
- `fill_*` / `click_*` / `verify_navigation` — real user actions via a locator resolved by
  `(strategy, target)` with a visible-first scan (`test_id`, `label`, `placeholder`, `text`, then role list).
- `verify_navigation` counts success if the URL changes, a tab opens, **or** a main-frame navigation
  request is observed (slow third-party destinations must not produce false failures).
- Telemetry is collected per attempt and reset between attempts, so a locator timeout does not inherit the
  previous case's console noise.

Screenshots are full-page and taken at final failure only.

## 4. Data model (Postgres 16 + pgvector)

| Table | Purpose |
| --- | --- |
| `workspaces` | tenant, plan, monthly audit limit |
| `users` | workspace membership (owner/admin/member) |
| `api_keys` | sha256-hashed keys, prefix, `revoked`, `last_used_at` |
| `usage_periods` | per `YYYY-MM`: audits used, tokens in/out, cost USD |
| `runs` | url/context/role, status, full plan JSONB, stats, token/cost, error, timings |
| `run_cases` | thin projection (id, priority, category, status, healed, screenshot) for queries |
| `rag_memories` | workspace + domain scoped failures/heals/testability, `vector(512)` |
| `run_events` | append-only event log for SSE replay and auditability |

The plan is stored twice on purpose: JSONB preserves the exact contract for artifact regeneration, while
`run_cases` keeps history/analytics cheap. Write amplification is negligible at audit scale.

## 5. Events and live UI

`src/zentriq/events.py` is an in-process pub/sub with a monotonically increasing per-run sequence. Each
event is persisted to `run_events` and fanned out to subscribers.

The SSE endpoint subscribes **first**, then replays history, skipping `seq <= last_seen`. This closes the
race between "run started" and "browser connected" without duplicates. A 20s keepalive plus a DB status
check terminates streams for runs that finished while the client was away.

Event types: `run_started`, `phase`, `snapshot`, `rag`, `plan` (includes all cases), `case_start`,
`case_retry`, `heal`, `case_end`, `artifacts`, `run_completed`, `run_failed`.

## 6. RAG design

- **Embeddings**: deterministic hashed bag-of-words (blake2b, signed feature hashing, sublinear TF, L2
  normalised, 512 dims). Zero cost, offline, reproducible across restarts.
- **Retrieval**: cosine distance in pgvector → top 20 candidates → re-rank `0.75 * similarity + 0.25 * lexical
  overlap` against title + content. Domain filter first, workspace filter always.
- **Ingest**: every FAIL, every self-heal, and every testability finding becomes a memory row (max 30/run).
  The planner receives the top 6 memories and is instructed to add regression coverage.
- **Why not LLM embeddings?** Cost per audit and non-determinism. The interface (`embed_text`) is a single
  function; swapping in a hosted embedding model is a one-file change plus a dim migration.

## 7. Multi-tenancy and quotas

- Auth: `X-API-Key` (or `Authorization: Bearer`), sha256 lookup, `revoked` flag, `last_used_at` touch.
- Every API query filters by `workspace_id`; artifacts and screenshots are served through authenticated
  endpoints with a path whitelist (no static mount).
- Quota: `consume_audit_credit` checks and increments the current period inside the request transaction,
  before enqueue. Exhausted → HTTP 429.
- Token/cost: OpenRouter `usage` is accumulated per run, persisted on `runs`, and rolled into
  `usage_periods`, so margin per workspace is observable (`GET /api/v1/me`).
- Provisioning: `POST /api/v1/workspaces` requires `X-Admin-Token`, returns the raw key exactly once.

## 8. Concurrency, failure modes, recovery

- `RunQueue`: `asyncio.Queue` + N workers (`ZENTRIQ_MAX_CONCURRENCY`). Chromium memory is the constraint;
  default is 2. The queue is behind a class boundary so a Redis/arq worker can replace it without touching
  the graph or API.
- Per-run hard timeout (`ZENTRIQ_RUN_TIMEOUT_SEC`, default 240s) via `asyncio.wait_for`; the browser is
  always closed in `finally`.
- On startup, runs left `QUEUED`/`RUNNING` by a previous process are marked `FAILED`
  ("Interrupted by server restart") — no zombie rows.
- Every failure path persists the partial plan and emits `run_failed`; the UI shows the error.
- A crash in RAG ingest or event persistence is logged, never allowed to fail the audit.

## 9. Security

- SSRF: scheme allow-list, credential rejection, DNS resolution checked against loopback/RFC1918/link-local/
  metadata ranges, cached 5 minutes, and enforced on **every** browser request through a route interceptor.
- Guardrails: destructive vocabulary blocked at plan time (prompt) and execute time (hard check) → `BLOCKED`.
- Browser: single context, `--no-sandbox` inside the container, `shm_size: 1gb` (Chromium crashes with the
  64MB default), per-case 45s ceiling, per-run 240s ceiling.
- Secrets: `.env` only; API keys stored hashed; raw keys shown once at creation.

## 10. Cost control

- DOM pruning keeps ~120 interactive elements (~80% fewer tokens than raw HTML).
- The plan is generated **once per audit**, not per step; execution is deterministic Playwright.
- Healer calls are bounded to one per case and only on failure.
- Cheap default models (`gpt-4o-mini` class); token/cost telemetry makes the trade-off measurable.
- Re-runs of a saved suite (exported pytest) cost zero LLM tokens.

## 11. Deliberate tradeoffs

| Decision | Alternative | Why |
| --- | --- | --- |
| Deterministic executor + LLM planner | LLM drives browser step-by-step | Repeatable, cheap, auditable; failures mean app failures, not model drift |
| One heal retry | Unbounded self-healing | Prevents masking real defects; every heal is visible in the report |
| Hashed embeddings | Hosted embeddings | Zero cost/offline; pluggable later |
| In-process queue | Celery/Redis | One deployable, still isolated behind an interface |
| Postgres JSONB plan + projection table | Fully normalised cases | Regeneration fidelity + cheap queries |
| API-key auth | Full user sessions | Matches CI/MCP usage; UI can add OAuth later |

## 12. Scaling path

1. Replace `RunQueue` with a Redis-backed worker pool; keep `process_run` unchanged.
2. Move artifacts to S3/MinIO; serve pre-signed URLs.
3. Force RLS on Postgres (or schema-per-tenant) for hard tenant isolation.
4. Add per-workspace rate limits and a model router (cheap model first, escalate on schema failure).
5. Build an HNSW index tuning pass once memories exceed ~100k rows per workspace.

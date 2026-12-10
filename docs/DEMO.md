# Demo runbook (3–5 minutes)

## Prep

```bash
docker compose up -d --build
# landing: http://localhost:8000    console: http://localhost:8000/app
```

1. Click **API key** and paste `ZENTRIQ_BOOTSTRAP_API_KEY` from `.env`.
2. Confirm the header badge says either your model id (LLM on) or `deterministic planner`.
3. Keep `.env` open in one tab and the console in another.

If you want a clean slate before recording:

```bash
uv run python scripts/reset_demo.py          # local dev
# or, with Docker (artifacts live in a volume):
docker compose exec db psql -U zentriq -d zentriq -c \
  "TRUNCATE runs, run_cases, run_events, rag_memories CASCADE; UPDATE usage_periods SET audits_used=0, tokens_in=0, tokens_out=0, cost_usd=0;"
docker compose down && docker volume rm zentriq_zentriq_data && docker compose up -d
```

## Script

**1. Set up the problem (15s).**
"QA coverage is usually either manual Excel checklists or brittle scripts. Both rot. Zentriq takes a
staging URL and produces an auditable test matrix *and* executable automation in one run."

**2. Run it on a real app (30s).**
URL `https://www.saucedemo.com`, role `guest`, max cases 12,
context: "login form validation, boundary inputs and responsive checks".
Click **Run audit**.

While it streams: "Crawl prunes the DOM to ~120 interactive elements — about 80% fewer tokens than raw
HTML. It recalls past failures for this domain from pgvector, plans P0–P3 cases, then executes them in
headless Chromium."

**3. Point at the matrix (45s).**
- `TC-001` P0 smoke: title, URL, zero page errors, zero 5xx.
- Validation / BVA / XSS cases against the same field but different techniques — that is ECP + BVA,
  not one happy-path script.
- Open one case in the Inspector: action, locator strategy, expected result, actual result.
- If a case was healed, point at the `healed` chip and read the heal note. If a case failed, show the
  screenshot and say "that is a real defect, evidence attached."

**4. Show the deliverables (45s).**
Click **Excel report**: four sheets — executive summary with chart and live COUNTIF formulas, test matrix
with conditional formatting, defects + telemetry triage, testability audit (missing aria-labels,
duplicate names, data-testid coverage).
Then **Pytest suite** and **GitHub Actions**: "the customer keeps runnable automation and a CI gate; no
runtime lock-in."

**5. Close on architecture (30s).**
"It is a LangGraph state machine: crawl → RAG → plan → execute → bounded heal → report. The LLM only
designs and heals locators; execution is deterministic Playwright. Every run is scoped to a workspace with
an API key and a monthly audit quota, and the same pipeline is exposed as MCP tools so Claude Code or
Cursor can trigger audits."

## Questions you should expect

| Question | Answer |
| --- | --- |
| "Does the AI click random things?" | No. The planner emits strict JSON with `action_type` + `locator_strategy`; the executor only performs those actions. Destructive labels are blocked. |
| "What stops infinite healing?" | One heal attempt, locator drift only. A second failure is finalised, screenshotted and reported. |
| "Why Postgres?" | Runs, quotas, token spend and the pgvector defect memory live in one transactional store; artifacts stay on disk. |
| "How do you control cost?" | Prune the DOM, plan once per audit, cheap models, one heal per failure, and exported pytest re-runs cost zero tokens. |
| "How does it scale?" | In-process queue is isolated behind `RunQueue`; swap for Redis workers, move artifacts to S3, enforce Postgres RLS. |
| "What did you measure?" | Token spend and cost per run are persisted (`GET /api/v1/me`), DOM payload is capped at 120 elements, per-run timeout 240s. |

## Failure drills (good for interviews)

- **No API key** → deterministic planner/healer still completes the pipeline. Shows graceful degradation.
- **Private URL** (`http://127.0.0.1`) → rejected by the SSRF guard before any browser starts.
- **Destructive control** → case returns `BLOCKED` with the guardrail reason, not a silent skip.
- **Kill the server mid-run** → restart marks the run `FAILED` ("Interrupted by server restart"); no zombies.

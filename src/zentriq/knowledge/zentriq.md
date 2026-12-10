# Zentriq product guide

Zentriq is an autonomous AI QA audit product. Point it at a URL and it crawls the page, designs a
risk-prioritised test matrix, executes it in a real browser, repairs drifted locators once, and returns
an auditor-grade Excel workbook plus a runnable pytest suite and a CI gate.

## Pipeline

crawl -> RAG recall -> plan (P0-P3) -> execute -> bounded heal -> report.

- Crawl prunes the DOM to interactive/structural elements and captures console, page errors, 4xx/5xx,
  load timings and accessibility signals. Depth 1 audits the page; depth 2 follows same-origin links;
  depth 3 follows two hops. Discovered pages are stored in the app map.
- RAG recall retrieves past failures, healed locators and testability notes from pgvector, scoped to the
  workspace and domain, so repeated audits add regression coverage.
- Plan uses a strict JSON schema. Priorities P0-P3, techniques include smoke, functional, negative,
  boundary (BVA), equivalence classes (ECP), security probes (XSS/SQLi strings), responsive and
  accessibility. A deterministic planner is used when the LLM is unavailable.
- Execute runs one case per fresh page load in headless Chromium. Actions: smoke_check, fill_only,
  fill_and_submit, click_element, verify_navigation, verify_error_handling, viewport_check,
  accessibility_check, mobile_check, api_request, voice_turn.
- Heal retries once, only for locator drift, and logs the old and new locator. Crashes, 5xx and auth
  walls are never healed over.
- Report writes the workbook, markdown plan, pytest suite, GitHub Actions workflow, JSON plan,
  screenshots and a zip bundle.

## Product modes

- Web: crawl and execute browser cases. Supports crawl depth 1-3, applications, labels, auth headers,
  cookies, and scripted login.
- API: async httpx checks from `config.endpoints`, each with method, path, expected status, optional
  body/headers. Exports an httpx pytest suite.
- Mobile: same browser engine in a selectable device viewport (default 390x844, is_mobile and touch).
  Adds horizontal-overflow and 44px tap-target assertions.
- PR: audits a preview URL, turns changed paths into explicit route cases, skips paths from review
  rules, posts a GitHub PR comment and a check run when configured, and sets gate=PASS or BLOCKED from
  P0/P1 failures.
- Voice: HTTP conversation endpoint by default (`turns` with user_utterance, expected_intent_keyword,
  max_ms). With `config.audio.enabled`, it synthesizes speech with edge-tts (offline espeak fallback),
  posts multipart audio, and transcribes audio replies when GROQ_API_KEY is set.

## Console pages

- Overview: prompt box, example targets, get-started progress, usage, integrations, recent runs.
- Test plans: every run with status, counts, duration, target.
- Test cases: latest completed plan; click a case to inspect evidence.
- Todos: failed cases as a triage queue.
- Results: live SSE stream, phase track, progress, matrix, inspector, screenshots, downloads.
- Pull requests: CI gate and workflow entry points.
- Insights: pass/fail counts, pass rate, duration, tokens, spend and trend charts.
- Coverage: category and priority distribution, routes covered, and the crawled app map.
- Configs: MCP endpoint, API usage.
- Automations: GitHub Actions/MCP/API entry points, scheduled audits, outbound webhook.
- Settings: General, Applications & Envs, Models, Device presets, Network, Knowledge, Crawling,
  Reviews, Labels, OS tools, Test data, API keys, Members, Authentication, Billing, Integrations,
  MCP server.
- Integrations: real connection state for API, MCP, webhooks, GitHub Actions/comments, plus request
  tracking.
- Memory: search the workspace defect memory.

## Settings and options

- General: workspace name, plan, usage, API key, light/dark, sign out.
- Applications & Envs: named URLs (development, staging, production), one default; run form pre-fills.
- Models: planner and healer model per workspace; default model fallback when the chosen model cannot
  run (for example insufficient OpenRouter credit).
- Device presets: name, width, height, user agent, default.
- Network: egress IP and the allowed crawl domains (enforced at run creation).
- Knowledge: assistant and test-agent knowledge injected into planning (flows, test accounts, banners,
  selectors).
- Crawling: allowlist, recent crawls, reset knowledge graph.
- Reviews: skip paths for PR changed routes and comment mode (summary, failures-only, off).
- Labels: create/delete labels.
- OS tools: Mailpit inbox with OTP and magic-link extraction; inbound email/SMS webhook inbox.
- Test data: generate emails, names, phones, cards, UUIDs, dates, text.
- API keys: list, create (shown once), revoke.
- Members: invite links (7-day, one-time) or temporary passwords; roles.
- Authentication: saved admin login (encrypted at rest), DNS TXT domain verification, SSO placeholder.
- Billing: plan usage, Stripe or Razorpay checkout (test mode supported), quota updates via webhook.
- Integrations: connection status and per-workspace requests.

## Run configuration

- `auth.headers`: same-origin HTTP headers, for token auth.
- `auth.cookies`: cookies scoped to the target URL.
- `auth.login`: login URL, username, password, optional username/password/submit selectors; blank
  selectors use common defaults. The password is scrubbed from the stored run after completion.
- `auth.use_admin`: use the workspace's saved admin login and set role to admin if none is given.
- `depth` (1-3), `max_pages`, `device` (width/height/user_agent), `labels`.
- PR: `changed_paths`, `repo`, `pr_number`, `head_sha`.
- API: `endpoints`, `load` (reserved).
- Voice: `turns`, `audio.enabled`, `voice`.
- `webhook_url` is workspace-level (Settings or Automations).

## Deliverables

- Excel workbook: summary with chart, P0-P3 matrix, defects/triage, testability findings.
- Markdown plan, pytest suite (Playwright or httpx for API/voice), GitHub Actions workflow, JSON plan.
- Screenshots per failure, landing screenshot, visual diff against the previous run of the same URL.
- Zip bundle. Filenames are prefixed with the target host for easy identification.

## Safety and tenancy

- SSRF guard on target and every subresource; private/loopback/metadata IPs blocked; DNS retries.
- Destructive actions (delete, remove, logout, checkout, purchase, pay) are blocked at plan and execute.
- Workspace-scoped API keys, monthly audit quotas, refunds for failed/interrupted runs, per-IP auth
  rate limits.
- Login passwords are encrypted for saved admin credentials and scrubbed from run records.

## Why Zentriq instead of alternatives

- Versus scripted suites: those are execution frameworks. Zentriq adds test design, prioritisation,
  evidence, a workbook, a defect memory and a maintained starter suite. You still get Playwright code.
- Versus manual QA: manual QA gives judgement but rarely repeatable evidence or regression code.
  Zentriq executes every run, captures screenshots/console/network, and exports a suite.
- Versus hosted AI QA: Zentriq is auditable and portable. The workbook, pytest suite, CI workflow and
  JSON are yours; it can run self-hosted with Docker and keeps defect memory in your Postgres.
- Versus black-box page scanners: Zentriq is risk-based and interactive. It uses the live DOM, performs
  real actions, heals locators once, and reports actual outcomes, not just static checks.
- Strengths: deterministic execution, an audit-grade workbook, exported code, MCP access, self-hosting,
  per-audit pricing, multi-tenant quotas, and support for web/API/mobile/PR/voice.
- Honest limits: native iOS/Android device clouds, telephony, email/SMS delivery, SSO/SAML/MFA, and
  billing checkout require external providers or credentials. Visual regression compares landing
  screenshots only. Accessibility uses axe-core plus heuristics, not a full manual audit.

## Common questions

- Which mode should I use? Web for UI flows, API for endpoints, Mobile for responsive/touch, PR for
  preview deployments and changed routes, Voice for conversational endpoints.
- Do I need an LLM key? No; the deterministic planner works. A key improves test design.
- Does it test logged-in pages? Yes: headers, cookies, scripted login, or the saved admin login.
- Can I run it in CI? Use the exported pytest suite and `zentriq.yml`, or the HTTP API/webhook.
- Where do reports go? Download them from Results; every artifact is prefixed with the site name.
- Can I self-host? Yes: Docker Compose with Postgres/pgvector and Caddy.

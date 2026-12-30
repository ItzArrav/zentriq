"""Marketing site: service catalog pages rendered server-side."""

from __future__ import annotations

from html import escape
from pathlib import Path

from .config import get_settings

SERVICES: list[dict] = [
    {
        "slug": "web-app-audits",
        "title": "Web application audits",
        "short": "Full pass over a staging build in a real browser.",
        "lede": "The core service. Zentriq loads your staging app, writes a P0–P3 matrix, and executes it in headless Chromium — with evidence for every case.",
        "checks": [
            "Initial load, title and smoke integrity",
            "Primary journeys and navigation",
            "Forms, required fields and validation",
            "Boundary values and equivalence classes",
            "Negative and XSS/SQLi payloads",
            "Responsive reflow at 390px",
            "Accessible names and heading structure",
            "Console, page and 4xx/5xx telemetry",
        ],
        "steps": [
            ("Crawl", "A pruned DOM of ~120 interactive elements plus runtime telemetry."),
            ("Plan", "Risk-prioritised cases with concrete actions and expected results."),
            ("Execute", "Fresh page per case, deterministic Playwright locators."),
            ("Heal", "One bounded retry on locator drift; everything else is reported."),
            ("Report", "Workbook, pytest suite, CI gate, screenshots, JSON plan."),
        ],
        "deliverables": [
            ("report.xlsx", "Executive summary, matrix, defects, testability."),
            ("test_zentriq_suite.py", "Runnable Playwright regression suite."),
            ("zentriq.yml", "GitHub Actions gate for pull requests."),
            ("plan.json + screenshots", "Machine-readable plan and failure evidence."),
        ],
        "meta": [("Surface", "Staging web app"), ("Priority", "P0–P3"), ("Evidence", "Screenshots + telemetry")],
    },
    {
        "slug": "test-design",
        "title": "Test design & validation",
        "short": "Risk-based cases grounded in the live DOM.",
        "lede": "No generic checklist. Every case is written against elements that exist on the page, with an assertion you can actually verify.",
        "checks": [
            "P0–P3 risk prioritisation",
            "Equivalence class partitioning",
            "Boundary value analysis on inputs",
            "Required-field and invalid-input handling",
            "Security probes: XSS and SQL injection strings",
            "Locator hygiene and duplicate labels",
            "Explicit preconditions for auth-walled flows",
            "Grounding pass that drops hallucinated locators",
        ],
        "steps": [
            ("Snapshot", "DOM elements, roles, labels, placeholders, test ids."),
            ("Draft", "Strict JSON plan from the QEA prompt."),
            ("Ground", "Each locator is matched back to a crawled element."),
            ("Normalise", "Fill/click actions corrected to the element type; duplicates collapsed."),
            ("Persist", "Plan stored as JSONB and rendered into every deliverable."),
        ],
        "deliverables": [
            ("test_plan.json", "Schema-stable plan for your own tooling."),
            ("test_plan.md", "Readable plan for PRs and client hand-off."),
            ("Matrix rows", "Technique, data, steps and expected result per case."),
            ("Traceability", "Case ids reused across UI, Excel and pytest."),
        ],
        "meta": [("Techniques", "BVA · ECP · negative"), ("Guarantee", "Grounded locators"), ("Format", "Strict JSON")],
    },
    {
        "slug": "accessibility-responsive",
        "title": "Accessibility & responsive",
        "short": "Names, headings and 390px reflow on every run.",
        "lede": "Accessibility failures are defects, not polish. Zentriq checks the basics automatically and reports them with evidence.",
        "checks": [
            "Interactive controls without accessible names",
            "Heading structure and H1 presence",
            "Images missing alt text",
            "Duplicate accessible names",
            "Horizontal overflow at 390×844",
            "Viewport meta and language attribute",
            "Keyboard-reachable controls (manual note)",
            "Findings mapped to fix recommendations",
        ],
        "steps": [
            ("Probe", "Evaluate the accessibility surface in the loaded page."),
            ("Measure", "Resize to 390×844 and compare scroll width to viewport."),
            ("Classify", "Fail only on concrete violations; note advisories."),
            ("Recommend", "Add names, labels, test ids or heading fixes."),
        ],
        "deliverables": [
            ("Accessibility cases", "P2/P3 checks with actual results."),
            ("Testability audit", "Missing names, duplicate labels, test-id coverage."),
            ("Screenshots", "Full-page evidence at failure time."),
            ("Responsive result", "Overflow measurement per viewport."),
        ],
        "meta": [("Viewports", "390 · 1366"), ("Priority", "P2–P3"), ("Output", "Findings + evidence")],
    },
    {
        "slug": "runtime-telemetry",
        "title": "Runtime telemetry & triage",
        "short": "Console errors, exceptions and failed requests, classified.",
        "lede": "A green UI can hide a broken app. Zentriq captures what the browser reports during load and interaction, then turns it into cases.",
        "checks": [
            "Console errors during load and clicks",
            "Uncaught page exceptions",
            "HTTP 4xx and 5xx responses",
            "Grouping of repeated failures",
            "Regression cases for captured signals",
            "Classification: application bug, environment/auth, flaky",
            "Likely cause and recommended action",
            "Zero-5xx/zero-pageerror assertions",
        ],
        "steps": [
            ("Capture", "Attach console, pageerror and response listeners."),
            ("Attribute", "Reset telemetry per attempt so noise is not inherited."),
            ("Triage", "Classify each signal and propose the next action."),
            ("Regress", "Re-run the signal as a dedicated verification case."),
        ],
        "deliverables": [
            ("Defects & Telemetry sheet", "Signal, classification, cause, action."),
            ("Regression cases", "verify_error_handling with concrete expectations."),
            ("Network evidence", "Status and URL for every failed request."),
            ("Run stats", "Request count and error totals per run."),
        ],
        "meta": [("Sources", "console · page · HTTP"), ("Triage", "bug / env / flake"), ("Priority", "P0–P1")],
    },
    {
        "slug": "ci-cd",
        "title": "CI/CD & PR gates",
        "short": "The audit becomes a suite your pipeline runs.",
        "lede": "Every run exports a pytest suite and a GitHub Actions workflow. P0/P1 regressions block the merge; evidence is uploaded as an artifact.",
        "checks": [
            "One pytest test per generated case",
            "Real locators and assertions",
            "Playwright + Chromium install step",
            "P0/P1 failure gate",
            "Artifact upload: report, screenshots, plan",
            "CLI gate with --fail-on-fail",
            "Suite runs without LLM tokens",
            "No proprietary runner required",
        ],
        "steps": [
            ("Export", "Generate tests and the workflow from the plan."),
            ("Commit", "Drop the folder into the repository."),
            ("Run", "pytest executes on every pull request."),
            ("Gate", "P0/P1 failures fail the check."),
        ],
        "deliverables": [
            ("zentriq.yml", "Ready GitHub Actions workflow."),
            ("test_zentriq_suite.py", "Executable regression suite."),
            ("pytest.ini", "Priority markers registered."),
            ("Artifacts", "Report and screenshots attached to the run."),
        ],
        "meta": [("Runner", "pytest + Playwright"), ("Gate", "P0/P1"), ("Cost", "0 tokens per re-run")],
    },
    {
        "slug": "mcp",
        "title": "MCP for AI agents",
        "short": "Audits and defect memory as MCP tools.",
        "lede": "Expose Zentriq to Claude Code, Cursor or OpenCode. Agents can start an audit, fetch results and search memory without leaving the editor.",
        "checks": [
            "zentriq_run_audit tool",
            "zentriq_get_run tool",
            "zentriq_search_defects tool",
            "Streamable HTTP and stdio transports",
            "Workspace-scoped bearer API key",
            "Structured JSON responses",
            "Artifact URLs returned to the agent",
            "Same pipeline as the API",
        ],
        "steps": [
            ("Register", "Add the /mcp URL and bearer key to your MCP client."),
            ("Call", "Invoke a tool with a URL or run id."),
            ("Poll", "Read status, counts, failures and artifact URLs back."),
            ("Iterate", "Ask the agent to inspect or extend the plan."),
        ],
        "deliverables": [
            ("Hosted endpoint", "Streamable HTTP at /mcp with Bearer auth."),
            ("Client config", "Copy-paste JSON for Claude, Cursor or OpenCode."),
            ("Tool schemas", "Run, fetch and memory tools with typed parameters."),
            ("Workspace scoping", "Per-key tenant isolation and artifact URLs."),
        ],
        "meta": [("Transport", "Streamable HTTP · stdio"), ("Tools", "3"), ("Auth", "Workspace key")],
        "note": "Available with a workspace API key.",
        "extra": """
  <section class="border-t border-line bg-wash">
    <div class="mx-auto max-w-shell px-6 py-14 grid md:grid-cols-12 gap-10">
      <div class="md:col-span-4">
        <div class="eyebrow">Connect</div>
        <h2 class="mt-3 text-[28px] leading-[1.08] tracking-[-0.02em] font-medium">Hosted config.</h2>
        <p class="mt-4 max-w-[18rem] text-[13px] leading-6 text-muted">Paste this into Claude Code, Cursor or OpenCode. The bearer token is your workspace API key.</p>
      </div>
      <div class="md:col-span-8">
        <pre class="overflow-x-auto rounded-[4px] border border-line bg-white p-5 font-mono text-[11.5px] leading-6 text-ink/85">{
  "mcpServers": {
    "zentriq": {
      "url": "https://zentriq.duckdns.org/mcp",
      "headers": { "Authorization": "Bearer zq_live_..." }
    }
  }
}</pre>
        <div class="mt-5 grid gap-3 sm:grid-cols-3">
          <div class="rounded-[4px] border border-line bg-white p-4"><div class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">zentriq_run_audit</div><p class="mt-2 text-[12px] leading-5 text-muted">url, context, role_or_state, max_cases. Queues a run and returns a run_id.</p></div>
          <div class="rounded-[4px] border border-line bg-white p-4"><div class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">zentriq_get_run</div><p class="mt-2 text-[12px] leading-5 text-muted">run_id. Returns status, plan, case results and artifact URLs.</p></div>
          <div class="rounded-[4px] border border-line bg-white p-4"><div class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">zentriq_search_defects</div><p class="mt-2 text-[12px] leading-5 text-muted">query, top_k. Searches workspace defect memory.</p></div>
        </div>
        <p class="mt-4 text-[12px] leading-6 text-muted">Local repo use is still supported with <span class="font-mono text-ink">"command": "zentriq", "args": ["mcp"]</span> over stdio.</p>
      </div>
    </div>
  </section>""",
    },
    {
        "slug": "reporting",
        "title": "Reporting & deliverables",
        "short": "A workbook an auditor can sign, plus the code the team keeps.",
        "lede": "The output is the product: a four-sheet Excel audit, a readable plan, runnable code and raw JSON — all from one run.",
        "checks": [
            "Executive summary with chart",
            "Live COUNTIF pass/fail metrics",
            "Full matrix with conditional formatting",
            "Defects and telemetry triage",
            "Testability and locator audit",
            "Self-heal notes per case",
            "Failure screenshots linked by case id",
            "Downloadable zip bundle",
        ],
        "steps": [
            ("Collect", "Plan, execution results, telemetry and artifacts."),
            ("Compose", "Workbook, markdown, pytest, workflow."),
            ("Package", "Zip with screenshots and JSON."),
            ("Serve", "Authenticated download endpoints."),
        ],
        "deliverables": [
            ("zentriq_report.xlsx", "Four-sheet audit workbook."),
            ("test_plan.md", "Human-readable plan."),
            ("Bundle .zip", "All artifacts in one file."),
            ("JSON", "Machine-readable source of truth."),
        ],
        "meta": [("Sheets", "4"), ("Formats", "xlsx · md · py · yml · json"), ("Access", "API key")],
    },
    {
        "slug": "defect-memory",
        "title": "Defect memory (RAG)",
        "short": "Past failures become coverage for the next run.",
        "lede": "Failures, healed locators and testability findings are embedded per workspace and domain, then recalled when planning the next audit.",
        "checks": [
            "Embeddings stored in pgvector",
            "Workspace and domain scoping",
            "Hybrid retrieval with lexical re-rank",
            "Top memories injected into the planner",
            "Regression coverage for known failures",
            "Healed locators remembered",
            "Search API for your own tooling",
            "No cross-tenant memory",
        ],
        "steps": [
            ("Write", "Store failures, heals and findings after each run."),
            ("Index", "Deterministic embeddings, cosine search."),
            ("Recall", "Retrieve relevant memories before planning."),
            ("Apply", "Planner adds regression cases for known issues."),
        ],
        "deliverables": [
            ("Memory inspector", "Search and injection preview in the console."),
            ("RAG API", "/api/v1/rag/search for integrations."),
            ("Regression cases", "Coverage that improves with every run."),
            ("Scoped storage", "Per workspace, per domain."),
        ],
        "meta": [("Store", "Postgres + pgvector"), ("Scoped", "Workspace · domain"), ("Use", "Planning context")],
    },
]

SERVICE_BY_SLUG = {s["slug"]: s for s in SERVICES}

_HEAD = """<!doctype html>
<html lang="en" class="scroll-smooth">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__ — Zentriq</title>
<meta name="description" content="__DESC__" />
<link rel="canonical" href="__CANONICAL__" />
<meta property="og:site_name" content="Zentriq" />
<meta property="og:title" content="__TITLE__ — Zentriq" />
<meta property="og:description" content="__DESC__" />
<meta property="og:type" content="__OG_TYPE__" />
<meta property="og:url" content="__CANONICAL__" />
<meta property="og:image" content="__OG_IMAGE__" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="__TITLE__ — Zentriq" />
<meta name="twitter:description" content="__DESC__" />
<meta name="twitter:image" content="__OG_IMAGE__" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='6' fill='%23171717'/%3E%3Cpath d='M20 20h24L28 44h16' stroke='%23E4F87A' stroke-width='6' fill='none'/%3E%3C/svg%3E" />
<link rel="preload" href="/static/fonts/gyByhwUxId8gMEwcGFU.woff2" as="font" type="font/woff2" crossorigin />
<link rel="preload" href="/static/fonts/or3nQ6H-1_WfwkMZI_qYFrcdmg.woff2" as="font" type="font/woff2" crossorigin />
<link rel="stylesheet" href="/static/site.css" />
<style>
  html { color-scheme: light; overflow-x: clip; }
  body { overflow-x: clip; }
  a:focus-visible, button:focus-visible, summary:focus-visible, input:focus-visible { outline: 2px solid #171717; outline-offset: 2px; }
  .eyebrow { font-size: 12px; font-weight: 500; color: #525252; }
  .mark { color: inherit; }
  a.link { text-decoration: underline; text-underline-offset: 3px; text-decoration-color: #D4D4D4; }
  a.link:hover { text-decoration-color: #171717; }
  ::selection { background: #E4F87A; color: #171717; }
</style>
</head>
<body class="bg-white text-ink antialiased font-sans">
"""

_HEADER = """<header class="sticky top-0 z-40 bg-white/95 backdrop-blur-sm border-b border-line">
  <div class="mx-auto max-w-shell px-6 h-16 flex items-center justify-between gap-6">
    <a href="/" class="flex items-center gap-2.5">
      <span class="h-6 w-6 rounded-[3px] bg-ink grid place-items-center text-mark text-[12px] font-bold">Z</span>
      <span class="text-[17px] font-medium tracking-[-0.02em]">zentriq</span>
    </a>
    <nav class="hidden md:flex items-center gap-1 text-[13.5px] text-muted">
  <div class="group relative">
    <button type="button" aria-haspopup="true" class="flex items-center gap-1.5 rounded-[4px] px-3 py-2 hover:bg-wash hover:text-ink">
      Product
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="h-3.5 w-3.5" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>
    </button>
    <div class="invisible absolute left-0 top-full z-50 w-[660px] rounded-[5px] border border-line bg-white p-6 opacity-0 shadow-[0_24px_70px_-30px_rgba(0,0,0,0.35)] transition-[opacity,visibility] duration-150 group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100">
      <div class="grid grid-cols-[1fr_1fr] gap-8">
        <div>
          <div class="eyebrow mb-2">Platform</div>
          <div class="space-y-1">
            <a href="/services/web-app-audits" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Web testing</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Crawl a web app and execute a P0–P3 matrix</span></span>
    </a>
            <a href="/services/test-design" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Test design</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Risk-based cases grounded in the live DOM</span></span>
    </a>
            <a href="/services/accessibility-responsive" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12z"/><circle cx="12" cy="12" r="2.5"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Accessibility</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Names, headings and 390px reflow</span></span>
    </a>
            <a href="/services/runtime-telemetry" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M3 12h4l2-6 4 12 2-6h6"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Telemetry & triage</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Console, page and 4xx/5xx signals</span></span>
    </a>
            <a href="/services/ci-cd" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="18" r="2.5"/><path d="M6 8.5V15a3 3 0 0 0 3 3h6"/><path d="M15 6h3v3"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">PR & CI testing</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Generated pytest suite and merge gate</span></span>
    </a>
            <a href="/services/mcp" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M4 7h16v10H4z"/><path d="M8 12l2 2 3-4 2 2"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">MCP</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Run audits from Cursor, Claude or OpenCode</span></span>
    </a>
          </div>
        </div>
        <div class="border-l border-line pl-8">
          <div class="eyebrow mb-2">Explore</div>
          <div class="space-y-1">
            <a href="/services" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">All services</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Eight services on one pipeline</span></span>
    </a>
            <a href="/compare" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M8 4v16M16 4v16M4 9h4M16 15h4"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Compare</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">vs scripted suites, manual QA, hosted AI QA</span></span>
    </a>
            <a href="/services/reporting" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M4 5a2 2 0 0 1 2-2h12v18H6a2 2 0 0 0-2 2z"/><path d="M4 19h14"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Deliverables</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Workbook, suite, CI workflow, evidence</span></span>
    </a>
            <a href="/services/defect-memory" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Defect memory</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Past failures become coverage</span></span>
    </a>
          </div>
          <div class="mt-4 border-t border-line pt-3">
            <a href="/signup" class="inline-flex h-9 items-center rounded-[4px] bg-ink px-4 text-[12.5px] font-medium text-white hover:bg-black">Run an audit</a>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="group relative">
    <button type="button" aria-haspopup="true" class="flex items-center gap-1.5 rounded-[4px] px-3 py-2 hover:bg-wash hover:text-ink">
      Solutions
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="h-3.5 w-3.5" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>
    </button>
    <div class="invisible absolute left-0 top-full z-50 w-[520px] rounded-[5px] border border-line bg-white p-6 opacity-0 shadow-[0_24px_70px_-30px_rgba(0,0,0,0.35)] transition-[opacity,visibility] duration-150 group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100">
      <div class="grid grid-cols-2 gap-x-8 gap-y-1">
        <a href="/services/web-app-audits" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M5 15c-1 3 0 4 0 4s2 0 4-1"/><path d="M14 4c4 1 6 3 6 7 0 5-6 9-6 9l-5-5s4-6 9-6"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Indie SaaS</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">A repeatable pre-release audit</span></span>
    </a>
        <a href="/services/reporting" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M4 21V6l8-3 8 3v15"/><path d="M9 21v-5h6v5M4 21h16"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Agencies</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Client-ready workbook and code</span></span>
    </a>
        <a href="/services/test-design" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M16 5a3 3 0 0 1 0 6M18 20c0-2.2-.9-4.2-2.3-5.6"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">QA teams</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Design rigour, automated execution</span></span>
    </a>
        <a href="/docs#deploy" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><rect x="3" y="4" width="18" height="7" rx="1.5"/><rect x="3" y="13" width="18" height="7" rx="1.5"/><path d="M7 7.5h.01M7 16.5h.01"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Self-hosted</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Docker + Postgres on your infrastructure</span></span>
    </a>
      </div>
      <div class="mt-3 border-t border-line pt-3"><a href="/compare" class="text-[12.5px] link">See how it compares →</a></div>
    </div>
  </div>

  <a href="/compare" class="rounded-[4px] px-3 py-2 hover:bg-wash hover:text-ink">Compare</a>

  <div class="group relative">
    <button type="button" aria-haspopup="true" class="flex items-center gap-1.5 rounded-[4px] px-3 py-2 hover:bg-wash hover:text-ink">
      Resources
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" class="h-3.5 w-3.5" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>
    </button>
    <div class="invisible absolute left-0 top-full z-50 w-[520px] rounded-[5px] border border-line bg-white p-6 opacity-0 shadow-[0_24px_70px_-30px_rgba(0,0,0,0.35)] transition-[opacity,visibility] duration-150 group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100">
      <div class="grid grid-cols-2 gap-x-8 gap-y-1">
        <a href="/docs" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M4 5a2 2 0 0 1 2-2h12v18H6a2 2 0 0 0-2 2z"/><path d="M4 19h14"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Docs</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">Setup, CLI and API reference</span></span>
    </a>
        <a href="/docs/core-concepts/ai-agent-testing" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Core concepts</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">How the agents and pipeline work</span></span>
    </a>
        <a href="/api/docs" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M9 8l-4 4 4 4M15 8l4 4-4 4"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">API reference</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">OpenAPI for every endpoint</span></span>
    </a>
        <a href="/docs#security" class="flex items-start gap-3 rounded-[4px] p-2 hover:bg-wash transition-colors">
      <span class="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[4px] border border-line bg-wash text-ink"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="h-[18px] w-[18px]" aria-hidden="true"><path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/></svg></span>
      <span><span class="block text-[13.5px] font-medium text-ink">Security</span><span class="mt-0.5 block text-[12px] leading-5 text-muted">SSRF, guardrails, tenancy</span></span>
    </a>
      </div>
      <div class="mt-3 border-t border-line pt-3"><a href="/status" class="text-[12.5px] link">Service status →</a></div>
    </div>
  </div>
</nav>
    <div class="flex items-center gap-3">
      <a href="/docs" class="hidden sm:inline text-[13.5px] text-muted hover:text-ink mr-2">Docs</a>
      <a href="/login" class="hidden sm:inline text-[13.5px] text-muted hover:text-ink">Sign in</a>
      <a href="/signup" class="h-9 px-4 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
      <button id="mnav-toggle" type="button" aria-label="Open navigation" aria-expanded="false" aria-controls="mnav"
        class="md:hidden grid h-9 w-9 place-items-center rounded-[4px] border border-line text-muted hover:text-ink">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" class="h-4 w-4" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
      </button>
    </div>
  </div>
  <div id="mnav" class="hidden md:hidden border-t border-line bg-white">
    <div class="mx-auto max-w-shell px-6 py-4">
      <div class="grid grid-cols-2 gap-x-6 gap-y-1 text-[13.5px] text-muted">
        <a href="/services" class="py-2 hover:text-ink">Product</a>
        <a href="/services" class="py-2 hover:text-ink">Solutions</a>
        <a href="/compare" class="py-2 hover:text-ink">Compare</a>
        <a href="/docs" class="py-2 hover:text-ink">Docs</a>
        <a href="/api/docs" class="py-2 hover:text-ink">API reference</a>
        <a href="/docs/core-concepts/ai-agent-testing" class="py-2 hover:text-ink">Core concepts</a>
        <a href="/login" class="py-2 hover:text-ink">Sign in</a>
      </div>
      <a href="/signup" class="mt-3 h-10 w-full inline-flex items-center justify-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
    </div>
  </div>
</header>
"""

_FOOTER = """<footer class="border-t border-line bg-white">
  <div class="mx-auto max-w-shell px-6 py-12 grid grid-cols-2 md:grid-cols-12 gap-8">
    <div class="col-span-2 md:col-span-3">
      <a href="/" class="flex items-center gap-2.5">
        <span class="h-6 w-6 rounded-[3px] bg-ink grid place-items-center text-mark text-[12px] font-bold">Z</span>
        <span class="text-[16px] font-medium tracking-[-0.02em]">zentriq</span>
      </a>
      <p class="mt-4 max-w-[15rem] text-[12px] leading-6 text-muted">Autonomous QA audits for web apps. Evidence, a workbook and a suite your team keeps.</p>
      <p class="mt-4 font-mono text-[10px] uppercase tracking-[0.1em] text-faint">SSRF-guarded · workspace-scoped</p>
    </div>
    <div class="md:col-span-3">
      <div class="eyebrow">Services</div>
      <ul class="mt-3 space-y-2 text-[12.5px] text-muted">
        <li><a href="/services/web-app-audits" class="hover:text-ink">Web application audits</a></li>
        <li><a href="/services/test-design" class="hover:text-ink">Test design &amp; validation</a></li>
        <li><a href="/services/accessibility-responsive" class="hover:text-ink">Accessibility &amp; responsive</a></li>
        <li><a href="/services/runtime-telemetry" class="hover:text-ink">Telemetry &amp; triage</a></li>
      </ul>
    </div>
    <div class="md:col-span-2">
      <div class="eyebrow">Platform</div>
      <ul class="mt-3 space-y-2 text-[12.5px] text-muted">
        <li><a href="/services/ci-cd" class="hover:text-ink">CI/CD gates</a></li>
        <li><a href="/services/mcp" class="hover:text-ink">MCP server</a></li>
        <li><a href="/services/reporting" class="hover:text-ink">Reporting</a></li>
        <li><a href="/services/defect-memory" class="hover:text-ink">Defect memory</a></li>
      </ul>
    </div>
    <div class="md:col-span-2">
      <div class="eyebrow">Compare</div>
      <ul class="mt-3 space-y-2 text-[12.5px] text-muted">
        <li><a href="/compare/scripted-frameworks" class="hover:text-ink">vs scripted suites</a></li>
        <li><a href="/compare/manual-qa" class="hover:text-ink">vs manual QA</a></li>
        <li><a href="/compare/hosted-ai-qa" class="hover:text-ink">vs hosted AI QA</a></li>
      </ul>
    </div>
    <div class="md:col-span-2">
      <div class="eyebrow">Company</div>
      <ul class="mt-3 space-y-2 text-[12.5px] text-muted">
        <li><a href="/services" class="hover:text-ink">All services</a></li>
        <li><a href="/docs" class="hover:text-ink">Docs</a></li>
        <li><a href="/api/docs" class="hover:text-ink">API reference</a></li>
        <li><a href="/login" class="hover:text-ink">Sign in</a></li>
        <li><a href="/status" class="hover:text-ink">Status</a></li>
        <li><a href="/terms" class="hover:text-ink">Terms</a></li>
        <li><a href="/privacy" class="hover:text-ink">Privacy</a></li>
      </ul>
    </div>
  </div>
  <div class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 font-mono text-[10px] uppercase tracking-[0.12em] text-faint">
      <span>Zentriq — Autonomous AI QA audits</span>
      <span>Built with LangGraph · Playwright · pgvector</span>
    </div>
  </div>
</footer>
<script>
(function () {
  var toggle = document.getElementById("mnav-toggle");
  var menu = document.getElementById("mnav");
  if (!toggle || !menu) return;
  function setOpen(open) {
    menu.classList.toggle("hidden", !open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? "Close navigation" : "Open navigation");
  }
  toggle.addEventListener("click", function () {
    setOpen(menu.classList.contains("hidden"));
  });
  Array.prototype.forEach.call(menu.querySelectorAll("a"), function (a) {
    a.addEventListener("click", function () { setOpen(false); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setOpen(false);
  });
})();
</script>"""


def _chrome(
    title: str,
    description: str,
    body: str,
    *,
    path: str = "/",
    og_type: str = "website",
    image_path: str = "/static/og.png",
) -> str:
    base = (get_settings().public_base_url or "http://localhost:8000").rstrip("/")
    clean_path = "/" + path.lstrip("/") if path != "/" else "/"
    canonical = f"{base}{clean_path}"
    image = f"{base}{image_path}"
    title_esc = title.replace("__", "&#95;&#95;")
    desc_esc = description.replace("__", "&#95;&#95;")
    head = (
        _HEAD.replace("__TITLE__", title_esc)
        .replace("__DESC__", desc_esc)
        .replace("__CANONICAL__", escape(canonical, quote=True))
        .replace("__OG_IMAGE__", escape(image, quote=True))
        .replace("__OG_TYPE__", escape(og_type, quote=True))
    )
    return head + _HEADER + body + _FOOTER


def render_services_index() -> str:
    rows = []
    for i, s in enumerate(SERVICES, start=1):
        rows.append(
            f"""<a href="/services/{s['slug']}" class="group grid grid-cols-[2.5rem_1fr_auto] items-baseline gap-4 py-6 border-b border-line hover:bg-wash transition-colors">
          <span class="font-mono text-[10px] text-faint">{i:02d}</span>
          <span>
            <span class="block text-[18px] font-medium tracking-[-0.01em] group-hover:text-black">{s['title']}</span>
            <span class="mt-1 block text-[13px] leading-6 text-muted">{s['short']}</span>
          </span>
          <span class="font-mono text-[11px] text-faint group-hover:text-ink">→</span>
        </a>"""
        )
    body = f"""<main>
  <section class="mx-auto max-w-shell px-6 pt-16 pb-10">
    <div class="max-w-[760px]">
      <div class="eyebrow">Services</div>
      <h1 class="mt-4 text-[44px] sm:text-[56px] leading-[1.02] tracking-[-0.035em] font-medium">Everything a release needs to be signed off.</h1>
      <p class="mt-6 max-w-[620px] text-[15px] leading-7 text-muted">Eight services, one pipeline. Start with a full web audit and take only the parts you need — reporting, CI gates, agent access or the defect memory.</p>
    </div>
  </section>
  <section class="mx-auto max-w-shell px-6 pb-16">
    <div class="border-t border-ink">{''.join(rows)}</div>
  </section>
  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-14 flex flex-col sm:flex-row items-start sm:items-end justify-between gap-6">
      <div>
        <div class="eyebrow">Start</div>
        <h2 class="mt-3 text-[30px] leading-[1.08] tracking-[-0.03em] font-medium">Run the audit. Keep the evidence.</h2>
      </div>
      <div class="flex items-center gap-4">
        <a href="/signup" class="h-10 px-5 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
        <a href="/docs" class="link text-[13px]">Read the docs</a>
      </div>
    </div>
  </section>
</main>"""
    return _chrome("Services", "Zentriq services: web audits, test design, accessibility, telemetry, CI/CD, MCP, reporting and defect memory.", body, path="/services")


def render_service(slug: str) -> str | None:
    s = SERVICE_BY_SLUG.get(slug)
    if s is None:
        return None

    checks = "".join(
        f'<li class="flex gap-3 py-2.5 border-b border-line text-[13px] leading-6 text-muted"><span class="mt-2 h-1 w-1 shrink-0 rounded-full bg-ink"></span>{c}</li>'
        for c in s["checks"]
    )
    steps = "".join(
        f"""<div class="grid grid-cols-[2rem_1fr] gap-4 py-4 border-b border-line">
          <span class="font-mono text-[10px] text-faint pt-1">{i:02d}</span>
          <div><div class="text-[14px] font-medium">{name}</div><p class="mt-1 text-[12.5px] leading-6 text-muted">{text}</p></div>
        </div>"""
        for i, (name, text) in enumerate(s["steps"], start=1)
    )
    deliverables = "".join(
        f'<div class="flex flex-col sm:flex-row sm:items-baseline gap-1 sm:gap-4 py-3 border-b border-line"><span class="font-mono text-[11px] whitespace-nowrap w-[190px]">{name}</span><span class="text-[12.5px] leading-6 text-muted">{text}</span></div>'
        for name, text in s["deliverables"]
    )
    meta = "".join(
        f'<div><dt class="eyebrow">{k}</dt><dd class="mt-1 text-[13px]">{v}</dd></div>' for k, v in s["meta"]
    )
    related = [x for x in SERVICES if x["slug"] != slug][:3]
    related_html = "".join(
        f'<a href="/services/{r["slug"]}" class="block py-4 border-b border-line group"><span class="text-[14px] font-medium group-hover:text-black">{r["title"]}</span><span class="mt-1 block text-[12px] text-muted">{r["short"]}</span></a>'
        for r in related
    )

    body = f"""<main>
  <section class="mx-auto max-w-shell px-6 pt-10">
    <div class="font-mono text-[10px] uppercase tracking-[0.12em] text-faint"><a href="/services" class="hover:text-ink">Services</a> <span class="px-2">/</span> {s['title']}</div>
  </section>
  <section class="mx-auto max-w-shell px-6 pt-8 pb-14 grid md:grid-cols-12 gap-10">
    <div class="md:col-span-7">
      <h1 class="text-[40px] sm:text-[50px] leading-[1.03] tracking-[-0.035em] font-medium">{s['title']}</h1>
      <p class="mt-6 max-w-[560px] text-[15px] leading-7 text-muted">{s['lede']}</p>
      <div class="mt-8 flex items-center gap-4">
        <a href="/signup" class="h-10 px-5 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run this audit</a>
        <a href="/services" class="link text-[13px]">All services</a>
      </div>
    </div>
    <div class="md:col-span-5">
      <div class="rounded-[4px] border border-line bg-wash p-6">
        <div class="eyebrow">At a glance</div>
        <dl class="mt-4 grid grid-cols-1 gap-4">{meta}</dl>
      </div>
      <p class="mt-4 font-mono text-[10px] uppercase tracking-[0.1em] text-faint">{s.get('note', 'Included in every audit workspace')}</p>
    </div>
  </section>

  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-14 grid md:grid-cols-12 gap-10">
      <div class="md:col-span-4">
        <div class="eyebrow">What we check</div>
        <h2 class="mt-3 text-[28px] leading-[1.08] tracking-[-0.02em] font-medium">The surface, explicitly.</h2>
      </div>
      <div class="md:col-span-8"><ul class="border-t border-ink">{checks}</ul></div>
    </div>
  </section>

  <section class="border-t border-line bg-wash">
    <div class="mx-auto max-w-shell px-6 py-14 grid md:grid-cols-12 gap-10">
      <div class="md:col-span-4">
        <div class="eyebrow">How it runs</div>
        <h2 class="mt-3 text-[28px] leading-[1.08] tracking-[-0.02em] font-medium">Inside the pipeline.</h2>
      </div>
      <div class="md:col-span-8"><div class="border-t border-ink">{steps}</div></div>
    </div>
  </section>

  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-14 grid md:grid-cols-12 gap-10">
      <div class="md:col-span-4">
        <div class="eyebrow">Deliverables</div>
        <h2 class="mt-3 text-[28px] leading-[1.08] tracking-[-0.02em] font-medium">What lands in the inbox.</h2>
      </div>
      <div class="md:col-span-8"><div class="border-t border-ink">{deliverables}</div></div>
    </div>
  </section>

  {s.get('extra', '')}

  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-14 grid md:grid-cols-12 gap-10">
      <div class="md:col-span-4"><div class="eyebrow">Next</div><h2 class="mt-3 text-[24px] leading-tight font-medium">Related services</h2></div>
      <div class="md:col-span-8 border-t border-ink">{related_html}</div>
    </div>
  </section>
</main>"""
    return _chrome(s["title"], s["lede"], body, path=f"/services/{slug}")


LEGAL: dict[str, dict] = {
    "terms": {
        "title": "Terms of Service",
        "description": "Terms for using the Zentriq autonomous QA audit service.",
        "updated": "11 December 2026",
        "intro": "These terms cover use of the Zentriq service, console, API and generated audit artifacts. By creating an account or running an audit you agree to them. If you use Zentriq for an organisation, you confirm you are authorised to accept these terms for it.",
        "sections": [
            (
                "The service",
                [
                    "Zentriq crawls a target you supply, designs a risk-prioritised test matrix, executes it in a headless browser and returns a workbook, test plan, Playwright suite, CI workflow and evidence.",
                    "Audits run against the URL and credentials you provide. You must own the target or have explicit permission to test it. Do not point Zentriq at systems you are not authorised to assess.",
                ],
            ),
            (
                "Accounts and API keys",
                [
                    "You are responsible for keeping your workspace API key and console session secure. Keys are stored hashed on the server and shown once when created.",
                    "You are responsible for activity performed with your workspace key. Tell us promptly if you believe a key has been compromised so it can be revoked.",
                ],
            ),
            (
                "Acceptable use",
                [
                    "Do not use Zentriq to attack, overload or exfiltrate data from a target, to bypass access controls, or to test systems without authorisation. Destructive actions such as delete, logout, checkout, purchase and pay are blocked by the product, but you remain responsible for the targets you choose.",
                    "Do not attempt to break the service's tenant isolation, quotas, rate limits or SSRF protections.",
                ],
            ),
            (
                "Usage limits",
                [
                    "Each workspace includes a monthly audit allowance and a per-run case cap. Usage is visible in the console and API.",
                    "We may adjust limits with reasonable notice for capacity and fair use.",
                ],
            ),
            (
                "Output and intellectual property",
                [
                    "You keep ownership of the target application, your data and the audit artifacts generated for your workspace. You may use the generated suite and reports internally or for client work.",
                    "Zentriq retains ownership of the platform, prompts, models, pipeline and site content. Do not resell access to the service itself without a written agreement.",
                ],
            ),
            (
                "Availability, warranty and liability",
                [
                    "Zentriq is provided as-is. An audit is evidence, not a guarantee that an application is free of defects or compliant with every standard. AI-assisted test design can miss cases and can produce false positives or negatives; review results before relying on them for a release decision.",
                    "To the extent permitted by law, Zentriq is not liable for indirect, incidental or consequential loss, lost profits, or lost data. Our aggregate liability is limited to the maximum extent permitted by applicable law.",
                ],
            ),
            (
                "Changes and termination",
                [
                    "We may update these terms as the service changes. Material changes will be noted on this page with a new date. Continued use after a change means you accept the updated terms.",
                    "You may stop using the service at any time. We may suspend or terminate access for non-payment, abuse, or a security risk.",
                ],
            ),
            (
                "Contact",
                [
                    "Questions about these terms can be raised through the support channel provided with your account or with the operator of this deployment.",
                ],
            ),
        ],
    },
    "privacy": {
        "title": "Privacy Policy",
        "description": "How Zentriq handles account, workspace and audit data.",
        "updated": "11 December 2026",
        "intro": "This policy explains what Zentriq collects, why it is collected, and how it is scoped and retained. The self-hosted edition stores data in the Postgres database you operate; the hosted edition stores it for the workspace that created it.",
        "sections": [
            (
                "Data we collect",
                [
                    "Account data: email address, password hash, workspace name, role and invite status. Passwords are hashed and never stored in plain text.",
                    "Workspace data: API keys (hashed), applications, device presets, labels, knowledge notes, defect-memory embeddings, usage counters and workspace settings.",
                    "Audit data: the target URL, page content and DOM snapshot used to plan a run, execution logs, screenshots, console and network telemetry, generated reports and the test suite.",
                ],
            ),
            (
                "Why we use it",
                [
                    "To authenticate you, run audits, stream progress, produce the deliverables, enforce quotas, prevent abuse, and improve the reliability of the pipeline.",
                    "Defect memory is embedded per workspace and domain and is recalled only when planning later audits in the same workspace. It is not shared across tenants.",
                ],
            ),
            (
                "Model providers",
                [
                    "If an LLM planner is configured, a pruned snapshot of the target DOM, telemetry and recalled defect notes are sent to the configured model provider to design the test matrix. Do not audit targets containing secrets you are not permitted to send to that provider.",
                    "Without a model key, Zentriq uses its deterministic planner and no audit content leaves the deployment.",
                ],
            ),
            (
                "Storage and retention",
                [
                    "Audit artifacts and run records are kept for the workspace until deleted by a workspace owner or removed with the deployment. Usage records may be kept longer in aggregate form.",
                    "Screenshots and logs can contain personal data from the target application. Treat audit artifacts with the same care as the system under test.",
                ],
            ),
            (
                "Security",
                [
                    "Keys are hashed at rest. Network requests are SSRF-validated on the target and every browser subresource. Tenant scoping is enforced on runs, artifacts, memory and settings.",
                    "No system is perfectly secure. Report a suspected vulnerability through the support channel provided with your account.",
                ],
            ),
            (
                "Your choices",
                [
                    "You can rename or delete workspace content from the console, revoke API keys, and ask a workspace owner to remove your membership.",
                    "For access, correction or deletion requests, contact the operator of the deployment that holds your workspace data.",
                ],
            ),
        ],
    },
}


def render_legal(kind: str) -> str | None:
    doc = LEGAL.get(kind)
    if doc is None:
        return None
    sections = "".join(
        f'<section class="border-t border-line pt-8"><h2 class="text-[26px] leading-[1.1] tracking-[-0.02em] font-medium">{title}</h2>'
        + "".join(f'<p class="mt-3 text-[13px] leading-7 text-muted">{para}</p>' for para in paras)
        + "</section>"
        for title, paras in doc["sections"]
    )
    body = f"""<main class="mx-auto max-w-shell px-6 py-14">
  <div class="max-w-[760px]">
    <div class="eyebrow">Legal</div>
    <h1 class="mt-4 text-[42px] sm:text-[52px] leading-[1.05] tracking-[-0.035em] font-medium">{doc['title']}</h1>
    <p class="mt-5 max-w-[680px] text-[14px] leading-7 text-muted">{doc['intro']}</p>
    <p class="mt-4 font-mono text-[10px] uppercase tracking-[0.12em] text-faint">Last updated {doc['updated']}</p>
  </div>
  <div class="mt-10 max-w-[760px] space-y-8">{sections}</div>
</main>"""
    return _chrome(doc["title"], doc["description"], body, path=f"/{kind}")


UI_DIR = Path(__file__).parent / "ui"

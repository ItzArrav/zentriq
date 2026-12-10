"""Marketing site: service catalog pages rendered server-side."""

from __future__ import annotations

from pathlib import Path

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
            "stdio transport",
            "Workspace-scoped API key",
            "Structured JSON responses",
            "Artifact paths returned to the agent",
            "Same pipeline as the API",
        ],
        "steps": [
            ("Register", "Add the server command to your MCP client."),
            ("Call", "Invoke a tool with a URL or run id."),
            ("Read", "Get counts, failures and artifact paths back."),
            ("Iterate", "Ask the agent to inspect or extend the plan."),
        ],
        "deliverables": [
            ("MCP config", "Copy-paste client configuration."),
            ("Tool schemas", "Parameters and return shapes."),
            ("Run summaries", "Status, counts and failure excerpts."),
            ("Memory search", "Historical defects for grounding."),
        ],
        "meta": [("Transport", "stdio"), ("Tools", "3"), ("Auth", "Workspace key")],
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
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='6' fill='%23171717'/%3E%3Cpath d='M20 20h24L28 44h16' stroke='%23E4F87A' stroke-width='6' fill='none'/%3E%3C/svg%3E" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet" />
<script src="https://cdn.tailwindcss.com"></script>
<script>
  tailwind.config = {
    theme: { extend: {
      colors: { ink: "#171717", muted: "#525252", faint: "#737373", line: "#E5E5E5", wash: "#FAFAF9", mark: "#E4F87A", good: "#15803D" },
      fontFamily: { sans: ['"Geist"', "ui-sans-serif", "system-ui", "sans-serif"], mono: ['"Geist Mono"', "ui-monospace", "monospace"] },
      maxWidth: { shell: "1120px" }, borderRadius: { DEFAULT: "4px", sm: "3px", md: "5px" },
    } },
  };
</script>
<style>
  html { color-scheme: light; }
  .eyebrow { font-family: "Geist Mono", monospace; font-size: 10px; letter-spacing: .14em; text-transform: uppercase; color: #737373; }
  .mark { background: #E4F87A; box-shadow: -0.18em 0 0 #E4F87A, 0.18em 0 0 #E4F87A; }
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
    <nav class="hidden md:flex items-center gap-8 text-[13.5px] text-muted">
      <a href="/services" class="hover:text-ink">Services</a>
      <a href="/#method" class="hover:text-ink">Method</a>
      <a href="/#console" class="hover:text-ink">Console</a>
      <a href="/#deliverables" class="hover:text-ink">Deliverables</a>
      <a href="/#pricing" class="hover:text-ink">Pricing</a>
    </nav>
    <div class="flex items-center gap-3">
      <a href="/docs" class="hidden sm:inline text-[13.5px] text-muted hover:text-ink mr-2">Docs</a>
      <a href="/app" class="h-9 px-4 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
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
      <p class="mt-4 max-w-[15rem] text-[12px] leading-6 text-muted">QA audits for B2B SaaS. Evidence, a workbook and a suite your team keeps.</p>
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
        <li><a href="/compare/playwright" class="hover:text-ink">vs Playwright</a></li>
        <li><a href="/compare/cypress" class="hover:text-ink">vs Cypress</a></li>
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
        <li><a href="/#pricing" class="hover:text-ink">Pricing</a></li>
        <li><a href="/healthz" class="hover:text-ink">Status</a></li>
      </ul>
    </div>
  </div>
  <div class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 font-mono text-[10px] uppercase tracking-[0.12em] text-faint">
      <span>Zentriq — QA audits for B2B SaaS</span>
      <span>Built with LangGraph · Playwright · pgvector</span>
    </div>
  </div>
</footer>"""


def _chrome(title: str, description: str, body: str) -> str:
    return _HEAD.replace("__TITLE__", title).replace("__DESC__", description) + _HEADER + body + _FOOTER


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
        <a href="/app" class="h-10 px-5 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
        <a href="/docs" class="link text-[13px]">Read the docs</a>
      </div>
    </div>
  </section>
</main>"""
    return _chrome("Services", "Zentriq services: web audits, test design, accessibility, telemetry, CI/CD, MCP, reporting and defect memory.", body)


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
        <a href="/app" class="h-10 px-5 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run this audit</a>
        <a href="/services" class="link text-[13px]">All services</a>
      </div>
    </div>
    <div class="md:col-span-5">
      <div class="rounded-[4px] border border-line bg-wash p-6">
        <div class="eyebrow">At a glance</div>
        <dl class="mt-4 grid grid-cols-1 gap-4">{meta}</dl>
      </div>
      <p class="mt-4 font-mono text-[10px] uppercase tracking-[0.1em] text-faint">Included in every plan</p>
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

  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-14 grid md:grid-cols-12 gap-10">
      <div class="md:col-span-4"><div class="eyebrow">Next</div><h2 class="mt-3 text-[24px] leading-tight font-medium">Related services</h2></div>
      <div class="md:col-span-8 border-t border-ink">{related_html}</div>
    </div>
  </section>
</main>"""
    return _chrome(s["title"], s["lede"], body)


UI_DIR = Path(__file__).parent / "ui"

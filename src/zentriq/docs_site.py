"""Docs: core concepts page."""

from __future__ import annotations

from .site import _chrome

AGENTS = [
    (
        "Planner",
        "Designs the matrix",
        "Reads the pruned DOM, telemetry and recalled defects. Emits strict JSON: priority, technique, action, locator, test data and an observable expected result. A grounding pass then rewrites or drops anything not present on the page.",
        "LLM · strict schema · deterministic fallback",
    ),
    (
        "Executor",
        "Runs the browser",
        "One fresh page per case. Resolves role, label, placeholder, text or test-id locators and performs the single declared action. Records console, page and 4xx/5xx telemetry for that attempt.",
        "Playwright · headless Chromium",
    ),
    (
        "Healer",
        "Repairs selector drift",
        "On a locator failure, captures the live DOM and asks for one grounded replacement. One retry only. Crashes, auth walls and 5xx are never healed over — they are reported.",
        "1 attempt · locator drift only",
    ),
    (
        "Reporter",
        "Writes the evidence",
        "Builds the four-sheet workbook, markdown plan, runnable pytest suite, GitHub Actions gate and zip bundle. Persists the plan and per-case projection for history.",
        "OpenPyXL · pytest · CI YAML",
    ),
]

ENTRY_POINTS = [
    ("Console", "Interactive audit", "Pick a URL, role/state and context. Events stream over SSE; failures open in the inspector with a screenshot."),
    ("CLI", "Local or cron", "zentriq audit <url> runs the same graph and writes the same artifacts. --fail-on-fail makes it a CI gate."),
    ("HTTP API", "Your own product", "POST /api/v1/runs queues a run; GET /events streams; GET /artifacts downloads the workbook and bundle."),
    ("CI", "Every pull request", "The exported pytest suite runs on the generated workflow. P0/P1 failures block the merge."),
    ("MCP", "Inside an editor", "zentriq_run_audit, zentriq_get_run and zentriq_search_defects are callable from Claude Code, Cursor or OpenCode."),
]


def render_core_concepts() -> str:
    agents = "".join(
        f"""<div class="grid md:grid-cols-12 gap-4 py-6 border-b border-line">
          <div class="md:col-span-3"><div class="text-[15px] font-medium">{name}</div><div class="mt-1 font-mono text-[9.5px] uppercase tracking-[0.1em] text-faint">{tag}</div></div>
          <div class="md:col-span-4 text-[13px] font-medium text-muted">{sub}</div>
          <div class="md:col-span-5 text-[12.5px] leading-6 text-muted">{body}</div>
        </div>"""
        for name, sub, body, tag in AGENTS
    )
    entries = "".join(
        f'<tr><td class="py-3.5 pr-4 align-top text-[13px] font-medium whitespace-nowrap">{name}</td><td class="py-3.5 pr-4 align-top text-[12px] text-muted whitespace-nowrap">{purpose}</td><td class="py-3.5 align-top text-[12.5px] leading-6 text-muted">{how}</td></tr>'
        for name, purpose, how in ENTRY_POINTS
    )

    body = f"""<main class="mx-auto max-w-shell px-6 py-12 grid lg:grid-cols-[180px_minmax(0,1fr)] gap-12">
  <nav class="hidden lg:block sticky top-8 self-start">
    <div class="eyebrow mb-3">Docs</div>
    <div class="space-y-2 border-l border-line pl-3 text-[12px]">
      <a href="/docs" class="block text-muted hover:text-ink">Overview</a>
      <a href="/docs/core-concepts/ai-agent-testing" class="block text-ink font-medium">Core concepts</a>
      <a href="/docs#api" class="block text-muted hover:text-ink">HTTP API</a>
      <a href="/docs#mcp" class="block text-muted hover:text-ink">MCP server</a>
      <a href="/docs#security" class="block text-muted hover:text-ink">Security</a>
    </div>
  </nav>

  <div class="min-w-0">
    <div class="font-mono text-[10px] uppercase tracking-[0.12em] text-faint">
      <a href="/docs" class="hover:text-ink">Docs</a><span class="px-2">/</span>Core concepts<span class="px-2">/</span>AI agents
    </div>
    <h1 class="mt-4 text-[42px] sm:text-[50px] leading-[1.03] tracking-[-0.035em] font-medium">How the agents work.</h1>
    <p class="mt-6 max-w-[640px] text-[14.5px] leading-7 text-muted">
      Four specialised roles share one stateful run. Only one of them is a language model. Execution is
      deterministic Playwright, so a red result means the application — not model drift.
    </p>

    <section class="mt-12">
      <div class="eyebrow">The four roles</div>
      <div class="mt-4 border-t border-ink">{agents}</div>
    </section>

    <section class="mt-14">
      <div class="eyebrow">Entry points</div>
      <h2 class="mt-3 text-[26px] leading-[1.1] tracking-[-0.02em] font-medium">Five doors, one graph.</h2>
      <p class="mt-3 max-w-[620px] text-[13px] leading-6 text-muted">Whatever starts the run, the same state machine executes it and the same artifacts come out.</p>
      <div class="mt-5 overflow-x-auto">
        <table class="w-full min-w-[640px] text-left border-y border-ink">
          <thead><tr class="eyebrow border-b border-line">
            <th class="py-3 pr-4 font-normal">Entry</th><th class="py-3 pr-4 font-normal">Purpose</th><th class="py-3 font-normal">How it runs</th>
          </tr></thead>
          <tbody class="divide-y divide-line">{entries}</tbody>
        </table>
      </div>
    </section>

    <section class="mt-14">
      <div class="eyebrow">A run, end to end</div>
      <h2 class="mt-3 text-[26px] leading-[1.1] tracking-[-0.02em] font-medium">What actually happens.</h2>
      <pre class="mt-5 overflow-x-auto rounded-[4px] border border-line bg-wash p-5 font-mono text-[11px] leading-6 text-ink/85">POST /api/v1/runs            {{"url": "https://www.saucedemo.com", "max_cases": 9}}

crawl      812 ms   3 interactive elements captured
           1 console error, 0 failed requests, 0 5xx
recall     6 memories  (workspace + domain, pgvector)
plan       3,466 tokens  gpt-4o-mini
           9 cases: P0 x3, P1 x3, P2 x2, P3 x1
execute    6 cases      1 fresh page each, 54.0 s total
heal       0 attempts    no locator drift this run
report     report.xlsx · test_plan.md · suite.py · zentriq.yml · bundle.zip

result     5 pass · 1 fail · 0 blocked
fail       TC-005  accessibility  → no H1 element</pre>
      <p class="mt-3 text-[12.5px] leading-6 text-muted">
        The failing case is the point: the audit reports it with a screenshot and a reason instead of hiding it behind a green run.
      </p>
    </section>

    <section class="mt-14">
      <div class="eyebrow">Routing</div>
      <h2 class="mt-3 text-[26px] leading-[1.1] tracking-[-0.02em] font-medium">What runs when.</h2>
      <div class="mt-4 border-t border-ink">
        <div class="grid grid-cols-[150px_1fr] gap-4 py-4 border-b border-line"><span class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">Initial load</span><span class="text-[13px] leading-6 text-muted">Smoke check: title, URL, zero uncaught page errors, zero 5xx.</span></div>
        <div class="grid grid-cols-[150px_1fr] gap-4 py-4 border-b border-line"><span class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">Captured error</span><span class="text-[13px] leading-6 text-muted">A dedicated regression case reloads the page and asserts the signal does not reproduce.</span></div>
        <div class="grid grid-cols-[150px_1fr] gap-4 py-4 border-b border-line"><span class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">Locator failure</span><span class="text-[13px] leading-6 text-muted">Healer proposes one grounded patch; the executor retries once; the outcome is logged either way.</span></div>
        <div class="grid grid-cols-[150px_1fr] gap-4 py-4 border-b border-ink"><span class="font-mono text-[10px] uppercase tracking-[0.1em] text-faint">Destructive label</span><span class="text-[13px] leading-6 text-muted">Blocked at plan time and execute time. Reported BLOCKED with the guardrail as the reason.</span></div>
      </div>
    </section>

    <section class="mt-14">
      <div class="eyebrow">Guardrails</div>
      <h2 class="mt-3 text-[26px] leading-[1.1] tracking-[-0.02em] font-medium">What it refuses to do.</h2>
      <ul class="mt-5 space-y-3 text-[13px] leading-6 text-muted">
        <li class="border-l-2 border-ink pl-3">No second heal attempt, and no healing of 5xx, crashes or auth walls.</li>
        <li class="border-l-2 border-line pl-3">No delete, logout, checkout, purchase or pay actions.</li>
        <li class="border-l-2 border-line pl-3">No private-network targets; every browser subresource is checked.</li>
        <li class="border-l-2 border-line pl-3">No fake passes: auth-walled flows are BLOCKED with preconditions.</li>
      </ul>
      <div class="mt-8 flex flex-wrap items-center gap-4">
        <a href="/app" class="h-10 px-5 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
        <a href="/docs" class="link text-[13px]">Back to docs</a>
      </div>
    </section>
  </div>
</main>"""
    return _chrome("Core concepts — AI agents", "How Zentriq's planner, executor, healer and reporter share one stateful QA run.", body, path="/docs/core-concepts/ai-agent-testing")

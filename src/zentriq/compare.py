"""Comparison pages: Zentriq against common QA approaches (no vendor names)."""

from __future__ import annotations

from .site import _chrome

COMPARISONS: list[dict] = [
    {
        "slug": "scripted-frameworks",
        "title": "Zentriq vs scripted suites",
        "short": "An audit product on top of the same browser automation you already use.",
        "intro": "Open-source browser frameworks are the execution engine. Zentriq adds what teams usually build by hand: test design, evidence, reporting and a maintained starter suite.",
        "other": "Scripted suites",
        "rows": [
            ("What it is", "Audit product with planner, executor and deliverables", "Browser automation framework"),
            ("Test design", "Generated P0–P3 matrix with expected results", "Written and maintained by your engineers"),
            ("Execution", "Deterministic browser automation", "Framework code you structure yourself"),
            ("Self-healing", "One bounded retry on locator drift, logged", "None by default"),
            ("Excel audit workbook", "Four sheets, formulas and chart", "Not included"),
            ("Runnable suite + CI gate", "Exported pytest suite and GitHub Actions", "You build and maintain both"),
            ("Defect memory", "pgvector recall per workspace and domain", "Not included"),
            ("Agent access", "MCP server built in", "Not included"),
            ("Time to first audit", "Minutes", "Days to weeks"),
            ("Cost model", "From ₹1,499 / $19 per month", "Free, plus engineering time"),
        ],
        "zwin": "You want a signed-off audit, the Excel matrix and a starter suite without building a framework first.",
        "owin": "You already have a mature QA platform and only need raw browser automation.",
    },
    {
        "slug": "manual-qa",
        "title": "Zentriq vs manual QA",
        "short": "The spreadsheet, with execution and evidence attached.",
        "intro": "Manual QA produces judgement. It rarely produces repeatable evidence. Zentriq keeps the test-design discipline and adds execution, screenshots and a suite.",
        "other": "Manual QA",
        "rows": [
            ("Test design", "P0–P3 with techniques and expected results", "Checklists and tribal knowledge"),
            ("Execution", "Headless browser, every run", "A person, when there is time"),
            ("Evidence", "Screenshots, console, network, timings", "Screenshots in chat"),
            ("Regression", "Exported pytest suite", "Re-run by hand"),
            ("Coverage drift", "Re-planned each run", "Depends on the tester"),
            ("Excel audit", "Generated four-sheet workbook", "Manually maintained"),
            ("Cost", "From ₹1,499 / $19 per month", "Salary or hourly time"),
            ("Best for", "Repeatable coverage with evidence", "Exploratory judgement and usability"),
        ],
        "zwin": "You want the audit matrix without paying for repeated manual execution.",
        "owin": "You need human judgement on usability, content and ambiguous flows.",
    },
    {
        "slug": "hosted-ai-qa",
        "title": "Zentriq vs hosted AI QA",
        "short": "Same category, different deliverable and deployment.",
        "intro": "Hosted AI QA platforms run agents in their cloud. Zentriq is built around an auditable workbook, exported code and a self-hosted option.",
        "other": "Hosted AI QA",
        "rows": [
            ("Deployment", "Self-host with Docker, or hosted", "Vendor cloud"),
            ("Deliverable", "Excel audit, markdown, pytest, CI, JSON", "Varies by vendor"),
            ("Code export", "Playwright pytest suite per run", "Often available, format varies"),
            ("Defect memory", "pgvector, scoped per workspace and domain", "Vendor-managed"),
            ("Agent access", "MCP server included", "Varies"),
            ("Guardrails", "SSRF filter and destructive-action blocks", "Vendor-managed"),
            ("Pricing", "From ₹1,499 / $19 per month", "Typically higher, usage-based"),
            ("Data location", "Your infrastructure, if self-hosted", "Vendor infrastructure"),
        ],
        "zwin": "You need the workbook and the code, or you need to keep test data on your own infrastructure.",
        "owin": "You want a fully managed cloud with no infrastructure to operate.",
    },
]

BY_SLUG = {c["slug"]: c for c in COMPARISONS}
REDIRECTS = {"playwright": "scripted-frameworks", "cypress": "scripted-frameworks"}


def _row(dim: str, z: str, o: str) -> str:
    return (
        f'<tr><td class="py-3.5 pr-4 align-top font-mono text-[9.5px] uppercase tracking-[0.1em] text-faint w-[190px]">{dim}</td>'
        f'<td class="py-3.5 px-4 align-top text-[12.5px] leading-5 bg-[#F1FBD3]">{z}</td>'
        f'<td class="py-3.5 px-4 align-top text-[12.5px] leading-5 text-muted">{o}</td></tr>'
    )


def render_compare_index() -> str:
    rows = "".join(
        f"""<a href="/compare/{c['slug']}" class="group grid grid-cols-[1fr_auto] items-baseline gap-4 py-6 border-b border-line hover:bg-wash transition-colors">
        <span><span class="block text-[18px] font-medium tracking-[-0.01em]">{c['title']}</span>
        <span class="mt-1 block text-[13px] leading-6 text-muted">{c['short']}</span></span>
        <span class="font-mono text-[11px] text-faint group-hover:text-ink">→</span></a>"""
        for c in COMPARISONS
    )
    body = f"""<main>
  <section class="mx-auto max-w-shell px-6 pt-16 pb-10">
    <div class="max-w-[760px]">
      <div class="eyebrow">Compare</div>
      <h1 class="mt-4 text-[44px] sm:text-[54px] leading-[1.02] tracking-[-0.035em] font-medium">Pick the right tool for the job.</h1>
      <p class="mt-6 max-w-[620px] text-[15px] leading-7 text-muted">Zentriq is an audit product, not a test runner. These pages lay out where it wins and where an existing framework or a managed platform is the better call.</p>
    </div>
  </section>
  <section class="mx-auto max-w-shell px-6 pb-16"><div class="border-t border-ink">{rows}</div></section>
</main>"""
    return _chrome("Compare", "Compare Zentriq against scripted suites, manual QA and hosted AI QA platforms.", body)


def render_compare(slug: str) -> str | None:
    c = BY_SLUG.get(slug)
    if c is None:
        return None
    rows = "".join(_row(*r) for r in c["rows"])
    others = [x for x in COMPARISONS if x["slug"] != slug]
    more = "".join(
        f'<a href="/compare/{o["slug"]}" class="block py-3 border-b border-line text-[13px] hover:text-black">{o["title"]}</a>'
        for o in others
    )
    body = f"""<main>
  <section class="mx-auto max-w-shell px-6 pt-10">
    <div class="font-mono text-[10px] uppercase tracking-[0.12em] text-faint"><a href="/compare" class="hover:text-ink">Compare</a><span class="px-2">/</span>{c['other']}</div>
  </section>
  <section class="mx-auto max-w-shell px-6 pt-8 pb-12">
    <h1 class="max-w-[760px] text-[40px] sm:text-[52px] leading-[1.02] tracking-[-0.035em] font-medium">{c['title']}</h1>
    <p class="mt-6 max-w-[640px] text-[15px] leading-7 text-muted">{c['intro']}</p>
  </section>

  <section class="mx-auto max-w-shell px-6 pb-14">
    <div class="overflow-x-auto">
      <table class="w-full min-w-[680px] text-left">
        <thead>
          <tr class="border-y border-ink">
            <th class="py-3.5 pr-4 eyebrow font-normal">Dimension</th>
            <th class="py-3.5 px-4 text-[15px] font-medium bg-[#F1FBD3]">Zentriq</th>
            <th class="py-3.5 px-4 text-[15px] font-medium">{c['other']}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">{rows}</tbody>
      </table>
    </div>
  </section>

  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-12 grid sm:grid-cols-2 gap-8">
      <div class="border-t border-ink pt-4"><div class="eyebrow">Where Zentriq fits</div><p class="mt-2 text-[13px] leading-6 text-muted">{c['zwin']}</p></div>
      <div class="border-t border-line pt-4"><div class="eyebrow">Where {c['other']} fits</div><p class="mt-2 text-[13px] leading-6 text-muted">{c['owin']}</p></div>
    </div>
  </section>

  <section class="border-t border-line">
    <div class="mx-auto max-w-shell px-6 py-12 grid md:grid-cols-12 gap-8">
      <div class="md:col-span-5"><div class="eyebrow">More comparisons</div><div class="mt-3 border-t border-ink">{more}</div></div>
      <div class="md:col-span-7 flex sm:justify-end items-end gap-4">
        <a href="/signup" class="h-10 px-5 inline-flex items-center rounded-[4px] bg-ink text-white text-[13px] font-medium hover:bg-black">Run an audit</a>
        <a href="/compare" class="link text-[13px]">All comparisons</a>
      </div>
    </div>
  </section>
</main>"""
    return _chrome(c["title"], c["short"], body)

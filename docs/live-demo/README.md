# Live demo evidence (December 2026)

Deployed instance: `https://172-197-248-204.sslip.io` (Azure Ubuntu 24.04, Caddy + Let's Encrypt,
FastAPI + Playwright + pgvector). Intended lifetime: **one month**; this folder keeps the proof after
the VM is deallocated.

Sample audit: `https://example.com`, depth 2, 4 cases — 3 pass, 1 real accessibility finding
(2 unnamed controls, images missing alt).

| File | What it is |
| --- | --- |
| `zentriq_report.xlsx` | Four-sheet audit workbook (summary + chart, matrix, defects, testability) |
| `zentriq_bundle.zip` | Full deliverable bundle from the run |
| `test_plan.md` | Markdown plan |
| `test_suite.py` | Runnable pytest suite |
| `zentriq.yml` | Generated GitHub Actions workflow |
| `test_plan.json` | Raw plan |
| `run.json` | API response for the run (status, counts, cases) |

Live console and landing screenshots: `docs/live-azure-overview.png`, `docs/live-azure-results.png`,
`docs/live-azure-landing.png`.

Before the VM expires: download one more completed run, record a 60-second walkthrough, and update the
resume link to "live demo on request" (or to the next deployment).

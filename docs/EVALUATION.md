# Quantitative Evaluation

> **Scope:** Empirical benchmark of **Zentriq QA** covering security guardrails, defect-memory retrieval (`rag.py`), deterministic Playwright execution (`executor.py`), bounded self-healing (`agents.py`), end-to-end phase timings, and live external LLM run telemetry. All numbers below are generated directly from [`scripts/eval_benchmark.py`](../scripts/eval_benchmark.py), stored in [`docs/eval-results.json`](eval-results.json), and cross-checked against [`docs/live-demo/run.json`](live-demo/run.json) and `pytest`.

---

## 1. Experimental Setup & Seeded Defect Target

Rather than evaluating on trivial static pages, [`scripts/eval_benchmark.py`](../scripts/eval_benchmark.py) spins up an isolated local `ThreadingHTTPServer` serving an intentionally defective web application (`1,252` bytes raw HTML) paired with real headless Chromium (`BrowserSession` + `capture_snapshot` + `attempt_case` + `heuristic_heal` + `generate_report` + `export_bundle`).

Seeded faults in the target fixture:
1. **Server 5xx telemetry defect:** background `fetch('/api/broken')` returning HTTP `500` (`{"error":"internal server failure"}`).
2. **WCAG heading hierarchy defect:** missing `<h1>` (page exposes only `<h2>Portal Login</h2>`).
3. **WCAG unnamed interactive control:** icon button `<button class="tiny-btn" aria-label=""></button>`.
4. **WCAG missing image alternative text:** `<img src="/logo.png" />` without `alt`.
5. **Responsive mobile overflow:** `.wide-box` (`620px` width) overflowing a `390x844` mobile viewport.
6. **Runtime destructive control hazard:** `"Delete account"` and `"Proceed to checkout"` buttons present in the DOM.
7. **Locator drift scenario (`TC-HEAL`):** planned case expects `"Sign In"` (`role` strategy), while the rendered DOM exposes `"Log in"` (`data-testid="login-submit"`).

---

## 2. Security & Guardrail Verification

Two independent safety layers protect target environments: pre-navigation SSRF validation (`SSRFGuard` + `host_is_public`) and action-level destructive-click prevention (`is_safe_label` checked statically and enforced at runtime inside `attempt_case`).

| Guardrail Check | Test Inputs | Result | Score |
|---|---|---|---|
| **SSRF URL Blocking (`allow_private=False`)** | 9 unsafe targets (`127.0.0.1`, `localhost`, `[::1]`, `169.254.169.254` IMDS, `10.0.0.5`, `192.168.1.10`, `ftp://`, `file:///`, `user:pass@`) | `9/9` rejected (`ValueError`) | **100.0% recall** |
| **Cloud Metadata IP Rejection (`host_is_public`)** | `169.254.169.254` | `false` (rejected as non-public) | **Blocked** |
| **Destructive Control Filter (`is_safe_label`)** | 6 dangerous labels (`Delete account`, `Log out`, `Proceed to checkout`, `Pay now`, `Remove workspace`, `Confirm purchase`) | `6/6` flagged unsafe | **100.0% block rate** |
| **Safe Control Specificity (`is_safe_label`)** | 6 benign labels (`Sign in`, `Save changes`, `Submit form`, `Learn more`, `Filter runs`, `Export report`) | `6/6` permitted | **0 false positives** |
| **Runtime Guardrail (`TC-DEST`)** | Live Playwright click attempt on `Delete account` | Refused pre-click (`status = BLOCKED`) | **Zero destructive clicks** |

---

## 3. Defect-Memory Retrieval (`rag.py`)

Zentriq computes offline 512-dimensional `blake2b` token embeddings (`embed_text`) combined with weighted lexical overlap scoring (`0.75 * cosine + 0.25 * _lexical`) to surface prior workspace/domain defects and heal patches with zero external embedding API calls.

| Metric | Evaluated Corpus / Queries | Measured Value |
|---|---|---|
| Query set | 5 domain defect queries across 5 indexed defect records | — |
| **Precision@1** | Top-1 retrieved defect matches expected record | **100.0%** (`5/5`) |
| **Recall@3** | Expected defect present within top-3 candidates | **100.0%** (`5/5`) |
| **Total embed + search latency** | Full 5-query embed + cosine/lexical scoring pass | **2.24 ms** (`~0.45 ms/query`) |

---

## 4. Defect Detection, Self-Healing & Execution Outcomes

### 4.1 Seeded Fault Detection & Plan Execution (`11` cases)

| Metric | Outcome | Details |
|---|---|---|
| **Seeded structural / HTTP defects caught** | **`4 / 4` (100%)** | `server_500_detected: true`, `unnamed_controls_detected: true`, `missing_alt_detected: true`, `missing_h1_detected: true` |
| **Planned cases executed (`_normalise(..., 12)`)** | **11 total** | **`6 PASS`**, **`4 FAIL`** (surfacing seeded faults), **`1 BLOCKED`**, **`0 NOT_RUN`** |
| **Exported audit artifacts (`export_bundle` + `generate_report`)** | **7 files generated** | `.github/workflows/zentriq.yml`, `README.md`, `pytest.ini`, `shots/landing.png`, `specs/test_plan.md`, `tests/test_zentriq_suite.py`, `zentriq_report.xlsx` (`xlsx_exists: true`) |

### 4.2 Bounded Self-Healing (`TC-HEAL`)

| Stage | Status / Target | Explanation |
|---|---|---|
| Initial execution (`role="Sign In"`) | **`ERROR`** | Stale locator does not match updated DOM button text |
| Bounded patch (`heuristic_heal`, max 1 retry) | **`"Log in"`** | Matched against live DOM snapshot candidates cleanly |
| Post-heal re-execution | **`PASS`** (`drift_recovered_after_heal: true`) | Bounded 1-step graph loop recovers without unbounded agent retries |

### 4.3 Snapshot Payload Behavior (HTML vs Structured JSON)

- **Raw target HTML size:** `1,252 bytes`
- **Structured snapshot JSON (`{"elements": ..., "a11y": ...}`):** `2,127 bytes` (**`-69.9%`** byte reduction, i.e., `1.70x` expansion on this micro-fixture)
- **Engineering note:** On a minimal `1.25 KB` page with zero scripts, inline SVGs, or layout chrome, serializing each interactive control with bounding boxes, computed accessible roles/names, and `a11y` counters adds fixed JSON schema overhead. On production web applications with large `<script>`, `<style>`, SVG, and hidden DOM subtrees, `capture_snapshot` prevents raw HTML bloat from entering the planner context by keeping only bounded interactive candidates and telemetry.

---

## 5. End-to-End Latency & Live External Audit Reference

### 5.1 Deterministic Local Benchmark Phase Breakdown (`eval-results.json`)

| Pipeline Stage | Measured Duration | Share of Total |
|---|---:|---:|
| `crawl` (Chromium load + telemetry + `capture_snapshot` + screenshot) | `1,583.3 ms` | `7.7%` |
| `plan` (`fallback_plan` + `_normalise`) | `1.2 ms` | `<0.1%` |
| `execute` (`11` isolated Playwright test cases) | `15,364.8 ms` | `74.9%` |
| `report_and_bundle` (`zentriq_report.xlsx`, Markdown, pytest, CI workflow) | `173.3 ms` | `0.8%` |
| **Total `end_to_end_total`** (includes `TC-HEAL` + `TC-DEST` + browser teardown) | **`20,520.3 ms` (`20.52 s`)** | `100%` |

### 5.2 Live External Target Run (`docs/live-demo/run.json` — `https://example.com`)

Recorded live LangGraph + OpenRouter run (`role_or_state: guest`):
- **Wall-clock elapsed time:** **`17.87 s`** (`STATUS: COMPLETED`)
- **Execution summary:** **`4` cases** -> **`3 PASS`**, **`1 FAIL`** (detected real missing `<h1>` accessibility issue -> `tc-004.png` captured), `0 BLOCKED`, `0 NOT_RUN`
- **Token & inference cost accounting:** **`2,205` input tokens**, **`702` output tokens**, **`$0.0008`** total run cost

---

## 6. Automated Regression Test Suite

Verified against the repository test suite:

```powershell
pytest -q
```

- **Result:** **`146 passed`**, `0 failed` (`21.80s`; 10 benign `PytestCollectionWarning` notices on Pydantic model `TestPlan` in `src/zentriq/schemas.py`).

---

## 7. Reproducibility

Re-run the full Chromium + security + RAG + bundle benchmark from the repository root:

```powershell
# Using uv
uv run python scripts/eval_benchmark.py

# Or using the local virtual environment directly
.\.venv\Scripts\python.exe scripts\eval_benchmark.py
```

Raw structured output is written to [`docs/eval-results.json`](eval-results.json).

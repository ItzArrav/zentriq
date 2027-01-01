"""Pydantic contracts shared by the planner, executor and reporters.

`PlannedCase` is exactly what the LLM must return (strict structured outputs).
`TestCase` adds runtime-only fields that the runner/report fills in.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Priority = Literal["P0", "P1", "P2", "P3"]
Category = Literal[
    "Smoke",
    "Functional",
    "Negative",
    "Boundary",
    "Security",
    "UI/Responsive",
    "Accessibility",
    "API/Network",
    "Voice/Conversational",
]
ActionType = Literal[
    "smoke_check",
    "fill_and_submit",
    "fill_only",
    "click_element",
    "verify_navigation",
    "verify_error_handling",
    "viewport_check",
    "accessibility_check",
    "mobile_check",
    "api_request",
    "voice_turn",
]
LocatorStrategy = Literal["role", "label", "placeholder", "text", "test_id", "url", "css", "none"]
CaseStatus = Literal["PASS", "FAIL", "BLOCKED", "NOT_RUN"]


class PlannedCase(BaseModel):
    id: str = Field(description="Stable id like TC-001")
    priority: Priority
    category: Category
    technique: str = Field(description="QA technique, e.g. BVA, ECP, Negative, Smoke, Security")
    role_or_state: str = Field(description="guest | authenticated user | admin | expired session ...")
    title: str
    preconditions: str
    test_data: str = Field(description="Concrete payload, empty string when not applicable")
    steps: list[str]
    action_type: ActionType
    locator_strategy: LocatorStrategy
    target_locator: str = Field(description="Exact label/name/placeholder/text/URL from the DOM snapshot")
    expected_result: str = Field(description="Observable outcome, never 'works properly'")
    automation_notes: str = ""


class HttpRequestInfo(BaseModel):
    method: str = ""
    url: str = ""
    status: int = 0
    duration_ms: int = 0


class CaseTelemetry(BaseModel):
    """Browser signals captured for one case, or an explicit not-captured state."""

    captured: bool = False
    console_errors: list[str] = Field(default_factory=list)
    page_errors: list[str] = Field(default_factory=list)
    failed_requests: list[str] = Field(default_factory=list)
    server_errors: list[str] = Field(default_factory=list)
    blocked_requests: list[str] = Field(default_factory=list)
    slow_requests: list[HttpRequestInfo] = Field(default_factory=list)
    request_count: int = 0


class MobileMetrics(BaseModel):
    viewport: dict[str, int] = Field(default_factory=dict)
    scroll_width: int = 0
    inner_width: int = 0
    overflow_px: int = 0
    tap_targets: int = 0
    small_targets: int = 0
    samples: list[str] = Field(default_factory=list)


class TestCase(PlannedCase):
    __test__ = False  # not a pytest test class

    status: CaseStatus = "NOT_RUN"
    healed: bool = False
    heal_note: str = ""
    actual_result: str = "Not executed"
    screenshot_path: str = ""
    elapsed_ms: int = 0
    telemetry: CaseTelemetry = Field(default_factory=CaseTelemetry)
    mobile: MobileMetrics | None = None
    origin: Literal["planner", "external", "code_review"] = "planner"
    route: str = ""
    tags: list[str] = Field(default_factory=list)
    retries: int = 0
    original_locator: str = ""
    defect_matches: list[str] = Field(default_factory=list)
    optimization: dict = Field(default_factory=dict)
    selected: bool = True
    selection_reason: str = ""
    flakiness_score: float = 0.0
    pass_rate: float | None = None
    p95_duration_ms: int = 0
    history_runs: int = 0


class TelemetryTriage(BaseModel):
    source: Literal["console_error", "page_error", "failed_request", "dom_state"]
    signal: str
    classification: Literal["application_bug", "environment_or_auth", "potential_flakiness"]
    likely_cause: str
    recommended_action: str


class TestabilityFinding(BaseModel):
    area: str
    issue: str
    impact: str
    fix_recommendation: str


class PlannerOutput(BaseModel):
    """Strict shape the LLM is forced to emit."""

    target_url: str
    role_or_state: str
    application_summary: str
    risk_areas: list[str]
    telemetry_triage: list[TelemetryTriage]
    testability_findings: list[TestabilityFinding]
    test_cases: list[PlannedCase]


class OptimizationItem(BaseModel):
    case_id: str
    title: str
    current_priority: Priority
    suggested_priority: Priority | None = None
    reasons: list[str] = Field(default_factory=list)
    recommended_locator_strategy: LocatorStrategy | None = None
    recommended_locator: str = ""
    related_case_ids: list[str] = Field(default_factory=list)
    flakiness_score: float = 0.0
    pass_rate: float | None = None
    p95_duration_ms: int = 0
    history_runs: int = 0


class CaseStability(BaseModel):
    case_id: str
    case_key: str = ""
    runs: int = 0
    pass_rate: float = 0.0
    flakiness_score: float = 0.0
    p95_duration_ms: int = 0
    statuses: list[str] = Field(default_factory=list)
    prior_pass_count: int = 0
    prior_runs: int = 0
    enough_history: bool = False


class OptimizationReport(BaseModel):
    method: str = "deterministic"
    summary: str = ""
    counts: dict[str, int] = Field(default_factory=dict)
    promoted: list[OptimizationItem] = Field(default_factory=list)
    locator_hardened: list[OptimizationItem] = Field(default_factory=list)
    merged_candidate: list[OptimizationItem] = Field(default_factory=list)
    stale_candidate: list[OptimizationItem] = Field(default_factory=list)
    changed_paths: list[str] = Field(default_factory=list)
    flakiness_scores: dict[str, float] = Field(default_factory=dict)
    stability: list[CaseStability] = Field(default_factory=list)
    stability_notes: list[dict] = Field(default_factory=list)


class TestSelectionItem(BaseModel):
    case_id: str
    title: str
    selected: bool = True
    reasons: list[str] = Field(default_factory=list)
    matched_routes: list[str] = Field(default_factory=list)
    matched_tokens: list[str] = Field(default_factory=list)


class TestSelectionReport(BaseModel):
    mode: Literal["smart", "all"] = "all"
    summary: str = ""
    total: int = 0
    selected_count: int = 0
    skipped_count: int = 0
    changed_routes: list[str] = Field(default_factory=list)
    changed_files: list[str] = Field(default_factory=list)
    deleted_files: list[str] = Field(default_factory=list)
    items: list[TestSelectionItem] = Field(default_factory=list)


class PrRiskSignal(BaseModel):
    rule: str
    path: str
    severity: Literal["high", "medium", "low"] = "medium"
    reason: str
    target_priority: Priority = "P1"


class PrRiskAssessment(BaseModel):
    level: Literal["high", "medium", "low"] = "low"
    signals: list[PrRiskSignal] = Field(default_factory=list)
    affected_routes: list[str] = Field(default_factory=list)
    elevated_cases: list[str] = Field(default_factory=list)
    summary: str = ""


class SiteAuditCheck(BaseModel):
    id: str
    category: Literal["seo", "performance", "security", "accessibility"]
    status: Literal["pass", "warn", "fail", "info"]
    title: str
    detail: str = ""
    evidence: str = ""
    fix: str = ""


class LighthouseAudit(BaseModel):
    available: bool = False
    error: str = ""
    fetched_at: str = ""
    scores: dict[str, float] = Field(default_factory=dict)
    metrics: dict[str, float | str | None] = Field(default_factory=dict)
    failed_audits: list[dict] = Field(default_factory=list)


class SiteAudit(BaseModel):
    url: str = ""
    score: int = 0
    counts: dict[str, int] = Field(default_factory=dict)
    checks: list[SiteAuditCheck] = Field(default_factory=list)
    lighthouse: LighthouseAudit | None = None


class TestPlan(BaseModel):
    """Full plan plus execution state, persisted and rendered into reports."""

    product: Literal["web", "api", "mobile", "pr", "voice"] = "web"
    target_url: str
    role_or_state: str = "guest"
    device_name: str = ""
    viewport: dict[str, int] = Field(default_factory=dict)
    application_summary: str = ""
    risk_areas: list[str] = Field(default_factory=list)
    telemetry_triage: list[TelemetryTriage] = Field(default_factory=list)
    testability_findings: list[TestabilityFinding] = Field(default_factory=list)
    site_audit: SiteAudit | None = None
    pr_risk: PrRiskAssessment | None = None
    test_selection: TestSelectionReport | None = None
    optimization_report: OptimizationReport | None = None
    optimized_cases: list[TestCase] = Field(default_factory=list)
    stability: list[CaseStability] = Field(default_factory=list)
    site_map: list[dict] = Field(default_factory=list)
    test_cases: list[TestCase] = Field(default_factory=list)

    def counts(self) -> dict[str, int]:
        out = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}
        for tc in self.test_cases:
            out[tc.status] = out.get(tc.status, 0) + 1
        out["TOTAL"] = len(self.test_cases)
        return out


class HealPatch(BaseModel):
    can_heal: bool
    locator_strategy: Literal["role", "label", "placeholder", "text", "test_id"] = "text"
    target_locator: str = ""
    reason: str = ""


class DomElement(BaseModel):
    idx: int = 0
    tag: str = ""
    role: str = ""
    type: str = ""
    name: str = ""
    text: str = ""
    href: str = ""


class Snapshot(BaseModel):
    url: str
    title: str = ""
    elements: list[DomElement] = Field(default_factory=list)
    console_errors: list[str] = Field(default_factory=list)
    page_errors: list[str] = Field(default_factory=list)
    failed_requests: list[str] = Field(default_factory=list)


# --- API contracts ---------------------------------------------------------


class CreateRunRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)
    context: str = Field(default="", max_length=4000)
    role_or_state: str = Field(default="guest", max_length=120)
    max_cases: int | None = Field(default=None, ge=3, le=30)
    product: Literal["web", "api", "mobile", "pr", "voice"] = "web"
    cases: list[dict] | None = Field(default=None, max_length=50)
    config: dict = Field(default_factory=dict)


class RunListItem(BaseModel):
    id: str
    url: str
    status: str
    created_at: str
    counts: dict[str, int]
    elapsed_sec: float | None = None


class CreateWorkspaceRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=320)
    plan: Literal["trial", "starter", "pro", "agency"] = "trial"
    monthly_audit_limit: int | None = None


class SignupRequest(BaseModel):
    email: str = Field(min_length=5, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    org_name: str = Field(min_length=2, max_length=120)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class PasswordResetRequestIn(BaseModel):
    email: str = Field(min_length=5, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class PasswordResetConfirmIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class ShareCreateIn(BaseModel):
    expires_days: int | None = Field(default=None, ge=1, le=365)


class CodeReviewOutcomeIn(BaseModel):
    finding_id: str = Field(min_length=4, max_length=64)
    verdict: Literal["accepted", "dismissed", "false_positive"]


class GoogleExchangeIn(BaseModel):
    token: str = Field(min_length=8, max_length=128)


class LLMKeyIn(BaseModel):
    provider: str | None = Field(default=None, max_length=32)
    api_key: str = Field(default="", max_length=400)
    base_url: str | None = Field(default=None, max_length=500)
    planner_model: str | None = Field(default=None, max_length=160)
    healer_model: str | None = Field(default=None, max_length=160)


class WorkspaceRename(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class SuiteRunRequest(BaseModel):
    case_ids: list[str] | None = Field(default=None, max_length=30)


class FixRequest(BaseModel):
    repo: str | None = None
    base_branch: str | None = None
    dry_run: bool = False
    open_pr: bool = True


class PrWebhookRequest(BaseModel):
    preview_url: str = Field(min_length=8, max_length=2048)
    changed_files: list[str] = Field(default_factory=list)
    deleted_files: list[str] = Field(default_factory=list)
    baseline_url: str | None = None
    baseline_run_id: str | None = None
    repo: str = ""
    pr_number: int = 0
    title: str = ""
    head_sha: str = ""
    changed_paths: list[str] = Field(default_factory=list)


class IntegrationRequestIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class AdminQuotaUpdate(BaseModel):
    monthly_audit_limit: int = Field(ge=1, le=10000)
    reset_usage: bool = False


class ApplicationIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    url: str = Field(min_length=8, max_length=2048)
    environment: Literal["development", "staging", "production"] = "production"
    is_default: bool = False


class KnowledgeIn(BaseModel):
    kind: Literal["assistant", "test_agent"] = "assistant"
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(min_length=2, max_length=4000)


class SettingsIn(BaseModel):
    planner_model: str | None = Field(default=None, max_length=120)
    healer_model: str | None = Field(default=None, max_length=120)
    allowed_domains: list[str] | None = None
    webhook_url: str | None = Field(default=None, max_length=2048)
    skip_paths: list[str] | None = None
    comment_mode: Literal["summary", "failures", "off"] | None = None
    load_requests: int | None = Field(default=None, ge=0, le=200)
    load_concurrency: int | None = Field(default=None, ge=1, le=20)


class MemberIn(BaseModel):
    email: str = Field(min_length=5, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    role: Literal["owner", "member"] = "member"


class AssistantIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class DeviceIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    width: int = Field(default=390, ge=200, le=2000)
    height: int = Field(default=844, ge=200, le=3000)
    user_agent: str = Field(default="", max_length=400)
    is_default: bool = False


class ScheduleIn(BaseModel):
    name: str = Field(default="Scheduled audit", max_length=120)
    url: str = Field(min_length=8, max_length=2048)
    product: Literal["web", "api", "mobile", "pr"] = "web"
    interval_minutes: int = Field(default=1440, ge=5, le=43200)
    config: dict = Field(default_factory=dict)


class LabelIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class InviteIn(BaseModel):
    email: str = Field(min_length=5, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    role: Literal["owner", "member"] = "member"


class InviteAcceptIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class TestDataIn(BaseModel):
    kind: Literal["email", "name", "phone", "card", "uuid", "date", "text"] = "email"
    count: int = Field(default=5, ge=1, le=50)


class CheckoutIn(BaseModel):
    plan: Literal["starter", "pro", "agency"]


class DomainIn(BaseModel):
    domain: str = Field(min_length=3, max_length=253, pattern=r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


class AdminLoginIn(BaseModel):
    url: str = Field(default="", max_length=2048)
    username: str = Field(min_length=1, max_length=320)
    password: str = Field(default="", max_length=256)
    username_selector: str = Field(default="", max_length=200)
    password_selector: str = Field(default="", max_length=200)
    submit_selector: str = Field(default="", max_length=200)


class AdminWorkspaceUpdate(BaseModel):
    plan: Literal["trial", "starter", "pro", "agency"] | None = None
    monthly_audit_limit: int | None = Field(default=None, ge=1, le=100000)
    add_audits: int | None = Field(default=None, ge=1, le=10000)
    reset_usage: bool = False


class AdminKeyIn(BaseModel):
    name: str = Field(default="admin", min_length=1, max_length=60)


class AdminUserIn(BaseModel):
    email: str = Field(min_length=5, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    role: Literal["owner", "member"] = "member"

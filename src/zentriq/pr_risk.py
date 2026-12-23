"""Deterministic high-risk PR path rules and case priority elevation."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from .schemas import PrRiskAssessment, PrRiskSignal, TestCase

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def _priority_order(value: str) -> int:
    return PRIORITY_ORDER.get(value, 99)


def _min_priority(current: str, target: str) -> str:
    return target if _priority_order(target) < _priority_order(current) else current


def _paths(config: dict[str, Any]) -> tuple[list[str], list[str], list[str]]:
    changed = config.get("changed_files") or config.get("diff_paths") or config.get("files") or []
    if isinstance(changed, str):
        changed = [changed]
    deleted = config.get("deleted_files") or config.get("deleted_paths") or []
    if isinstance(deleted, str):
        deleted = [deleted]
    routes = config.get("changed_paths") or []
    if isinstance(routes, str):
        routes = [routes]
    return (
        [str(p).strip() for p in changed if str(p).strip()],
        [str(p).strip() for p in deleted if str(p).strip()],
        [str(p).strip() for p in routes if str(p).strip()],
    )


def assess_pr_risk(config: dict[str, Any] | None) -> PrRiskAssessment:
    """Evaluate deterministic PR path rules before any LLM planning."""
    config = config or {}
    changed, deleted, routes = _paths(config)
    signals: list[PrRiskSignal] = []

    def add(rule: str, path: str, severity: str, reason: str, target_priority: str) -> None:
        signals.append(
            PrRiskSignal(
                rule=rule,
                path=path,
                severity=severity,  # type: ignore[arg-type]
                reason=reason,
                target_priority=target_priority,  # type: ignore[arg-type]
            )
        )

    for path in changed:
        lowered = path.lower().replace("\\", "/")
        name = lowered.rsplit("/", 1)[-1]
        if any(
            pattern in lowered
            for pattern in (
                "migrations/",
                "migration/",
                "alembic",
                "prisma/migrations",
                "flyway",
                "liquibase",
                "db/migrate",
            )
        ) or lowered.endswith(".sql") or name.startswith("schema."):
            add("database_migration", path, "high", "Database migration or schema file changed", "P0")
            continue
        if any(
            token in lowered
            for token in (
                "auth",
                "oauth",
                "session",
                "jwt",
                "security",
                "middleware",
                "permission",
                "rbac",
                "acl",
                "crypto",
                "password",
                "login",
            )
        ):
            add("auth_security", path, "high", "Authentication, security or middleware code changed", "P0")
            continue
        if any(
            pattern in lowered
            for pattern in (".github/workflows/", ".gitlab-ci", "jenkinsfile", "dockerfile", "docker-compose")
        ) or name in ("makefile", "ci.yml", "ci.yaml"):
            add("ci_workflow", path, "medium", "CI, workflow or container configuration changed", "P1")
            continue
        if name in (
            "package.json",
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
            "pyproject.toml",
            "requirements.txt",
            "poetry.lock",
            "pipfile",
            "pipfile.lock",
            "go.mod",
            "go.sum",
            "cargo.toml",
            "cargo.lock",
            "pom.xml",
            "build.gradle",
            "gemfile",
            "gemfile.lock",
            "composer.json",
        ):
            add("dependency_manifest", path, "medium", "Dependency or version manifest changed", "P1")

    for path in deleted:
        add("deleted_route", path, "medium", "File or route removed; verify no dangling references", "P1")

    # deleted paths passed as routes (e.g. deleted_routes) are covered by config.deleted_paths.
    deleted_routes = config.get("deleted_routes") or []
    if isinstance(deleted_routes, str):
        deleted_routes = [deleted_routes]
    for route in deleted_routes:
        if str(route).strip():
            add("deleted_route", str(route).strip(), "medium", "Route removed; verify navigation and error handling", "P1")
            if str(route).strip() not in routes:
                routes.append(str(route).strip())

    high = any(s.severity == "high" for s in signals)
    medium = any(s.severity == "medium" for s in signals)
    level = "high" if high else "medium" if medium else "low"
    if signals:
        target = "P0" if high else "P1"
        bits = ", ".join(f"{s.rule} ({s.path})" for s in signals[:4])
        summary = f"{level.title()} risk PR — {len(signals)} rule signal(s): {bits}. Affected cases elevated to {target} or higher."
    else:
        summary = "Low risk PR — no high-risk paths detected by the deterministic rules."
    return PrRiskAssessment(
        level=level,  # type: ignore[arg-type]
        signals=signals,
        affected_routes=list(dict.fromkeys(routes)),
        summary=summary,
    )


RULE_KEYWORDS = {
    "database_migration": ("migration", "schema", "database", "sql", "table", "column"),
    "auth_security": ("login", "auth", "sign in", "signin", "session", "password", "logout", "permission", "role", "token", "security"),
    "ci_workflow": ("workflow", "pipeline", "ci ", "build", "deploy"),
    "dependency_manifest": ("dependency", "package", "upgrade", "version"),
    "deleted_route": ("deleted", "removed", "404", "missing route"),
}


def apply_pr_risk(cases: list[TestCase], risk: PrRiskAssessment) -> list[str]:
    """Elevate matching case priorities in place; returns elevated case ids."""
    if not risk.signals:
        return []
    target = "P0" if any(s.target_priority == "P0" for s in risk.signals) else "P1"
    elevated: list[str] = []
    for tc in cases:
        blob = " ".join(
            [tc.title, tc.target_locator, tc.route, tc.expected_result, " ".join(tc.steps), tc.category]
        ).lower()
        route_hit = False
        for route in risk.affected_routes:
            if not route:
                continue
            if route.startswith(("http://", "https://")):
                path = urlparse(route).path or "/"
            else:
                path = route
            if path in blob or (path != "/" and path.rstrip("/") in blob):
                route_hit = True
                break
        rule_hit = False
        for signal in risk.signals:
            if signal.rule in ("auth_security", "database_migration") and any(
                word in blob for word in RULE_KEYWORDS.get(signal.rule, ())
            ):
                rule_hit = True
                break
            if signal.rule == "deleted_route" and signal.path.lower().rstrip("/") in blob:
                rule_hit = True
                break
        if route_hit or rule_hit:
            new_priority = _min_priority(tc.priority, target)
            if new_priority != tc.priority:
                tc.priority = new_priority  # type: ignore[assignment]
            elevated.append(tc.id)
    risk.elevated_cases = elevated
    if elevated:
        risk.summary = (risk.summary + f" Elevated cases: {', '.join(elevated[:8])}.").strip()
    return elevated

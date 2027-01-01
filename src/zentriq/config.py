from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. All fields map to env vars of the same name."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- storage -----------------------------------------------------------
    database_url: str = "postgresql+asyncpg://zentriq:zentriq@localhost:5432/zentriq"
    zentriq_data_dir: str = "./data"

    # --- LLM ---------------------------------------------------------------
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str = "http://localhost:8000"
    openrouter_app_name: str = "Zentriq"
    zentriq_planner_model: str = "openai/gpt-4o-mini"
    zentriq_healer_model: str = "openai/gpt-4o-mini"
    zentriq_llm_timeout: float = 75.0

    # --- auth / tenancy ----------------------------------------------------
    zentriq_bootstrap_api_key: str = "zq_live_local_dev_key_change_me"
    zentriq_bootstrap_workspace: str = "Zentriq Demo"
    zentriq_bootstrap_email: str = "founder@zentriq.local"
    zentriq_admin_token: str = "dev-admin-token-change-me"
    zentriq_webhook_token: str = ""
    github_token: str = ""
    github_app_id: str = ""
    github_app_private_key: str = ""
    github_webhook_secret: str = ""
    # Google Sign-In (OAuth 2.0 authorization code). Empty = button hidden.
    google_client_id: str = ""
    google_client_secret: str = ""
    # GitHub Sign-In (separate from GITHUB_TOKEN, which is the PAT for API actions)
    github_oauth_client_id: str = ""
    github_oauth_client_secret: str = ""
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_starter: str = ""
    stripe_price_pro: str = ""
    stripe_price_agency: str = ""
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    public_base_url: str = "http://localhost:8000"
    zentriq_secret_key: str = "dev-secret-change-me"
    mailpit_api_url: str = "http://mailpit:8025"
    # Outbound mail for password resets. Point at a real SMTP relay in
    # production (ZENTRIQ_SMTP_HOST/PORT/FROM); the default targets the
    # bundled Mailpit sink so self-hosted dev flows still work end-to-end.
    zentriq_smtp_host: str = "mailpit"
    zentriq_smtp_port: int = 1025
    zentriq_smtp_from: str = "Zentriq <no-reply@zentriq.local>"
    zentriq_smtp_username: str = ""
    zentriq_smtp_password: str = ""
    zentriq_smtp_tls: bool = False
    groq_api_key: str = ""
    voice_tts_voice: str = "en-US-AriaNeural"
    zentriq_default_monthly_audits: int = 30
    # Comma-separated account emails with unlimited audit quota and no run rate limit.
    # Kept in server env (never hardcoded in the public repository).
    zentriq_unlimited_emails: str = ""

    # --- execution ---------------------------------------------------------
    zentriq_max_concurrency: int = 2
    zentriq_run_timeout_sec: int = 240
    # Hard per-audit wall-clock budget. The effective timeout is the smaller of
    # zentriq_run_timeout_sec and this cap, so no single request can pin a worker.
    zentriq_audit_timeout_sec: int = 360
    zentriq_browser_memory_mb: int = 1024
    zentriq_lighthouse_timeout_sec: int = 40
    zentriq_max_cases: int = 15
    zentriq_headless: bool = True
    zentriq_allow_private_targets: bool = False
    zentriq_max_elements: int = 120
    zentriq_embedding_dim: int = 512

    # --- API / MCP abuse protection ----------------------------------------
    zentriq_rate_limit_per_minute: int = 120
    zentriq_rate_limit_runs_per_minute: int = 20
    zentriq_rate_limit_mcp_per_minute: int = 60
    zentriq_trust_proxy_headers: bool = True

    # --- PR code review (pre-flight diff review) ---------------------------
    zentriq_code_review_enabled: bool = True
    zentriq_code_review_gate_mode: str = "shadow"  # shadow | enforce
    zentriq_code_review_timeout_sec: int = 120
    zentriq_code_review_max_files: int = 30
    zentriq_code_review_max_patch_bytes: int = 300000
    zentriq_code_review_max_chunk_tokens: int = 6000
    zentriq_code_review_max_findings_per_chunk_stage: int = 5
    zentriq_code_review_max_findings_stored: int = 50
    zentriq_code_review_min_confidence: float = 0.5
    zentriq_code_review_max_review_tokens: int = 60000
    zentriq_code_review_synthesize: bool = False
    zentriq_code_review_inline_comments: bool = False  # opt-in: post inline PR review comments

    # --- retention / operational lifecycle ---------------------------------
    zentriq_artifact_retention_days: int = 30
    zentriq_history_retention_days: int = 30
    zentriq_retention_interval_sec: int = 3600

    @property
    def data_dir(self) -> Path:
        p = Path(self.zentriq_data_dir).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def runs_dir(self) -> Path:
        p = self.data_dir / "runs"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openrouter_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

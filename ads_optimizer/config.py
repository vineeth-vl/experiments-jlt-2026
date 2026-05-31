from __future__ import annotations

import importlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class BudgetPolicy:
    enabled: bool = True
    min_conversions: float = 3.0
    high_utilization_threshold: float = 0.90
    low_utilization_threshold: float = 0.45
    max_increase_pct: float = 0.15
    max_decrease_pct: float = 0.10
    min_daily_budget_micros: int = 5_000_000
    max_daily_budget_micros: int = 1_000_000_000


@dataclass(frozen=True)
class EmailConfig:
    enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    username: str | None = None
    password: str | None = None
    from_addr: str = ""
    to_addrs: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class NotificationConfig:
    console: bool = True
    slack_webhook_url: str | None = None
    email: EmailConfig = field(default_factory=EmailConfig)


@dataclass(frozen=True)
class OptimizerConfig:
    customer_ids: list[str]
    lookback_days: int = 7
    output_dir: str = "reports"
    dry_run: bool = True
    target_cpa_micros: int | None = None
    target_roas: float | None = None
    budget_policy: BudgetPolicy = field(default_factory=BudgetPolicy)
    notifications: NotificationConfig = field(default_factory=NotificationConfig)


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_int(name: str, default: int | None) -> int | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def load_config(path: str | Path) -> OptimizerConfig:
    config_path = Path(path)
    raw: dict[str, Any] = {}
    if config_path.exists():
        yaml = importlib.import_module("yaml")
        raw = yaml.safe_load(config_path.read_text()) or {}

    budget_raw = raw.get("budget_policy", {}) or {}
    notifications_raw = raw.get("notifications", {}) or {}
    email_raw = notifications_raw.get("email", {}) or {}

    customer_ids = os.getenv("GOOGLE_ADS_CUSTOMER_IDS")
    parsed_customer_ids = (
        [item.strip() for item in customer_ids.split(",") if item.strip()]
        if customer_ids
        else [str(item) for item in raw.get("customer_ids", [])]
    )
    if not parsed_customer_ids:
        raise ValueError("At least one customer ID is required in config or GOOGLE_ADS_CUSTOMER_IDS.")

    email = EmailConfig(
        enabled=_env_bool("OPTIMIZER_EMAIL_ENABLED", bool(email_raw.get("enabled", False))),
        smtp_host=os.getenv("OPTIMIZER_SMTP_HOST", str(email_raw.get("smtp_host", ""))),
        smtp_port=int(os.getenv("OPTIMIZER_SMTP_PORT", email_raw.get("smtp_port", 587))),
        username=os.getenv("OPTIMIZER_SMTP_USERNAME", email_raw.get("username")),
        password=os.getenv("OPTIMIZER_SMTP_PASSWORD", email_raw.get("password")),
        from_addr=os.getenv("OPTIMIZER_EMAIL_FROM", str(email_raw.get("from_addr", ""))),
        to_addrs=[str(item) for item in email_raw.get("to_addrs", [])],
    )

    return OptimizerConfig(
        customer_ids=parsed_customer_ids,
        lookback_days=int(os.getenv("OPTIMIZER_LOOKBACK_DAYS", raw.get("lookback_days", 7))),
        output_dir=os.getenv("OPTIMIZER_OUTPUT_DIR", str(raw.get("output_dir", "reports"))),
        dry_run=_env_bool("OPTIMIZER_DRY_RUN", bool(raw.get("dry_run", True))),
        target_cpa_micros=_env_int("OPTIMIZER_TARGET_CPA_MICROS", raw.get("target_cpa_micros")),
        target_roas=(
            float(os.getenv("OPTIMIZER_TARGET_ROAS"))
            if os.getenv("OPTIMIZER_TARGET_ROAS")
            else raw.get("target_roas")
        ),
        budget_policy=BudgetPolicy(
            enabled=bool(budget_raw.get("enabled", True)),
            min_conversions=float(budget_raw.get("min_conversions", 3.0)),
            high_utilization_threshold=float(budget_raw.get("high_utilization_threshold", 0.90)),
            low_utilization_threshold=float(budget_raw.get("low_utilization_threshold", 0.45)),
            max_increase_pct=float(budget_raw.get("max_increase_pct", 0.15)),
            max_decrease_pct=float(budget_raw.get("max_decrease_pct", 0.10)),
            min_daily_budget_micros=int(budget_raw.get("min_daily_budget_micros", 5_000_000)),
            max_daily_budget_micros=int(budget_raw.get("max_daily_budget_micros", 1_000_000_000)),
        ),
        notifications=NotificationConfig(
            console=bool(notifications_raw.get("console", True)),
            slack_webhook_url=os.getenv(
                "OPTIMIZER_SLACK_WEBHOOK_URL", notifications_raw.get("slack_webhook_url")
            ),
            email=email,
        ),
    )

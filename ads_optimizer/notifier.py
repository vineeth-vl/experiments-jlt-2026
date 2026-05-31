from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

import requests

from ads_optimizer.config import NotificationConfig
from ads_optimizer.models import BudgetRecommendation


def build_summary(recommendations: list[BudgetRecommendation], report_path: Path) -> str:
    changes = [item for item in recommendations if item.has_change]
    lines = [
        "Daily Google Ads optimization complete.",
        f"Report: {report_path}",
        f"Recommendations: {len(recommendations)}",
        f"Changes: {len(changes)}",
    ]
    for item in changes[:20]:
        lines.append(
            f"- {item.customer_id} / {item.campaign_name}: {item.action.value} "
            f"{item.current_budget_micros} -> {item.recommended_budget_micros} micros; {item.reason}"
        )
    if len(changes) > 20:
        lines.append(f"- ...and {len(changes) - 20} more changes in the report.")
    return "\n".join(lines)


def send_notifications(config: NotificationConfig, summary: str) -> None:
    if config.console:
        print(summary)
    if config.slack_webhook_url:
        response = requests.post(config.slack_webhook_url, json={"text": summary}, timeout=20)
        response.raise_for_status()
    if config.email.enabled:
        _send_email(config, summary)


def _send_email(config: NotificationConfig, summary: str) -> None:
    email = config.email
    message = EmailMessage()
    message["Subject"] = "Daily Google Ads optimization summary"
    message["From"] = email.from_addr
    message["To"] = ", ".join(email.to_addrs)
    message.set_content(summary)

    with smtplib.SMTP(email.smtp_host, email.smtp_port) as smtp:
        smtp.starttls()
        if email.username and email.password:
            smtp.login(email.username, email.password)
        smtp.send_message(message)

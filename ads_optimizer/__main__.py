from __future__ import annotations

import argparse

from ads_optimizer.config import load_config
from ads_optimizer.google_ads_client import GoogleAdsGateway
from ads_optimizer.notifier import build_summary, send_notifications
from ads_optimizer.optimizer import DailyGoogleAdsOptimizer
from ads_optimizer.reporting import write_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run daily Google Ads optimization.")
    parser.add_argument("--config", default="config.yaml", help="Path to optimizer YAML config.")
    parser.add_argument("--dry-run", action="store_true", help="Force dry-run mode for this execution.")
    parser.add_argument("--live", action="store_true", help="Allow live Google Ads mutations.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config)
    if args.dry_run:
        config = config.__class__(**{**config.__dict__, "dry_run": True})
    if args.live:
        config = config.__class__(**{**config.__dict__, "dry_run": False})

    optimizer = DailyGoogleAdsOptimizer(config=config, gateway=GoogleAdsGateway())
    recommendations = optimizer.run()
    report_path = write_report(config.output_dir, recommendations)
    summary = build_summary(recommendations, report_path)
    send_notifications(config.notifications, summary)


if __name__ == "__main__":
    main()

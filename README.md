# Daily Google Ads Optimizer

A production-ready Python workflow for daily Google Ads account optimization.

The system pulls recent Google Ads performance data, identifies budget and bid opportunities,
optionally sends a daily summary, and can apply safe, bounded changes through the Google Ads API.
It is designed to run once per day from cron, GitHub Actions, Airflow, Cloud Scheduler, or any
container scheduler.

## What it optimizes

The first strategy included in this repo focuses on campaign-level daily budget pacing:

- detects campaigns whose recent spend is well below target and suggests budget decreases;
- detects campaigns with strong CPA/ROAS and high budget utilization and suggests budget increases;
- applies configurable guardrails for minimum conversions, max daily budget, and max percent change;
- supports dry-run mode by default and Google Ads API `validate_only` checks before applying mutations.

The design is intentionally modular so additional optimizers can be added for keyword bids,
search terms, asset groups, negatives, geo/device modifiers, experiments, or Performance Max asset audits.

## Repository layout

```text
ads_optimizer/
  __main__.py              # CLI entrypoint
  config.py                # Environment and YAML config loading
  google_ads_client.py     # Google Ads API adapter
  models.py                # Typed domain models
  notifier.py              # Console, Slack, and email notifications
  optimizer.py             # Budget-pacing strategy and orchestration
  reporting.py             # JSON report writer
config.example.yaml        # Example optimization policy
requirements.txt           # Runtime dependencies
scripts/run_daily.sh       # Cron-friendly wrapper
.github/workflows/daily-google-ads-optimizer.yml
```

## Quick start

1. Create and activate a virtual environment.
2. Install dependencies.
3. Copy `config.example.yaml` to `config.yaml` and tune the accounts and guardrails.
4. Configure Google Ads API credentials in the environment or in `google-ads.yaml`.
5. Run the optimizer in dry-run mode.

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
python -m ads_optimizer --config config.yaml --dry-run
```

## Google Ads API credentials

The workflow uses the official `google-ads` Python client. You can authenticate using the
standard client configuration file or environment variables supported by that library.
At minimum, a typical OAuth setup needs:

- developer token;
- OAuth client ID and client secret;
- refresh token;
- login customer ID for manager-account access, when applicable.

Keep credentials out of Git. Use your scheduler's secret store for production runs.

## Configuration

See `config.example.yaml` for a complete example. The most important settings are:

- `customer_ids`: Google Ads customer IDs to process;
- `lookback_days`: number of recent days used for decisions;
- `target_cpa_micros`: target cost per acquisition in micros for CPA guardrails;
- `target_roas`: optional target return on ad spend;
- `dry_run`: defaults to `true`; set to `false` only after validating output;
- `budget_policy`: max increase/decrease percentages, minimum conversion volume, and budget caps;
- `notifications`: console, Slack webhook, or SMTP email summaries.

## Daily execution

### Cron

```cron
15 7 * * * cd /path/to/repo && ./scripts/run_daily.sh >> logs/optimizer.log 2>&1
```

### GitHub Actions

This repo includes `.github/workflows/daily-google-ads-optimizer.yml`, which runs daily and can
also be triggered manually. Store credentials and notification values in GitHub Actions secrets.

## Safety model

The optimizer has three layers of protection:

1. **Dry-run first**: no mutations are sent unless `dry_run` is disabled.
2. **API validation**: live mode sends a `validate_only` request before applying budget changes.
3. **Policy guardrails**: each recommendation is bounded by max percent changes, max budgets,
   minimum conversion thresholds, and campaign status filters.

Always review several dry-run reports before enabling live changes.

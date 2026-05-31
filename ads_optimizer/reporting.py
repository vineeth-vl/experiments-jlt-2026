from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from ads_optimizer.models import BudgetRecommendation


def write_report(output_dir: str, recommendations: list[BudgetRecommendation]) -> Path:
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    report_path = path / f"google_ads_optimization_{timestamp}.json"
    payload = {
        "generated_at": timestamp,
        "recommendation_count": len(recommendations),
        "change_count": sum(1 for item in recommendations if item.has_change),
        "recommendations": [asdict(item) for item in recommendations],
    }
    report_path.write_text(json.dumps(payload, indent=2, default=str) + "\n")
    return report_path

#!/usr/bin/env python3
"""Build the static surebets dashboard.

Pipeline:
  1. Fetch live odds from The Odds API (falls back to mock data if no key).
  2. Detect surebets (arbitrage opportunities).
  3. Encrypt the result with the dashboard password.
  4. Render the static HTML and write the encrypted payload to docs/.

Environment variables:
  THE_ODDS_API_KEY   API key for The Odds API (optional; mock data if absent).
  DASHBOARD_PASSWORD Password used to encrypt the payload and to log in.
"""

import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

import mock_data
from crypto_box import encrypt_payload
from fetch_odds import fetch_all_odds
from surebet_engine import find_surebets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("build")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
TEMPLATE_DIR = ROOT / "templates"

DEFAULT_PASSWORD = "surebets"  # local-dev only; override with DASHBOARD_PASSWORD


def _gather_surebets() -> tuple[list[dict], bool]:
    events = fetch_all_odds()
    demo = False
    if not events:
        logger.warning("Using mock data (no live odds available)")
        events = mock_data.mock_events()
        demo = True
    surebets = find_surebets(events)
    return surebets, demo


def _build_payload(surebets: list[dict], demo: bool) -> dict:
    tz = timezone(timedelta(hours=-3))
    now = datetime.now(tz)
    sports = sorted({s["sport"] for s in surebets})
    best = max((s["profit_pct"] for s in surebets), default=0.0)
    return {
        "surebets": surebets,
        "demo": demo,
        "stats": {
            "total": len(surebets),
            "best_profit_pct": round(best, 2),
            "num_sports": len(sports),
        },
        "sports": sports,
        "updated_at": now.strftime("%d/%m/%Y às %H:%M (Brasília)"),
    }


def main() -> int:
    password = os.environ.get("DASHBOARD_PASSWORD", "").strip() or DEFAULT_PASSWORD
    if password == DEFAULT_PASSWORD:
        logger.warning(
            "DASHBOARD_PASSWORD not set; using default '%s' (set it in production)",
            DEFAULT_PASSWORD,
        )

    surebets, demo = _gather_surebets()
    payload = _build_payload(surebets, demo)

    # Local plaintext copies for debugging (git-ignored, never published).
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "surebets.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    envelope = encrypt_payload(payload, password)

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "data.enc.json").write_text(
        json.dumps(envelope), encoding="utf-8"
    )

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True
    )
    template = env.get_template("dashboard.html")
    (DOCS_DIR / "index.html").write_text(
        template.render(year=datetime.now().year), encoding="utf-8"
    )

    logger.info(
        "Built dashboard: %d surebets (demo=%s) -> %s",
        payload["stats"]["total"],
        demo,
        DOCS_DIR / "index.html",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

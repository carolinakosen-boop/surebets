#!/usr/bin/env python3
"""Build the static surebets dashboard.

The dashboard fetches odds live from the browser (only while logged in), so the
build step just encrypts the runtime config (API key + polling settings) with
the dashboard password and renders the static page. No odds are fetched here.

Environment variables:
  THE_ODDS_API_KEY   API key for The Odds API (embedded, encrypted, in the page).
  DASHBOARD_PASSWORD Password used to encrypt the config and to log in.
  SUREBETS_SPORTS    Comma-separated sport keys (optional; sensible default).
  SUREBETS_REGIONS   Comma-separated regions (optional; default "eu,uk").
  SUREBETS_POLL_SECONDS Default polling interval in seconds (optional; default 10).
"""

import logging
import json
import os
import sys
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from crypto_box import encrypt_payload

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("build")

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
TEMPLATE_DIR = ROOT / "templates"

DEFAULT_PASSWORD = "surebets"  # local-dev only; override with DASHBOARD_PASSWORD
DEFAULT_REGIONS = "eu,uk"
DEFAULT_POLL_SECONDS = 10
MAX_SPORTS = 8  # cap embedded sports so per-poll credit cost stays predictable

# Sport groups (from The Odds API) we care about for h2h surebets.
PREFERRED_GROUPS = {
    "Soccer", "Basketball", "Tennis", "Mixed Martial Arts",
    "American Football", "Baseball", "Ice Hockey", "Boxing",
}
# Higher-liquidity leagues get priority when there are more than MAX_SPORTS active.
PREFERRED_KEYS = [
    "soccer_epl", "soccer_brazil_campeonato", "soccer_uefa_champs_league",
    "soccer_spain_la_liga", "soccer_italy_serie_a", "soccer_germany_bundesliga",
    "soccer_france_ligue_one", "soccer_usa_mls", "basketball_nba",
    "mma_mixed_martial_arts", "americanfootball_nfl", "baseball_mlb",
    "icehockey_nhl",
]
# Static fallback if the sports list can't be fetched (client tolerates 404s).
FALLBACK_SPORTS = [
    "soccer_epl", "soccer_brazil_campeonato", "mma_mixed_martial_arts",
]


def _split(value: str | None, fallback: list[str]) -> list[str]:
    if not value:
        return fallback
    return [item.strip() for item in value.split(",") if item.strip()]


def fetch_active_sports(api_key: str) -> list[str]:
    """Return currently-active sport keys in our preferred groups (free call)."""
    url = f"https://api.the-odds-api.com/v4/sports/?apiKey={api_key}"
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, ValueError) as exc:
        logger.warning("Could not fetch sports list (%s); using fallback", exc)
        return FALLBACK_SPORTS

    active = [
        s["key"]
        for s in data
        if s.get("active") and s.get("group") in PREFERRED_GROUPS
    ]
    ordered = [k for k in PREFERRED_KEYS if k in active]
    ordered += [k for k in active if k not in ordered]
    return ordered[:MAX_SPORTS] or FALLBACK_SPORTS


def build_config() -> dict:
    api_key = os.environ.get("THE_ODDS_API_KEY", "").strip()
    override = os.environ.get("SUREBETS_SPORTS")
    if override:
        sports = _split(override, FALLBACK_SPORTS)
    elif api_key:
        sports = fetch_active_sports(api_key)
    else:
        sports = FALLBACK_SPORTS
    return {
        "api_key": api_key,
        "sports": sports,
        "regions": os.environ.get("SUREBETS_REGIONS", DEFAULT_REGIONS).strip(),
        "markets": "h2h",
        "poll_seconds": int(
            os.environ.get("SUREBETS_POLL_SECONDS", DEFAULT_POLL_SECONDS)
        ),
    }


def main() -> int:
    password = os.environ.get("DASHBOARD_PASSWORD", "").strip() or DEFAULT_PASSWORD
    if password == DEFAULT_PASSWORD:
        logger.warning(
            "DASHBOARD_PASSWORD not set; using default '%s' (set it in production)",
            DEFAULT_PASSWORD,
        )

    config = build_config()
    if not config["api_key"]:
        logger.warning("THE_ODDS_API_KEY not set; dashboard will run in demo mode")

    envelope = encrypt_payload(config, password)

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    (DOCS_DIR / "config.enc.json").write_text(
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
        "Built dashboard (sports=%d, regions=%s, poll=%ss) -> %s",
        len(config["sports"]),
        config["regions"],
        config["poll_seconds"],
        DOCS_DIR / "index.html",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

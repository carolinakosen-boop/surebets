#!/usr/bin/env python3
"""Fetch live bookmaker odds from The Odds API.

Docs: https://the-odds-api.com/liveapi/guides/v4/

Set the API key via the THE_ODDS_API_KEY environment variable. If no key is
present the module returns an empty list so callers can fall back to mock data.
"""

import logging
import os
from typing import Any

import requests

logger = logging.getLogger("fetch_odds")

API_BASE = "https://api.the-odds-api.com/v4"

# Sports to query. Keep this list short on the free tier (500 requests/month):
# each odds request costs roughly len(REGIONS) * len(MARKETS) credits.
DEFAULT_SPORTS = [
    "soccer_brazil_campeonato",
    "soccer_epl",
    "soccer_uefa_champs_league",
    "basketball_nba",
    "tennis_atp_french_open",
    "mma_mixed_martial_arts",
]

REGIONS = "eu,uk"
MARKETS = "h2h"
ODDS_FORMAT = "decimal"

TIMEOUT = 20


def _api_key() -> str | None:
    key = os.environ.get("THE_ODDS_API_KEY", "").strip()
    return key or None


def fetch_sport_odds(sport_key: str, api_key: str) -> list[dict[str, Any]]:
    """Fetch odds for a single sport. Returns the raw event list."""
    url = f"{API_BASE}/sports/{sport_key}/odds"
    params = {
        "apiKey": api_key,
        "regions": REGIONS,
        "markets": MARKETS,
        "oddsFormat": ODDS_FORMAT,
    }
    resp = requests.get(url, params=params, timeout=TIMEOUT)
    if resp.status_code == 422:
        # Sport not in season / no events available right now.
        logger.info("No events for %s (422)", sport_key)
        return []
    resp.raise_for_status()
    remaining = resp.headers.get("x-requests-remaining")
    if remaining is not None:
        logger.info("%s: %s API requests remaining", sport_key, remaining)
    return resp.json()


def fetch_all_odds(sports: list[str] | None = None) -> list[dict[str, Any]]:
    """Fetch odds for all configured sports.

    Returns a flat list of event dicts as returned by The Odds API. Returns an
    empty list (and logs a warning) when no API key is configured.
    """
    api_key = _api_key()
    if not api_key:
        logger.warning("THE_ODDS_API_KEY not set; no live odds will be fetched")
        return []

    sports = sports or DEFAULT_SPORTS
    events: list[dict[str, Any]] = []
    for sport_key in sports:
        try:
            events.extend(fetch_sport_odds(sport_key, api_key))
        except requests.RequestException as exc:
            logger.error("Failed to fetch %s: %s", sport_key, exc)
    logger.info("Fetched %d events across %d sports", len(events), len(sports))
    return events

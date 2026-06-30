#!/usr/bin/env python3
"""Detect surebets (arbitrage opportunities) from raw bookmaker odds.

A surebet exists for a market when you can back every possible outcome at
different bookmakers such that the sum of implied probabilities is below 1:

    margin = sum(1 / best_odd_for_outcome) < 1

The guaranteed profit (as a fraction of total stake) is then:

    profit = (1 / margin) - 1

Stakes are split so the return is identical regardless of the outcome.
"""

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("surebet_engine")


def _best_odds_per_outcome(
    bookmakers: list[dict[str, Any]], market_key: str
) -> dict[str, dict[str, Any]]:
    """For a given market, find the best (highest) odd per outcome.

    Returns a mapping: outcome_name -> {"odd": float, "bookmaker": str}.
    """
    best: dict[str, dict[str, Any]] = {}
    for book in bookmakers:
        title = book.get("title") or book.get("key") or "?"
        for market in book.get("markets", []):
            if market.get("key") != market_key:
                continue
            for outcome in market.get("outcomes", []):
                name = outcome.get("name")
                price = outcome.get("price")
                if name is None or not isinstance(price, (int, float)):
                    continue
                if name not in best or price > best[name]["odd"]:
                    best[name] = {"odd": float(price), "bookmaker": title}
    return best


def _compute_stakes(
    outcomes: list[dict[str, Any]], total_stake: float = 100.0
) -> None:
    """Mutate outcomes in place, adding stake and return for each."""
    inv_sum = sum(1.0 / o["odd"] for o in outcomes)
    guaranteed_return = total_stake / inv_sum
    for o in outcomes:
        stake = guaranteed_return / o["odd"]
        o["stake_pct"] = round(stake / total_stake * 100, 2)
        o["stake"] = round(stake, 2)
    return None


def find_surebets(
    events: list[dict[str, Any]], market_keys: tuple[str, ...] = ("h2h",)
) -> list[dict[str, Any]]:
    """Scan events for arbitrage opportunities."""
    surebets: list[dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    for event in events:
        bookmakers = event.get("bookmakers", [])
        if len(bookmakers) < 2:
            continue

        for market_key in market_keys:
            best = _best_odds_per_outcome(bookmakers, market_key)
            if len(best) < 2:
                continue

            inv_sum = sum(1.0 / v["odd"] for v in best.values())
            if inv_sum >= 1.0:
                continue  # bookmaker margin too high — no surebet

            profit_pct = (1.0 / inv_sum - 1.0) * 100.0
            outcomes = [
                {
                    "name": name,
                    "odd": round(info["odd"], 3),
                    "bookmaker": info["bookmaker"],
                }
                for name, info in best.items()
            ]
            _compute_stakes(outcomes)

            surebets.append(
                {
                    "id": f"{event.get('id', '')}-{market_key}",
                    "sport": event.get("sport_title")
                    or event.get("sport_key", ""),
                    "market": market_key,
                    "event": _event_name(event),
                    "commence_time": event.get("commence_time"),
                    "profit_pct": round(profit_pct, 2),
                    "margin": round(inv_sum, 4),
                    "num_bookmakers": len(bookmakers),
                    "outcomes": outcomes,
                    "fetched_at": now_iso,
                }
            )

    surebets.sort(key=lambda s: s["profit_pct"], reverse=True)
    logger.info("Found %d surebets", len(surebets))
    return surebets


def _event_name(event: dict[str, Any]) -> str:
    home = event.get("home_team")
    away = event.get("away_team")
    if home and away:
        return f"{home} x {away}"
    return event.get("id", "Evento")

#!/usr/bin/env python3
"""Mock bookmaker odds in The Odds API format, for demoing without an API key.

A few events are deliberately constructed so the best odds across bookmakers
form a surebet, so the dashboard always has something to show.
"""

from datetime import datetime, timedelta, timezone


def _event(event_id, sport_key, sport_title, home, away, books, hours_ahead=6):
    commence = datetime.now(timezone.utc) + timedelta(hours=hours_ahead)
    bookmakers = []
    for title, outcomes in books:
        bookmakers.append(
            {
                "key": title.lower().replace(" ", "_"),
                "title": title,
                "markets": [
                    {
                        "key": "h2h",
                        "outcomes": [
                            {"name": name, "price": price}
                            for name, price in outcomes
                        ],
                    }
                ],
            }
        )
    return {
        "id": event_id,
        "sport_key": sport_key,
        "sport_title": sport_title,
        "home_team": home,
        "away_team": away,
        "commence_time": commence.isoformat(),
        "bookmakers": bookmakers,
    }


def mock_events():
    return [
        # Surebet: best Home=2.10 (Bet365), Away=2.10 (Pinnacle) -> margin 0.952
        _event(
            "mock-flamengo-palmeiras",
            "soccer_brazil_campeonato",
            "Brasileirão Série A",
            "Flamengo",
            "Palmeiras",
            [
                ("Bet365", [("Flamengo", 2.10), ("Palmeiras", 1.85)]),
                ("Pinnacle", [("Flamengo", 1.95), ("Palmeiras", 2.10)]),
                ("Betfair", [("Flamengo", 2.00), ("Palmeiras", 1.90)]),
            ],
        ),
        # Surebet (3-way): Home 3.50, Draw 3.90, Away 2.70 -> margin ~0.928
        _event(
            "mock-arsenal-chelsea",
            "soccer_epl",
            "Premier League",
            "Arsenal",
            "Chelsea",
            [
                ("Bet365", [("Arsenal", 3.50), ("Draw", 3.40), ("Chelsea", 2.20)]),
                ("Pinnacle", [("Arsenal", 2.90), ("Draw", 3.90), ("Chelsea", 2.55)]),
                ("William Hill", [("Arsenal", 3.10), ("Draw", 3.50), ("Chelsea", 2.70)]),
            ],
        ),
        # No surebet: margins above 1
        _event(
            "mock-nba-lakers-celtics",
            "basketball_nba",
            "NBA",
            "Los Angeles Lakers",
            "Boston Celtics",
            [
                ("Bet365", [("Los Angeles Lakers", 1.80), ("Boston Celtics", 2.00)]),
                ("Pinnacle", [("Los Angeles Lakers", 1.85), ("Boston Celtics", 1.95)]),
            ],
        ),
        # Surebet (2-way tennis): 1.95 / 2.15 -> margin ~0.978
        _event(
            "mock-tennis-alcaraz-sinner",
            "tennis_atp",
            "ATP",
            "Carlos Alcaraz",
            "Jannik Sinner",
            [
                ("Bet365", [("Carlos Alcaraz", 1.95), ("Jannik Sinner", 1.85)]),
                ("Pinnacle", [("Carlos Alcaraz", 1.80), ("Jannik Sinner", 2.15)]),
            ],
        ),
    ]

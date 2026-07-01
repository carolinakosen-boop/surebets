#!/usr/bin/env python3
"""Sanity tests for the surebet algorithm (the reference the JS mirrors) and the
password-based encryption.

Run with: python3 test_surebets.py
"""

from crypto_box import decrypt_payload, encrypt_payload
from surebet_engine import find_surebets


def _event(event_id, home, away, books):
    return {
        "id": event_id,
        "sport_key": "soccer_test",
        "sport_title": "Teste",
        "home_team": home,
        "away_team": away,
        "commence_time": "2030-01-01T00:00:00Z",
        "bookmakers": [
            {
                "key": title.lower(),
                "title": title,
                "markets": [
                    {
                        "key": "h2h",
                        "outcomes": [
                            {"name": n, "price": p} for n, p in outs
                        ],
                    }
                ],
            }
            for title, outs in books
        ],
    }


def _sample_events():
    return [
        # Surebet: best Home 2.10 (Bet365) / Away 2.10 (Pinnacle) -> margin 0.952
        _event(
            "flamengo-palmeiras",
            "Flamengo",
            "Palmeiras",
            [
                ("Bet365", [("Flamengo", 2.10), ("Palmeiras", 1.85)]),
                ("Pinnacle", [("Flamengo", 1.95), ("Palmeiras", 2.10)]),
            ],
        ),
        # No surebet: bookmaker margin above 1.
        _event(
            "lakers-celtics",
            "Lakers",
            "Celtics",
            [
                ("Bet365", [("Lakers", 1.80), ("Celtics", 2.00)]),
                ("Pinnacle", [("Lakers", 1.85), ("Celtics", 1.95)]),
            ],
        ),
    ]


def test_surebet_detection():
    events = {s["event"] for s in find_surebets(_sample_events())}
    assert "Flamengo x Palmeiras" in events
    assert not any("Lakers" in e for e in events)


def test_stakes_sum_and_profit():
    surebets = find_surebets(_sample_events())
    match = next(s for s in surebets if s["event"] == "Flamengo x Palmeiras")
    assert abs(sum(o["stake_pct"] for o in match["outcomes"]) - 100) < 0.5
    returns = [o["odd"] * o["stake"] for o in match["outcomes"]]
    assert max(returns) - min(returns) < 0.5
    assert match["profit_pct"] > 0


def test_crypto_roundtrip():
    payload = {"api_key": "abc", "sports": ["soccer_epl"], "n": [1, 2, 3]}
    env = encrypt_payload(payload, "senha-secreta")
    assert decrypt_payload(env, "senha-secreta") == payload
    try:
        decrypt_payload(env, "errada")
    except Exception:
        pass
    else:
        raise AssertionError("wrong password should not decrypt")


if __name__ == "__main__":
    test_surebet_detection()
    test_stakes_sum_and_profit()
    test_crypto_roundtrip()
    print("All tests passed.")

#!/usr/bin/env python3
"""Lightweight sanity tests for the surebet engine and crypto box.

Run with: python3 test_surebets.py
"""

import mock_data
from crypto_box import decrypt_payload, encrypt_payload
from surebet_engine import find_surebets


def test_surebet_detection():
    surebets = find_surebets(mock_data.mock_events())
    events = {s["event"] for s in surebets}
    # The two-way Flamengo match (2.10 / 2.10) is a surebet.
    assert "Flamengo x Palmeiras" in events
    # The NBA match has bookmaker margin > 0 — must NOT be flagged.
    assert not any("Lakers" in e for e in events)


def test_stakes_sum_and_profit():
    surebets = find_surebets(mock_data.mock_events())
    flamengo = next(s for s in surebets if s["event"] == "Flamengo x Palmeiras")
    assert abs(sum(o["stake_pct"] for o in flamengo["outcomes"]) - 100) < 0.5
    # Each leg returns the same gross amount (true arbitrage).
    returns = [o["odd"] * o["stake"] for o in flamengo["outcomes"]]
    assert max(returns) - min(returns) < 0.5
    assert flamengo["profit_pct"] > 0


def test_crypto_roundtrip():
    payload = {"hello": "olá", "n": [1, 2, 3]}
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

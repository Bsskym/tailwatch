"""Deterministic signal rules.

Every alert the agent emits is produced by one of these rules from a
number that came straight from the CoinGecko response (or the previous
snapshot) — the agent never invents a figure. Each alert carries the
rule name and the underlying values so a reader can verify it.
"""


def _pct(x):
    return None if x is None else float(x)


def evaluate(market, thresholds, prev_price=None):
    """Return a list of alert dicts for one token's market row."""
    alerts = []
    price = float(market["current_price"])
    chg1 = _pct(market.get("price_change_percentage_1h_in_currency"))
    chg24 = _pct(market.get("price_change_percentage_24h_in_currency"))
    mcap = float(market.get("market_cap") or 0)
    vol = float(market.get("total_volume") or 0)

    if chg24 is not None and abs(chg24) >= thresholds["move_24h_pct"]:
        alerts.append({"rule": "BIG_MOVE_24H",
                       "detail": f"24h change {chg24:+.2f}% (threshold ±{thresholds['move_24h_pct']}%)"})
    if chg1 is not None and abs(chg1) >= thresholds["momentum_1h_pct"]:
        alerts.append({"rule": "MOMENTUM_1H",
                       "detail": f"1h change {chg1:+.2f}% (threshold ±{thresholds['momentum_1h_pct']}%)"})
    if mcap > 0 and vol / mcap >= thresholds["volume_to_mcap"]:
        alerts.append({"rule": "VOLUME_SPIKE",
                       "detail": f"24h volume/market-cap {vol / mcap:.2f} (threshold {thresholds['volume_to_mcap']})"})
    high, low = market.get("high_24h"), market.get("low_24h")
    if high and price >= high * (1 - thresholds["range_edge_pct"] / 100):
        alerts.append({"rule": "NEAR_24H_HIGH",
                       "detail": f"price ${price:,.4f} within {thresholds['range_edge_pct']}% of 24h high ${float(high):,.4f}"})
    if low and price <= low * (1 + thresholds["range_edge_pct"] / 100):
        alerts.append({"rule": "NEAR_24H_LOW",
                       "detail": f"price ${price:,.4f} within {thresholds['range_edge_pct']}% of 24h low ${float(low):,.4f}"})
    if prev_price:
        delta = 100.0 * (price - prev_price) / prev_price
        if abs(delta) >= thresholds["since_last_check_pct"]:
            alerts.append({"rule": "SINCE_LAST_CHECK",
                           "detail": f"{delta:+.2f}% since previous snapshot (${prev_price:,.4f} -> ${price:,.4f})"})
    return alerts

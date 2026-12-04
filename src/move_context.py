"""Deterministic context for a triggered TailWatch signal.

The calculations in this module use only the price and reported-volume
series returned by CoinGecko's ``market_chart`` endpoint. They describe
when a move became sustained, how wide the chart range was, and how the
reported-volume series changed. They never infer a news event or cause.
"""
from datetime import datetime, timezone


def _points(series):
    """Return sorted, de-duplicated ``(datetime, float)`` points."""
    cleaned = {}
    for item in series or []:
        try:
            timestamp_ms, value = item
            timestamp = datetime.fromtimestamp(float(timestamp_ms) / 1000.0,
                                               tz=timezone.utc)
            value = float(value)
        except (TypeError, ValueError, OSError, OverflowError):
            continue
        if value >= 0:
            cleaned[timestamp] = value
    return sorted(cleaned.items())


def _sustained_onset(price_points):
    """Find when price crossed 25% of its net move and stayed beyond it.

    This is a transparent descriptive rule, not a claim about the first
    trade or a causal starting point. A one-point crossing at the end of
    the window is still reported as such because all remaining points (the
    final point itself) satisfy the rule.
    """
    first_price = price_points[0][1]
    last_price = price_points[-1][1]
    net_change_pct = 100.0 * (last_price - first_price) / first_price
    if first_price <= 0 or abs(net_change_pct) < 1.0:
        return None, net_change_pct

    threshold = first_price + 0.25 * (last_price - first_price)
    moving_up = last_price > first_price
    for index, (timestamp, _price) in enumerate(price_points):
        remaining = [price for _ts, price in price_points[index:]]
        if moving_up and all(price >= threshold for price in remaining):
            return timestamp, net_change_pct
        if not moving_up and all(price <= threshold for price in remaining):
            return timestamp, net_change_pct
    return None, net_change_pct


def _volume_trend(volume_points, window_end):
    """Compare mean reported volume in the latest and prior six hours."""
    if not volume_points:
        return None
    end_seconds = window_end.timestamp()
    recent = [value for ts, value in volume_points
              if end_seconds - 6 * 3600 < ts.timestamp() <= end_seconds]
    prior = [value for ts, value in volume_points
             if end_seconds - 12 * 3600 < ts.timestamp() <= end_seconds - 6 * 3600]
    if not recent or not prior:
        return None
    recent_avg = sum(recent) / len(recent)
    prior_avg = sum(prior) / len(prior)
    change_pct = (100.0 * (recent_avg - prior_avg) / prior_avg
                  if prior_avg > 0 else None)
    return {
        "recent_average": recent_avg,
        "prior_average": prior_avg,
        "change_pct": change_pct,
        "recent_points": len(recent),
        "prior_points": len(prior),
    }


def summarize_market_chart(chart):
    """Summarize one CoinGecko ``market_chart`` response.

    Returns ``None`` when the response does not contain at least two
    usable, positive price points.
    """
    if not isinstance(chart, dict):
        return None
    price_points = [(ts, value) for ts, value in _points(chart.get("prices"))
                    if value > 0]
    if len(price_points) < 2:
        return None

    volume_points = _points(chart.get("total_volumes"))
    window_start, start_price = price_points[0]
    window_end, end_price = price_points[-1]
    low_timestamp, low_price = min(price_points, key=lambda point: point[1])
    high_timestamp, high_price = max(price_points, key=lambda point: point[1])
    onset, net_change_pct = _sustained_onset(price_points)

    return {
        "window_start": window_start,
        "window_end": window_end,
        "start_price": start_price,
        "end_price": end_price,
        "net_change_pct": net_change_pct,
        "onset_at": onset,
        "onset_rule": "first point after which price stayed beyond 25% of the net move",
        "low_price": low_price,
        "low_at": low_timestamp,
        "high_price": high_price,
        "high_at": high_timestamp,
        "range_pct": (100.0 * (high_price - low_price) / low_price
                      if low_price > 0 else None),
        "volume_trend": _volume_trend(volume_points, window_end),
        "point_count": len(price_points),
    }

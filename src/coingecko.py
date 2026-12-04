"""CoinGecko API client.

Works with NO key against the public API (api.coingecko.com, rate-limited).
If COINGECKO_API_KEY is set in the environment or the repository .env file,
it is used automatically:
  - COINGECKO_API_TIER=demo  -> header x-cg-demo-api-key, public base URL
  - otherwise (including tier unset) -> header x-cg-pro-api-key, pro base URL
The complimentary hackathon Analyst key is a Pro key.
"""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"
_DOTENV_LOADED = False


def _load_dotenv():
    """Load simple KEY=VALUE pairs from the repository .env, if present.

    Values already present in the process environment win. The file is
    intentionally not parsed as shell code and the key is never printed.
    """
    global _DOTENV_LOADED
    if _DOTENV_LOADED:
        return
    _DOTENV_LOADED = True
    path = Path(__file__).resolve().parent.parent / ".env"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        name, value = stripped.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if name:
            os.environ.setdefault(name, value)


def _api_key_and_tier():
    _load_dotenv()
    return (os.environ.get("COINGECKO_API_KEY", "").strip(),
            os.environ.get("COINGECKO_API_TIER", "").strip().lower())


def has_api_key():
    """Whether any CoinGecko API key is available at runtime."""
    return bool(_api_key_and_tier()[0])


def pro_api_enabled():
    """Whether the runtime key should be treated as a Pro/Analyst key.

    The hackathon key is a Pro key. ``COINGECKO_API_TIER=demo`` is the one
    explicit opt-out, so a key supplied without a tier uses the Pro API.
    """
    key, tier = _api_key_and_tier()
    return bool(key and tier != "demo")


def _request(path, params):
    key, tier = _api_key_and_tier()
    is_demo = bool(key and tier == "demo")
    base = PRO_BASE if (key and not is_demo) else PUBLIC_BASE
    url = base + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"accept": "application/json",
                                               "user-agent": "tailwatch-agent/0.1"})
    if key:
        if is_demo:
            req.add_header("x-cg-demo-api-key", key)
        else:
            req.add_header("x-cg-pro-api-key", key)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_markets(ids, vs_currency="usd"):
    """One /coins/markets call for the whole watchlist (key-efficient)."""
    return _request("/coins/markets", {
        "vs_currency": vs_currency,
        "ids": ",".join(ids),
        "price_change_percentage": "1h,24h,7d",
        "precision": "full",
    })


def fetch_market_chart(coin_id, vs_currency="usd", days=1):
    """Historical prices/volumes used for triggered-signal move context."""
    return _request(f"/coins/{coin_id}/market_chart", {
        "vs_currency": vs_currency, "days": days,
    })

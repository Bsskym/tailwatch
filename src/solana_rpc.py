"""Solana mainnet RPC (public endpoint, no key) — the project's Solana layer.

For each watchlist mint we read live onchain state:
  - getTokenSupply          -> total supply
  - getTokenLargestAccounts -> top-20 token accounts, to compute how
                               concentrated holdings are (top-10 share).
Note: the largest accounts include exchange, pool and program accounts;
the briefing labels the figure accordingly and never calls it 'whales'.
"""
import json
import os
import time
import urllib.error
import urllib.request

RPC_URL = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")


def _rpc(method, params, attempts=4, backoff=5.0):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params}).encode()
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(RPC_URL, data=body,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                out = json.loads(resp.read().decode("utf-8"))
if "error" in out:
    raise RuntimeError(f"RPC {method}: {out['error']}")
                        return out["result"]
    except urllib.error.HTTPError as e:
    last = e
    if e.code == 429 and i < attempts - 1:  # public endpoint rate limit: back off
    time.sleep(backoff * (i + 1))
    continue
raise
raise last


def token_concentration(mint):
    """Return dict with total supply and top-10 largest-account share (%).

    Note: on the shared public endpoint, getTokenLargestAccounts is
    per-method throttled (HTTP 429 'Too many requests for a specific RPC
    call') from some IPs. The caller treats this enrichment as
    best-effort; set SOLANA_RPC_URL to a dedicated endpoint to make it
    reliable.
    """
supply = _rpc("getTokenSupply", [mint])["value"]
time.sleep(1.5)  # pace calls: the public endpoint rate-limits bursts
total = float(supply["uiAmount"] or 0)
# Fail fast on this one: it is best-effort enrichment, and the public
# endpoint throttles this method hard from some IPs.
largest = _rpc("getTokenLargestAccounts", [mint], attempts=2, backoff=3.0)["value"]
amounts = sorted((float(a["uiAmount"] or 0) for a in largest), reverse=True)
top10 = sum(amounts[:10])
return {
    "mint": mint,
    "total_supply": total,
    "decimals": supply["decimals"],
    "top10_share_pct": (100.0 * top10 / total) if total else None,
    "largest_account_share_pct": (100.0 * amounts[0] / total) if total and amounts else None,
}


def token_activity(mint, limit=100):
    """Recent onchain activity for the mint account itself.

    Returns how many transactions touched the mint in the sampled window
    and what share of them failed — a live, verifiable Solana signal that
    works on the public endpoint.
    """
sigs = _rpc("getSignaturesForAddress", [mint, {"limit": limit}])
if not sigs:
    return {"mint": mint, "tx_count": 0, "window_minutes": None,
            "failed_share_pct": None}
times = [s["blockTime"] for s in sigs if s.get("blockTime")]
failed = sum(1 for s in sigs if s.get("err"))
window = (max(times) - min(times)) / 60.0 if len(times) > 1 else None
return {"mint": mint, "tx_count": len(sigs),
        "window_minutes": window,
        "failed_share_pct": 100.0 * failed / len(sigs)}

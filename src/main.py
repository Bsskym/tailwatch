"""TailWatch agent — one monitoring run.

Usage:
    python3 -m src.main --once            # live run (CoinGecko public API, no key needed)
    python3 -m src.main --once --offline  # run against sample/sample_markets.json
    python3 -m src.main --loop 900        # monitor: repeat every N seconds

Each run: fetch watchlist markets from CoinGecko -> enrich with Solana
mainnet holder concentration -> evaluate signal rules -> compare with the
previous snapshot (data/state.json) -> write output/briefing.md and
output/briefing.html -> save the new snapshot.
"""
import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import briefing, coingecko, move_context, signals, solana_rpc  # noqa: E402


def load_config():
    return json.loads((ROOT / "config" / "watchlist.json").read_text())


def load_state():
    p = ROOT / "data" / "state.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def save_state(rows):
    state = {r["market"]["id"]: r["market"]["current_price"] for r in rows}
    (ROOT / "data" / "state.json").write_text(json.dumps(state, indent=2))


def run_once(offline=False):
    cfg = load_config()
    ids = [t["coingecko_id"] for t in cfg["tokens"]]
    if offline:
        markets = json.loads((ROOT / "sample" / "sample_markets.json").read_text())
    else:
        markets = coingecko.fetch_markets(ids, cfg.get("vs_currency", "usd"))
    by_id = {m["id"]: m for m in markets}
    prev = load_state()
    rows = []
    for token in cfg["tokens"]:
        m = by_id.get(token["coingecko_id"])
        if m is None:
            print(f"WARN: {token['coingecko_id']} missing from CoinGecko response", file=sys.stderr)
            continue
        row = {"symbol": token["symbol"], "market": m,
               "alerts": signals.evaluate(m, cfg["thresholds"], prev.get(m["id"]))}
        # Pro-only enrichment: with no runtime key this block is skipped
        # completely, so the public/free-tier path makes no chart calls.
        if not offline and row["alerts"] and coingecko.pro_api_enabled():
            try:
                chart = coingecko.fetch_market_chart(
                    token["coingecko_id"], cfg.get("vs_currency", "usd"), days=1)
                context = move_context.summarize_market_chart(chart)
                if context:
                    row["move_context"] = context
            except Exception as e:  # context is additive; never kill a briefing
                print(f"WARN: CoinGecko move context failed for {token['symbol']}: {e}",
                      file=sys.stderr)
        if not offline and token.get("mint"):
            try:
                row["activity"] = solana_rpc.token_activity(token["mint"])
            except Exception as e:  # RPC hiccup must not kill the briefing
                print(f"WARN: Solana activity failed for {token['symbol']}: {e}", file=sys.stderr)
            time.sleep(1.5)  # be polite to the public RPC endpoint
            try:
                row["concentration"] = solana_rpc.token_concentration(token["mint"])
            except Exception as e:  # best-effort: this method is throttled on the public endpoint
                print(f"WARN: Solana concentration failed for {token['symbol']}: {e}", file=sys.stderr)
            time.sleep(1.5)
        rows.append(row)
    now = datetime.now(timezone.utc)
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    (out / "briefing.md").write_text(briefing.render_markdown(rows, now))
    (out / "briefing.html").write_text(briefing.render_html(rows, now))
    save_state(rows)
    fired = sum(len(r["alerts"]) for r in rows)
    print(f"[{now.isoformat()}] {len(rows)} tokens, {fired} alerts -> output/briefing.md")
    return rows


def main():
    ap = argparse.ArgumentParser(description="TailWatch Solana token research agent")
    ap.add_argument("--once", action="store_true", help="run a single monitoring pass")
    ap.add_argument("--loop", type=int, metavar="SECONDS", help="repeat every N seconds")
    ap.add_argument("--offline", action="store_true", help="use sample data (no network)")
    args = ap.parse_args()
    if args.loop:
        while True:
            run_once(args.offline)
            time.sleep(args.loop)
    else:
        run_once(args.offline)


if __name__ == "__main__":
    main()

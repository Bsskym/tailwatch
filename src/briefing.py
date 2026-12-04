"""Render the agent's briefing as Markdown and a self-contained HTML page.

Attribution: every output carries 'Data by CoinGecko API' as required by
the hackathon rules / CoinGecko attribution guide, and a research-only
disclaimer. Numbers are printed exactly as computed from API responses.
"""
import html
from datetime import datetime, timezone

ATTRIBUTION = "Data by CoinGecko API"
DISCLAIMER = "Research output only — not financial advice."


def _fmt_pct(x):
    return "n/a" if x is None else f"{float(x):+.2f}%"


def _fmt_usd(x):
    if x is None:
        return "n/a"
    x = float(x)
    if x >= 1:
        return f"${x:,.2f}"
    if x >= 0.01:
        return f"${x:,.4f}"
    return "$" + f"{x:.8f}".rstrip("0")


def _fmt_time(value):
    return value.strftime("%Y-%m-%d %H:%M UTC")


def _move_context_lines(context):
    """Plain-language, data-only lines for a Pro market_chart summary."""
    if not context:
        return []
    lines = [
        "Chart window: {} to {} ({} price points); net chart move {}.".format(
            _fmt_time(context["window_start"]), _fmt_time(context["window_end"]),
            context["point_count"], _fmt_pct(context["net_change_pct"])),
    ]
    if context.get("onset_at"):
        lines.append(
            "Sustained move marker: {} — {}.".format(
                _fmt_time(context["onset_at"]), context["onset_rule"]))
    else:
        lines.append("Sustained move marker: none identified by the 25%-of-net-move rule.")
    lines.append(
        "Intraday range: {} at {} to {} at {} (width {}).".format(
            _fmt_usd(context["low_price"]), _fmt_time(context["low_at"]),
            _fmt_usd(context["high_price"]), _fmt_time(context["high_at"]),
            f"{context['range_pct']:.2f}%"))
    trend = context.get("volume_trend")
    if trend:
        lines.append(
            "Reported-volume trend: latest 6h average {} vs prior 6h {} ({}).".format(
                _fmt_usd(trend["recent_average"]), _fmt_usd(trend["prior_average"]),
                _fmt_pct(trend["change_pct"])))
    else:
        lines.append("Reported-volume trend: unavailable from this chart response.")
    return lines


def render_markdown(rows, generated_at):
    ts = generated_at.strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# TailWatch briefing — {ts}", "",
             "Solana watchlist monitored by the TailWatch agent. "
             "Every figure below comes from the CoinGecko API response or Solana mainnet RPC.", ""]
    alert_rows = [r for r in rows if r["alerts"]]
    lines.append("## Alerts")
    if not alert_rows:
        lines.append("No rule fired this run. The watchlist is quiet — that is also a report.")
    for r in alert_rows:
        lines.append(f"### {r['symbol']} — {_fmt_usd(r['market']['current_price'])}")
        for a in r["alerts"]:
            lines.append(f"- **{a['rule']}**: {a['detail']}")
        context_lines = _move_context_lines(r.get("move_context"))
        if context_lines:
            lines.append("- **Move context (CoinGecko Pro `market_chart`, 24h)**:")
            for context_line in context_lines:
                lines.append(f"  - {context_line}")
        lines.append("")
    lines.append("## Watchlist")
    lines.append("| Token | Price | 1h | 24h | 7d | 24h volume | Market cap |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in rows:
        m = r["market"]
        lines.append("| {sym} | {p} | {h} | {d} | {w} | {v} | {c} |".format(
            sym=r["symbol"], p=_fmt_usd(m["current_price"]),
            h=_fmt_pct(m.get("price_change_percentage_1h_in_currency")),
            d=_fmt_pct(m.get("price_change_percentage_24h_in_currency")),
            w=_fmt_pct(m.get("price_change_percentage_7d_in_currency")),
            v=f"${float(m['total_volume']):,.0f}", c=f"${float(m['market_cap']):,.0f}"))
    lines += ["", "## Onchain data (Solana mainnet)"]
    lines.append("Activity: transactions touching the token mint in the sampled window. "
                 "Concentration: top-10 largest token accounts as a share of total supply "
                 "(largest accounts include exchange, pool and program accounts; n/a when the "
                 "public RPC throttles that method — set SOLANA_RPC_URL to a dedicated endpoint).")
    lines.append("")
    lines.append("| Token | Recent tx | Window | Failed tx | Top-10 share |")
    lines.append("|---|---|---|---|---|")
    for r in rows:
        a = r.get("activity")
        c = r.get("concentration")
        if a:
            tx = str(a["tx_count"])
            win = f"{a['window_minutes']:.0f} min" if a["window_minutes"] else "n/a"
            failed = f"{a['failed_share_pct']:.0f}%"
        else:
            tx, win, failed = "n/a", "n/a", "n/a"
        top10 = f"{c['top10_share_pct']:.1f}%" if c and c["top10_share_pct"] is not None else "n/a"
        lines.append(f"| {r['symbol']} | {tx} | {win} | {failed} | {top10} |")
    lines += ["", f"---", ATTRIBUTION + ". Onchain data: Solana mainnet RPC.", DISCLAIMER]
    return "\n".join(lines) + "\n"


def render_html(rows, generated_at):
    ts = generated_at.strftime("%Y-%m-%d %H:%M UTC")
    trs = []
    alert_sections = []
    for r in rows:
        m = r["market"]
        badges = " ".join(f"<span class='badge'>{html.escape(a['rule'])}</span>" for a in r["alerts"])
        trs.append("<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            html.escape(r["symbol"]), _fmt_usd(m["current_price"]),
            _fmt_pct(m.get("price_change_percentage_1h_in_currency")),
            _fmt_pct(m.get("price_change_percentage_24h_in_currency")),
            f"${float(m['total_volume']):,.0f}", badges or "—"))
        if r["alerts"]:
            items = "".join(
                f"<li><strong>{html.escape(a['rule'])}</strong>: {html.escape(a['detail'])}</li>"
                for a in r["alerts"])
            context_html = ""
            context_lines = _move_context_lines(r.get("move_context"))
            if context_lines:
                context_items = "".join(f"<li>{html.escape(line)}</li>"
                                          for line in context_lines)
                context_html = ("<h4>Move context "
                                "(CoinGecko Pro market_chart, 24h)</h4>"
                                f"<ul>{context_items}</ul>")
            alert_sections.append(
                f"<section class='alert'><h3>{html.escape(r['symbol'])} — "
                f"{_fmt_usd(m['current_price'])}</h3><ul>{items}</ul>"
                f"{context_html}</section>")
    alerts_html = "\n".join(alert_sections) or "<p>No rule fired this run.</p>"
    return """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>TailWatch briefing</title><style>
body{{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.4rem .6rem;text-align:left}}
.badge{{background:#ffe9a8;border-radius:.5rem;padding:.05rem .45rem;margin-right:.3rem;font-size:.8em}}
.alert{{border:1px solid #ddd;border-radius:.5rem;padding:.25rem 1rem;margin:1rem 0}}
footer{{color:#555;margin-top:2rem;font-size:.9em}}</style></head><body>
<h1>TailWatch briefing — {ts}</h1>
<h2>Alerts &amp; move context</h2>
{alerts}
<h2>Watchlist</h2>
<table><tr><th>Token</th><th>Price</th><th>1h</th><th>24h</th><th>24h volume</th><th>Signals</th></tr>
{trs}</table>
<footer>{attr}. Onchain data: Solana mainnet RPC. {disc}</footer>
</body></html>""".format(ts=ts, alerts=alerts_html, trs="\n".join(trs),
                          attr=ATTRIBUTION, disc=DISCLAIMER)

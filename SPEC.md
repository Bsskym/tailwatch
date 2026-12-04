# TailWatch — Product Spec (Long Tail Hackathon, AI Agents track)

## Problem
Solana's long tail has thousands of tradable tokens. A retail researcher or a
small fund analyst cannot watch them all: prices gap 5–10% in an hour, volume
spikes precede news, and holder concentration quietly changes risk. Existing
screeners show raw tables; nobody writes the short, sourced note that says
*what changed, by how much, and where the number came from*.

## Users
- Solo crypto researchers and small trading teams holding a Solana watchlist
  (the builder is one: an equity/crypto researcher who already works this way
  for stocks).
- DAO contributors who need a periodic, citable market brief for a token set.

## Product
**TailWatch** is an autonomous research agent. On every run it:
1. Pulls live market data for a configurable Solana-token watchlist from the
   CoinGecko API.
2. Reads live onchain state from Solana mainnet (token supply and largest
   token accounts) to measure holder concentration.
3. Applies transparent, deterministic signal rules (no invented numbers —
   every alert names the rule and the values that fired it).
4. Compares prices with its previous snapshot and reports what moved *since
   the last check* — the monitoring behaviour a static dashboard can't do.
5. Writes a briefing (Markdown + HTML) in which every figure is traceable to
   a CoinGecko API field or an RPC response.

Track fit: the FAQ says "if the main thing you built is the agent, enter AI
Agents." TailWatch's core is the autonomous monitor-and-report loop; the
briefing is what the agent *does*, not a publishing tool a human operates.

## Features
### MVP (scaffolded and running)
- Watchlist config (`config/watchlist.json`) with per-agent thresholds.
- One-call CoinGecko `/coins/markets` fetch (1h/24h/7d change, volume, mcap,
  24h range) — works on the free public tier with no key.
- Solana mainnet RPC enrichment: total supply + top-10 largest-account share
  per token (labelled honestly: largest accounts include exchanges/pools).
- Signal rules: BIG_MOVE_24H, MOMENTUM_1H, VOLUME_SPIKE, NEAR_24H_HIGH/LOW,
  SINCE_LAST_CHECK (vs previous snapshot in `data/state.json`).
- Briefing output: `output/briefing.md` + `output/briefing.html`, both with
  "Data by CoinGecko API" attribution and a not-financial-advice disclaimer.
- `--loop N` monitoring mode; `--offline` mode against a captured sample so
  judges can run it with zero network.
### Pro enhancement (implemented; activates only with a runtime Pro key)
- For every token with a fired alert, TailWatch fetches the 24-hour
  `/coins/{id}/market_chart` price and reported-volume series and adds a
  **move context** block to the briefing. The block is deterministic and
  data-only: the chart window and net move, a sustained-move marker (the
  first point after which price stayed beyond 25% of the net move), the
  intraday low/high and range width, and the latest-6-hour versus
  prior-6-hour average reported volume.
- It deliberately does **not** say why a token moved in causal or news
  terms: CoinGecko chart data cannot establish a cause, so TailWatch does
  not invent one.
- With no key in the environment or `.env`, this block is skipped
  completely — no `market_chart` call is made and the free-tier briefing
  is unchanged. In offline mode it is also skipped.

### Remaining stretch ideas (not in the submission build)
- New-pool scan via CoinGecko onchain endpoints (Solana network) / megafilter.
- Delivery: post the briefing to Telegram/Discord on each loop run.
- WebSocket streaming prices (Analyst includes WebSocket) for near-real-time alerts.

## Architecture
```
config/watchlist.json ──► src/main.py (agent loop / one-shot)
                            ├─ src/coingecko.py   CoinGecko REST (public | demo | pro via env/.env)
                            ├─ src/solana_rpc.py  Solana mainnet JSON-RPC (supply, largest accounts)
                            ├─ src/signals.py     deterministic rules, fully testable offline
                            ├─ src/move_context.py Pro market_chart calculations (onset, range, volume)
                            └─ src/briefing.py    Markdown + HTML rendering, attribution built in
data/state.json           previous snapshot for SINCE_LAST_CHECK
output/                   briefing.md / briefing.html
```
Python 3 standard library only — a judge can run it from the README with no
install step beyond Python itself.

## Data used
- CoinGecko: `GET /coins/markets` (core for every run) and, only when a
  Pro/Analyst key is present at runtime and a signal has fired,
  `GET /coins/{id}/market_chart?days=1` for move context.
- Solana: mainnet JSON-RPC `getTokenSupply`, `getTokenLargestAccounts`
  (network activity and holder state — the project's Solana layer; a wallet
  connect is deliberately NOT required to read a briefing).

## Demo recording shot list (exactly 3:00 maximum)

### Before pressing record (not timed)
- Open a terminal in the repository root. Make the window at least 120
  columns wide and increase the font until commands are readable.
- Have `config/watchlist.json`, `output/briefing.html`, and this shot list
  ready in separate tabs/windows.
- If recording the Pro path, configure `COINGECKO_API_KEY` in the shell or
  `.env` **before** recording. Never open `.env`, echo the key, or show a
  CoinGecko dashboard page containing it.
- Network fallback: if the live run stalls, cut to the already-tested
  offline command in Shot 2 and say "offline sample mode" on camera; do not
  restart the recording from zero.

| Time | Screen | Exact action / command or click | Narration line |
|---|---|---|---|
| 0:00–0:18 | Terminal, repository root | Type nothing yet. Keep the repository prompt visible. | "Solana's long tail moves while you sleep. A table tells you the price; it doesn't tell you what changed, by how much, or where the number came from." |
| 0:18–0:35 | Editor | Open `config/watchlist.json`. Highlight one token row and the `thresholds` block. | "TailWatch monitors a configurable watchlist. These are the tokens, and these transparent thresholds decide when the agent speaks." |
| 0:35–0:58 | Terminal | Run `python3 -m src.main --once`. Wait for the line ending `-> output/briefing.md`. Fallback only if needed: `python3 -m src.main --once --offline`. | "One command runs the agent. It fetches the whole watchlist from CoinGecko, checks Solana mainnet, applies the rules, and writes the briefing." |
| 0:58–1:28 | Browser | Open `output/briefing.html`. Click **Alerts & move context**. Point to one fired rule, then to its rule detail. | "Every alert names the rule and the values that fired it. Nothing here is a black-box score, and every figure traces back to the CoinGecko response." |
| 1:28–1:52 | Browser | Stay on the same alert. If a **Move context** block is visible, point to the sustained-move marker, range, and volume-trend lines in that order. If recording keyless, skip directly to the watchlist table. | "With an Analyst key, the same alert gains chart context: when the move became sustained, how wide the range was, and how reported volume changed. It describes the move; it does not invent a cause." |
| 1:52–2:14 | Browser | Scroll to **Watchlist**. Point across one row: price, 1h, 24h, 7d, volume, market cap. | "The full watchlist stays in the briefing, including the quiet tokens. A run with no alert is still a report: the agent checked, and no rule fired." |
| 2:14–2:38 | Browser, then terminal | Scroll to the onchain section in `output/briefing.md` or the HTML footer area. Then switch to the terminal, run `python3 -m src.main --loop 900`, wait for the first run line, and press **Ctrl+C**. | "TailWatch also reads Solana mainnet activity directly. Largest-account data is labelled carefully because exchanges and pools are not whales. And this is a monitor, not a one-off script: loop mode compares each run with the previous snapshot." |
| 2:38–3:00 | Browser | Return to the top of `output/briefing.html`. Point to the briefing title, one alert, and the footer. End on the footer. | "TailWatch is a research agent for people who cannot watch thousands of tokens all day. It reports only what the data supports. Data by CoinGecko API." |

**Timing check:** 18 + 17 + 23 + 30 + 24 + 22 + 24 + 22 seconds = **180
seconds**. If any live call runs long, shorten Shot 6 first; do not cut
the attribution line in Shot 8.

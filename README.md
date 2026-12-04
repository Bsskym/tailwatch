# TailWatch — a Solana token research agent

TailWatch watches a configurable list of Solana tokens so a researcher
doesn't have to. On every run it pulls live market data from the CoinGecko
API, reads holder concentration straight from Solana mainnet, applies
transparent signal rules, compares against its previous snapshot, and writes
a short briefing in which **every number is traceable to the data behind
it**. No invented figures, no black box.

Built for the **Long Tail hackathon** (CoinGecko API × Superteam, AI Agents
track), 1–15 December 2026. This is a new project, built from scratch during
the hackathon window.

## What was built after 1 December

Everything in this repository was built after 1 December 2026 for this
hackathon: the watchlist agent, CoinGecko and Solana clients, deterministic
signal rules, Markdown/HTML briefing renderer, offline sample mode, Pro
`market_chart` move context, tests, screenshots, and demo script. No part of
TailWatch is a pre-hackathon project with a new label.

## Quick start

Requires Python 3.10+. No dependencies — standard library only.

```bash
git clone <this repo> && cd long-tail-hackathon

# 1) Offline demo (captured sample data, no network, no key):
python3 -m src.main --once --offline
cat output/briefing.md

# 2) Live run on CoinGecko's free public API (no key needed):
python3 -m src.main --once

# 3) Monitoring mode — repeat every 15 minutes:
python3 -m src.main --loop 900
```

Edit `config/watchlist.json` to change the tokens and alert thresholds.

## Using the Analyst API key (optional, higher limits)

The agent runs keyless on the public tier. With a CoinGecko API key it
automatically uses it — copy `.env.example` to `.env`:

```
COINGECKO_API_KEY=<your key>     # never commit this file; .env is git-ignored
COINGECKO_API_TIER=pro           # hackathon Analyst keys are Pro keys
```

The application loads `.env` itself at runtime (values already exported in
the shell take precedence), or you can export the variables instead. Demo
keys use `COINGECKO_API_TIER=demo`; a non-demo key is treated as Pro. The
key is only read from the runtime environment — it is never written into
code, briefings, screenshots, or logs by TailWatch.

When a Pro key is present, every fired alert also triggers one
`market_chart` request and gains the move-context block described below.
When no key is present, TailWatch makes **no** `market_chart` request and
the briefing is exactly the free-tier briefing.

## How CoinGecko API is used

CoinGecko data is the core of the product — it drives every signal and every
line of the briefing:

- `GET /coins/markets` — one call per run for the whole watchlist: price,
  1h/24h/7d % change, 24h volume, market cap, 24h high/low. These fields feed
  the BIG_MOVE_24H, MOMENTUM_1H, VOLUME_SPIKE and NEAR_24H_HIGH/LOW rules.
- `GET /coins/{id}/market_chart?days=1` — **Pro/Analyst only, and only for
  a token whose signal fired.** TailWatch computes a deterministic move
  context from the returned price and reported-volume series: chart window
  and net move; a sustained-move marker (the first point after which price
  stayed beyond 25% of the net move); intraday low/high, their times, and
  range width; and average reported volume in the latest six hours versus
  the prior six hours. This describes the shape of the move. It does not
  claim a news cause, because chart data cannot establish one.

Data by CoinGecko API — attribution appears in every generated briefing,
per the CoinGecko attribution guide.

## How Solana is used

- Solana mainnet JSON-RPC for each watchlist mint: `getSignaturesForAddress`
  (recent onchain activity: transaction count, window, failed share),
  `getTokenSupply` and `getTokenLargestAccounts` (live total supply and the
  share held by the top-10 largest token accounts — the briefing's
  holder-concentration section; largest accounts include exchange, pool and
  program accounts, and the briefing says so). Note: the shared public
  endpoint per-method-throttles `getTokenLargestAccounts` from some IPs, so
  that one enrichment is best-effort there and reliable via your own
  `SOLANA_RPC_URL`.
- Set `SOLANA_RPC_URL` in `.env` to use your own endpoint; the default is
  the public mainnet endpoint, which rate-limits bursts (the agent retries
  with backoff and degrades gracefully — a failed enrichment never kills
  the briefing).

## Repo structure

```
config/watchlist.json   tokens (CoinGecko id + Solana mint) and thresholds
src/coingecko.py        CoinGecko REST client (public / demo / pro)
src/solana_rpc.py       Solana mainnet RPC enrichment
src/signals.py          deterministic signal rules
src/move_context.py     Pro market_chart onset/range/volume calculations
src/briefing.py         Markdown + HTML briefing rendering
src/main.py             agent entry point (--once / --loop / --offline)
tests/                  offline unit tests for move context and the Pro gate
docs/assets/            README screenshots in this section
sample/                 captured API response for the offline demo
data/                   previous-snapshot state (git-ignored)
output/                 generated briefings (git-ignored)
SPEC.md                 product spec and timed demo shot list
USER_CHECKLIST.md       entrant's account/key checklist
```

## Screenshots

Stills from the verified keyless live run on 4 December 2026. They are
clean static renders of the actual terminal result and briefing data, so
the numbers remain readable in the README.

### Terminal — one live free-tier run

![TailWatch terminal run](docs/assets/terminal-run.png)

### Briefing — fired alerts and watchlist snapshot

![TailWatch briefing alerts](docs/assets/briefing-alerts.png)

### Briefing data — CoinGecko watchlist and Solana mainnet activity

![TailWatch watchlist and onchain tables](docs/assets/briefing-onchain.png)

In a Pro-key run, the alert area additionally shows the data-only
**Move context** block (sustained-move marker, intraday range, and
reported-volume trend) for each fired signal.

## Tests

```bash
python3 -m py_compile src/*.py tests/*.py
python3 -m unittest discover -s tests -v
python3 -m src.main --once --offline   # deterministic sample-data run
python3 -m src.main --once             # live public-tier run (no key required)
```

The unit tests cover the move-context mathematics and prove that the Pro
feature is gated: no runtime key means no Pro context and no chart call in
the agent flow.

## TODO — mapped to the 15 Dec 23:59 UTC deadline

- [x] 4 Dec — scaffold: CoinGecko fetch, signals, Solana enrichment, briefing output (runs keyless)
- [x] 4 Dec — entrant accounts and Analyst-key claim completed outside the repo; the key itself stays with the entrant and is supplied only at runtime
- [x] 4 Dec — Pro move context implemented (`market_chart`, onset/range/volume), gated by the runtime key and covered by unit tests; live Pro verification still requires the entrant's runtime key
- [x] 4 Dec — screenshots added to README; HTML briefing shows alert details and optional move context
- [ ] Before recording — run one live Pro pass with the entrant's key in the local shell/`.env` and confirm the Move context block appears; never commit `.env`
- [ ] 14 Dec — create/push the public GitHub repository (agent cannot push without the entrant's GitHub credentials)
- [ ] 14 Dec — record demo video (≤ 3 min, timed shot list in SPEC.md)
- [ ] Before submission — bind the entrant's Solana wallet in Superteam Earn if the submission/payout flow requires it (wallet action is the entrant's)
- [ ] 15 Dec — entrant submits on Superteam Earn well before 23:59 UTC; agent supplies the final repo/demo details for the form

## Disclaimer

TailWatch produces research output only. It is not financial advice.

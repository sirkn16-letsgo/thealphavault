# Bots

Each strategy is its own Docker image. They share a common `bot-template/` base
(the `Bot` ABC + Polymarket adapter) but ship as standalone containers so a
buggy strategy can't take down others.

## Layout

```
bots/
├── bot-template/           shared base — Bot ABC, MarketAdapter, FastAPI factory
│   ├── bot.py
│   ├── polymarket_adapter.py
│   └── requirements.txt
├── strategy-1-momentum/
├── strategy-2-mean-revert/
└── strategy-3-volatility/
```

Each strategy folder contains:
- `strategy.py` — subclasses `Bot`, implements `decide_trades`
- `Dockerfile` — copies the template files + this strategy file

## Build context

The Dockerfiles assume the build context is `bots/` (the parent directory),
not the strategy folder itself. This is set in `docker-compose.yml`:

```yaml
build:
  context: ./bots
  dockerfile: strategy-1-momentum/Dockerfile
```

This lets each Dockerfile do `COPY bot-template/bot.py ./` cleanly without
duplicating the base files into every strategy.

## Modes

- `BOT_MODE=paper` (default) — synthetic markets, simulated fills, no creds needed
- `BOT_MODE=live` — uses `py-clob-client` against real Polymarket (uncomment the
  pin in `bot-template/requirements.txt`, set `POLYMARKET_API_KEY/SECRET/PASSPHRASE`)

The `LivePolymarketAdapter` is scaffolded but raises `NotImplementedError` on
`list_markets`/`place_trade` until the real API integration is filled in.

## Endpoints (each bot exposes on port 8080)

- `GET /health` — liveness, tick count, last tick timestamp, error count
- `GET /positions` — open positions

The platform's Celery health-check pings these every 30 seconds.

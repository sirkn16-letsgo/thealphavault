# Prediction Strategy Marketplace — MVP

A non-custodial marketplace where quant developers run dockerized trading bots on prediction markets (Polymarket for MVP), and investors deposit USDC into ERC-4626 vaults to allocate capital to those strategies.

## MVP scope

- **Polymarket only** (Kalshi in Phase 2)
- **3 hardcoded skeleton strategies** (no external uploads yet)
- **Polygon Amoy testnet** deployment
- **Paper trading** by default — bots simulate fills against live order books

## Stack

- Frontend: Next.js 14 (App Router), TypeScript, Tailwind, wagmi + viem + RainbowKit, Zustand, Recharts
- Backend: FastAPI (Python 3.11), SQLAlchemy async, Celery + Redis, PostgreSQL + TimescaleDB
- Contracts: Solidity, Foundry, OpenZeppelin (ERC-4626, AccessControl), Polygon
- Bots: Docker, Python, `py-clob-client`

## Local dev

1. `cp .env.example .env` and fill in values
2. `docker compose up --build`
3. Frontend: http://localhost:3000 — Backend: http://localhost:8000/docs

## Repo layout

```
frontend/    Next.js app (marketplace UI)
backend/     FastAPI app (REST + WebSocket + Celery)
contracts/   Foundry project (StrategyVault, VaultFactory)
bots/        Dockerized strategy containers
```

## Build status

- [x] Step 1: Smart contracts
- [x] Step 2: Database schema
- [x] Step 3: Backend API
- [x] Step 4: Bot infrastructure
- [x] Step 5: Frontend

## Running migrations

```bash
docker compose up -d postgres redis
docker compose run --rm backend alembic upgrade head
```

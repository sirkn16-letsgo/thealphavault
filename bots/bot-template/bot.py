"""
Bot template — strategies subclass `Bot` and override `decide_trades`.

The template handles:
  - FastAPI app with /health, /status, /positions
  - Background poll loop calling decide_trades(market_state)
  - Paper/live mode switch via BOT_MODE env var
  - Structured JSON logging to stdout (captured by Docker)

Each strategy is its own Docker image. The platform injects credentials at startup:
  PRIVATE_KEY, WALLET_ADDRESS, RPC_URL, STRATEGY_ID, BOT_MODE
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from fastapi import FastAPI


# ============================================================
# Structured logging
# ============================================================

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if hasattr(record, "extra_data"):
            payload.update(record.extra_data)
        return json.dumps(payload)


def _configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


# ============================================================
# Domain types
# ============================================================

class TradeSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class MarketState:
    market_id: str
    market_name: str
    yes_price: Decimal       # implied probability of YES, 0..1
    no_price: Decimal
    bid: Decimal
    ask: Decimal
    spread: Decimal
    volume_24h: Decimal
    price_history: list[Decimal] = field(default_factory=list)  # most recent first


@dataclass(frozen=True)
class TradeIntent:
    """What the strategy decided to do — the adapter handles the actual placement."""
    market_id: str
    market_name: str
    side: TradeSide
    size: Decimal      # in USDC notional
    limit_price: Decimal | None = None  # None = market order


@dataclass
class Position:
    market_id: str
    market_name: str
    side: TradeSide
    size: Decimal
    entry_price: Decimal
    opened_at: datetime
    realized_pnl: Decimal = Decimal(0)


# ============================================================
# Adapter protocol — paper or live both implement this
# ============================================================

class MarketAdapter(ABC):
    @abstractmethod
    async def list_markets(self, limit: int = 20) -> list[MarketState]: ...

    @abstractmethod
    async def get_market(self, market_id: str) -> MarketState | None: ...

    @abstractmethod
    async def place_trade(self, intent: TradeIntent) -> dict: ...

    @abstractmethod
    async def get_positions(self) -> list[Position]: ...


# ============================================================
# Bot base class
# ============================================================

class Bot(ABC):
    """Subclass and override decide_trades. The template wires up everything else."""

    POLL_INTERVAL_SECONDS = 60

    def __init__(self) -> None:
        self.strategy_id: str = os.getenv("STRATEGY_ID", "unknown")
        self.mode: str = os.getenv("BOT_MODE", "paper")
        self.wallet_address: str = os.getenv("WALLET_ADDRESS", "")
        self.private_key: str = os.getenv("PRIVATE_KEY", "")
        self.log = logging.getLogger(f"bot.{self.strategy_id}")
        self.adapter: MarketAdapter = self._build_adapter()
        self._running = False
        self._last_tick: datetime | None = None
        self._tick_count = 0
        self._error_count = 0

    def _build_adapter(self) -> MarketAdapter:
        # Lazy import to avoid pulling py-clob-client when running paper-only
        if self.mode == "live":
            from polymarket_adapter import LivePolymarketAdapter
            return LivePolymarketAdapter(
                private_key=self.private_key,
                wallet_address=self.wallet_address,
            )
        from polymarket_adapter import PaperPolymarketAdapter
        return PaperPolymarketAdapter()

    @abstractmethod
    async def decide_trades(self, markets: list[MarketState]) -> list[TradeIntent]:
        """Strategy logic. Return zero or more intents per poll."""

    async def _poll_once(self) -> None:
        try:
            markets = await self.adapter.list_markets(limit=20)
            intents = await self.decide_trades(markets)
            for intent in intents:
                receipt = await self.adapter.place_trade(intent)
                self.log.info(
                    "trade_placed",
                    extra={"extra_data": {
                        "strategy_id": self.strategy_id,
                        "mode": self.mode,
                        "market_id": intent.market_id,
                        "market_name": intent.market_name,
                        "side": intent.side.value,
                        "size": str(intent.size),
                        "limit_price": str(intent.limit_price) if intent.limit_price else None,
                        "receipt": receipt,
                    }},
                )
            self._tick_count += 1
            self._last_tick = datetime.now(timezone.utc)
        except Exception as e:
            self._error_count += 1
            self.log.exception("poll_error: %s", e)

    async def run_loop(self) -> None:
        self._running = True
        self.log.info(
            "bot_started",
            extra={"extra_data": {
                "strategy_id": self.strategy_id,
                "mode": self.mode,
                "poll_interval": self.POLL_INTERVAL_SECONDS,
            }},
        )
        while self._running:
            await self._poll_once()
            await asyncio.sleep(self.POLL_INTERVAL_SECONDS)

    def stop(self) -> None:
        self._running = False


# ============================================================
# FastAPI app factory — strategies use this to build their service
# ============================================================

def build_app(bot: Bot) -> FastAPI:
    _configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(bot.run_loop())
        try:
            yield
        finally:
            bot.stop()
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass

    app = FastAPI(title=f"Bot: {bot.strategy_id}", lifespan=lifespan)

    @app.get("/health")
    async def health() -> dict:
        return {
            "status": "alive",
            "strategy": bot.strategy_id,
            "mode": bot.mode,
            "tick_count": bot._tick_count,
            "error_count": bot._error_count,
            "last_tick": bot._last_tick.isoformat() if bot._last_tick else None,
        }

    @app.get("/positions")
    async def positions() -> list[dict]:
        positions = await bot.adapter.get_positions()
        return [
            {
                "market_id": p.market_id,
                "market_name": p.market_name,
                "side": p.side.value,
                "size": str(p.size),
                "entry_price": str(p.entry_price),
                "opened_at": p.opened_at.isoformat(),
                "realized_pnl": str(p.realized_pnl),
            }
            for p in positions
        ]

    return app

"""
Polymarket adapter implementations.

PaperPolymarketAdapter — synthetic markets, simulated fills. Default for MVP.
LivePolymarketAdapter   — real py-clob-client integration. Inert until creds are provided.
"""
from __future__ import annotations

import logging
import os
import random
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from bot import MarketAdapter, MarketState, Position, TradeIntent, TradeSide

log = logging.getLogger(__name__)


# ============================================================
# Paper adapter
# ============================================================

class PaperPolymarketAdapter(MarketAdapter):
    """
    Simulates a small universe of prediction markets. Prices random-walk on each fetch
    so strategies see non-stationary state. Fills happen instantly at the displayed mid.
    """

    SEED_MARKETS = [
        ("0xpaper-pres-2028", "Will the next US president be a Democrat?", Decimal("0.52")),
        ("0xpaper-btc-150k", "Will BTC hit $150K before end of year?", Decimal("0.34")),
        ("0xpaper-eth-flip", "Will ETH market cap flip BTC by 2027?", Decimal("0.08")),
        ("0xpaper-sb-champion", "Will Kansas City win Super Bowl LXII?", Decimal("0.18")),
        ("0xpaper-fed-cut", "Will Fed cut rates next meeting?", Decimal("0.62")),
        ("0xpaper-recession", "US recession declared in 2026?", Decimal("0.27")),
        ("0xpaper-ai-regulation", "Will EU pass major AI regulation in Q3?", Decimal("0.71")),
        ("0xpaper-tesla-1t", "Will Tesla market cap exceed $2T this year?", Decimal("0.14")),
    ]

    def __init__(self) -> None:
        self._prices: dict[str, Decimal] = {mid: p for mid, _, p in self.SEED_MARKETS}
        self._history: dict[str, list[Decimal]] = {mid: [p] for mid, _, p in self.SEED_MARKETS}
        self._positions: list[Position] = []
        random.seed(int(os.getenv("PAPER_SEED", "42")))

    def _step_price(self, mid: str) -> Decimal:
        """Random-walk the price within [0.01, 0.99]. Strategies should see drift."""
        p = self._prices[mid]
        delta = Decimal(str(random.gauss(0, 0.015)))
        new_p = p + delta
        if new_p < Decimal("0.01"):
            new_p = Decimal("0.01")
        if new_p > Decimal("0.99"):
            new_p = Decimal("0.99")
        self._prices[mid] = new_p
        history = self._history[mid]
        history.insert(0, new_p)
        # Keep last 50 ticks
        del history[50:]
        return new_p

    async def list_markets(self, limit: int = 20) -> list[MarketState]:
        out: list[MarketState] = []
        for mid, name, _ in self.SEED_MARKETS[:limit]:
            yes = self._step_price(mid)
            no = Decimal("1") - yes
            spread = Decimal("0.01")
            bid = max(yes - spread / 2, Decimal("0.01"))
            ask = min(yes + spread / 2, Decimal("0.99"))
            out.append(
                MarketState(
                    market_id=mid,
                    market_name=name,
                    yes_price=yes,
                    no_price=no,
                    bid=bid,
                    ask=ask,
                    spread=spread,
                    volume_24h=Decimal(random.randint(10_000, 500_000)),
                    price_history=list(self._history[mid]),
                )
            )
        return out

    async def get_market(self, market_id: str) -> MarketState | None:
        all_m = await self.list_markets(limit=len(self.SEED_MARKETS))
        return next((m for m in all_m if m.market_id == market_id), None)

    async def place_trade(self, intent: TradeIntent) -> dict:
        market = await self.get_market(intent.market_id)
        if market is None:
            return {"status": "rejected", "reason": "market_not_found"}

        fill_price = intent.limit_price if intent.limit_price else market.yes_price
        receipt = {
            "status": "filled",
            "fill_price": str(fill_price),
            "size": str(intent.size),
            "tx_id": f"paper-{uuid.uuid4().hex[:16]}",
            "mode": "paper",
        }

        self._positions.append(
            Position(
                market_id=intent.market_id,
                market_name=intent.market_name,
                side=intent.side,
                size=intent.size,
                entry_price=fill_price,
                opened_at=datetime.now(timezone.utc),
            )
        )
        return receipt

    async def get_positions(self) -> list[Position]:
        return list(self._positions)


# ============================================================
# Live adapter — scaffolded but inert until creds + py-clob-client are wired
# ============================================================

class LivePolymarketAdapter(MarketAdapter):
    """
    Real Polymarket integration via py-clob-client.

    NOT FUNCTIONAL until POLYMARKET_API_KEY/SECRET/PASSPHRASE env vars are set
    AND py-clob-client is installed in the bot image.

    Kept inert so paper-mode bots don't accidentally pull this in.
    """

    def __init__(self, private_key: str, wallet_address: str) -> None:
        self.private_key = private_key
        self.wallet_address = wallet_address
        # Lazy import — only resolved when live mode is actually selected
        try:
            from py_clob_client.client import ClobClient  # type: ignore[import-not-found]
        except ImportError:
            raise RuntimeError(
                "py-clob-client not installed. Add to requirements.txt and rebuild the bot image."
            )
        api_key = os.getenv("POLYMARKET_API_KEY")
        if not api_key:
            raise RuntimeError("POLYMARKET_API_KEY not set — cannot run in live mode.")
        self.client = ClobClient(
            host=os.getenv("POLYMARKET_API_URL", "https://clob.polymarket.com"),
            key=private_key,
            chain_id=137,
        )
        log.warning("LivePolymarketAdapter initialized — will place REAL orders.")

    async def list_markets(self, limit: int = 20) -> list[MarketState]:
        # TODO: real implementation when API access is set up.
        # The shape: client.get_markets() → adapt to MarketState records.
        raise NotImplementedError("Live market listing not yet wired up.")

    async def get_market(self, market_id: str) -> MarketState | None:
        raise NotImplementedError

    async def place_trade(self, intent: TradeIntent) -> dict:
        raise NotImplementedError("Live order placement not yet wired up.")

    async def get_positions(self) -> list[Position]:
        return []

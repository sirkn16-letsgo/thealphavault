"""
Momentum strategy: buy markets where YES price has trended up over the last N ticks.

Naive MVP logic — for skeleton purposes only:
  - For each market, compare current price to price 5 ticks ago
  - If gain > 3%, buy YES with a fixed notional
  - Skip if already holding a position in that market
"""
from __future__ import annotations

import uvicorn
from decimal import Decimal

from bot import Bot, MarketState, TradeIntent, TradeSide, build_app


_TREND_LOOKBACK = 5
_TREND_THRESHOLD = Decimal("0.03")
_TRADE_SIZE_USDC = Decimal("100")


class MomentumBot(Bot):
    async def decide_trades(self, markets: list[MarketState]) -> list[TradeIntent]:
        intents: list[TradeIntent] = []
        held = {p.market_id for p in await self.adapter.get_positions()}

        for m in markets:
            if m.market_id in held:
                continue
            history = m.price_history
            if len(history) <= _TREND_LOOKBACK:
                continue
            past = history[_TREND_LOOKBACK]
            current = history[0]
            if past <= 0:
                continue
            change = (current - past) / past
            if change >= _TREND_THRESHOLD:
                intents.append(
                    TradeIntent(
                        market_id=m.market_id,
                        market_name=m.market_name,
                        side=TradeSide.BUY,
                        size=_TRADE_SIZE_USDC,
                        limit_price=m.ask,
                    )
                )
        return intents


bot = MomentumBot()
app = build_app(bot)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)

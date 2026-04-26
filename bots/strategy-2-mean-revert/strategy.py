"""
Mean-reversion strategy: buy when price drops far below recent average, sell when above.

Naive MVP logic:
  - Compute mean of last 20 ticks
  - If current price is > 5% below mean → BUY YES (expect bounce)
  - If current price is > 5% above mean AND we hold a YES position → SELL
"""
from __future__ import annotations

import uvicorn
from decimal import Decimal

from bot import Bot, MarketState, TradeIntent, TradeSide, build_app


_LOOKBACK = 20
_DEVIATION_THRESHOLD = Decimal("0.05")
_TRADE_SIZE_USDC = Decimal("100")


def _mean(prices: list[Decimal]) -> Decimal:
    if not prices:
        return Decimal(0)
    return sum(prices, Decimal(0)) / Decimal(len(prices))


class MeanRevertBot(Bot):
    async def decide_trades(self, markets: list[MarketState]) -> list[TradeIntent]:
        intents: list[TradeIntent] = []
        held = {p.market_id: p for p in await self.adapter.get_positions()}

        for m in markets:
            history = m.price_history
            if len(history) < _LOOKBACK:
                continue
            window = history[:_LOOKBACK]
            avg = _mean(window)
            if avg <= 0:
                continue
            current = history[0]
            deviation = (current - avg) / avg

            if deviation < -_DEVIATION_THRESHOLD and m.market_id not in held:
                intents.append(
                    TradeIntent(
                        market_id=m.market_id,
                        market_name=m.market_name,
                        side=TradeSide.BUY,
                        size=_TRADE_SIZE_USDC,
                        limit_price=m.ask,
                    )
                )
            elif deviation > _DEVIATION_THRESHOLD and m.market_id in held:
                intents.append(
                    TradeIntent(
                        market_id=m.market_id,
                        market_name=m.market_name,
                        side=TradeSide.SELL,
                        size=held[m.market_id].size,
                        limit_price=m.bid,
                    )
                )
        return intents


bot = MeanRevertBot()
app = build_app(bot)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)

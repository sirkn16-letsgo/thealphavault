"""
Volatility strategy: trade markets with elevated short-term volatility.

Naive MVP logic:
  - Compute rolling stdev of last 10 ticks
  - If stdev exceeds threshold AND price has just turned (last tick reverses direction
    of preceding 3-tick trend), enter a small position in the direction of the reversal
  - High-spread or low-volume markets are skipped
"""
from __future__ import annotations

import statistics
import uvicorn
from decimal import Decimal

from bot import Bot, MarketState, TradeIntent, TradeSide, build_app


_VOL_LOOKBACK = 10
_VOL_THRESHOLD = Decimal("0.02")
_MIN_VOLUME = Decimal("50000")
_MAX_SPREAD = Decimal("0.03")
_TRADE_SIZE_USDC = Decimal("75")


def _stdev(prices: list[Decimal]) -> Decimal:
    if len(prices) < 2:
        return Decimal(0)
    floats = [float(p) for p in prices]
    return Decimal(str(statistics.stdev(floats)))


class VolatilityBot(Bot):
    async def decide_trades(self, markets: list[MarketState]) -> list[TradeIntent]:
        intents: list[TradeIntent] = []
        held = {p.market_id for p in await self.adapter.get_positions()}

        for m in markets:
            if m.market_id in held:
                continue
            if m.volume_24h < _MIN_VOLUME or m.spread > _MAX_SPREAD:
                continue
            history = m.price_history
            if len(history) < _VOL_LOOKBACK:
                continue
            window = history[:_VOL_LOOKBACK]
            vol = _stdev(window)
            if vol < _VOL_THRESHOLD:
                continue

            # Detect reversal: last tick moves opposite to the prior 3-tick trend.
            if len(history) < 5:
                continue
            prior_trend = history[1] - history[4]  # 3 ticks ago vs now-1
            last_move = history[0] - history[1]
            if prior_trend == 0 or last_move == 0:
                continue

            reversal_up = prior_trend < 0 and last_move > 0
            reversal_down = prior_trend > 0 and last_move < 0
            if reversal_up:
                intents.append(
                    TradeIntent(
                        market_id=m.market_id,
                        market_name=m.market_name,
                        side=TradeSide.BUY,
                        size=_TRADE_SIZE_USDC,
                        limit_price=m.ask,
                    )
                )
            elif reversal_down:
                intents.append(
                    TradeIntent(
                        market_id=m.market_id,
                        market_name=m.market_name,
                        side=TradeSide.SELL,
                        size=_TRADE_SIZE_USDC,
                        limit_price=m.bid,
                    )
                )
        return intents


bot = VolatilityBot()
app = build_app(bot)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deposit import Deposit
from app.models.performance import PerformanceSnapshot
from app.models.strategy import MarketCategory, Platform, RiskLevel, Strategy, StrategyStatus
from app.models.vault import Vault


_ALLOWED_SORTS = {
    "total_return": Strategy.total_return,
    "sharpe_ratio": Strategy.sharpe_ratio,
    "current_aum": Strategy.current_aum,
    "created_at": Strategy.created_at,
}


async def list_strategies(
    db: AsyncSession,
    *,
    market_category: MarketCategory | None = None,
    platform: Platform | None = None,
    risk_level: RiskLevel | None = None,
    sort_by: str = "total_return",
    limit: int = 50,
    offset: int = 0,
) -> list[Strategy]:
    """List live strategies with optional filters. Always excludes pending/retired."""
    stmt = select(Strategy).where(Strategy.status.in_([StrategyStatus.LIVE, StrategyStatus.PROBATION]))
    if market_category:
        stmt = stmt.where(Strategy.market_category == market_category)
    if platform:
        stmt = stmt.where(Strategy.platform == platform)
    if risk_level:
        stmt = stmt.where(Strategy.risk_level == risk_level)

    sort_col = _ALLOWED_SORTS.get(sort_by, Strategy.total_return)
    stmt = stmt.order_by(sort_col.desc().nullslast()).limit(limit).offset(offset)

    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_strategy(db: AsyncSession, strategy_id: int) -> Strategy | None:
    result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
    return result.scalar_one_or_none()


async def get_investor_count(db: AsyncSession, strategy_id: int) -> int:
    """Count of distinct depositors for a strategy's vault."""
    stmt = (
        select(func.count(distinct(Deposit.user_id)))
        .join(Vault, Deposit.vault_id == Vault.id)
        .where(Vault.strategy_id == strategy_id)
    )
    result = await db.execute(stmt)
    return result.scalar_one() or 0


async def get_performance_series(
    db: AsyncSession,
    strategy_id: int,
    *,
    days: int = 30,
) -> list[PerformanceSnapshot]:
    """Time-series of vault value for charting. Capped at `days` of history."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    stmt = (
        select(PerformanceSnapshot)
        .where(PerformanceSnapshot.strategy_id == strategy_id)
        .where(PerformanceSnapshot.timestamp >= cutoff)
        .order_by(PerformanceSnapshot.timestamp.asc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())

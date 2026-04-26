from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.deposit import Deposit, TxStatus
from app.models.fee import Fee
from app.models.strategy import Strategy, StrategyStatus
from app.models.user import User
from app.models.vault import Vault
from app.models.withdrawal import Withdrawal


async def positions_for_wallet(db: AsyncSession, wallet_address: str) -> list[dict]:
    """
    Aggregate per-strategy positions for a wallet.

    Note: this uses DB-recorded deposits/withdrawals. For real-time accuracy we'd cross-reference
    on-chain `balanceOf`, but for MVP the DB mirror — refreshed by the chain-watching task — is fine.
    """
    wallet = wallet_address.lower()
    user_q = select(User).where(User.wallet_address == wallet)
    user = (await db.execute(user_q)).scalar_one_or_none()
    if user is None:
        return []

    # Sum confirmed deposits/withdrawals per vault
    deposits_sum = (
        select(
            Deposit.vault_id,
            func.coalesce(func.sum(Deposit.amount), 0).label("dep_total"),
            func.coalesce(func.sum(Deposit.shares_received), 0).label("shares_total"),
        )
        .where(Deposit.user_id == user.id, Deposit.status == TxStatus.CONFIRMED)
        .group_by(Deposit.vault_id)
        .subquery()
    )
    withdrawals_sum = (
        select(
            Withdrawal.vault_id,
            func.coalesce(func.sum(Withdrawal.amount_received), 0).label("wd_total"),
            func.coalesce(func.sum(Withdrawal.shares_burned), 0).label("shares_burned_total"),
        )
        .where(Withdrawal.user_id == user.id, Withdrawal.status == TxStatus.CONFIRMED)
        .group_by(Withdrawal.vault_id)
        .subquery()
    )

    stmt = (
        select(
            Vault,
            Strategy,
            deposits_sum.c.dep_total,
            deposits_sum.c.shares_total,
            withdrawals_sum.c.wd_total,
            withdrawals_sum.c.shares_burned_total,
        )
        .select_from(Vault)
        .join(Strategy, Vault.strategy_id == Strategy.id)
        .join(deposits_sum, Vault.id == deposits_sum.c.vault_id)
        .outerjoin(withdrawals_sum, Vault.id == withdrawals_sum.c.vault_id)
    )
    rows = (await db.execute(stmt)).all()

    positions: list[dict] = []
    for vault, strategy, dep_total, shares_total, wd_total, shares_burned_total in rows:
        wd_total = wd_total or Decimal(0)
        shares_burned_total = shares_burned_total or Decimal(0)
        net_deposited = Decimal(dep_total) - Decimal(wd_total)
        net_shares = Decimal(shares_total) - Decimal(shares_burned_total)
        if net_shares <= 0:
            continue  # fully exited

        # current_value attribution: user's share fraction of total vault value
        total_supply_proxy = vault.total_deposits - vault.total_withdrawals
        if total_supply_proxy > 0:
            user_value = vault.current_value * net_shares / total_supply_proxy
        else:
            user_value = net_deposited

        unrealized = user_value - net_deposited
        pct = (unrealized / net_deposited * 100) if net_deposited > 0 else Decimal(0)

        positions.append(
            {
                "strategy_id": strategy.id,
                "strategy_name": strategy.name,
                "vault_contract_address": vault.vault_contract_address,
                "shares_held": net_shares,
                "deposited_amount": net_deposited,
                "current_value": user_value,
                "unrealized_pnl": unrealized,
                "unrealized_pnl_pct": pct,
                "fees_paid": Decimal(0),  # TODO: attribute fees from Fee table proportionally
            }
        )

    return positions


async def marketplace_stats(db: AsyncSession) -> dict:
    """Aggregate marketplace-wide metrics for the landing page."""
    aum_q = select(func.coalesce(func.sum(Strategy.current_aum), 0)).where(
        Strategy.status.in_([StrategyStatus.LIVE, StrategyStatus.PROBATION])
    )
    strat_count_q = select(func.count(Strategy.id)).where(
        Strategy.status.in_([StrategyStatus.LIVE, StrategyStatus.PROBATION])
    )
    investor_count_q = select(func.count(distinct(Deposit.user_id))).where(Deposit.status == TxStatus.CONFIRMED)

    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    volume_24h_q = (
        select(func.coalesce(func.sum(Deposit.amount), 0))
        .where(Deposit.status == TxStatus.CONFIRMED, Deposit.created_at >= cutoff)
    )

    total_aum = (await db.execute(aum_q)).scalar_one() or 0
    strategy_count = (await db.execute(strat_count_q)).scalar_one() or 0
    investor_count = (await db.execute(investor_count_q)).scalar_one() or 0
    volume_24h = (await db.execute(volume_24h_q)).scalar_one() or 0

    return {
        "total_aum": Decimal(total_aum),
        "strategy_count": int(strategy_count),
        "investor_count": int(investor_count),
        "total_volume_24h": Decimal(volume_24h),
    }

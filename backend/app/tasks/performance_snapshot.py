"""Snapshot every active vault's value to performance_snapshots (TimescaleDB hypertable)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.models.performance import PerformanceSnapshot
from app.models.strategy import Strategy, StrategyStatus
from app.models.vault import Vault
from app.services.vault_service import fetch_onchain_status
from app.tasks._runner import run_async
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _snapshot_all() -> int:
    """For each LIVE/PROBATION strategy, read on-chain vault value and write a snapshot row."""
    written = 0
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        stmt = (
            select(Strategy, Vault)
            .join(Vault, Vault.strategy_id == Strategy.id)
            .where(Strategy.status.in_([StrategyStatus.LIVE, StrategyStatus.PROBATION]))
        )
        rows = (await db.execute(stmt)).all()

        for strategy, vault in rows:
            onchain = await fetch_onchain_status(vault.vault_contract_address)
            if onchain.get("current_value") is None:
                logger.warning("Skipping snapshot for %s — RPC unavailable", strategy.name)
                continue

            current_value = Decimal(onchain["current_value"])
            initial = vault.total_deposits - vault.total_withdrawals
            cumulative_return = (
                (current_value - initial) / initial * 100 if initial > 0 else Decimal(0)
            )

            hwm = Decimal(onchain["high_water_mark"]) if onchain.get("high_water_mark") else vault.high_water_mark
            drawdown = (
                (hwm - current_value) / hwm * 100 if hwm > 0 and current_value < hwm else Decimal(0)
            )

            snap = PerformanceSnapshot(
                timestamp=now,
                strategy_id=strategy.id,
                vault_value=current_value,
                cumulative_return=cumulative_return,
                drawdown_from_peak=drawdown,
            )
            db.add(snap)
            written += 1

            # Mirror to vault row for fast reads
            vault.current_value = current_value
            if onchain.get("high_water_mark"):
                vault.high_water_mark = hwm

        await db.commit()
    logger.info("Wrote %d performance snapshots", written)
    return written


@celery_app.task(name="app.tasks.performance_snapshot.snapshot_all_vaults")
def snapshot_all_vaults() -> int:
    return run_async(_snapshot_all())

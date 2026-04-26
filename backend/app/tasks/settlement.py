"""Fee settlement task — calls settleFees() on each vault that has accrued profits above HWM."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.models.fee import Fee
from app.models.strategy import Strategy, StrategyStatus
from app.models.vault import Vault
from app.services.vault_service import fetch_onchain_status
from app.tasks._runner import run_async
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


_SETTLEMENT_PERIOD = timedelta(days=1)


async def _settle_due() -> int:
    """
    Walk live vaults, find ones whose share price exceeds HWM, and queue an on-chain
    settleFees() call. For MVP we only RECORD the intent in the Fee table — the actual
    on-chain transaction submission is left for the chain-watcher service (Step 4+).

    This intentionally does not hold a private key. A signing service / multisig handles
    the actual settleFees() broadcast based on the queued Fee rows.
    """
    queued = 0
    now = datetime.now(timezone.utc)
    period_start = now - _SETTLEMENT_PERIOD

    async with AsyncSessionLocal() as db:
        stmt = (
            select(Strategy, Vault)
            .join(Vault, Vault.strategy_id == Strategy.id)
            .where(Strategy.status == StrategyStatus.LIVE)
        )
        rows = (await db.execute(stmt)).all()

        for strategy, vault in rows:
            onchain = await fetch_onchain_status(vault.vault_contract_address)
            current_value = onchain.get("current_value")
            hwm = onchain.get("high_water_mark")
            if current_value is None or hwm is None:
                continue
            if current_value <= hwm:
                continue  # no profit above HWM, nothing to settle

            gross_pnl = Decimal(current_value) - Decimal(hwm)
            # Tier-derived fee% should match what's set on-chain; we store it on Vault for audit.
            fee_pct = vault.fee_tier_pct / Decimal(100)
            creator_fee = gross_pnl * fee_pct
            platform_fee = gross_pnl * Decimal("0.05")  # mirrors PLATFORM_CUT_BPS

            fee_row = Fee(
                vault_id=vault.id,
                period_start=period_start,
                period_end=now,
                gross_pnl=gross_pnl,
                creator_fee=creator_fee,
                platform_fee=platform_fee,
            )
            db.add(fee_row)
            queued += 1
            logger.info("Queued settlement for %s: gross=%s creator=%s platform=%s",
                        strategy.name, gross_pnl, creator_fee, platform_fee)

        await db.commit()
    return queued


@celery_app.task(name="app.tasks.settlement.settle_due_vaults")
def settle_due_vaults() -> int:
    return run_async(_settle_due())

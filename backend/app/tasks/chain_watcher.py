"""
Chain watcher — polls Polygon for Deposit/Withdraw events on registered vaults
and reconciles them with pending DB rows.

Runs as a Celery beat task on a short interval. Stores last-processed block in Redis
so it picks up where it left off across restarts.

For MVP this uses polling rather than a subscription — operationally simpler and the
deposit cadence on a prediction-market vault doesn't justify a streaming subscriber.
"""
from __future__ import annotations

import logging
from decimal import Decimal

import redis.asyncio as aioredis
from eth_utils import to_checksum_address
from sqlalchemy import select, update
from web3 import Web3

from app.config import settings
from app.db.database import AsyncSessionLocal
from app.models.deposit import Deposit, TxStatus
from app.models.vault import Vault
from app.models.withdrawal import Withdrawal
from app.tasks._runner import run_async
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


_LAST_BLOCK_KEY = "chain_watcher:last_block"
_BLOCK_LOOKBACK = 50  # how far back to scan if no checkpoint exists


# ERC-4626 standard event signatures
_DEPOSIT_EVENT_ABI = {
    "anonymous": False,
    "inputs": [
        {"indexed": True, "name": "sender", "type": "address"},
        {"indexed": True, "name": "owner", "type": "address"},
        {"indexed": False, "name": "assets", "type": "uint256"},
        {"indexed": False, "name": "shares", "type": "uint256"},
    ],
    "name": "Deposit",
    "type": "event",
}
_WITHDRAW_EVENT_ABI = {
    "anonymous": False,
    "inputs": [
        {"indexed": True, "name": "sender", "type": "address"},
        {"indexed": True, "name": "receiver", "type": "address"},
        {"indexed": True, "name": "owner", "type": "address"},
        {"indexed": False, "name": "assets", "type": "uint256"},
        {"indexed": False, "name": "shares", "type": "uint256"},
    ],
    "name": "Withdraw",
    "type": "event",
}


async def _scan() -> dict:
    """Single pass: scan from last checkpoint to latest block. Returns counters for logging."""
    redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    w3 = Web3(Web3.HTTPProvider(settings.POLYGON_RPC_URL))

    if not w3.is_connected():
        logger.warning("Chain RPC not reachable; skipping scan")
        await redis.aclose()
        return {"deposits": 0, "withdrawals": 0, "skipped": True}

    latest = w3.eth.block_number
    last_str = await redis.get(_LAST_BLOCK_KEY)
    from_block = int(last_str) + 1 if last_str else max(latest - _BLOCK_LOOKBACK, 0)
    if from_block > latest:
        await redis.aclose()
        return {"deposits": 0, "withdrawals": 0, "from_block": from_block, "to_block": latest}

    # Pull all known vault addresses
    async with AsyncSessionLocal() as db:
        vaults = (await db.execute(select(Vault))).scalars().all()
        if not vaults:
            await redis.set(_LAST_BLOCK_KEY, latest)
            await redis.aclose()
            return {"deposits": 0, "withdrawals": 0, "no_vaults": True}

        vault_addrs = [to_checksum_address(v.vault_contract_address) for v in vaults]
        vault_by_addr = {to_checksum_address(v.vault_contract_address): v for v in vaults}

        # Build event signatures (topic[0] hashes)
        contract = w3.eth.contract(abi=[_DEPOSIT_EVENT_ABI, _WITHDRAW_EVENT_ABI])
        deposit_topic = contract.events.Deposit.build_filter().topics[0]
        withdraw_topic = contract.events.Withdraw.build_filter().topics[0]

        # web3.py's eth_getLogs accepts a list of addresses + a list of topics
        try:
            logs = w3.eth.get_logs({
                "fromBlock": from_block,
                "toBlock": latest,
                "address": vault_addrs,
                "topics": [[deposit_topic, withdraw_topic]],
            })
        except Exception as e:
            logger.exception("get_logs failed: %s", e)
            await redis.aclose()
            return {"deposits": 0, "withdrawals": 0, "error": str(e)}

        deposit_count = 0
        withdraw_count = 0

        for raw in logs:
            vault = vault_by_addr.get(to_checksum_address(raw["address"]))
            if vault is None:
                continue
            tx_hash = raw["transactionHash"].hex()
            topic0 = raw["topics"][0].hex()
            try:
                if topic0 == deposit_topic.hex():
                    decoded = contract.events.Deposit().process_log(raw)
                    assets = Decimal(decoded["args"]["assets"])
                    shares = Decimal(decoded["args"]["shares"])
                    owner = decoded["args"]["owner"].lower()
                    deposit_count += await _reconcile_deposit(db, vault, owner, assets, shares, tx_hash)
                elif topic0 == withdraw_topic.hex():
                    decoded = contract.events.Withdraw().process_log(raw)
                    assets = Decimal(decoded["args"]["assets"])
                    shares = Decimal(decoded["args"]["shares"])
                    owner = decoded["args"]["owner"].lower()
                    withdraw_count += await _reconcile_withdraw(db, vault, owner, assets, shares, tx_hash)
            except Exception as e:
                logger.exception("Error decoding log: %s", e)

        await db.commit()

    await redis.set(_LAST_BLOCK_KEY, latest)
    await redis.aclose()
    return {
        "deposits": deposit_count,
        "withdrawals": withdraw_count,
        "from_block": from_block,
        "to_block": latest,
    }


async def _reconcile_deposit(db, vault: Vault, owner: str, assets: Decimal, shares: Decimal, tx_hash: str) -> int:
    """Match a chain-confirmed Deposit event to a pending DB row. Idempotent on tx_hash."""
    # Skip if already reconciled
    existing = (await db.execute(select(Deposit).where(Deposit.tx_hash == tx_hash))).scalar_one_or_none()
    if existing is not None and existing.status == TxStatus.CONFIRMED:
        return 0

    # Find oldest pending row for this owner+vault and finalize it
    from app.models.user import User
    user = (await db.execute(select(User).where(User.wallet_address == owner))).scalar_one_or_none()
    if user is None:
        return 0

    pending = (await db.execute(
        select(Deposit)
        .where(Deposit.user_id == user.id)
        .where(Deposit.vault_id == vault.id)
        .where(Deposit.status == TxStatus.PENDING)
        .order_by(Deposit.created_at.asc())
        .limit(1)
    )).scalar_one_or_none()

    if pending is None:
        # Out-of-band deposit (user called the contract directly without hitting our API).
        # Insert a confirmed row so accounting stays correct.
        pending = Deposit(
            user_id=user.id,
            vault_id=vault.id,
            amount=assets,
            shares_received=shares,
        )
        db.add(pending)

    pending.amount = assets
    pending.shares_received = shares
    pending.tx_hash = tx_hash
    pending.status = TxStatus.CONFIRMED

    # Mirror to vault totals
    await db.execute(
        update(Vault)
        .where(Vault.id == vault.id)
        .values(total_deposits=Vault.total_deposits + assets)
    )
    return 1


async def _reconcile_withdraw(db, vault: Vault, owner: str, assets: Decimal, shares: Decimal, tx_hash: str) -> int:
    existing = (await db.execute(select(Withdrawal).where(Withdrawal.tx_hash == tx_hash))).scalar_one_or_none()
    if existing is not None and existing.status == TxStatus.CONFIRMED:
        return 0

    from app.models.user import User
    user = (await db.execute(select(User).where(User.wallet_address == owner))).scalar_one_or_none()
    if user is None:
        return 0

    pending = (await db.execute(
        select(Withdrawal)
        .where(Withdrawal.user_id == user.id)
        .where(Withdrawal.vault_id == vault.id)
        .where(Withdrawal.status == TxStatus.PENDING)
        .order_by(Withdrawal.created_at.asc())
        .limit(1)
    )).scalar_one_or_none()

    if pending is None:
        pending = Withdrawal(
            user_id=user.id,
            vault_id=vault.id,
            shares_burned=shares,
            amount_received=assets,
        )
        db.add(pending)

    pending.shares_burned = shares
    pending.amount_received = assets
    pending.tx_hash = tx_hash
    pending.status = TxStatus.CONFIRMED

    await db.execute(
        update(Vault)
        .where(Vault.id == vault.id)
        .values(total_withdrawals=Vault.total_withdrawals + assets)
    )
    return 1


@celery_app.task(name="app.tasks.chain_watcher.scan_chain")
def scan_chain() -> dict:
    return run_async(_scan())

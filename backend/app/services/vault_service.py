"""Vault service — prepares unsigned transactions for users to sign client-side."""
from __future__ import annotations

from decimal import Decimal

from eth_utils import to_checksum_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from web3 import Web3

from app.config import settings
from app.models.deposit import Deposit, TxStatus
from app.models.strategy import Strategy
from app.models.vault import Vault
from app.models.withdrawal import Withdrawal


# Minimal ERC-4626 + ERC-20 ABI fragments — only what we need for tx encoding.
_VAULT_ABI = [
    {
        "name": "deposit",
        "type": "function",
        "stateMutability": "nonpayable",
        "inputs": [
            {"name": "assets", "type": "uint256"},
            {"name": "receiver", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "redeem",
        "type": "function",
        "stateMutability": "nonpayable",
        "inputs": [
            {"name": "shares", "type": "uint256"},
            {"name": "receiver", "type": "address"},
            {"name": "owner", "type": "address"},
        ],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "totalAssets",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "account", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "highWaterMark",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "tradingHalted",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "bool"}],
    },
    {
        "name": "paused",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "bool"}],
    },
    {
        "name": "isWithdrawalWindowOpen",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "bool"}],
    },
]


_w3: Web3 | None = None


def _web3() -> Web3:
    """Lazily initialize a Web3 client. Network calls are made only when explicitly invoked."""
    global _w3
    if _w3 is None:
        _w3 = Web3(Web3.HTTPProvider(settings.POLYGON_RPC_URL))
    return _w3


async def get_vault_by_id(db: AsyncSession, vault_id: int) -> Vault | None:
    result = await db.execute(select(Vault).where(Vault.id == vault_id))
    return result.scalar_one_or_none()


async def get_vault_with_strategy(db: AsyncSession, vault_id: int) -> tuple[Vault, Strategy] | None:
    stmt = select(Vault, Strategy).join(Strategy, Vault.strategy_id == Strategy.id).where(Vault.id == vault_id)
    result = await db.execute(stmt)
    row = result.first()
    return (row[0], row[1]) if row else None


def encode_deposit_tx(vault_address: str, assets: int, receiver: str) -> dict:
    """Returns an unsigned tx blob the frontend can sign. `assets` is in raw token units."""
    contract = _web3().eth.contract(address=to_checksum_address(vault_address), abi=_VAULT_ABI)
    data = contract.encode_abi("deposit", args=[assets, to_checksum_address(receiver)])
    return {
        "to": vault_address.lower(),
        "data": data,
        "value": "0x0",
        "chain_id": settings.POLYGON_CHAIN_ID,
    }


def encode_redeem_tx(vault_address: str, shares: int, owner_and_receiver: str) -> dict:
    contract = _web3().eth.contract(address=to_checksum_address(vault_address), abi=_VAULT_ABI)
    receiver = to_checksum_address(owner_and_receiver)
    data = contract.encode_abi("redeem", args=[shares, receiver, receiver])
    return {
        "to": vault_address.lower(),
        "data": data,
        "value": "0x0",
        "chain_id": settings.POLYGON_CHAIN_ID,
    }


async def fetch_onchain_status(vault_address: str) -> dict:
    """
    Pull live state from chain. Returns sane defaults if RPC is unreachable —
    we don't want a flaky RPC to break the whole API. The fallback is "treat as open"
    because the on-chain transaction will revert anyway if the user tries an invalid action.
    """
    try:
        w3 = _web3()
        contract = w3.eth.contract(address=to_checksum_address(vault_address), abi=_VAULT_ABI)
        return {
            "current_value": contract.functions.totalAssets().call(),
            "high_water_mark": contract.functions.highWaterMark().call(),
            "is_paused": contract.functions.paused().call(),
            "is_trading_halted": contract.functions.tradingHalted().call(),
            "is_withdrawal_window_open": contract.functions.isWithdrawalWindowOpen().call(),
        }
    except Exception:
        return {
            "current_value": None,
            "high_water_mark": None,
            "is_paused": False,
            "is_trading_halted": False,
            "is_withdrawal_window_open": True,
        }


async def record_pending_deposit(
    db: AsyncSession,
    *,
    user_id: int,
    vault_id: int,
    amount: Decimal,
    expected_shares: Decimal,
) -> Deposit:
    """
    Insert a pending deposit row. The tx_hash is filled in later by the frontend
    via /api/vaults/{id}/confirm-tx, and finalized by a chain-watching task.
    """
    deposit = Deposit(
        user_id=user_id,
        vault_id=vault_id,
        amount=amount,
        shares_received=expected_shares,
        status=TxStatus.PENDING,
    )
    db.add(deposit)
    await db.commit()
    await db.refresh(deposit)
    return deposit


async def record_pending_withdrawal(
    db: AsyncSession,
    *,
    user_id: int,
    vault_id: int,
    shares: Decimal,
    expected_amount: Decimal,
) -> Withdrawal:
    w = Withdrawal(
        user_id=user_id,
        vault_id=vault_id,
        shares_burned=shares,
        amount_received=expected_amount,
        status=TxStatus.PENDING,
    )
    db.add(w)
    await db.commit()
    await db.refresh(w)
    return w

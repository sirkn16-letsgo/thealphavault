from decimal import Decimal

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.vault import DepositRequest, UnsignedTx, VaultStatus, WithdrawRequest
from app.services import vault_service

router = APIRouter()


@router.get("/{vault_id}/status", response_model=VaultStatus)
async def get_status(vault_id: int, db: DbSession) -> VaultStatus:
    pair = await vault_service.get_vault_with_strategy(db, vault_id)
    if pair is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault not found")
    vault, _strategy = pair

    onchain = await vault_service.fetch_onchain_status(vault.vault_contract_address)

    return VaultStatus(
        vault_id=vault.id,
        strategy_id=vault.strategy_id,
        vault_contract_address=vault.vault_contract_address,
        current_value=Decimal(onchain["current_value"]) if onchain.get("current_value") is not None else vault.current_value,
        high_water_mark=Decimal(onchain["high_water_mark"]) if onchain.get("high_water_mark") is not None else vault.high_water_mark,
        total_deposits=vault.total_deposits,
        total_withdrawals=vault.total_withdrawals,
        fee_tier_pct=vault.fee_tier_pct,
        is_paused=onchain["is_paused"],
        is_trading_halted=onchain["is_trading_halted"],
        is_withdrawal_window_open=onchain["is_withdrawal_window_open"],
    )


@router.post("/{vault_id}/deposit", response_model=UnsignedTx)
async def prepare_deposit(
    vault_id: int,
    payload: DepositRequest,
    db: DbSession,
    user: CurrentUser,
) -> UnsignedTx:
    vault = await vault_service.get_vault_by_id(db, vault_id)
    if vault is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault not found")

    # Encode and return — frontend signs and broadcasts.
    # The naive expected-shares estimate is amount / share_price; we'll refine post-confirm.
    expected_shares = payload.amount  # 1:1 placeholder; real value comes from on-chain receipt
    await vault_service.record_pending_deposit(
        db,
        user_id=user.id,
        vault_id=vault.id,
        amount=payload.amount,
        expected_shares=expected_shares,
    )

    tx = vault_service.encode_deposit_tx(vault.vault_contract_address, int(payload.amount), user.wallet_address)
    return UnsignedTx(**tx)


@router.post("/{vault_id}/withdraw", response_model=UnsignedTx)
async def prepare_withdraw(
    vault_id: int,
    payload: WithdrawRequest,
    db: DbSession,
    user: CurrentUser,
) -> UnsignedTx:
    vault = await vault_service.get_vault_by_id(db, vault_id)
    if vault is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vault not found")

    expected_amount = payload.shares  # placeholder; real value comes from receipt
    await vault_service.record_pending_withdrawal(
        db,
        user_id=user.id,
        vault_id=vault.id,
        shares=payload.shares,
        expected_amount=expected_amount,
    )

    tx = vault_service.encode_redeem_tx(vault.vault_contract_address, int(payload.shares), user.wallet_address)
    return UnsignedTx(**tx)

from decimal import Decimal

from pydantic import Field

from app.models.deposit import TxStatus
from app.schemas.common import EthAddress, ORMModel, TxHash


class VaultStatus(ORMModel):
    """Current on-chain + DB-mirrored vault state."""
    vault_id: int
    strategy_id: int
    vault_contract_address: EthAddress
    current_value: Decimal
    high_water_mark: Decimal
    total_deposits: Decimal
    total_withdrawals: Decimal
    fee_tier_pct: Decimal
    is_paused: bool = False
    is_trading_halted: bool = False
    is_withdrawal_window_open: bool = True


class DepositRequest(ORMModel):
    amount: Decimal = Field(gt=0, description="USDC amount in token units (6-decimal raw, e.g. 100000000 = 100 USDC)")


class WithdrawRequest(ORMModel):
    shares: Decimal = Field(gt=0, description="Vault shares to redeem (18-decimal raw)")


class UnsignedTx(ORMModel):
    """Unsigned tx blob for the frontend to sign with the user's wallet."""
    to: EthAddress
    data: str  # hex-encoded calldata
    value: str = "0"  # hex-encoded wei
    chain_id: int


class TxConfirmation(ORMModel):
    tx_hash: TxHash
    status: TxStatus

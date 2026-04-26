from datetime import datetime
from decimal import Decimal

from app.schemas.common import EthAddress, ORMModel


class PortfolioPosition(ORMModel):
    strategy_id: int
    strategy_name: str
    vault_contract_address: EthAddress
    shares_held: Decimal
    deposited_amount: Decimal
    current_value: Decimal
    unrealized_pnl: Decimal
    unrealized_pnl_pct: Decimal
    fees_paid: Decimal


class PortfolioSummary(ORMModel):
    wallet_address: EthAddress
    total_deposited: Decimal
    total_current_value: Decimal
    total_unrealized_pnl: Decimal
    total_unrealized_pnl_pct: Decimal
    positions: list[PortfolioPosition]


class PortfolioHistoryPoint(ORMModel):
    timestamp: datetime
    total_value: Decimal
    cumulative_return: Decimal


class MarketplaceStats(ORMModel):
    total_aum: Decimal
    strategy_count: int
    investor_count: int
    total_volume_24h: Decimal

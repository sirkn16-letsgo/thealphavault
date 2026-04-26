"""Import all models so Alembic autogenerate sees them."""
from app.models.user import User
from app.models.strategy import Strategy, StrategyStatus, MarketCategory, Platform, RiskLevel
from app.models.vault import Vault
from app.models.deposit import Deposit, TxStatus
from app.models.withdrawal import Withdrawal
from app.models.trade import Trade, TradeSide
from app.models.performance import PerformanceSnapshot
from app.models.fee import Fee

__all__ = [
    "User",
    "Strategy",
    "StrategyStatus",
    "MarketCategory",
    "Platform",
    "RiskLevel",
    "Vault",
    "Deposit",
    "TxStatus",
    "Withdrawal",
    "Trade",
    "TradeSide",
    "PerformanceSnapshot",
    "Fee",
]

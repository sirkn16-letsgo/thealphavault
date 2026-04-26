from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.models.strategy import MarketCategory, Platform, RiskLevel, StrategyStatus
from app.schemas.common import EthAddress, ORMModel


class StrategySummary(ORMModel):
    """Card-level info for the marketplace listing."""
    id: int
    name: str
    market_category: MarketCategory
    platform: Platform
    risk_level: RiskLevel
    status: StrategyStatus
    vault_address: EthAddress | None
    aum_cap: Decimal
    current_aum: Decimal
    creator_stake_amount: Decimal
    sharpe_ratio: Decimal | None
    max_drawdown: Decimal | None
    total_return: Decimal | None
    win_rate: Decimal | None


class StrategyDetail(StrategySummary):
    """Full strategy profile."""
    description: str
    bot_docker_image: str
    creator_id: int
    investor_count: int = 0
    created_at: datetime


class PerformancePoint(ORMModel):
    timestamp: datetime
    vault_value: Decimal
    cumulative_return: Decimal
    drawdown_from_peak: Decimal | None


class StrategyListFilters(ORMModel):
    market_category: MarketCategory | None = None
    platform: Platform | None = None
    risk_level: RiskLevel | None = None
    sort_by: str = Field(default="total_return", pattern="^(total_return|sharpe_ratio|current_aum|created_at)$")
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)

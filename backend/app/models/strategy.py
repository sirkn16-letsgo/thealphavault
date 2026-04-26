import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class MarketCategory(str, enum.Enum):
    POLITICS = "politics"
    SPORTS = "sports"
    CRYPTO = "crypto"
    MACRO = "macro"


class Platform(str, enum.Enum):
    POLYMARKET = "polymarket"
    KALSHI = "kalshi"
    MULTI = "multi"


class RiskLevel(str, enum.Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class StrategyStatus(str, enum.Enum):
    PENDING = "pending"
    PROBATION = "probation"
    LIVE = "live"
    PAUSED = "paused"
    RETIRED = "retired"


class Strategy(Base):
    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")

    market_category: Mapped[MarketCategory] = mapped_column(
        SQLEnum(MarketCategory, name="market_category"), nullable=False
    )
    platform: Mapped[Platform] = mapped_column(SQLEnum(Platform, name="platform"), nullable=False)
    risk_level: Mapped[RiskLevel] = mapped_column(SQLEnum(RiskLevel, name="risk_level"), nullable=False)

    vault_address: Mapped[str | None] = mapped_column(String(42), nullable=True, unique=True, index=True)
    bot_docker_image: Mapped[str] = mapped_column(String(255), nullable=False, default="")

    aum_cap: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    current_aum: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    creator_stake_amount: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)

    status: Mapped[StrategyStatus] = mapped_column(
        SQLEnum(StrategyStatus, name="strategy_status"), nullable=False, default=StrategyStatus.PENDING
    )

    sharpe_ratio: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    max_drawdown: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    total_return: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    win_rate: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)

    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    creator = relationship("User", foreign_keys=[creator_id])
    vault = relationship("Vault", back_populates="strategy", uselist=False, cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Strategy id={self.id} name={self.name} status={self.status}>"

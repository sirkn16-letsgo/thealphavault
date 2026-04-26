import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, Enum as SQLEnum, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.strategy import Platform


class TradeSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class Trade(Base):
    """
    TimescaleDB hypertable, partitioned by `executed_at`.

    Composite primary key (executed_at, id) is required by Timescale's
    create_hypertable — the time column must be part of the PK.
    """
    __tablename__ = "trades"

    # Note: id is BigInteger but NOT autoincrement in the standard sense — we use a sequence
    # and the (executed_at, id) composite PK so Timescale can chunk on time.
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True, nullable=False)

    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), nullable=False)
    market_name: Mapped[str] = mapped_column(String(255), nullable=False)
    market_id: Mapped[str] = mapped_column(String(128), nullable=False)

    side: Mapped[TradeSide] = mapped_column(SQLEnum(TradeSide, name="trade_side"), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    size: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    pnl: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)

    platform: Mapped[Platform] = mapped_column(SQLEnum(Platform, name="platform"), nullable=False)

    __table_args__ = (
        Index("ix_trades_strategy_executed", "strategy_id", "executed_at"),
    )

    def __repr__(self) -> str:
        return f"<Trade strategy={self.strategy_id} {self.side} {self.size}@{self.price}>"

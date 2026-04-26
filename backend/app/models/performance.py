from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class PerformanceSnapshot(Base):
    """
    TimescaleDB hypertable. Composite PK (timestamp, id) per Timescale convention.
    """
    __tablename__ = "performance_snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True, nullable=False)

    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), nullable=False)
    vault_value: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    cumulative_return: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False, default=0)
    sharpe_ratio: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)
    drawdown_from_peak: Mapped[Decimal | None] = mapped_column(Numeric(20, 8), nullable=True)

    __table_args__ = (
        Index("ix_perf_strategy_time", "strategy_id", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<PerformanceSnapshot strat={self.strategy_id} t={self.timestamp} v={self.vault_value}>"

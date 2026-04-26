from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Fee(Base):
    __tablename__ = "fees"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    vault_id: Mapped[int] = mapped_column(ForeignKey("vaults.id"), nullable=False, index=True)

    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    gross_pnl: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    creator_fee: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    platform_fee: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)

    creator_fee_tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True)
    platform_fee_tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    vault = relationship("Vault", back_populates="fees")

    def __repr__(self) -> str:
        return f"<Fee vault={self.vault_id} period={self.period_start}..{self.period_end}>"

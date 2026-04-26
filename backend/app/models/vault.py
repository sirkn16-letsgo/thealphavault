from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Vault(Base):
    __tablename__ = "vaults"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"), nullable=False, unique=True, index=True)
    vault_contract_address: Mapped[str] = mapped_column(String(42), unique=True, nullable=False, index=True)

    total_deposits: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    total_withdrawals: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    current_value: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=0)
    high_water_mark: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False, default=Decimal("1"))
    fee_tier_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=10)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    strategy = relationship("Strategy", back_populates="vault")
    deposits = relationship("Deposit", back_populates="vault", cascade="all, delete-orphan")
    withdrawals = relationship("Withdrawal", back_populates="vault", cascade="all, delete-orphan")
    fees = relationship("Fee", back_populates="vault", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Vault id={self.id} contract={self.vault_contract_address}>"

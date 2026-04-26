import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class TxStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class Deposit(Base):
    __tablename__ = "deposits"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    vault_id: Mapped[int] = mapped_column(ForeignKey("vaults.id"), nullable=False, index=True)

    amount: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)
    shares_received: Mapped[Decimal] = mapped_column(Numeric(38, 18), nullable=False)

    tx_hash: Mapped[str | None] = mapped_column(String(66), unique=True, nullable=True, index=True)
    status: Mapped[TxStatus] = mapped_column(SQLEnum(TxStatus, name="tx_status"), nullable=False, default=TxStatus.PENDING)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user = relationship("User")
    vault = relationship("Vault", back_populates="deposits")

    def __repr__(self) -> str:
        return f"<Deposit id={self.id} amount={self.amount} status={self.status}>"

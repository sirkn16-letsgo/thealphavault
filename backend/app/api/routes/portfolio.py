from decimal import Decimal

from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas.portfolio import PortfolioPosition, PortfolioSummary
from app.services import portfolio_service

router = APIRouter()


@router.get("/{wallet_address}", response_model=PortfolioSummary)
async def get_portfolio(wallet_address: str, db: DbSession) -> PortfolioSummary:
    """Public endpoint — anyone can look up a wallet's portfolio (read-only)."""
    positions_raw = await portfolio_service.positions_for_wallet(db, wallet_address)
    positions = [PortfolioPosition.model_validate(p) for p in positions_raw]

    total_dep = sum((p.deposited_amount for p in positions), Decimal(0))
    total_val = sum((p.current_value for p in positions), Decimal(0))
    total_pnl = total_val - total_dep
    total_pct = (total_pnl / total_dep * 100) if total_dep > 0 else Decimal(0)

    return PortfolioSummary(
        wallet_address=wallet_address.lower(),
        total_deposited=total_dep,
        total_current_value=total_val,
        total_unrealized_pnl=total_pnl,
        total_unrealized_pnl_pct=total_pct,
        positions=positions,
    )

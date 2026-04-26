from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas.portfolio import MarketplaceStats
from app.services import portfolio_service

router = APIRouter()


@router.get("/marketplace", response_model=MarketplaceStats)
async def get_marketplace_stats(db: DbSession) -> MarketplaceStats:
    stats = await portfolio_service.marketplace_stats(db)
    return MarketplaceStats(**stats)

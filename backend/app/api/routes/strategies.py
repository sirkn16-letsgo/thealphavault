from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession
from app.models.strategy import MarketCategory, Platform, RiskLevel
from app.schemas.strategy import PerformancePoint, StrategyDetail, StrategySummary
from app.services import strategy_service

router = APIRouter()


@router.get("", response_model=list[StrategySummary])
async def list_strategies(
    db: DbSession,
    market_category: MarketCategory | None = None,
    platform: Platform | None = None,
    risk_level: RiskLevel | None = None,
    sort_by: Annotated[str, Query(pattern="^(total_return|sharpe_ratio|current_aum|created_at)$")] = "total_return",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[StrategySummary]:
    rows = await strategy_service.list_strategies(
        db,
        market_category=market_category,
        platform=platform,
        risk_level=risk_level,
        sort_by=sort_by,
        limit=limit,
        offset=offset,
    )
    return [StrategySummary.model_validate(r) for r in rows]


@router.get("/{strategy_id}", response_model=StrategyDetail)
async def get_strategy(strategy_id: int, db: DbSession) -> StrategyDetail:
    strat = await strategy_service.get_strategy(db, strategy_id)
    if strat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Strategy not found")
    investor_count = await strategy_service.get_investor_count(db, strategy_id)
    detail = StrategyDetail.model_validate(strat)
    detail.investor_count = investor_count
    return detail


@router.get("/{strategy_id}/performance", response_model=list[PerformancePoint])
async def get_performance(
    strategy_id: int,
    db: DbSession,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
) -> list[PerformancePoint]:
    snaps = await strategy_service.get_performance_series(db, strategy_id, days=days)
    return [PerformancePoint.model_validate(s) for s in snaps]

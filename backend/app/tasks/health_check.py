"""Bot health-check task. Pings each strategy's bot container and updates strategy status."""
from __future__ import annotations

import logging

import httpx
from sqlalchemy import select, update

from app.db.database import AsyncSessionLocal
from app.models.strategy import Strategy, StrategyStatus
from app.tasks._runner import run_async
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(5.0)


async def _ping_one(name: str, url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            r = await client.get(f"{url}/health")
            return r.status_code == 200
    except Exception as e:
        logger.warning("Bot %s health check failed: %s", name, e)
        return False


async def _ping_all() -> dict[str, bool]:
    """For MVP we keep a static map of strategy_id → bot URL. Once dynamic deployment lands,
    this will read from Strategy.bot_docker_image / a separate registry."""
    bot_endpoints = {
        "momentum": "http://bot-momentum:8080",
        "mean-revert": "http://bot-mean-revert:8080",
        "volatility": "http://bot-volatility:8080",
    }

    results: dict[str, bool] = {}
    async with AsyncSessionLocal() as db:
        for slug, url in bot_endpoints.items():
            healthy = await _ping_one(slug, url)
            results[slug] = healthy

            # Find the strategy by name match (matches Strategy.bot_docker_image or name)
            stmt = select(Strategy).where(Strategy.bot_docker_image.ilike(f"%{slug}%"))
            strat = (await db.execute(stmt)).scalar_one_or_none()
            if strat is None:
                continue

            new_status = strat.status
            if not healthy and strat.status == StrategyStatus.LIVE:
                new_status = StrategyStatus.PAUSED
                logger.warning("Strategy %s auto-paused due to failed health check", strat.name)
            elif healthy and strat.status == StrategyStatus.PAUSED:
                new_status = StrategyStatus.LIVE
                logger.info("Strategy %s resumed after health check recovered", strat.name)

            if new_status != strat.status:
                await db.execute(update(Strategy).where(Strategy.id == strat.id).values(status=new_status))
        await db.commit()
    return results


@celery_app.task(name="app.tasks.health_check.ping_all_bots")
def ping_all_bots() -> dict[str, bool]:
    return run_async(_ping_all())

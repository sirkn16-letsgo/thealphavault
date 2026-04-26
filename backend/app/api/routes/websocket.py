"""Real-time updates over WebSocket via Redis pub/sub."""
from __future__ import annotations

import asyncio
import logging

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


_PERF_CHANNEL = "perf:updates"
_VAULT_CHANNEL_PREFIX = "vault:"


@router.websocket("/ws/performance")
async def performance_feed(ws: WebSocket) -> None:
    """
    Broadcast channel for marketplace-wide performance ticks. The Celery
    `performance_snapshot` task publishes JSON payloads to `perf:updates`.
    """
    await ws.accept()
    redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe(_PERF_CHANNEL)
    try:
        while True:
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg and msg["type"] == "message":
                await ws.send_text(msg["data"])
            await asyncio.sleep(0)  # yield
    except WebSocketDisconnect:
        logger.info("Client disconnected from performance feed")
    except Exception as e:
        logger.exception("WS performance feed error: %s", e)
    finally:
        await pubsub.unsubscribe(_PERF_CHANNEL)
        await pubsub.aclose()
        await redis.aclose()


@router.websocket("/ws/vault/{vault_id}")
async def vault_feed(ws: WebSocket, vault_id: int) -> None:
    """Per-vault live updates (P&L, trade events). Subscribes to `vault:{id}`."""
    channel = f"{_VAULT_CHANNEL_PREFIX}{vault_id}"
    await ws.accept()
    redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe(channel)
    try:
        while True:
            msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if msg and msg["type"] == "message":
                await ws.send_text(msg["data"])
            await asyncio.sleep(0)
    except WebSocketDisconnect:
        logger.info("Client disconnected from vault %s feed", vault_id)
    except Exception as e:
        logger.exception("WS vault feed error: %s", e)
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
        await redis.aclose()

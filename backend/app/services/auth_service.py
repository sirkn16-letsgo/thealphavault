"""Wallet-based auth: sign-message → verify → JWT."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

import jwt
import redis.asyncio as aioredis
from eth_account.messages import encode_defunct
from eth_account import Account
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User


_NONCE_TTL_SECONDS = 300  # 5 minutes
_redis: aioredis.Redis | None = None


def _redis_client() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


def _nonce_key(wallet: str) -> str:
    return f"auth:nonce:{wallet.lower()}"


def _build_sign_message(wallet: str, nonce: str) -> str:
    """Stable, human-readable string the user signs in their wallet."""
    return (
        "Sign in to Prediction Strategy Marketplace.\n\n"
        f"Wallet: {wallet.lower()}\n"
        f"Nonce: {nonce}\n\n"
        "This signature will not trigger an on-chain transaction or cost any gas."
    )


async def issue_nonce(wallet: str) -> tuple[str, str]:
    """Generate a fresh nonce, store it in Redis, return (message, nonce)."""
    wallet = wallet.lower()
    nonce = secrets.token_hex(16)
    msg = _build_sign_message(wallet, nonce)
    await _redis_client().setex(_nonce_key(wallet), _NONCE_TTL_SECONDS, nonce)
    return msg, nonce


async def verify_signature_and_consume_nonce(wallet: str, signature: str, nonce: str) -> bool:
    """
    Recover the signer from the EIP-191 message + signature. The message MUST be
    rebuilt from the same nonce we issued and never trust client-supplied text.
    """
    wallet = wallet.lower()
    redis = _redis_client()
    stored = await redis.get(_nonce_key(wallet))
    if stored is None or stored != nonce:
        return False

    message = _build_sign_message(wallet, nonce)
    try:
        recovered = Account.recover_message(encode_defunct(text=message), signature=signature)
    except Exception:
        return False

    if recovered.lower() != wallet:
        return False

    # Consume the nonce — single-use to prevent replay
    await redis.delete(_nonce_key(wallet))
    return True


async def get_or_create_user(db: AsyncSession, wallet: str) -> User:
    wallet = wallet.lower()
    result = await db.execute(select(User).where(User.wallet_address == wallet))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(wallet_address=wallet)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


def issue_jwt(user_id: int, wallet: str) -> str:
    payload = {
        "sub": str(user_id),
        "wallet": wallet.lower(),
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_jwt(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])

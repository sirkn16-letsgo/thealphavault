"""Auth + user routes."""
from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.user import LoginRequest, LoginResponse, NonceResponse, UserOut
from app.services.auth_service import (
    get_or_create_user,
    issue_jwt,
    issue_nonce,
    verify_signature_and_consume_nonce,
)

router = APIRouter()


@router.get("/auth/nonce", response_model=NonceResponse)
async def get_nonce(wallet: str) -> NonceResponse:
    """
    Issues a one-time message for the given wallet to sign.
    The user signs `message` with their wallet, then POSTs to /auth/login.
    """
    if not wallet.startswith("0x") or len(wallet) != 42:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid wallet address")
    message, nonce = await issue_nonce(wallet)
    return NonceResponse(message=message, nonce=nonce)


@router.post("/auth/login", response_model=LoginResponse)
async def login(payload: LoginRequest, db: DbSession) -> LoginResponse:
    ok = await verify_signature_and_consume_nonce(payload.wallet_address, payload.signature, payload.nonce)
    if not ok:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature or expired nonce")

    user = await get_or_create_user(db, payload.wallet_address)
    token = issue_jwt(user.id, user.wallet_address)
    return LoginResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/users/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)

from datetime import datetime

from app.schemas.common import EthAddress, ORMModel


class UserOut(ORMModel):
    id: int
    wallet_address: EthAddress
    created_at: datetime


class NonceResponse(ORMModel):
    """Issued in response to /api/auth/nonce — user signs this message with their wallet."""
    message: str
    nonce: str


class LoginRequest(ORMModel):
    wallet_address: EthAddress
    signature: str
    nonce: str


class LoginResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

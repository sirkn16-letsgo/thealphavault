"""Shared schema primitives."""
from __future__ import annotations

import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict


_ETH_ADDR = re.compile(r"^0x[a-fA-F0-9]{40}$")
_TX_HASH = re.compile(r"^0x[a-fA-F0-9]{64}$")


def _validate_eth_address(v: str) -> str:
    if not _ETH_ADDR.match(v):
        raise ValueError(f"invalid Ethereum address: {v!r}")
    return v.lower()


def _validate_tx_hash(v: str) -> str:
    if not _TX_HASH.match(v):
        raise ValueError(f"invalid tx hash: {v!r}")
    return v.lower()


EthAddress = Annotated[str, AfterValidator(_validate_eth_address)]
TxHash = Annotated[str, AfterValidator(_validate_tx_hash)]


class ORMModel(BaseModel):
    """Base for response models that read from SQLAlchemy ORM objects."""
    model_config = ConfigDict(from_attributes=True)

"""Public-key-only verifier for the schema v1 Ed25519 signature format."""

import re
from typing import Any, Mapping

from .canonical import canonical_bytes


class Ed25519Verifier:
    """Pin one raw 32-byte public key. Install the ed25519 extra to use it."""

    def __init__(self, public_key: bytes) -> None:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

        self._key = Ed25519PublicKey.from_public_bytes(public_key)

    def verify(self, record: Mapping[str, Any]) -> bool:
        from cryptography.exceptions import InvalidSignature

        signature = record.get("signature")
        if not isinstance(signature, str) or not re.fullmatch("ed25519:[0-9a-f]{128}", signature):
            return False
        try:
            self._key.verify(bytes.fromhex(signature[8:]), canonical_bytes(record))
        except InvalidSignature:
            return False
        return True

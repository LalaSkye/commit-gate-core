"""Public package surface for commit-gate-core.

Promoted path: CommitGate.authorize / Authorizer.authorize
TwoPhaseCommit lives under experimental/ and is not a package module.
"""

from .authorize import AuthorizationResult, Authorizer, payload_hash
from .canonical import SIGNED_FIELDS, canonical_bytes
from .gate import (
    AuditSink,
    Clock,
    CommitGate,
    GateResult,
    NonceLedger,
    SignatureVerifier,
    SystemClock,
)
from .ed25519 import Ed25519Verifier
from .sqlite_ledger import SQLiteNonceLedger
from .hmac_mac import HmacSha256Verifier

__version__ = "0.2.0"

__all__ = [
    "AuditSink",
    "AuthorizationResult",
    "Authorizer",
    "Clock",
    "CommitGate",
    "GateResult",
    "Ed25519Verifier",
    "SQLiteNonceLedger",
    "HmacSha256Verifier",
    "NonceLedger",
    "SIGNED_FIELDS",
    "SignatureVerifier",
    "SystemClock",
    "canonical_bytes",
    "payload_hash",
    "__version__",
]

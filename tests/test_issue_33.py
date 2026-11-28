"""Public gate checks for pinned Ed25519 approvals and a shared SQLite ledger."""

from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from multiprocessing import get_context

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from commit_gate_core import CommitGate, Ed25519Verifier, SQLiteNonceLedger, canonical_bytes
from test_authorize import FakeClock, PAYLOAD, RecordingAuditSink, SCOPE
from commit_gate_core import payload_hash


@pytest.fixture
def approval():
    record = dict(
        **SCOPE, decision_id="decision", nonce="once", verdict="ALLOW", policy_version="1",
        issued_at="2026-04-27T05:00:00Z", expires_at="2026-04-27T05:05:00Z",
        commit_hash=payload_hash(PAYLOAD),
    )
    private = Ed25519PrivateKey.generate()
    signature = private.sign(canonical_bytes(record))
    record["signature"] = "ed25519:" + signature.hex()
    return record, private.public_key().public_bytes_raw()


def authorize(path, record, public, payload=PAYLOAD, audit=None):
    gate = CommitGate(
        verifier=Ed25519Verifier(public),
        nonce_ledger=SQLiteNonceLedger(path),
        audit=audit or RecordingAuditSink(),
        accepted_policy_versions=("1",),
        clock=FakeClock(datetime(2026, 4, 27, 5, 1, tzinfo=timezone.utc)),
    )
    return gate.authorize(record, payload, **SCOPE).code


@pytest.mark.parametrize("case", ["wrong_key", "truncated", "uppercase", "changed_payload"])
def test_refusal_leaves_nonce_available(tmp_path, approval, case):
    record, public = approval
    offered = record.copy()
    key = public
    payload = PAYLOAD
    expected = "DENY:INVALID_SIGNATURE"
    if case == "wrong_key":
        key = Ed25519PrivateKey.generate().public_key().public_bytes_raw()
    elif case == "truncated":
        offered["signature"] = offered["signature"][:-2]
    elif case == "uppercase":
        offered["signature"] = offered["signature"].upper()
    else:
        payload = b"changed"
        expected = "DENY:PAYLOAD_HASH_MISMATCH"
    path = tmp_path / "ledger.db"
    assert authorize(path, offered, key, payload) == expected
    assert authorize(path, record, public) == "AUTHORIZED"


def test_two_workers_and_restart(tmp_path, approval):
    path = tmp_path / "ledger.db"
    context = get_context("spawn")
    with ProcessPoolExecutor(2, mp_context=context) as pool:
        attempts = [pool.submit(authorize, path, *approval) for _ in range(2)]
        assert sorted(f.result() for f in attempts) == ["AUTHORIZED", "DENY:NONCE_REPLAYED"]
    with ProcessPoolExecutor(1, mp_context=context) as fresh:
        assert fresh.submit(authorize, path, *approval).result() == "DENY:NONCE_REPLAYED"


def test_rollback_ownership_and_audit_failure(tmp_path, approval):
    path = tmp_path / "ledger.db"
    ledger = SQLiteNonceLedger(path)
    assert ledger.consume("other", "owner")
    ledger.rollback("other", "stranger")
    assert ledger.contains("other")
    audit = RecordingAuditSink(fail_on="GATE_AUTHORIZED")
    assert authorize(path, *approval, audit=audit).startswith("DENY:AUTH_AUDIT_FAILED:")
    assert authorize(path, *approval) == "AUTHORIZED"

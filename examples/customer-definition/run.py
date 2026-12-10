"""Worked example: bind a customer-count approval to its definition and evidence.

This is a synthetic, in-memory demonstration. It does not change the world.
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPOSITORY_ROOT / "src"))

from commit_gate_core.authorize import Authorizer, payload_hash  # noqa: E402
from commit_gate_core.hmac_mac import HmacSha256Verifier  # noqa: E402


POLICY_VERSION = "customer-definition-example-v1"
SYNTHETIC_KEY = b"synthetic-example-key-not-for-real-use"
FIXED_NOW = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
SAFE_INTEGER = 9_007_199_254_740_991


DEFINITIONS: dict[str, dict[str, str]] = {
    "sales": {
        "definition_id": "sales-customer",
        "version": "v1",
        "owner": "sales-ops",
        "eligibility_field": "sales_eligible",
    },
    "finance": {
        "definition_id": "finance-customer",
        "version": "v1",
        "owner": "finance-ops",
        "eligibility_field": "finance_eligible",
    },
}


def _validate_jcs_subset(value: Any, path: str = "$") -> None:
    """Reject values outside this fixture's RFC 8785-compatible JSON subset.

    The example uses printable ASCII strings, safe integers, booleans, arrays,
    and objects with printable ASCII keys. That restricted domain avoids
    claiming a general-purpose RFC 8785 implementation.
    """
    if value is None or isinstance(value, bool):
        return
    if isinstance(value, int):
        if abs(value) > SAFE_INTEGER:
            raise ValueError(f"integer outside the safe JSON range at {path}")
        return
    if isinstance(value, str):
        if any(ord(char) < 0x20 or ord(char) > 0x7E for char in value):
            raise ValueError(f"non-printable or non-ASCII string at {path}")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_jcs_subset(item, f"{path}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str) or any(ord(char) < 0x20 or ord(char) > 0x7E for char in key):
                raise ValueError(f"non-printable or non-ASCII object key at {path}")
            _validate_jcs_subset(item, f"{path}.{key}")
        return
    raise ValueError(f"unsupported JSON value {type(value).__name__} at {path}")


def canonical_fixture_bytes(value: Any) -> bytes:
    """Return RFC 8785-compatible bytes for this example's restricted data."""
    _validate_jcs_subset(value)
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def sha256_fingerprint(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_fixture_bytes(value)).hexdigest()


def make_synthetic_dataset() -> list[dict[str, Any]]:
    """Create 20,000 synthetic records: 10,000 in each disjoint cohort."""
    rows: list[dict[str, Any]] = []
    for number in range(1, 10_001):
        rows.append(
            {
                "customer_id": f"sales-{number:05d}",
                "sales_eligible": True,
                "finance_eligible": False,
            }
        )
    for number in range(1, 10_001):
        rows.append(
            {
                "customer_id": f"finance-{number:05d}",
                "sales_eligible": False,
                "finance_eligible": True,
            }
        )
    return rows


def build_approval_payload(
    rows: list[dict[str, Any]],
    definition: dict[str, str],
    *,
    evidence_id: str = "synthetic-customer-dataset-v1",
) -> tuple[bytes, dict[str, Any]]:
    selected_ids = sorted(
        row["customer_id"] for row in rows if row[definition["eligibility_field"]]
    )
    receipt = {
        "schema": "customer-count-approval-v1",
        "definition": {
            "definition_id": definition["definition_id"],
            "version": definition["version"],
            "owner": definition["owner"],
        },
        "evidence": {
            "evidence_id": evidence_id,
            "dataset_fingerprint": sha256_fingerprint(rows),
        },
        "count": len(selected_ids),
        "selected_customer_ids": selected_ids,
    }
    return canonical_fixture_bytes(receipt), receipt


class FixedClock:
    def now(self) -> datetime:
        return FIXED_NOW


class InMemoryNonceLedger:
    def __init__(self) -> None:
        self.used: set[str] = set()

    def contains(self, nonce: str) -> bool:
        return nonce in self.used

    def consume(self, nonce: str, decision_id: str) -> bool:
        if nonce in self.used:
            return False
        self.used.add(nonce)
        return True

    def rollback(self, nonce: str, decision_id: str) -> None:
        self.used.discard(nonce)


class InMemoryAudit:
    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def append(self, event: dict[str, Any]) -> None:
        self.events.append(dict(event))


@dataclass
class ExampleRun:
    verifier: HmacSha256Verifier
    authorizer: Authorizer
    audit: InMemoryAudit


def make_example_run() -> ExampleRun:
    verifier = HmacSha256Verifier(SYNTHETIC_KEY)
    audit = InMemoryAudit()
    authorizer = Authorizer(
        verifier=verifier,
        nonce_ledger=InMemoryNonceLedger(),
        audit=audit,
        accepted_policy_versions=(POLICY_VERSION,),
        clock=FixedClock(),
    )
    return ExampleRun(verifier=verifier, authorizer=authorizer, audit=audit)


def signed_decision(
    verifier: HmacSha256Verifier,
    payload: bytes,
    *,
    decision_id: str,
    definition_id: str,
) -> dict[str, str]:
    record = {
        "decision_id": decision_id,
        "actor_id": "synthetic-approver",
        "action": "approve_customer_count",
        "object_id": definition_id,
        "environment": "synthetic-only",
        "commit_hash": payload_hash(payload),
        "verdict": "ALLOW",
        "policy_version": POLICY_VERSION,
        "issued_at": "2026-12-09T11:00:00Z",
        "expires_at": "2026-12-09T13:00:00Z",
        "nonce": decision_id + "-nonce",
        "signature": "",
    }
    record["signature"] = verifier.sign(record)
    return record


def authorize_payload(
    example: ExampleRun,
    payload: bytes,
    *,
    decision_id: str,
    definition_id: str,
) -> Any:
    record = signed_decision(
        example.verifier,
        payload,
        decision_id=decision_id,
        definition_id=definition_id,
    )
    return authorize_record(
        example,
        record,
        payload,
        definition_id=definition_id,
    )


def authorize_record(
    example: ExampleRun,
    record: dict[str, str],
    payload: bytes,
    *,
    definition_id: str,
) -> Any:
    return example.authorizer.authorize(
        record,
        payload,
        actor_id="synthetic-approver",
        action="approve_customer_count",
        object_id=definition_id,
        environment="synthetic-only",
    )


@dataclass(frozen=True)
class PreauthorizationResult:
    authorized: bool
    code: str


def load_frozen_expectations() -> dict[str, Any]:
    return json.loads(
        (Path(__file__).resolve().parent / "expectations.json").read_text(
            encoding="utf-8"
        )
    )


def preauthorize_receipt(
    rows: list[dict[str, Any]],
    declared_definition_key: str,
    receipt_payload: bytes,
    expectations: dict[str, Any] | None = None,
) -> PreauthorizationResult:
    """Check receipt evidence before asking the core authorizer."""
    if not receipt_payload:
        return PreauthorizationResult(False, "HOLD:NO_RECEIPT")
    try:
        receipt = json.loads(receipt_payload)
        if canonical_fixture_bytes(receipt) != receipt_payload:
            return PreauthorizationResult(False, "HOLD:NO_RECEIPT")
    except (TypeError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return PreauthorizationResult(False, "HOLD:NO_RECEIPT")
    if (
        not isinstance(receipt, dict)
        or not receipt
        or receipt.get("schema") != "customer-count-approval-v1"
    ):
        return PreauthorizationResult(False, "HOLD:NO_RECEIPT")

    definition = DEFINITIONS.get(declared_definition_key)
    if definition is None:
        return PreauthorizationResult(False, "HOLD:UNKNOWN_DEFINITION")
    expected = expectations if expectations is not None else load_frozen_expectations()
    expected_definition = {
        "definition_id": definition["definition_id"],
        "version": definition["version"],
        "owner": definition["owner"],
    }
    if receipt.get("definition") != expected_definition:
        return PreauthorizationResult(False, "HOLD:UNKNOWN_DEFINITION")

    actual_dataset_fingerprint = sha256_fingerprint(rows)
    expected_dataset_fingerprint = "sha256:" + expected["sha256"]["dataset"]
    evidence = receipt.get("evidence")
    if (
        not isinstance(evidence, dict)
        or evidence.get("evidence_id") != expected.get("evidence_id")
        or evidence.get("dataset_fingerprint") != actual_dataset_fingerprint
        or actual_dataset_fingerprint != expected_dataset_fingerprint
    ):
        return PreauthorizationResult(False, "HOLD:DATASET_FINGERPRINT_MISMATCH")

    recomputed_ids = sorted(
        row["customer_id"]
        for row in rows
        if row[definition["eligibility_field"]]
    )
    supplied_ids = receipt.get("selected_customer_ids")
    supplied_count = receipt.get("count")
    if (
        not isinstance(supplied_ids, list)
        or isinstance(supplied_count, bool)
        or not isinstance(supplied_count, int)
        or supplied_count != len(supplied_ids)
        or supplied_count != len(recomputed_ids)
    ):
        return PreauthorizationResult(False, "HOLD:COUNT_LIST_MISMATCH")

    expected_members_fingerprint = (
        "sha256:" + expected["sha256"]["members"][declared_definition_key]
    )
    if (
        supplied_ids != recomputed_ids
        or sha256_fingerprint(supplied_ids) != expected_members_fingerprint
    ):
        return PreauthorizationResult(False, "HOLD:MEMBER_LIST_MISMATCH")

    return PreauthorizationResult(True, "PRECHECK:PASS")


def authorize_after_precheck(
    rows: list[dict[str, Any]],
    declared_definition_key: str,
    receipt_payload: bytes,
    core_gate: Any,
    expectations: dict[str, Any] | None = None,
) -> Any:
    """Call the core gate only after the pinned recount has passed."""
    checked = preauthorize_receipt(
        rows, declared_definition_key, receipt_payload, expectations
    )
    if not checked.authorized:
        return checked
    return core_gate()


def create_summary() -> dict[str, Any]:
    rows = make_synthetic_dataset()
    outputs: dict[str, tuple[bytes, dict[str, Any]]] = {
        name: build_approval_payload(rows, definition)
        for name, definition in DEFINITIONS.items()
    }
    example = make_example_run()

    result_rows = []
    sales_decision: dict[str, str] | None = None
    for name, (payload, receipt) in outputs.items():
        decision = signed_decision(
            example.verifier,
            payload,
            decision_id=f"decision-{name}-v1",
            definition_id=receipt["definition"]["definition_id"],
        )
        if name == "sales":
            sales_decision = decision
        result = authorize_after_precheck(
            rows,
            name,
            payload,
            lambda: authorize_record(
                example,
                decision,
                payload,
                definition_id=receipt["definition"]["definition_id"],
            ),
        )
        result_rows.append(
            {
                "definition": receipt["definition"],
                "count": receipt["count"],
                "evidence_id": receipt["evidence"]["evidence_id"],
                "dataset_fingerprint": receipt["evidence"]["dataset_fingerprint"],
                "members_fingerprint": sha256_fingerprint(receipt["selected_customer_ids"]),
                "authorization": result.code,
            }
        )

    sales_receipt = outputs["sales"][1]
    finance_payload = outputs["finance"][0]
    assert sales_decision is not None
    finance_receipt = outputs["finance"][1]
    sales_definition = DEFINITIONS["sales"]
    mislabelled_finance_payload = canonical_fixture_bytes(
        {
            **finance_receipt,
            "definition": {
                "definition_id": sales_definition["definition_id"],
                "version": sales_definition["version"],
                "owner": sales_definition["owner"],
            },
        }
    )
    cross_definition = authorize_after_precheck(
        rows,
        "sales",
        mislabelled_finance_payload,
        lambda: authorize_record(
            make_example_run(),
            sales_decision,
            mislabelled_finance_payload,
            definition_id=sales_receipt["definition"]["definition_id"],
        ),
    )

    return {
        "status": "SYNTHETIC EXAMPLE — NO WORLD EFFECT",
        "dataset_rows": len(rows),
        "recounted_definitions": result_rows,
        "same_count_different_definition_refusal": cross_definition.code,
        "clock": FIXED_NOW.isoformat().replace("+00:00", "Z"),
    }


def run_tests() -> bool:
    suite = unittest.defaultTestLoader.discover(
        start_dir=str(Path(__file__).resolve().parent),
        pattern="test_customer_definition.py",
        top_level_dir=str(Path(__file__).resolve().parent),
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return result.wasSuccessful()


def main() -> int:
    if not run_tests():
        return 1
    print(json.dumps(create_summary(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

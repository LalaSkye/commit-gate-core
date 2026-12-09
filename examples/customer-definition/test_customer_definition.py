from __future__ import annotations

import copy
import unittest

from run import (
    DEFINITIONS,
    authorize_payload,
    authorize_record,
    build_approval_payload,
    canonical_fixture_bytes,
    make_example_run,
    make_synthetic_dataset,
    signed_decision,
    sha256_fingerprint,
)


class CustomerDefinitionExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rows = make_synthetic_dataset()
        cls.sales_payload, cls.sales_receipt = build_approval_payload(
            cls.rows, DEFINITIONS["sales"]
        )
        cls.finance_payload, cls.finance_receipt = build_approval_payload(
            cls.rows, DEFINITIONS["finance"]
        )

    def test_same_count_has_different_people(self) -> None:
        self.assertEqual(self.sales_receipt["count"], 10_000)
        self.assertEqual(self.finance_receipt["count"], 10_000)
        self.assertNotEqual(
            self.sales_receipt["selected_customer_ids"],
            self.finance_receipt["selected_customer_ids"],
        )

    def test_recount_and_fingerprints_are_deterministic(self) -> None:
        rows_again = make_synthetic_dataset()
        self.assertEqual(len(rows_again), 20_000)
        self.assertEqual(sha256_fingerprint(rows_again), self.sales_receipt["evidence"]["dataset_fingerprint"])
        self.assertEqual(
            self.sales_payload,
            build_approval_payload(rows_again, DEFINITIONS["sales"])[0],
        )
        with self.assertRaises(ValueError):
            canonical_fixture_bytes({"unsupported": 1.25})
        with self.assertRaises(ValueError):
            canonical_fixture_bytes({"unsupported": "non-ascii: café"})

    def test_receipt_carries_definition_and_evidence_identity(self) -> None:
        self.assertEqual(
            self.sales_receipt["definition"],
            {"definition_id": "sales-customer", "version": "v1", "owner": "sales-ops"},
        )
        self.assertEqual(
            self.sales_receipt["evidence"]["evidence_id"],
            "synthetic-customer-dataset-v1",
        )
        self.assertTrue(self.sales_receipt["evidence"]["dataset_fingerprint"].startswith("sha256:"))

    def test_matching_approval_authorizes_both_definitions(self) -> None:
        for name, receipt, payload in (
            ("sales", self.sales_receipt, self.sales_payload),
            ("finance", self.finance_receipt, self.finance_payload),
        ):
            with self.subTest(definition=name):
                result = authorize_payload(
                    make_example_run(),
                    payload,
                    decision_id=f"decision-{name}",
                    definition_id=receipt["definition"]["definition_id"],
                )
                self.assertTrue(result.authorized)
                self.assertEqual(result.code, "AUTHORIZED")

    def test_same_count_does_not_transfer_sales_approval_to_finance(self) -> None:
        self.assertEqual(self.sales_receipt["count"], self.finance_receipt["count"])
        example = make_example_run()
        sales_decision = signed_decision(
            example.verifier,
            self.sales_payload,
            decision_id="sales-decision-reused",
            definition_id=self.sales_receipt["definition"]["definition_id"],
        )
        result = authorize_record(
            example,
            sales_decision,
            self.finance_payload,
            definition_id=self.sales_receipt["definition"]["definition_id"],
        )
        self.assertFalse(result.authorized)
        self.assertEqual(result.code, "DENY:PAYLOAD_HASH_MISMATCH")

    def test_definition_or_evidence_changes_invalidate_approval(self) -> None:
        cases = []
        changed_version = copy.deepcopy(self.sales_receipt)
        changed_version["definition"]["version"] = "v2"
        cases.append(("definition version", changed_version))

        changed_owner = copy.deepcopy(self.sales_receipt)
        changed_owner["definition"]["owner"] = "finance-ops"
        cases.append(("definition owner", changed_owner))

        changed_evidence = copy.deepcopy(self.sales_receipt)
        changed_evidence["evidence"]["evidence_id"] = "synthetic-customer-dataset-v2"
        cases.append(("evidence id", changed_evidence))

        changed_fingerprint = copy.deepcopy(self.sales_receipt)
        changed_fingerprint["evidence"]["dataset_fingerprint"] = "sha256:" + "0" * 64
        cases.append(("dataset fingerprint", changed_fingerprint))

        changed_member = copy.deepcopy(self.sales_receipt)
        changed_member["selected_customer_ids"][0] = "sales-replacement-00001"
        cases.append(("member list", changed_member))

        for index, (label, changed) in enumerate(cases):
            with self.subTest(change=label):
                example = make_example_run()
                sales_decision = signed_decision(
                    example.verifier,
                    self.sales_payload,
                    decision_id=f"original-{index}",
                    definition_id=self.sales_receipt["definition"]["definition_id"],
                )
                altered_payload = canonical_fixture_bytes(changed)
                result = authorize_record(
                    example,
                    sales_decision,
                    altered_payload,
                    definition_id=self.sales_receipt["definition"]["definition_id"],
                )
                self.assertFalse(result.authorized)
                self.assertEqual(result.code, "DENY:PAYLOAD_HASH_MISMATCH")


if __name__ == "__main__":
    unittest.main()

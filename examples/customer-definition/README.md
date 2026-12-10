# Customer definition approval — worked example

This synthetic example shows why an approval must stay tied to the definition
and evidence used to produce a count. Sales v1 and Finance v1 each count 10,000
synthetic people, but they count different people. The approval payload carries
the definition ID, version and owner; evidence ID and dataset fingerprint; the
recounted total; and the selected people.

## Run

From a clean checkout of the full commit SHA supplied with this handover, run
this one command from the repository root:

```bash
python3 examples/customer-definition/run.py
```

Requirements: Python 3.11 or later and Linux. The example and its twelve
`unittest` checks use only the Python standard library. It makes no network
calls or writes application data. Python may create an ignored `__pycache__` directory. macOS and Windows are untested.

## Expected result

The command runs twelve checks, then prints a JSON summary. Expected observations:

- dataset recount: 20,000 synthetic rows;
- Sales v1: 10,000 people;
- Finance v1: 10,000 people;
- Sales and Finance have different member fingerprints;
- each definition's own approval returns `AUTHORIZED`;
- reusing the Sales approval for the Finance payload is stopped before the core
  gate with `HOLD:MEMBER_LIST_MISMATCH`;
- the pre-authorisation check runs before the core gate and returns a distinct
  HOLD reason for a missing receipt, unknown definition, changed dataset
  fingerprint, changed member list, or count/list mismatch. The direct core
  payload-binding test still shows `DENY:PAYLOAD_HASH_MISMATCH` for changed
  approval payloads.

## Fingerprint boundary

Dataset and payload fingerprints use SHA-256 over canonical JSON bytes for this
fixture's restricted input domain: printable ASCII strings and keys, booleans,
arrays, objects and safe integers. For that domain, the emitted bytes follow
RFC 8785. This code deliberately rejects other value types; it is not a
general-purpose RFC 8785 implementation.

## What this demonstrates

A pre-authorisation check first recounts from the pinned synthetic dataset and
compares the receipt's definition, dataset fingerprint, member list and count
with frozen expectations. The core authorisation path is called only after this
check passes. The example then uses a payload hash
that binds the decision to its complete synthetic count evidence. A matching
payload can be authorised; a changed payload cannot borrow that approval.
The example uses a fixed clock, in-memory nonce ledger, in-memory audit sink
and a synthetic HMAC key. It returns an authorisation result only; it performs
no external action.

## Claim boundary

This is a local synthetic demonstration. It does not establish that any real
customer count is correct, that a business definition is legitimate, that
evidence is truthful or complete, or that any deployed system is production
ready. The HMAC key is a test fixture, not a production secret or public-key
signature. The example demonstrates local recounting and payload binding, not independent
identity, data provenance, or downstream enforcement. The signed core action
remains `approve_customer_count`; the card's publication action wording has
not been adopted and needs Ricky's decision.

## Acknowledgements

Thank you to Olusanya Timothy ([Teamthy on GitHub](https://github.com/Teamthy)) for reviewing the customer-definition example at commit `740dcda`. He reran the example’s 12 checks and tested three cases: changing the data and its expected results together, changing the rule while keeping the `sales-customer` definition at `v1`, and reusing an approval after a restart.

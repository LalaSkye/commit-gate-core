# Examples

This folder contains small runnable demonstrations for inspecting execution-boundary behaviour.

## Runtime Refusal Demo v0.3

Run:

```bash
python examples/runtime_refusal_demo_v0_3.py
```

Runtime Refusal Demo v0.3 is a minimal, in-memory path-local demonstration.

It shows that on one controlled path:

- a mutation is attempted
- the gate refuses execution because authority is missing
- the execution layer records `mutation_committed=false`
- before/after tracked state hashes are compared
- a v0.2 Runtime Refusal Receipt is generated
- the receipt hash is checked

Expected output shape:

```text
Runtime Refusal Demo v0.3: PASS
Gate verdict: REFUSE
Mutation committed: false
State unchanged: true
Receipt hash valid: true
Downstream status: VERIFIED_NOT_COMMITTED
```

## Customer definition approval

Run the [`customer-definition` worked example](customer-definition/README.md)
from a clean checkout with:

```bash
python3 examples/customer-definition/run.py
```

It recounts two distinct synthetic groups of 10,000 people and checks that an
approval cannot be reused when the definition or its evidence changes. The
example uses the standard library only, returns an authorisation result, and
does not perform a world mutation.

## Claim boundary

This is a path-local synthetic demonstration.

It proves only that, on this controlled in-memory path, the refused mutation did not change the tracked state and a refusal receipt was generated.

It does not prove production enforcement, external tool control, persistence-layer enforcement, concurrency safety, compliance, adoption, or path-universal coverage.

# Commit Gate Core

Commit Gate Core is a small Python gate that checks whether a decision record
authorises one exact set of payload bytes. On this branch it returns
authorisation or a named refusal, and it never applies the payload.

> **Check your version first.** GitHub's **Latest** release is still `v0.1.1`,
> and it behaves differently from this branch. See
> [Which version am I looking at?](#which-version-am-i-looking-at) before you
> install or cite anything.

## What it does

You give the gate two things: the `payload_bytes` you intend to act on, and a
DecisionRecord. The gate hashes the bytes itself, then checks the record for
verdict, scope, policy version, time window, verifier result and nonce
freshness. It returns `AUTHORIZED` or a deny/error code.

It checks the configured verifier. The demonstrated tests use an HMAC-SHA256
lab MAC.

It does not apply the payload. `mutation_callback` is never invoked.
`execute` is a deprecated wrapper: it requires `payload_bytes` and only calls
`authorize`. A `commit_hash` with no payload is refused
(`DENY:COMMIT_HASH_ONLY_FORBIDDEN`).

Unreleased `main` supports optional Ed25519 verification via the `ed25519`
extra. One-use approvals across workers and restarts require all workers to
use the same intact, explicitly provisioned SQLite nonce ledger.

## Try it

You need Python 3.11 or later. The gate itself has no dependencies. The tests
need `pytest`, so install the development requirements first.

From a clone of this branch:

```bash
python -m pip install -r requirements-dev.txt
PYTHONPATH=src python -m pytest tests/test_authorize.py tests/test_beau_failure_classes.py -q
```

Expected: those files pass. They prove authorise-without-mutate, hash-only
refusal, payload binding inside `authorize`, and audit-failure rollback with
the in-memory test ledger.

## What it refuses

On the demonstrated path the gate refuses when:

- there is no record
- required fields are missing or empty
- verdict is not `ALLOW`
- policy version is not accepted
- the configured verifier does not accept the record
- the record is not yet valid or has expired
- actor, action, object, environment, or payload hash do not match
- the nonce was already consumed
- `payload_bytes` is omitted
- only a caller-supplied `commit_hash` is offered
- the authorised audit event cannot be written; authorisation is refused and
  nonce rollback is attempted. Rollback failure has a separate error code.

Two-phase apply lives under `experimental/` and is not a public export.

## What it does not claim

This object does not claim:

- production readiness, enterprise deployment, compliance or certification
- path-universal enforcement
- crash-safe durable nonces, or atomic PREPARED+nonce persistence
- that consequence cannot occur outside this process
- one-use across separate or recreated ledgers, or safe retry when the outcome
  of an audit write is uncertain
- certificates or algorithm agility
- that the lab MAC is a signature
- that the separate `start-here` demonstration repository is this kernel
- that GitHub Latest is this tree

## Which version am I looking at?

| Object | Status | Behaviour |
| --- | --- | --- |
| `v0.1.1` | Latest tagged release | Historical predecessor. `CommitGate.execute` can invoke a caller-supplied mutation callback. It is not the authorize-only kernel described on this page. |
| `main` / this branch / `0.2.0` | Unreleased | Binds exact payload bytes and returns authorisation or refusal. It never applies the payload. Not Latest. |

This branch holds unreleased work towards `v0.2.0`. It becomes Latest only
when `v0.2.0` is tagged in a separate release step and `/releases/latest`
resolves to that tag. Until then, GitHub's **Latest** badge identifies the
latest release, not the function present on this tree.

The authorize-only successor entered `main` in merge commit
[`c0fbc5f`](https://github.com/LalaSkye/commit-gate-core/commit/c0fbc5fb425291a48bc2aed590dfbb66f0c77785).

Do not install or cite `v0.1.1` as evidence of the authorize-only kernel.
Until `v0.2.0` is tagged, installing from the tag looks like this:

```bash
python -m pip install "commit-gate-core @ git+https://github.com/LalaSkye/commit-gate-core.git@v0.1.1"
```

That command installs the historical Latest object, not this kernel.

## Further reading

- Research map: https://lalaskye.github.io/inspection-surface/
- Canonical message format: [`docs/governance/CANONICAL_BYTES_AND_ED25519_V1.md`](docs/governance/CANONICAL_BYTES_AND_ED25519_V1.md)
- Working paper (broader than this package): https://doi.org/10.5281/zenodo.19980275

## License

MIT.

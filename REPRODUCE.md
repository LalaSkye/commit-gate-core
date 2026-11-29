# Reproduce the authorise-only tests

**Tested commit:** `610d155232fbc3f590ed40656e48403ef4d20dcf`<br>
**Scope:** Unreleased authorise-only candidate. Release `v0.1.1` is an earlier, callback-capable version and falls outside this guide.

Record two SHAs in your receipt:

- **Tested SHA:** the commit above.
- **Guide revision:** the commit SHA in the permalink of the guide you actually read.

Keep the guide permalink open while you test the pinned commit in a separate checkout.

**Two distinct evidence paths:** Sections 1–3 below preserve the earlier 12-test
baseline at `610d155`. For the later Ed25519 and SQLite nonce-ledger changes,
see [Issue #33 reproduction](#issue-33-reproduction) at the separately pinned
commit. Neither path tests the historical Latest release `v0.1.1`.

## At a glance

| Step | What to do |
|---|---|
| 1 | Check the prerequisites. |
| 2 | Run the commands for your platform. |
| 3 | Fill in the receipt and send it back. |

| Platform | Evidence |
|---|---|
| Linux | [Builder-reported internal repeat](https://github.com/LalaSkye/commit-gate-core/pull/42#issuecomment-7129743859). 12 passed, 0 failed at tested commit `610d155`, using guide revision `4ad2fc8`. See the [outside reviewer’s run](#independent-linux-run) below. |
| macOS | Untested. |
| Windows PowerShell | Untested. |

## Independent Linux run

On 28 November 2026, outside reviewer **Olusanya Timothy** followed guide revision `4e9e9a5` against tested commit `610d155`, in a fresh Ubuntu 24.04 environment without coaching from the maintainers. His published logs record 12 passed and 0 failed on each of [Python 3.11.18](https://github.com/Teamthy/ai-redteam-five-tests/blob/0ded49bce50f076f6b8ed5357bb9d935acad685a/independent-runs/2026-11-28_commit-gate-core/logs/run_B_python3.11.log) and [Python 3.13.18](https://github.com/Teamthy/ai-redteam-five-tests/blob/0ded49bce50f076f6b8ed5357bb9d935acad685a/independent-runs/2026-11-28_commit-gate-core/logs/run_A_python3.13.log), with pytest 9.2.0. See [his completed receipt](https://github.com/Teamthy/ai-redteam-five-tests/blob/0ded49bce50f076f6b8ed5357bb9d935acad685a/independent-runs/2026-11-28_commit-gate-core/RECEIPT.txt).

Timothy found that the guide requested the pip version without printing it. He also reported that the documented invocation passed while alternative pytest invocations stopped during test collection. His [findings](https://github.com/Teamthy/ai-redteam-five-tests/blob/0ded49bce50f076f6b8ed5357bb9d935acad685a/independent-runs/2026-11-28_commit-gate-core/FINDINGS.md) also cover the two existing limitations tracked in [issue 33](https://github.com/LalaSkye/commit-gate-core/issues/33).

## 1. Prerequisites

- **Python 3.11 or later**, as specified in [`pyproject.toml`](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/pyproject.toml#L10).
- **Git** and network access to GitHub and the package index used by pip.
- The commands install the test dependencies. The project specifies **pytest 8.0 or later** in [`pyproject.toml`](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/pyproject.toml#L29-L30) and [`requirements-dev.txt`](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/requirements-dev.txt#L1-L2).

The install step follows the pinned [Package workflow](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/.github/workflows/package.yml#L18-L27). Dependency versions may vary between runs. Record the versions installed in your receipt.

Each block creates a fresh temporary checkout, verifies the full SHA and checks that the working tree is clean. It then runs the two authorise-only test files named in the [pinned README](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/README.md#L65-L75).

Skip the README’s [install-from-tag command](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/README.md#L77-L85). It installs `v0.1.1`.

## 2a. Linux or macOS

**Linux:** [Builder-reported internal repeat](https://github.com/LalaSkye/commit-gate-core/pull/42#issuecomment-7129743859). 12 passed, 0 failed at tested commit `610d155`, using guide revision `4ad2fc8`. See the [outside reviewer’s run](#independent-linux-run) below.

**macOS:** untested.

```bash
set -eu
target=610d155232fbc3f590ed40656e48403ef4d20dcf
test_root="$(mktemp -d)"
git clone --no-checkout https://github.com/LalaSkye/commit-gate-core.git "$test_root/repo"
git -C "$test_root/repo" fetch origin "$target"
git -C "$test_root/repo" checkout --detach "$target"
test "$(git -C "$test_root/repo" rev-parse HEAD)" = "$target"
test -z "$(git -C "$test_root/repo" status --porcelain)"
git -C "$test_root/repo" rev-parse HEAD
python3 -m venv "$test_root/venv"
. "$test_root/venv/bin/activate"
python --version
python -m pip install --upgrade build pytest
python -m pip show build pytest
cd "$test_root/repo"
PYTHONPATH=src python -m pytest tests/test_authorize.py tests/test_beau_failure_classes.py -q
```

If setup stops before pytest runs, record the step and its exact message.

## 2b. Windows PowerShell

**Windows:** untested.

If `python` resolves to the wrong version and you have both the Windows Python launcher and Python 3.11 installed, use `py -3.11 -m venv $venv` for the virtual environment creation step. Record the exact command you used.

```powershell
$ErrorActionPreference = "Stop"
$target = "610d155232fbc3f590ed40656e48403ef4d20dcf"
$testRoot = Join-Path $env:TEMP ("commit-gate-repro-" + [guid]::NewGuid().ToString("N"))
$repo = Join-Path $testRoot "repo"
$venv = Join-Path $testRoot "venv"
New-Item -ItemType Directory -Path $testRoot | Out-Null
git clone --no-checkout https://github.com/LalaSkye/commit-gate-core.git $repo
if ($LASTEXITCODE -ne 0) { throw "git clone failed with exit code $LASTEXITCODE" }
git -C $repo fetch origin $target
if ($LASTEXITCODE -ne 0) { throw "git fetch failed with exit code $LASTEXITCODE" }
git -C $repo checkout --detach $target
if ($LASTEXITCODE -ne 0) { throw "git checkout failed with exit code $LASTEXITCODE" }
$actual = (git -C $repo rev-parse HEAD)
if ($LASTEXITCODE -ne 0) { throw "git rev-parse failed with exit code $LASTEXITCODE" }
$actual = $actual.Trim()
if ($actual -ne $target) { throw "Expected $target, got $actual" }
$worktreeStatus = git -C $repo status --porcelain
if ($LASTEXITCODE -ne 0) { throw "git status failed with exit code $LASTEXITCODE" }
if ($worktreeStatus) { throw "Checkout is not clean" }
git -C $repo rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw "git rev-parse failed with exit code $LASTEXITCODE" }
python -m venv $venv
if ($LASTEXITCODE -ne 0) { throw "python -m venv failed with exit code $LASTEXITCODE" }
$python = Join-Path $venv "Scripts\python.exe"
& $python --version
if ($LASTEXITCODE -ne 0) { throw "python --version failed with exit code $LASTEXITCODE" }
& $python -m pip install --upgrade build pytest
if ($LASTEXITCODE -ne 0) { throw "pip install failed with exit code $LASTEXITCODE" }
& $python -m pip show build pytest
if ($LASTEXITCODE -ne 0) { throw "pip show failed with exit code $LASTEXITCODE" }
Push-Location $repo
$env:PYTHONPATH = "src"
& $python -m pytest tests/test_authorize.py tests/test_beau_failure_classes.py -q
$testExit = $LASTEXITCODE
Pop-Location
if ($testExit -ne 0) { exit $testExit }
```

If setup stops before pytest runs, record the step and its exact message.

## 3. Return receipt

Copy this receipt and record what actually happened. Use “unknown” for any field you cannot establish.

```text
Guide revision (commit SHA from the guide permalink):
Tested SHA:
OS and version:
Python version:
pip version:
build version:
pytest version:
Exact commands:
Tests passed:
Tests failed:
Other test totals / skipped:
Mismatch or failure (quote exactly, or “none”):
```

## What a pass shows

A pass records the outcome of the two documented test files at the pinned commit on your platform. The [pinned README’s claim boundary](https://github.com/LalaSkye/commit-gate-core/blob/610d155232fbc3f590ed40656e48403ef4d20dcf/README.md#L87-L99) applies in full.

## Who ran it matters

- An **internal repeat** is a run by the repository owner or tools working for them.
- An **independent reproduction** is a run of the same pinned commit by an outside reviewer in their own environment, with their own receipt.

If that’s you, thank you. Your receipt is the evidence.


## Issue #33 reproduction

**Tested commit:** `658e9337ea358cb15e7648f57a896d7c4f1189b8`

**Scope:** Unreleased authorise-only v0.2.0 prepare, including optional Ed25519
verification and the explicitly provisioned SQLite nonce ledger. Preserve the
earlier baseline above; do not substitute this SHA into its receipt.

Evidence: the [maintainer report](https://github.com/LalaSkye/commit-gate-core/issues/33#issuecomment-7243519131)
records 75 passed on Python 3.12.14. The [independent reviewer report](https://github.com/LalaSkye/commit-gate-core/issues/33#issuecomment-7253365818)
by Teamthy (Olusanya Timothy) records 12 baseline tests passed, 9 issue #33
tests passed, and 75 tests passed in the full suite on each of Python 3.11.18
and 3.13.18 (Ubuntu 24.04, pytest 9.2.0, cryptography 50.0.2).
The full-suite total includes the targeted tests; do not sum the three counts.
The reviewer also reports a separate eight-process test with exactly one
authorisation. This extra test is not part of the commands below.

### Linux reproduction instructions

Requires Git, Python 3.11 or newer with venv, and access to GitHub and the
package index. The pinned [pyproject.toml](https://github.com/LalaSkye/commit-gate-core/blob/658e9337ea358cb15e7648f57a896d7c4f1189b8/pyproject.toml)
defines the `dev` extra (pytest and cryptography). These instructions are
prepared from the pinned configuration and reviewer report; this exact
documentation revision has not yet been rerun. Other platforms are not
established by the cited issue #33 reports.

```bash
set -eu
target=658e9337ea358cb15e7648f57a896d7c4f1189b8
test_root="$(mktemp -d)"
git clone --no-checkout https://github.com/LalaSkye/commit-gate-core.git "$test_root/repo"
git -C "$test_root/repo" fetch origin "$target"
git -C "$test_root/repo" checkout --detach "$target"
test "$(git -C "$test_root/repo" rev-parse HEAD)" = "$target"
test -z "$(git -C "$test_root/repo" status --porcelain)"
git -C "$test_root/repo" rev-parse HEAD
python3 -m venv "$test_root/venv"
. "$test_root/venv/bin/activate"
cd "$test_root/repo"
python --version
python -m pip --version
python -m pip install -e '.[dev]'
python -m pip show pytest cryptography
python -m pytest tests/test_authorize.py tests/test_beau_failure_classes.py -q
python -m pytest tests/test_issue_33.py -v
python -m pytest -q
```

Reference counts are 12, 9, and 75 respectively, not guaranteed results on a
different environment. Record the guide revision and tested SHA separately,
OS, Python/pip/pytest/cryptography versions, exact commands, each test total,
and any errors or mismatch. If setup fails, report the actual failing step.

### Claim boundary

Signature verification does not establish current authority by itself.
One-use across workers and restart depends on sharing the same intact,
explicitly provisioned ledger. Ordinary startup refuses missing files or
tables; different or recreated files do not share spent nonces. Uncertain
audit-write outcomes were not tested by the cited reviewer and are outside
the demonstrated safe-retry guarantee. No claim of production readiness,
compliance, certification, external consequence prevention or universal
enforcement. Issue #33 remains open.

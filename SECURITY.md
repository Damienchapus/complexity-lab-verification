# Reporting a vulnerability

> 🔬 The laboratory, online: **[complexity-lab.org](https://complexity-lab.org)**

## Where to write

**contact@complexity-lab.org** — please do not open a public issue for an
exploitable flaw.

Reply within **7 days**. If you have heard nothing after that, write again: this
repository is held by a non-profit association, not by an on-call team.

## What counts as a vulnerability here

This package is neither a service nor a server: it exposes no port, reads no
remote input and holds nobody else's data. The flaws we care about are therefore
of another kind.

**Serious — a check that lies:**

- a way to alter a link in the chain without `verify_chain.py` declaring it
  BROKEN;
- a way to get a wrong figure past the watchdog;
- a way to backdate a pre-registration, or to write a verdict before the
  measurement it judges;
- a recipe that re-reads a summary instead of recomputing, and still passes the
  tests.

**Also serious:**

- arbitrary code execution triggered by an `affirmations.json` file or a recipe,
  beyond what the user wrote themselves;
- a secret present in the repository or in its history.

**Out of scope:**

- the fact that a local seal does not prove priority against a third party — that
  is not a flaw, it is written in the README and it is the whole reason the
  external anchor exists;
- the `data/secret.key` key: it is local, generated on the first certificate, and
  authenticates nothing beyond "this certificate comes from this installation";
- the fact that the `demo/` dataset describes an effect hard-coded in its own
  generator: that is deliberate, and the README says so.

## If you find a secret in the history

Write to us **before** publishing its value, even partially. The key will be
revoked and replaced, and the report will then be made public once the revocation
is done.

## Supported versions

The `main` branch only. There is no backporting: the repository is small and
updates as a whole.

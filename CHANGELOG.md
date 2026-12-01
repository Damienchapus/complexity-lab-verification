# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Semantic versioning.

## [Unreleased]

## [1.1.0] — 2026-12-01

The documents speak the language of the people who read them, and the first screen now shows a run instead of describing one.

### Changed
- **The documents are now in English** (README, CONTRIBUTING, SECURITY,
  CODE_OF_CONDUCT, this changelog), with a French summary kept at the end of the
  README. A research repository is read in English, and the link to the
  laboratory — [complexity-lab.org](https://complexity-lab.org) — now appears at
  the top of every document. Identifiers and in-code comments stay in French:
  renaming them would move the syntactic provenance fingerprints already sealed
  in the chain.
- The association is described as **filed** with the prefecture on 28 November
  2026 **with registration pending**, not as "registered": the receipt has not
  arrived yet, and a status one does not hold is not a status one claims.

### Added
- `CITATION.cff`: the repository is citable, with the author's ORCID.
- Continuous integration (`.github/workflows/tests.yml`): the 27 tests on
  Python 3.11, 3.12 and 3.13, plus the three demonstration commands from the
  README, on every push and every Monday.
- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, this changelog.
- `docs/ARCHITECTURE.md`: what each module does, and why it exists.
- Issue templates, including "A figure is wrong".

- The README opens on a **sixty-second run**: clone, one command, the real
  output, then the run that fails on purpose. It also states why the tool
  answers in French — its source is what the chain fingerprints.

### Moved
- `AUDIT-AVANT-PUBLICATION.md` → `docs/AUDIT-AVANT-PUBLICATION.md`, with an
  update note: it described the state "nothing is published", which has not been
  true since 28 November 2026.

## [1.0.0] — 2026-11-28

First release. The verifiability layer extracted from a research laboratory,
with no data and no application domain whatsoever.

### Contents
- **Ledger of recomputable claims** (`core/ledger.py`) on a SHA-256 chain: every
  published figure carries the recipe that recomputes it, and a figure with no
  recipe is counted as debt rather than deleted.
- **Watchdog** (`outils/chien_de_garde.py`): re-derives every declared figure
  from the raw data, reports the gaps, and records its pass in the chain.
- **Sealed pre-registration** (`outils/preenregistrer.py`): the prediction enters
  the chain before the computation; the verifier refuses to seal when no quantity
  is measurable.
- **Provenance fingerprint** (`core/provenance.py`): targeted and syntactic, it
  moves when a threshold moves, not when a comment is added.
- **Refutation kit** (`outils/refutation.py`): seven objections, a check executed
  for each, the seventh declared unanswerable — a test fails if the dossier
  pretends to answer it.
- **Priority** (`outils/anteriorite.py`) and **Bitcoin anchoring**
  (`outils/ancrer_bitcoin.py`, OpenTimestamps): the only file in the package that
  reaches the network, and it sends only 32 bytes of hash.
- **Integrity check** (`verify_chain.py`): INTACT / BROKEN verdict and an
  HMAC-SHA256 certificate.
- A fabricated demonstration dataset (`demo/`) and 27 tests.

### Deliberately not included
No data, no application domain, no scientific result, no secrets, no interface.
The reasons are detailed in the README.

# Architecture

*3,279 lines of Python, two dependencies, no service. This document says what
each file does, and above all **why it exists** — that is, which real defect it
prevents.*

> 🔬 The laboratory, online: **[complexity-lab.org](https://complexity-lab.org)**

---

## Overview

```
                     raw data (demo/mesures-brutes.csv)
                                    │
                                    ▼
      affirmations.json  ──▶  recettes/<module>.py  ──▶  recomputed value
      (published text,            (redoes the computation)        │
       value, tolerance,                                          │
       recipe, source)                                            ▼
              │                                        gap? ──▶ reported
              └──────────────▶  outils/chien_de_garde.py  ───────────┐
                                                                     │
   prediction sealed BEFORE the computation                          │
   outils/preenregistrer.py  ─────────────────────────────┐          │
                                                          ▼          ▼
   syntactic fingerprint of the code             core/ledger.py (SHA-256 chain)
   core/provenance.py  ──────────────────────────────────▶   │
                                                              ├─▶ verify_chain.py
   seven objections, checked                                  │     INTACT / BROKEN
   outils/refutation.py  ────────────────────────────────────┤     + HMAC certificate
                                                              │
   seal of a document                                         │
   outils/anteriorite.py  ───────────────────────────────────┘
              │
              ▼
   outils/ancrer_bitcoin.py  ──▶  OpenTimestamps  ──▶  Bitcoin blockchain
   (the only file that reaches the network: 32 bytes of hash, never the content)
```

ℹ️ **Identifiers and in-code comments are in French**, as is the laboratory that
produced them: `chien_de_garde` = watchdog, `preenregistrer` = preregister,
`anteriorite` = priority, `recettes` = recipes, `affirmations` = claims,
`scelles` = seals, `chaine` = chain, `maillons` = links. Renaming them would move
the syntactic provenance fingerprints that are already sealed in the chain, so
they stay.

---

## `core/` — the machinery

### `core/ledger.py` (349 lines)

The ledger, and the hash chain that makes it non-rewritable. Every write computes
`SHA-256(content + fingerprint of the previous link)`: altering a past link
breaks every following one, and `verify_chain.py` says so.

**The defect prevented.** A researcher quietly correcting a past value, in good
faith included, because "it was only a typo". The chain does not stop them: it
makes the correction visible, dated, and distinct from the original measurement.

**What it does not do.** It does not hold against a third party. A local chain
proves integrity — its keeper can no longer rewrite their own past — never
priority. Hence the external anchor.

### `core/provenance.py` (253 lines)

The fingerprint of the code that produced a result. It is **targeted** (only the
files that actually determine the value) and **syntactic** (computed on the
syntax tree of the code, not on its bytes).

**The defect prevented — both at once.** A fingerprint over the bytes moves when
a comment is added: the alert fires all the time, and one learns to ignore it. A
fingerprint that is too broad does the same. A fingerprint over the single "main"
file does not move when the threshold that moved lives in a neighbouring module:
the alert never fires. The compromise kept here moves when a constant or a
threshold moves, and not otherwise.

### `core/config.py` (100 lines)

Reads `config.yaml`. Paths, tolerances, location of the ledger.

---

## `outils/` — the five gestures

### `outils/chien_de_garde.py` (655 lines) — the biggest file, and rightly so

It re-reads `affirmations.json`, **redoes** each computation from the raw data,
compares against the published value, and reports the gap together with the exact
place where the sentence sits. It also checks that the files and the commands
cited in the documentation exist and compile. Then it records its pass in the
chain: the history of gaps found **and fixed** is not rewritable.

**The defect prevented.** Silent drift. A figure stays in a document for months
after the computation it came from has changed. Nobody is lying; the figure has
simply become false, and nothing says so.

**To watch it fail**, which is the most instructive run: change `1.854` to `9.9`
in `demo/affirmations.json` and run it again.

### `outils/preenregistrer.py` (503 lines)

Seals a prediction into the chain **before** the computation, with the
fingerprint of the code as it stood. The verdict comes afterwards, and presents
itself as **partial** if a quantity could not be measured.

**The defect prevented — two defects.** The explanation found afterwards: measure
first, then decide what counted as success. And absence dressed up as a result:
the verifier **refuses to seal** a verdict when no quantity is measurable,
because a missing measurement is not a zero out of zero.

### `outils/refutation.py` (341 lines)

The seven objections a serious team will raise, and for each one a check that
**executes**. The seventh — "your model is not reality" — is declared
**unanswerable**, and a test fails if the dossier pretends to answer it.

**The defect prevented.** The defence file that manufactures confidence: seven
objections, seven answers, therefore all is well. An objection that cannot be
answered must stay unanswered in the dossier.

### `outils/anteriorite.py` (203 lines)

Seals a document into the chain and states **exactly what that does not prove**.
That last part is not modesty: without it, a local seal reads as an opposable
proof, which it is not.

### `outils/ancrer_bitcoin.py` (312 lines)

Anchors a fingerprint through OpenTimestamps. **The only file in the package that
reaches the network.** It never goes out on its own — it has to be called
explicitly — and it sends only 32 bytes of hash, never the content.

This is what turns integrity (which holds against oneself) into priority (which
holds against a third party). The full attestation takes a few hours: the time
for the transaction to be confirmed.

---

## `verify_chain.py` (44 lines)

```bash
python verify_chain.py --certificat
```

Verdict **INTACT / BROKEN**, head hash, and a JSON certificate signed with
HMAC-SHA256 using a local key (`data/secret.key`, created on first call, excluded
by `.gitignore`).

⚠️ The key is local. The certificate attests "this ledger comes from this
installation and has not been rewritten", nothing more.

---

## `recettes/` — the extension point

A recipe is a function `f(cfg, *args) -> float | None` in a module under
`recettes/`, called through the declaration `calcul:<module>:<function>`.
`recettes/demo.py` (197 lines) shows five of them.

The other families shipped, which require no code: `chaine:ok`,
`compteur:<table>`, `maillons:<type>`, `scelles:<quantity>`, `tests:pytest`.

**The two rules that carry the whole device:**

1. A recipe **redoes** the computation from the raw data. It never re-reads a
   summary that has already been written — otherwise it is checking that a copy
   is faithful to a copy, which is always true and measures nothing.
2. A recipe with **nothing** to measure returns `None`, **never zero**. Zero is a
   plausible value for a count: a broken recipe that returns zero gets published
   as a measurement.

---

## `tests/` — 27 tests

`test_chaine.py` (92 lines) exercises the chain: an altered link must break the
verification. `test_verification.py` (228 lines) exercises the rules above —
including the one that fails the suite if the refutation kit pretends to answer
the seventh objection.

They run in under a second, with no network and no service.

---

## `demo/` — a fabricated dataset, and what must not be concluded from it

`demo/resultats.json` describes an effect **hard-coded in its own generator**.
Reading it as a discovery would be exactly the mistake this package exists to
prevent. It is there so that the machinery runs on your machine in a minute, and
for nothing else.

---

## What the architecture cannot do

None of these modules catches a false interpretation of a correct figure, shaky
reasoning, or a conclusion drawn too broadly from a sound measurement. For those,
no automaton exists: someone has to read.

And no component is novel taken alone — hash-chained ledgers, pre-registration,
public timestamping and code fingerprinting are all established. What is offered
here is the **assembly**, built and runnable.

# Contributing

> 🔬 The laboratory, online: **[complexity-lab.org](https://complexity-lab.org)**

Thank you for the interest. This repository is small and deliberately austere:
it exists to make a piece of research checkable by someone who does not trust
its author. The most useful contributions are therefore not features, but
**refutations**.

## The most valuable contribution: showing that a figure is wrong

If you run the watchdog and it lets a discrepancy through, or if you find a
recipe that re-reads a summary instead of redoing the computation, open an issue
of type **"A figure is wrong"**. That is the heart of the device: a verifier
that is never caught out has never been tested.

Say what you ran, what you expected, what you got, and your Python version. A
reproducible example beats a description.

## Before opening a pull request

```bash
pip install -r requirements.txt
python -m pytest tests -q        # 27 tests must pass
python outils/chien_de_garde.py  # no discrepancy reported
```

Continuous integration re-runs both commands on Python 3.11, 3.12 and 3.13, plus
the three demonstration commands from the README.

## The rules that carry the device

They are not style preferences: each one comes from a defect that was actually
committed, and the tests enforce them.

1. **A recipe redoes the computation from the raw data.** It never re-reads a
   summary that has already been written, otherwise it is checking that a copy is
   faithful to a copy.
2. **A recipe with nothing to measure returns `None`, never zero.** Zero is a
   plausible value for a count: a broken recipe that returns zero gets published
   as a measurement.
3. **A verdict is not written before the measurement.** The pre-registration
   enters the chain first; the verifier refuses to seal an empty verdict.
4. **No figure without its recipe.** A figure with no recipe is counted as debt
   and displayed as such, never deleted.
5. **Atomic writes.** Write beside, then replace (`os.replace`). Never open a
   file for writing ahead of a computation that can fail.
6. **No secrets, ever.** No API key, no token, no `.env`. The only key in the
   device is generated locally and excluded by `.gitignore`. If you discover one
   in the history, see [SECURITY.md](SECURITY.md).

## What will be declined

- An extra dependency, barring a decisive argument. The package stands on the
  standard library, `pyyaml` and `pytest`: that is what makes it auditable.
- A server, a web interface, an external database. This layer is read from the
  command line, and that is what makes it verifiable by a third party.
- A network call. `outils/ancrer_bitcoin.py` is the only file that reaches out,
  it sends only 32 bytes of hash, and it never goes out on its own.
- A claim the package cannot keep. The README states explicitly what the device
  does not prove; that list must not shrink without evidence.

## Language

The documents are in English, because a research repository is read in English.
**Identifiers and in-code comments are in French**, as is the laboratory that
produced them (`chien_de_garde` = watchdog, `preenregistrer` = preregister,
`recettes` = recipes). Renaming them would move the syntactic provenance
fingerprints that are already sealed in the chain, so they stay.

Issues and pull requests in either language are welcome — answer in whichever
comes naturally to you.

## Licence

By contributing, you agree that your contribution is published under the
repository's Apache 2.0 licence.

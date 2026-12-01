## What this pull request changes

<!-- One sentence. The detail comes after. -->

## Why

<!-- The defect observed, or what was missing. If it is a refutation of a
     published figure, say which one and attach the command that shows it. -->

## Checks

- [ ] `python -m pytest tests -q` — the 27 tests pass
- [ ] `python outils/chien_de_garde.py` — no discrepancy reported
- [ ] No dependency added (or: the reason is explained above)
- [ ] No secret, no key, no token, no personal absolute path
- [ ] The rules in `CONTRIBUTING.md` are respected — in particular: a recipe
      recomputes from the raw data, and returns `None` rather than zero when
      there is nothing to measure

## What this does not do

<!-- What the change leaves open, so that nobody discovers it later. -->

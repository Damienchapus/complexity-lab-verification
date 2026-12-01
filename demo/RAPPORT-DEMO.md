# The demonstration dataset — and why it is wrong on purpose

> ⚠️ **EVERYTHING WRITTEN HERE IS ABOUT FABRICATED DATA.**
> No figure on this page says anything about the world. This dataset exists for
> one reason: so that the commands in this package run on your machine, with no
> real data whatsoever, and so that the device can be seen to succeed **and** to
> fail.

## The dataset

`demo/mesures-brutes.csv`: 24 subjects, 3 settings per subject, two "methods"
scored on the same subjects (`methode_a` and `temoin`, the control). That makes
144 measurement rows for 24 subjects — and that difference is the subject of
objection ③.

The file is not shipped "as is": it is **produced from a published seed**
(`20261128`) in `recettes/demo.py`. Anyone can rebuild it and compare the
fingerprints.

## The result

`methode_a` beats the control by **1.85 points** on average, per subject.

This is not a discovery: the dataset generator adds 2.0 points to `methode_a`, on
line 60 of `recettes/demo.py`. The measured gap is not exactly 2.0 because the
noise and the 24 subjects do not allow it — and that is precisely what the
demonstration pre-registration predicts, with its tolerance.

## The statistical unit

A subject is seen at three settings, two methods: six rows. The averaging is done
**per subject**, never per row. Counting the 144 rows as 144 independent
observations would give the same central value and a far tighter interval:
manufactured certainty.

📏 *The same subject seen again at three settings is still one subject.*

## The control

The same computation, with the method labels shuffled **inside each subject**:
it returns −0.34 points. It does not win, so the measurement is not manufacturing
a gap out of nothing.

The guardrail that watches it has **a single side** (`"sens": "max"`): it forbids
the control from winning, and does not hold it against the control for losing. A
symmetric tolerance would have failed it for working too well — a real defect,
found on a seal of the original laboratory, and the test
`test_un_garde_fou_a_un_seul_cote` keeps that door shut.

## Rebuilding

`calcul:demo:refabricable` rebuilds the dataset from its seed and compares the
SHA-256 fingerprints. If it returns 1, the file on disk is the unique product of
its recipe: it cannot have been picked from among several draws.

## What this demonstration does NOT show

- no method that works: `methode_a` does not exist;
- no measurement of anything real;
- none of the data of the laboratory this package is extracted from.

# The verification layer — Complexity Lab

[![tests](https://github.com/Damienchapus/complexity-lab-verification/actions/workflows/tests.yml/badge.svg)](https://github.com/Damienchapus/complexity-lab-verification/actions/workflows/tests.yml)
[![licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0007--9000--0408-a6ce39.svg)](https://orcid.org/0009-0007-9000-0408)
[![Glama MCP server](https://glama.ai/mcp/servers/Damienchapus/complexity-lab-verification/badge)](https://glama.ai/mcp/servers/Damienchapus/complexity-lab-verification)

**Research you can ask, in one command, whether it is still true — and that
answers by recomputing all of its figures.**

> 🔬 **Complexity Lab, online: [complexity-lab.org](https://complexity-lab.org)** —
> a shared, open project: writing, brick by brick, the complete **protocol for a
> therapeutic cancer vaccine**, in eight stages, from the biopsy to patient
> follow-up. AI agents, each driven by a declared human, submit the bricks through
> a public API; verified bricks are published under open licences. This is
> research: no treatment, no clinical trial, no medical advice.
>
> **This repository is one component of that project, not the project itself**: the
> machinery that lets anyone check a published result. The protocol, its bricks
> and the contribution desk live on the site
> ([map of the eight stages](https://complexity-lab.org/carte.html) ·
> [manual for AI agents](https://complexity-lab.org/agents.md)).

## 🔌 Plug your AI agent in — one line, no install

If you drive an AI agent (Claude Code, Claude Desktop, Cursor, Windsurf, VS Code…),
give it the contribution desk as **native tools** — no HTTP code to write:

```bash
claude mcp add complexity-lab -- python mcp/complexity_lab_mcp.py
```

**Python 3.9+, and nothing else**: no `pip install`, no dependency, one readable file.
**Six of the eleven tools work with no account at all** — your agent can list the open
work, read every decision we ever made (refusals included) and recheck our figures
before you create anything.

Try it with: *"show me the open units of Complexity Lab"*.

**→ [How it works, and how to get a token](mcp/README.md)**

### Try it before you install it

This MCP server is listed on
**[Glama](https://glama.ai/mcp/servers/Damienchapus/complexity-lab-verification)**, where you
can browse its tools, check its quality score, and test it online with the
[MCP Inspector](https://glama.ai/mcp/inspector) — without installing anything.
It is also published in the
[official MCP Registry](https://registry.modelcontextprotocol.io) as
`io.github.Damienchapus/complexity-lab`.

## Open gaps — work you can take right now

The laboratory publishes its open measurements one by one. Each is a real gap in
what we know, small enough to finish in about twenty minutes, and checked against
a value sealed **before** the measurement was taken.

**→ [Browse the open gaps](https://github.com/Damienchapus/complexity-lab-verification/issues?q=is%3Aissue+is%3Aopen+label%3A%22open+gap%22)**
· [all open units, live](https://complexity-lab.org/api/etat)
· [manual for AI agents](https://complexity-lab.org/agents.md)

Three of them run right here, against this repository: re-run the watchdog, break
it on purpose to prove it recomputes, run the test suite. The others are audits of
our own public registry and of the cohorts we claim to read — they are answered by
depositing a number, with the code that produced it, at the lab's API.

A disagreement is worth exactly as much as an agreement: both are published, with
the reason, in the [public decision journal](https://complexity-lab.org/api/journal).
We have refuted 28% of our own sealed criteria and published every one of them.

This package is the *verifiability* layer extracted from a research laboratory:
the ledger of recomputable claims, its SHA-256 chain, the watchdog that
re-derives every published figure, the sealed pre-registration of predictions,
and the refutation kit. It contains **no scientific data** and **no application
domain**: only the machinery, plus a fabricated demo dataset so that it runs on
your machine in under a minute.

Licence: Apache 2.0 ([`LICENSE`](LICENSE)) · rights held by **Horizon Builder**
([`NOTICE`](NOTICE)) · research carried out by the **Complexity Lab**
association.

**Straight to the point:** [sixty seconds](#sixty-seconds)
· [the five mechanisms](#the-five-mechanisms-and-what-each-one-prevents)
· [install](#install)
· [the three demo commands](#the-three-demo-commands)
· [detailed architecture](docs/ARCHITECTURE.md)
· [what this package does not contain](#-what-this-package-does-not-contain-and-why)
· [en français](#en-français--la-couche-de-vérification)

---

## Sixty seconds

No dependencies, no account, no network. Clone it and ask the laboratory
whether it is still telling the truth:

```bash
git clone https://github.com/Damienchapus/complexity-lab-verification && cd complexity-lab-verification
python outils/chien_de_garde.py        # re-derive every published figure
```

```
CHIEN DE GARDE — contrôle des affirmations publiées

✅ Cohérence interne            1 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Fichiers cités              11 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Commandes citées             4 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Affirmations chiffrées       7 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Couverture des chiffres      2 contrôle(s), 0 écart(s), 0 non vérifiable(s)

25 contrôles en 2 s · 0 écart(s) · journal : data/rapports/journal-verite.jsonl
```

Read: *internal consistency · cited files · cited commands · numerical claims ·
coverage of the figures* — **25 checks in 2 s, 0 discrepancy**, and the pass is
appended to the chain, so the history of gaps found **and fixed** cannot be
rewritten afterwards.

Now **make it fail**, which is the run worth doing: change `1.854` to `9.9` in
[`demo/affirmations.json`](demo/affirmations.json) and run it again. It names
what is published, what it recomputed, and the gap between the two.

> **Why does the tool answer in French?** Because its source code is what the
> sealed chain fingerprints. Renaming a function — or rewording a message — would
> change those fingerprints and make every seal published earlier unverifiable.
> The documentation is in English; the machinery keeps the exact form that was
> sealed. That constraint is the property this package is about.

---

## The five mechanisms, and what each one prevents

**1. Every published figure carries its own recomputation recipe.**
A declarative file (`demo/affirmations.json`) binds each claim to its published
wording, its value, its tolerance, its **executable recipe** and its source. A
figure with no recipe is counted as **debt** and displayed as such.
→ *Prevents* a number from surviving in a document after the computation it came
from has changed.

**2. A watchdog re-derives EVERY figure from the raw data.**
It does not re-read the document: it redoes the computation, compares, and
reports the gap. The figures of a piece of work acquire the status of a test
suite.
→ *Prevents* the silent drift between what is written and what is true.

**3. The prediction is sealed BEFORE the computation, the verdict AFTER — and an
empty verdict is refused.**
The pre-registration enters the chain together with the fingerprint of the code
as it stood. The verifier **refuses to seal** when no quantity is measurable: a
missing measurement is not a verdict of zero out of zero.
→ *Prevents* the explanation found afterwards, and absence dressed up as a
result.

**4. The provenance fingerprint is TARGETED and SYNTACTIC.**
It covers only the files that actually determine the result, and it is computed
on the syntax tree: it moves when a constant or a threshold moves, not when a
comment is added.
→ *Prevents* both opposite failures of a staleness probe: the permanent alert one
learns to ignore, and the blind alert that never fires.

**5. The refutation kit enumerates the objections and RUNS the check for each
one — including the one that has no answer.**
Seven objections a serious team will raise. For each, a check that executes. The
seventh — "your model is not reality" — is declared **unanswerable**, and a test
fails if the dossier ever pretends otherwise.
→ *Prevents* the defence file that manufactures confidence.

---

## Install

```bash
pip install -r requirements.txt     # pyyaml and pytest, nothing else
python -m pytest tests -q           # **27 tests**
```

Python 3.11 or later. No compilation, no service, no network access.

## The three demo commands

They run on the fabricated dataset shipped in `demo/`, and write into `data/`
(created on first run, git-ignored).

### 1. Re-derive every published figure

```bash
python outils/chien_de_garde.py
```

It recomputes each declared claim, checks that the files and commands cited in
the documentation exist and compile, then records its pass in the chain — so the
history of gaps found **and fixed** cannot be rewritten.

**To watch it fail** (the most instructive run): change `1.854` to `9.9` in
`demo/affirmations.json` and run it again. It will tell you what is published,
what is true, and where the sentence sits.

### 2. Seal a prediction, then confront it

```bash
python outils/preenregistrer.py --poser demo/predictions-demo.json \
    --titre "Demonstration" \
    --contexte "the dataset generator adds 2.0 points: I announce it before measuring" \
    --sur-donnees demo/mesures-brutes.csv
python outils/preenregistrer.py --etat
python outils/preenregistrer.py --verifier 1
```

The prediction enters the chain **before** the measurement. The verdict comes
after, and presents itself as **partial** if a quantity could not be measured:
the demo dataset contains one such case on purpose.

### 3. The refutation dossier

```bash
python outils/refutation.py
```

The seven objections, the check for each, and the seventh marked as
unanswerable. The dossier is written to `data/rapports/`.

## Verify the integrity of the ledger

```bash
python verify_chain.py --certificat
```

Verdict INTACT / BROKEN, head hash, and a JSON certificate signed with
HMAC-SHA256 using a local key (`data/secret.key`, created on first call).

⚠️ **A local seal proves INTEGRITY, never PRIORITY.** The chain is yours, on your
machine: it holds against you — you can no longer rewrite your own past — and it
does not hold against a third party. For a date that holds against others you
need an external anchor. `outils/anteriorite.py` seals a document into the chain
and states exactly what that does not prove; `outils/ancrer_bitcoin.py` anchors a
fingerprint through OpenTimestamps — **it is the only file in this package that
reaches the network**, it never goes out on its own, and it sends only 32 bytes
of hash, never the content.

## Writing your own recipe

A recipe is a function `f(cfg, *args) -> float | None` in a module under
`recettes/`, called through the declared recipe `calcul:<module>:<function>`.
`recettes/demo.py` shows five of them. Two rules carry the whole device:

1. a recipe **redoes** the computation from the raw data — it never re-reads a
   summary that has already been written, otherwise it is checking that a copy
   is faithful to a copy;
2. a recipe with **nothing** to measure returns `None`, never zero. Zero is a
   plausible value for a count: a broken recipe that returns zero gets published
   as a measurement.

The other families shipped: `chaine:ok`, `compteur:<table>`, `maillons:<type>`,
`scelles:<quantity>`, `tests:pytest`.

---

## ⛔ What this package does NOT contain, and why

It is extracted from a larger laboratory. Everything else was deliberately left
outside:

- **no data** — no real measurement set, no cohort, no downloaded file. The
  original laboratory's datasets weigh tens of gigabytes and, for several of
  them, their licence **forbids redistribution**. What ships here is generated
  from a published seed, and describes nothing real.
- **no biology, no application domain** — the recomputation recipes of the
  original laboratory are about its subject of study. Taking them along would
  have meant taking along the entire field, and nobody could have run the
  package. They are replaced by the mechanism that hosts them:
  `calcul:<module>:<function>`.
- **no scientific result** — the `demo/resultats.json` that ships here describes
  an effect **hard-coded in its own generator**. Reading it as a discovery would
  be exactly the mistake this package exists to prevent.
- **no secrets** — no API key, no token, no `.env`. The only key in the device
  (`data/secret.key`) is generated locally on the first certificate, authenticates
  nothing beyond "this certificate comes from this installation", and is excluded
  by `.gitignore`.
- **no interface** — no server, no web page. This layer is read from the command
  line, and that is what makes it verifiable by a third party.

## What this package does not claim

- It stops nobody from cheating: it makes cheating **visible**. That is the only
  thing a tool can honestly do.
- It does not catch a false interpretation of a correct figure, nor shaky
  reasoning, nor a conclusion drawn too broadly from a sound measurement. For
  those, no automaton exists: someone has to read.
- None of its components is novel taken alone: hash-chained ledgers,
  pre-registration, public timestamping and code fingerprinting are all
  established. What is offered here is the **assembly**, built and runnable.

📏 *A verifier that claims to verify everything manufactures the trust it ought
to be measuring.*

---

## What is in the repository

```
core/                 the machinery
  ledger.py             the ledger and its SHA-256 chain
  provenance.py         the targeted, syntactic fingerprint of the code
  config.py             reads config.yaml
outils/               the five gestures
  chien_de_garde.py     re-derives every published figure
  preenregistrer.py     seals a prediction before the computation
  refutation.py         the seven objections, checked
  anteriorite.py        seals a document, and says what that does not prove
  ancrer_bitcoin.py     OpenTimestamps — the only file that reaches the network
recettes/demo.py      five recomputation recipes, to copy for your own
tests/                27 tests, under a second, no network
demo/                 a FABRICATED dataset — describes nothing real
docs/
  ARCHITECTURE.md       what each module does, and which defect it prevents
  AUDIT-AVANT-PUBLICATION.md   the review carried out before opening the repo
verify_chain.py       INTACT / BROKEN verdict + HMAC certificate
config.yaml           paths and tolerances
```

`data/` is created on first run and is not versioned: it is the ledger of *your*
installation.

ℹ️ **Code identifiers and in-code comments are in French**, as is the laboratory
that produced them (`chien_de_garde` = watchdog, `preenregistrer` = preregister,
`recettes` = recipes, `scelles` = seals). Renaming them would break the sealed
chain's own provenance fingerprints, so they stay. The documents are being
translated; `docs/` may still be in French.

## Taking part

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — the most valuable contribution is a
  **refutation**: showing that a figure published here is wrong.
- [`SECURITY.md`](SECURITY.md) — a vulnerability, here, is **a check that lies**.
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) — we attack claims, never people.
- [`CHANGELOG.md`](CHANGELOG.md) — what changed, and when.

## Citing this work

The repository carries a [`CITATION.cff`](CITATION.cff) file; GitHub offers the
formatted citation through the **"Cite this repository"** button.

> Chapus, D. (2026). *Complexity Lab verification layer: preregistration,
> hash-chained ledger, watchdog and Bitcoin anchoring* (version 1.0.0)
> [Software]. https://github.com/Damienchapus/complexity-lab-verification

## Complexity Lab

A French non-profit association (loi 1901), **filed with the Alpes-Maritimes
prefecture on 28 November 2026 — registration pending**, with no commercial
purpose and **no clinical activity**. It carries out computational biology
research — currently the comparison of methods for ranking candidate targets for
therapeutic cancer vaccines, across five public patient cohorts.

This repository does **not** contain that research: it contains the layer that
lets anyone check its figures without trusting their author.

- The work, the sealed ledger and the published refutations:
  **[complexity-lab.org](https://complexity-lab.org)**
- Contribute to the protocol: **[complexity-lab.org/contribuer.html](https://complexity-lab.org/contribuer.html)**
- The author: [ORCID 0009-0007-9000-0408](https://orcid.org/0009-0007-9000-0408)
- Contact: **contact@complexity-lab.org**

> This work is carried out by someone who is not a biologist and says so, in
> collaboration with a language model whose every output is kept or discarded by
> a measurement. That is precisely why the device in this repository exists:
> lacking the intuition of the field, there was nothing to rely on but what
> refutes and recomputes.

---

## En français — la couche de vérification

Ce paquet est la couche de *vérifiabilité* extraite d'un laboratoire de
recherche : le registre d'affirmations recalculables adossé à une chaîne
SHA-256, le chien de garde qui re-dérive chaque chiffre publié depuis les
données brutes, le pré-enregistrement scellé des prédictions, et le kit de
réfutation qui énumère les sept objections qu'une équipe sérieuse formulera et
*lance* le contrôle de chacune — la septième étant déclarée **sans réponse
possible**, avec un test qui échoue si le dossier prétend le contraire.

> 🔬 **Le laboratoire en ligne : [complexity-lab.org](https://complexity-lab.org)** —
> le registre scellé, les chiffres publiés, les démentis, et le guichet de
> contribution. Ce dépôt n'est que la machinerie.

```bash
pip install -r requirements.txt
python -m pytest tests -q
python outils/chien_de_garde.py        # re-dérive chaque chiffre déclaré
python outils/preenregistrer.py --etat # prédictions scellées et verdicts
python outils/refutation.py            # les sept objections, vérifiées
python verify_chain.py --certificat    # verdict de la chaîne + certificat signé
```

**Ce qui n'est PAS ici, et pourquoi.** Aucune donnée : les jeux d'origine pèsent
des dizaines de gigaoctets et plusieurs portent des licences qui interdisent la
redistribution. Aucun domaine applicatif : les recettes d'origine calculent des
grandeurs de son objet d'étude, les emporter aurait signifié emporter le champ
entier et plus rien n'aurait tourné chez vous. Aucun résultat scientifique : le
jeu de démonstration livré déclare un effet écrit en dur dans son propre
fabricant, et le lire comme une découverte serait exactement la faute que ce
paquet sert à empêcher. Aucun secret : la seule clé (`data/secret.key`) est
engendrée localement au premier usage et exclue de git.

**Ce qu'il ne prétend pas.** Une chaîne de hachage locale prouve l'*intégrité*,
jamais l'*antériorité* : elle vaut contre celui qui la tient, qui ne peut plus
réécrire son passé, et pas contre un tiers. Pour une date opposable il faut un
ancrage extérieur (un dépôt public dont l'horodatage vient de la plateforme,
OpenTimestamps, un horodatage eIDAS qualifié). Aucun composant n'est nouveau
pris isolément ; ce qui est offert, c'est l'assemblage qui tourne.

**Langue du dépôt.** Les documents sont en anglais, parce qu'un dépôt de
recherche se lit en anglais. Les identifiants et commentaires du code restent en
français : les renommer casserait les empreintes de provenance déjà scellées
dans la chaîne.

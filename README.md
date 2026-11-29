# La couche de vérification — Complexity Lab

[![tests](https://github.com/Damienchapus/complexity-lab-verification/actions/workflows/tests.yml/badge.svg)](https://github.com/Damienchapus/complexity-lab-verification/actions/workflows/tests.yml)
[![licence Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0007--9000--0408-a6ce39.svg)](https://orcid.org/0009-0007-9000-0408)

**Un travail de recherche dont on peut demander, en une commande, s'il est
encore vrai — et qui répond en refaisant tous ses calculs.**

Ce paquet est la couche de *vérifiabilité* extraite d'un laboratoire de
recherche : le registre d'affirmations recalculables, sa chaîne SHA-256, le
chien de garde qui re-dérive les chiffres publiés, le pré-enregistrement scellé
des prédictions, et le kit de réfutation. Il ne contient **aucune donnée
scientifique** et **aucun domaine applicatif** : seulement la machinerie, et un
jeu de démonstration fabriqué pour qu'elle tourne chez vous en une minute.

Licence : Apache 2.0 ([`LICENSE`](LICENSE)) · droits détenus par **Horizon Builder** ([`NOTICE`](NOTICE)) · recherche menée par l'association **Complexity Lab**.

**Pour aller droit au but :** [les cinq mécanismes](#les-cinq-mécanismes-et-ce-que-chacun-empêche)
· [installation](#installation) · [les trois commandes](#les-trois-commandes-de-démonstration)
· [architecture détaillée](docs/ARCHITECTURE.md)
· [ce que le paquet ne contient pas](#-ce-que-ce-paquet-ne-contient-pas-et-pourquoi)
· [English](#in-english--the-verification-layer)

---

## Les cinq mécanismes, et ce que chacun empêche

**1. Chaque chiffre publié porte sa recette de recalcul.**
Un fichier déclaratif (`demo/affirmations.json`) associe à chaque affirmation :
son texte publié, sa valeur, sa tolérance, sa **recette exécutable** et sa
source. Un chiffre sans recette est compté comme **dette** et affiché comme tel.
→ *Empêche* qu'un nombre survive dans un document après que le calcul dont il
venait a changé.

**2. Un chien de garde re-dérive TOUS les chiffres depuis les données brutes.**
Il ne relit pas le document : il refait le calcul, compare, et signale l'écart.
Les chiffres d'un travail acquièrent le statut d'une suite de tests.
→ *Empêche* le décalage silencieux entre ce qui est écrit et ce qui est vrai.

**3. La prédiction est scellée AVANT le calcul, le verdict APRÈS — et un
verdict vide est refusé.**
Le pré-enregistrement entre dans la chaîne avec l'empreinte du code du moment.
Le vérificateur **refuse de sceller** quand aucune grandeur n'est mesurable :
une absence de mesure n'est pas un verdict de zéro sur zéro.
→ *Empêche* l'explication trouvée après coup, et l'absence déguisée en résultat.

**4. L'empreinte de provenance est CIBLÉE et SYNTAXIQUE.**
Elle ne porte que sur les fichiers qui déterminent réellement le résultat, et
elle est calculée sur l'arbre syntaxique : elle bouge quand une constante ou un
seuil bouge, pas quand un commentaire est ajouté.
→ *Empêche* les deux échecs opposés d'une sonde de péremption : l'alerte
permanente qu'on apprend à ignorer, et l'alerte aveugle qui ne se déclenche
jamais.

**5. Le kit de réfutation énumère les objections et LANCE la vérification de
chacune — y compris celle qui n'a pas de réponse.**
Sept objections qu'une équipe sérieuse formulera. Pour chacune, un contrôle qui
s'exécute. La septième — « votre modèle n'est pas le réel » — est déclarée
**sans réponse possible**, et un test échoue si le dossier prétend y répondre.
→ *Empêche* le dossier de défense qui fabrique de l'assurance.

---

## Installation

```bash
pip install -r requirements.txt     # pyyaml et pytest, rien d'autre
python -m pytest tests -q           # **27 tests**
```

Python 3.11 ou plus. Aucune compilation, aucun service, aucun accès réseau.

## Les trois commandes de démonstration

Elles tournent sur le jeu fabriqué livré dans `demo/`, et écrivent dans `data/`
(créé au premier lancement, ignoré par git).

### 1. Re-dériver tous les chiffres publiés

```bash
python outils/chien_de_garde.py
```

Il recalcule chaque affirmation déclarée, vérifie que les fichiers et les
commandes citées dans la documentation existent et compilent, puis inscrit son
passage dans la chaîne — donc l'historique des écarts trouvés **et corrigés**
n'est pas réécrivable.

**Pour le voir échouer** (c'est le plus instructif) : changez `1.854` en `9.9`
dans `demo/affirmations.json` et relancez. Il dira ce qui est publié, ce qui est
vrai, et où la phrase se trouve.

### 2. Sceller une prédiction, puis la confronter

```bash
python outils/preenregistrer.py --poser demo/predictions-demo.json \
    --titre "Démonstration" \
    --contexte "le fabricant du jeu ajoute 2,0 point : je l'annonce avant de mesurer" \
    --sur-donnees demo/mesures-brutes.csv
python outils/preenregistrer.py --etat
python outils/preenregistrer.py --verifier 1
```

La prédiction entre dans la chaîne **avant** la mesure. Le verdict arrive après,
et se présente comme **partiel** si une grandeur n'a pas pu être mesurée : le
jeu de démonstration en contient une exprès.

### 3. Le dossier de réfutation

```bash
python outils/refutation.py
```

Les sept objections, la vérification de chacune, et la septième marquée sans
réponse possible. Le dossier est écrit dans `data/rapports/`.

## Vérifier l'intégrité du registre

```bash
python verify_chain.py --certificat
```

Verdict INTACTE / CASSÉE, hash de tête, et un certificat JSON signé en
HMAC-SHA256 avec une clé locale (`data/secret.key`, créée au premier appel).

⚠️ **Un scellé local prouve l'INTÉGRITÉ, jamais l'ANTÉRIORITÉ.** La chaîne est la
vôtre, sur votre machine : elle vaut contre vous (vous ne pouvez plus réécrire
votre passé), elle ne vaut pas contre un tiers. Pour une date opposable, il faut
un ancrage extérieur. `outils/anteriorite.py` scelle un document dans la chaîne
et dit exactement ce que cela ne prouve pas ; `outils/ancrer_bitcoin.py` ancre
une empreinte via OpenTimestamps — **c'est le seul fichier de ce paquet qui sort
sur le réseau**, il ne part jamais seul, et il n'envoie que 32 octets de hachage,
jamais le contenu.

## Écrire sa propre recette

Une recette est une fonction `f(cfg, *args) -> float | None` dans un module de
`recettes/`, appelée par la recette déclarée `calcul:<module>:<fonction>`.
`recettes/demo.py` en montre cinq. Deux règles portent tout le dispositif :

1. une recette **refait** le calcul depuis les données brutes — elle ne relit
   jamais un résumé déjà écrit, sinon elle vérifie que la copie est fidèle à la
   copie ;
2. une recette qui n'a **rien** à mesurer rend `None`, jamais zéro. Zéro est une
   valeur plausible pour un compte : une recette cassée qui rend zéro se publie
   comme une mesure.

Les autres familles livrées : `chaine:ok`, `compteur:<table>`,
`maillons:<type>`, `scelles:<grandeur>`, `tests:pytest`.

---

## ⛔ Ce que ce paquet NE contient PAS, et pourquoi

Il est extrait d'un laboratoire plus large. Tout le reste est resté dehors,
volontairement :

- **aucune donnée** — ni jeu de mesures réel, ni cohorte, ni fichier
  téléchargé. Les jeux du laboratoire d'origine pèsent des dizaines de
  gigaoctets et, pour plusieurs d'entre eux, leur licence **interdit la
  redistribution**. Ce qui est livré ici est fabriqué par une graine publiée, et
  ne décrit rien de réel.
- **aucune biologie, aucun domaine applicatif** — les recettes de recalcul du
  laboratoire d'origine portent sur son objet d'étude. Les emporter aurait
  signifié emporter le domaine entier, et personne n'aurait pu faire tourner le
  paquet. Elles sont remplacées par le mécanisme qui les accueille :
  `calcul:<module>:<fonction>`.
- **aucun résultat scientifique** — le `demo/resultats.json` livré décrit un
  effet **écrit en dur dans son propre fabricant**. Le lire comme une découverte
  serait exactement la faute que ce paquet sert à empêcher.
- **aucun secret** — pas de clé d'API, pas de jeton, pas de `.env`. La seule clé
  du dispositif (`data/secret.key`) est générée localement au premier
  certificat, n'authentifie rien d'autre que « ce certificat vient de cette
  installation », et est exclue par `.gitignore`.
- **aucune interface** — pas de serveur, pas de page web. Cette couche se lit en
  ligne de commande, et c'est ce qui la rend vérifiable par un tiers.

## Ce que ce paquet ne prétend pas

- Il n'empêche personne de tricher : il rend la triche **visible**. C'est la
  seule chose qu'un outil puisse faire honnêtement.
- Il n'attrape pas une interprétation fausse d'un chiffre juste, ni un
  raisonnement bancal, ni une conclusion trop large tirée d'une mesure correcte.
  Pour ceux-là, il n'existe pas d'automate : il faut relire.
- Aucun de ses composants n'est nouveau pris isolément : registre en chaîne de
  hachage, pré-enregistrement, horodatage public, empreinte de code sont tous
  établis. Ce qui est offert ici est l'**assemblage**, réalisé et exécutable.

📏 *Un vérificateur qui prétend tout vérifier fabrique la confiance qu'il
devrait mesurer.*

---

## Ce qu'il y a dans le dépôt

```
core/                 la machinerie
  ledger.py             le registre et sa chaîne SHA-256
  provenance.py         l'empreinte syntaxique et ciblée du code
  config.py             lecture de config.yaml
outils/               les cinq gestes
  chien_de_garde.py     re-dérive tous les chiffres publiés
  preenregistrer.py     scelle une prédiction avant le calcul
  refutation.py         les sept objections, vérifiées
  anteriorite.py        scelle un document, et dit ce que cela ne prouve pas
  ancrer_bitcoin.py     OpenTimestamps — le seul fichier qui sorte sur le réseau
recettes/demo.py      cinq recettes de recalcul, à copier pour écrire les vôtres
tests/                27 tests, moins d'une seconde, sans réseau
demo/                 un jeu FABRIQUÉ — ne décrit rien de réel
docs/
  ARCHITECTURE.md       ce que fait chaque module, et quel défaut il empêche
  AUDIT-AVANT-PUBLICATION.md   le contrôle mené avant d'ouvrir le dépôt
verify_chain.py       verdict INTACTE / CASSÉE + certificat HMAC
config.yaml           chemins et tolérances
```

`data/` est créé au premier lancement et n'est pas versionné : c'est le registre
de *votre* installation.

## Participer

- [`CONTRIBUTING.md`](CONTRIBUTING.md) — la contribution la plus précieuse est
  un **démenti** : montrer qu'un chiffre publié ici est faux.
- [`SECURITY.md`](SECURITY.md) — une faille, ici, c'est **un contrôle qui ment**.
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) — on attaque les affirmations,
  jamais les personnes.
- [`CHANGELOG.md`](CHANGELOG.md) — ce qui a changé, et quand.

## Citer ce travail

Le dépôt porte un fichier [`CITATION.cff`](CITATION.cff) ; GitHub en propose la
citation formatée via le bouton **« Cite this repository »**.

> Chapus, D. (2026). *Complexity Lab verification layer: preregistration,
> hash-chained ledger, watchdog and Bitcoin anchoring* (version 1.0.0)
> [Logiciel]. https://github.com/Damienchapus/complexity-lab-verification

## Complexity Lab

Association loi 1901 déclarée en préfecture des Alpes-Maritimes le
**28 novembre 2026**, sans but lucratif et **sans activité de soin**. Elle mène
des recherches en biologie computationnelle — actuellement la comparaison de
méthodes d'ordonnancement de cibles candidates pour les vaccins thérapeutiques
contre le cancer, sur cinq cohortes publiques de patients.

Ce dépôt ne contient **pas** cette recherche : il contient la couche qui permet
d'en vérifier les chiffres sans faire confiance à son auteur.

- Les travaux, le registre scellé et les démentis publiés : **https://complexity-lab.org**
- L'auteur : [ORCID 0009-0007-9000-0408](https://orcid.org/0009-0007-9000-0408)
- Contact : **contact@complexity-lab.org**

> Ce travail est conduit par une personne qui n'est pas biologiste et le dit, en
> collaboration avec un modèle de langage dont chaque sortie est retenue ou
> écartée par une mesure. C'est précisément pourquoi le dispositif de ce dépôt
> existe : n'ayant pas l'intuition du domaine, il n'y avait à quoi se fier que
> ce qui se réfute et se recalcule.

---

## In English — the verification layer

This package is the *verifiability* layer extracted from a research laboratory:
a declarative ledger of **recomputable claims** backed by a SHA-256 hash chain,
a watchdog that re-derives every published figure from the raw data, sealed
pre-registration of predictions, and a refutation kit that states the seven
objections a serious reviewer will raise and *runs* the check for each one — the
seventh being declared **unanswerable**, with a test that fails if the dossier
ever claims otherwise.

```bash
pip install -r requirements.txt
python -m pytest tests -q
python outils/chien_de_garde.py        # re-derive every declared figure
python outils/preenregistrer.py --etat # sealed predictions and their verdicts
python outils/refutation.py            # the seven objections, checked
python verify_chain.py --certificat    # chain verdict + signed certificate
```

**What is NOT here, and why.** No data of any kind: the original datasets are
tens of gigabytes and several carry licences that forbid redistribution. No
application domain: the original recipes compute things about its subject
matter, so shipping them would mean shipping the whole field and nothing would
run for you. No scientific result: the bundled demo declares an effect that is
hard-coded in its own generator, and reading it as a finding would be precisely
the mistake this package exists to prevent. No secrets: the only key
(`data/secret.key`) is generated locally on first use and git-ignored.

**What it does not claim.** A local hash chain proves *integrity*, never
*priority*: it holds against its own keeper, who can no longer rewrite their
past, and not against a third party. For a date that holds against others you
need an external anchor (a public repository whose timestamp comes from the
platform, OpenTimestamps, a qualified eIDAS timestamp). None of the components
is novel in isolation; what is offered is the working assembly.

# Architecture

*3 279 lignes de Python, deux dépendances, aucun service. Ce document dit ce que
fait chaque fichier, et surtout **pourquoi il existe** — c'est-à-dire quel
défaut réel il empêche.*

---

## Vue d'ensemble

```
                     données brutes (demo/mesures-brutes.csv)
                                    │
                                    ▼
      affirmations.json  ──▶  recettes/<module>.py  ──▶  valeur recalculée
      (texte publié,              (refait le calcul)             │
       valeur, tolérance,                                        │
       recette, source)                                          ▼
              │                                        écart ? ──▶ signalé
              └──────────────▶  outils/chien_de_garde.py  ───────────┐
                                                                     │
   prédiction scellée AVANT calcul                                   │
   outils/preenregistrer.py  ─────────────────────────────┐          │
                                                          ▼          ▼
   empreinte syntaxique du code                   core/ledger.py (chaîne SHA-256)
   core/provenance.py  ──────────────────────────────────▶   │
                                                              ├─▶ verify_chain.py
   sept objections vérifiées                                  │     INTACTE / CASSÉE
   outils/refutation.py  ────────────────────────────────────┤     + certificat HMAC
                                                              │
   scellé d'un document                                       │
   outils/anteriorite.py  ───────────────────────────────────┘
              │
              ▼
   outils/ancrer_bitcoin.py  ──▶  OpenTimestamps  ──▶  blockchain Bitcoin
   (seul fichier qui sort sur le réseau : 32 octets de hachage, jamais le contenu)
```

---

## `core/` — la machinerie

### `core/ledger.py` (349 lignes)

Le registre, et la chaîne de hachage qui le rend non réécrivable. Chaque
écriture calcule `SHA-256(contenu + empreinte du maillon précédent)` : modifier
un maillon passé casse tous les suivants, et `verify_chain.py` le dit.

**Le défaut empêché.** Un chercheur qui corrige discrètement une valeur passée,
y compris de bonne foi, parce que « ce n'était qu'une coquille ». La chaîne ne
l'en empêche pas : elle rend la correction visible, datée, et distincte de la
mesure d'origine.

**Ce qu'elle ne fait pas.** Elle ne vaut pas contre un tiers. Une chaîne locale
prouve l'intégrité — son gardien ne peut plus réécrire son passé — jamais
l'antériorité. D'où l'ancrage extérieur.

### `core/provenance.py` (253 lignes)

L'empreinte du code qui a produit un résultat. Elle est **ciblée** (seulement
les fichiers qui déterminent réellement la valeur) et **syntaxique** (calculée
sur l'arbre du code, pas sur ses octets).

**Le défaut empêché — les deux à la fois.** Une empreinte sur les octets bouge
quand on ajoute un commentaire : l'alerte se déclenche tout le temps, et on
apprend à l'ignorer. Une empreinte trop large fait la même chose. Une empreinte
sur le seul fichier « principal » ne bouge pas quand le seuil déplacé est dans
un module voisin : l'alerte ne se déclenche jamais. Le compromis retenu bouge
quand une constante ou un seuil bouge, et pas autrement.

### `core/config.py` (100 lignes)

Lecture de `config.yaml`. Chemins, tolérances, emplacement du registre.

---

## `outils/` — les cinq gestes

### `outils/chien_de_garde.py` (655 lignes) — le plus gros fichier, et c'est normal

Il relit `affirmations.json`, **refait** chaque calcul depuis les données
brutes, compare à la valeur publiée, et signale l'écart avec l'endroit exact où
la phrase se trouve. Il vérifie aussi que les fichiers et les commandes cités
dans la documentation existent et compilent. Puis il inscrit son passage dans la
chaîne : l'historique des écarts trouvés **et corrigés** n'est pas réécrivable.

**Le défaut empêché.** Le décalage silencieux. Un chiffre reste dans un document
des mois après que le calcul dont il venait a changé. Personne ne ment ; le
chiffre est simplement devenu faux, et rien ne le dit.

**Pour le voir échouer**, ce qui est le plus instructif : changez `1.854` en
`9.9` dans `demo/affirmations.json` et relancez.

### `outils/preenregistrer.py` (503 lignes)

Scelle une prédiction dans la chaîne **avant** le calcul, avec l'empreinte du
code du moment. Le verdict arrive après, et se présente comme **partiel** si une
grandeur n'a pas pu être mesurée.

**Le défaut empêché — deux défauts.** L'explication trouvée après coup : on
mesure, puis on décide ce qui comptait comme succès. Et l'absence déguisée en
résultat : le vérificateur **refuse de sceller** un verdict quand aucune
grandeur n'est mesurable, parce qu'une absence de mesure n'est pas un zéro sur
zéro.

### `outils/refutation.py` (341 lignes)

Les sept objections qu'une équipe sérieuse formulera, et pour chacune un
contrôle qui **s'exécute**. La septième — « votre modèle n'est pas le réel » —
est déclarée **sans réponse possible**, et un test échoue si le dossier prétend
y répondre.

**Le défaut empêché.** Le dossier de défense qui fabrique de l'assurance : sept
objections, sept réponses, donc tout va bien. Une objection à laquelle on ne
peut pas répondre doit rester sans réponse dans le dossier.

### `outils/anteriorite.py` (203 lignes)

Scelle un document dans la chaîne et dit **exactement ce que cela ne prouve
pas**. Cette dernière partie n'est pas de la modestie : sans elle, un scellé
local se lit comme une preuve opposable, ce qu'il n'est pas.

### `outils/ancrer_bitcoin.py` (312 lignes)

Ancre une empreinte via OpenTimestamps. **Seul fichier du paquet qui sorte sur
le réseau.** Il ne part jamais seul — il faut l'appeler explicitement — et il
n'envoie que 32 octets de hachage, jamais le contenu.

C'est ce qui transforme l'intégrité (qui vaut contre soi) en antériorité (qui
vaut contre un tiers). L'attestation complète demande quelques heures : le temps
que la transaction soit confirmée.

---

## `verify_chain.py` (44 lignes)

```bash
python verify_chain.py --certificat
```

Verdict **INTACTE / CASSÉE**, hash de tête, et un certificat JSON signé en
HMAC-SHA256 avec une clé locale (`data/secret.key`, créée au premier appel,
exclue par `.gitignore`).

⚠️ La clé est locale. Le certificat atteste « ce registre vient de cette
installation et n'a pas été réécrit », rien d'autre.

---

## `recettes/` — le point d'extension

Une recette est une fonction `f(cfg, *args) -> float | None` dans un module de
`recettes/`, appelée par la déclaration `calcul:<module>:<fonction>`.
`recettes/demo.py` (197 lignes) en montre cinq.

Les autres familles livrées, qui ne demandent pas de code :
`chaine:ok`, `compteur:<table>`, `maillons:<type>`, `scelles:<grandeur>`,
`tests:pytest`.

**Les deux règles qui portent tout le dispositif :**

1. Une recette **refait** le calcul depuis les données brutes. Elle ne relit
   jamais un résumé déjà écrit — sinon elle vérifie que la copie est fidèle à
   la copie, ce qui est toujours vrai et ne mesure rien.
2. Une recette qui n'a **rien** à mesurer rend `None`, **jamais zéro**. Zéro est
   une valeur plausible pour un compte : une recette cassée qui rend zéro se
   publie comme une mesure.

---

## `tests/` — 27 tests

`test_chaine.py` (92 lignes) éprouve la chaîne : un maillon modifié doit casser
la vérification. `test_verification.py` (228 lignes) éprouve les règles
ci-dessus — dont celle qui fait échouer la suite si le kit de réfutation
prétend répondre à la septième objection.

Ils tournent en moins d'une seconde, sans réseau, sans service.

---

## `demo/` — un jeu fabriqué, et ce qu'il ne faut pas en conclure

`demo/resultats.json` décrit un effet **écrit en dur dans son propre
fabricant**. Le lire comme une découverte serait exactement la faute que ce
paquet sert à empêcher. Il est là pour que la machinerie tourne chez vous en une
minute, et pour rien d'autre.

---

## Ce que l'architecture ne peut pas faire

Aucun de ces modules n'attrape une interprétation fausse d'un chiffre juste, un
raisonnement bancal, ou une conclusion trop large tirée d'une mesure correcte.
Pour ceux-là il n'existe pas d'automate : il faut relire.

Et aucun composant n'est nouveau pris isolément — registre en chaîne de hachage,
pré-enregistrement, horodatage public, empreinte de code sont tous établis. Ce
qui est offert ici est l'**assemblage**, réalisé et exécutable.

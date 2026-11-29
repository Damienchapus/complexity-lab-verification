# AUDIT AVANT PUBLICATION

> ⚠️ **Document historique, conservé tel quel.** Il a été écrit *avant* la
> décision de publier, et sa phrase « rien n'a été publié » n'est plus vraie :
> le dépôt a été rendu public le **28 novembre 2026**. Rien n'a été retiré ni
> réécrit — un rapport de contrôle que l'on corrige après coup ne vaut plus
> rien. Il est gardé ici parce qu'il dit ce qui a été vérifié avant publication,
> et ce qui ne l'a pas été.

*Contrôle effectué le 28/11/2026 · rien n'a été publié, poussé, ni envoyé.*

> Ce document est le rapport de contrôle du paquet
> `export/ouverture-verification/`. Il dit ce qui a été vérifié, **comment**, ce
> qui a été trouvé, et ce qui reste à décider. Il n'autorise rien : la décision
> de publier reste entière.

---

## 0. Ce qui a été fait, et ce qui n'a PAS été fait

**Fait** : lecture de `README.md`, `CONTRIBUTION.md`, `DOCUMENTATION.md` (entête)
du laboratoire ; cartographie des imports réels de `verify_chain.py`,
`core/ledger.py`, `outils/chien_de_garde.py`, `outils/preenregistrer.py`,
`outils/refutation.py`, `outils/anteriorite.py`, `outils/ancrer_bitcoin.py` ;
constitution du paquet ; fabrication d'un jeu de démonstration ; exécution réelle
des commandes ; scans de secrets, de données personnelles et de chemins absolus.

**PAS fait, et volontairement** : aucun dépôt créé, aucun `git init`, aucun
commit, aucun `git push`, aucun appel réseau, aucune publication. Le laboratoire
existant n'a pas été modifié : **toutes les écritures sont dans
`export/ouverture-verification/`** et nulle part ailleurs.

---

## 1. Secrets — RÉSULTAT : aucun secret dans le paquet

Scan sur `*.py`, `*.md`, `*.json`, `*.yaml`, `*.txt`, `*.csv` :
`api[_-]?key`, `apikey`, `secret_key =`, `token`, `password`, `mot de passe`,
`bearer`, `sk-…`, `xox[baprs]-`, `AKIA`, `BEGIN (RSA|OPENSSH|PRIVATE)`.

**Une seule occurrence, et ce n'est pas un secret** :
`core/ledger.py:215` → `chemin_cle.write_text(secrets.token_hex(32), …)`, qui
**génère** une clé locale. Aucune valeur de clé n'existe dans le paquet.

**La seule clé du dispositif** est `data/secret.key`, créée à l'exécution par
`Ledger.certificat()`. Mesures prises :

- `.gitignore` exclut `data/`, `*.key`, `secret.key`, `.env`, `.env.*`, `*.pem` ;
- un test (`test_certificat_signe_et_verifiable`) vérifie que la valeur de la clé
  **n'apparaît pas** dans le certificat émis — vérifié : `False` ;
- le dossier `data/` a été **supprimé** du paquet livré : il se régénère au
  premier lancement.

⚠️ **Aucune clé à régénérer n'a été trouvée.** Rien n'a été affiché, rien n'a
fuité par ma sortie.

## 2. Données personnelles — RÉSULTAT : aucune

Scan : `jonquille`, `@yahoo`, `@gmail`, `@hotmail`, `@outlook`, `antibes`,
`cannes`, `date de naissance`, `né(e) le`, `JJ/MM/19xx`, `+33`, numéros mobiles
`06 xx xx xx xx`, `iban`, et le motif général d'adresse e-mail.
**Zéro occurrence.** Aucune adresse postale, aucune date de naissance, aucun
numéro, aucune adresse e-mail — pas même `contact@complexity-lab.org`
(cf. décision n°6 ci-dessous).

**Seule mention nominative** : `LICENSE`, ligne 204 — `Copyright 2026 Damien
Chapus`. C'est la mention de copyright d'un Apache 2.0, elle est **nécessaire** à
la licence et ne constitue pas une donnée personnelle sensible. Décision à
prendre : la laisser au nom propre ou la basculer au nom de l'association
(cf. §6).

## 3. Employeur salarié — RÉSULTAT : aucune mention

Scan : `fedex`, `federal express`, et par précaution tous les noms de projets de
Damien susceptibles d'identifier un contexte professionnel (`sphereflow`,
`upmychain`, `mixprism`, `damian william`, `overclub`, `virtualhost`, `hrzbldr`,
`horizonbuilder`, `aline`). **Zéro occurrence** dans tout le paquet.

Aucun nom d'entreprise, d'employeur, de client ou de collègue n'apparaît. Aucune
référence à un emploi salarié.

## 4. Données de cohorte, dossier `data\`, chemins absolus — RÉSULTAT : aucune

- **Aucun fichier du `data\` du laboratoire n'a été copié.** Zéro octet. Le
  fichier déclaratif réel (`data/affirmations.json`, 97 ko, 157 affirmations) a
  été **lu pour comprendre sa structure** puis **remplacé par un fichier
  fabriqué de 7 affirmations**.
- Scan `cohorte|patient|hla|peptide|tumeur|cancer|génom|néoantigène|ic50|…` :
  **2 occurrences**, toutes deux dans des phrases qui disent que ces choses ne
  sont PAS là (`README.md` « ni cohorte, ni fichier téléchargé »). Aucun contenu
  biologique, aucun nom de gène, aucune séquence, aucun identifiant de patient.
- Scan chemins absolus `C:\Users`, `C:/Users`, `Administrateur`, `/home/`,
  `/root/` dans tous les fichiers publiables : **zéro occurrence**. Tous les
  chemins du paquet sont relatifs et résolus par `core/config.py` à partir du
  dossier de `config.yaml`.
- Le registre généré pendant les essais a été inspecté table par table
  (`chaine.charge`, `etat.valeur`) après correction du défaut n°1 ci-dessous :
  **aucune occurrence** de `cohorte`, `patient`, `Administrateur`, `app.py`,
  `association`, etc.

---

## 5. DÉFAUTS TROUVÉS ET CORRIGÉS PENDANT L'AUDIT

### ⛔ Défaut n°1 — FUITE RÉELLE : la provenance lisait le dépôt git du laboratoire

**Ce qui se passait.** `core/provenance.py` lance `git status --porcelain` avec
`cwd` = le dossier du paquet. Or ce dossier est **inclus dans le dépôt git du
laboratoire** : git a donc répondu pour le dépôt englobant. Le premier essai du
kit de réfutation a affiché, et **écrit dans son rapport** :

```
provenance : code 5c7d570792 · arbre e3826f69e63e · 12 fichiers · ⚠️ 114 fichier(s) non commis
  ⚠️ 114 fichier(s) non commis au moment de ce contrôle :
        DATA_SOURCES.md
        ETUDE-FAISABILITE-CAR-T-2026-11.md
        app.py
        association/
        …
```

**Pourquoi c'est grave, et pas cosmétique.** `provenance()` est appelée par
`poser()` et par `sceller()` : sa sortie entre dans la **charge scellée** d'un
maillon de la chaîne. La liste des fichiers d'un projet qu'on ne publie pas se
retrouvait donc dans un maillon **qu'on ne peut plus réécrire sans casser la
chaîne**. Une fuite dans un scellé est définitive.

**Correction.** Ajout de `depot_propre_au_paquet()` : la provenance compare
`git rev-parse --show-toplevel` à sa propre racine, et **se tait** si le dépôt
trouvé n'est pas le sien. Elle le DIT (`depot_du_paquet: false`,
« aucun dépôt propre à ce paquet ») au lieu de prétendre « dépôt propre ».
Deux tests gardent la porte fermée : `test_la_provenance_ne_parle_jamais_d_un_autre_depot`
et `test_le_resume_dit_qu_il_n_a_pas_de_depot`. Le registre souillé par le
premier essai a été **détruit** et tout a été rejoué.

📏 *Un outil qui interroge son environnement doit vérifier qu'il parle bien de
lui-même. Sinon il rapporte la vérité de quelqu'un d'autre — et un scellé
l'emporte pour toujours.*

### ⚠️ Défaut n°2 — un en-tête réseau qui nommait le projet

`outils/ancrer_bitcoin.py` envoyait `User-Agent: complexity-lab-anteriorite/1.0`
aux calendriers OpenTimestamps publics. Tout l'intérêt d'OpenTimestamps est de
pouvoir dater un contenu **sans rien en révéler** ; y joindre le nom du projet
annule une partie de cette propriété. Remplacé par `ots-anteriorite/1.0`, avec le
commentaire qui dit pourquoi.

### ⚠️ Défaut n°3 — deux contrôles qui ne comptaient que leurs échecs

`controler_fichiers` et `controler_couverture` n'émettaient une ligne qu'en cas
de problème : « 30 chemins vérifiés, aucun absent » s'affichait donc
`1 contrôle(s)`, exactement comme « motif cassé, rien regardé ». C'est le défaut
que le laboratoire avait déjà corrigé sur `controler_commandes` et pas sur les
deux autres. Corrigé : chaque chemin vérifié et chaque document balayé émettent
leur ligne, et l'absence totale de résultat est désormais un **échec**.

### ⚠️ Défaut n°4 — un nom de table concaténé dans du SQL

La recette `compteur:<table>` construisait `SELECT COUNT(*) FROM {table}` par
concaténation (un nom d'objet SQL ne peut pas être un paramètre lié). Dans le
laboratoire, la protection était un commentaire (« nom en dur »). Dans un paquet
ouvert, où le fichier d'affirmations peut venir de n'importe où, c'est
insuffisant : ajout d'une **liste fermée** `TABLES_COMPTABLES` et du test
`test_compteur_refuse_une_table_hors_liste`.

---

## 6. CE QUE J'AI HÉSITÉ À INCLURE, ET COMMENT J'AI TRANCHÉ

| Fichier / élément | Tranché | Pourquoi |
|---|---|---|
| `outils/chien_de_garde.py` **entier** (136 ko, 2 800 lignes) | ❌ **non** — moteur générique réécrit (32 ko) | Sur ses ~45 familles de recettes, **2 sont génériques** et toutes les autres appellent `core.genomique.*` (cohortes, HLA, peptides, néoantigènes) ou 60 outils d'analyse du domaine. Le copier aurait emporté la biologie entière, ou livré un fichier dont 95 % des branches lèvent à la première ligne. J'ai gardé l'architecture (dispatch `famille:argument`, les trois portes « vrai / faux / non vérifié », le journal dans la chaîne) et remplacé les recettes de domaine par le **mécanisme qui les accueille** : `calcul:<module>:<fonction>`. |
| `core/ledger.py` **entier** (48 ko) | ❌ **non** — couche traçabilité seule (16 ko) | Il importe `pandas` et, en import tardif, `core/plugins/__init__.py`, qui importe `patient.py`, `genome.py`, `tumeur.py` : **la biologie arriverait par la porte de derrière**. Les tables métier (campagnes, instances, résultats de solveurs, anomalies, jugements, embeddings) n'ont aucun rapport avec la vérifiabilité. Gardé **à l'identique** : la chaîne, `verifier_chaine()`, `certificat()`, `etat_fusionner()` et leurs commentaires d'incident. Résultat : **zéro dépendance** hors bibliothèque standard. |
| `data/affirmations.json` (157 affirmations réelles) | ❌ **non** — 7 affirmations fabriquées | 24 recettes `ecart:`, 9 `decoupe:`, 7 `cohorte:`, 6 `epitope:`, 5 `hla:`… : le fichier **est** le registre biologique du laboratoire, et il vit dans `data/`. Un jeu fabriqué était explicitement demandé, et c'est aussi le seul qui tourne chez un tiers. |
| `outils/refutation.py` — dictionnaire `RESULTATS` | ❌ **non** — rendu déclaratif (`demo/resultats.json`) | Les 4 résultats y étaient **écrits en dur** et portaient tous sur les néoantigènes (cohortes, IC50, prédicteurs d'affinité). Le mécanisme, lui, est générique. L'externaliser dans un JSON déclaratif retire le domaine **et** améliore l'outil : un tiers déclare ses propres résultats sans toucher au code. Les sept objections sont conservées mot pour mot, la septième reste sans réponse, et un test échoue si elle cesse de l'être. |
| `cohorte_refabricable()` (objection ⑤) | ❌ **non** — remplacé par `recette_refabrication` | Il refabriquait des patients simulés à partir du protéome de référence. Remplacé par une recette déclarée, démontrée sur le jeu fabriqué (`calcul:demo:refabricable` : on refabrique depuis la graine publiée et on compare les SHA-256). ⭐ Point d'attention : **sans recette déclarée, l'objection est rendue « non vérifiée », pas « réussie »** — un contrôle qu'on n'a pas écrit ne se compte pas comme un contrôle réussi. |
| `outils/ancrer_bitcoin.py` (OpenTimestamps) | ✅ **oui**, tel quel (en-tête corrigé) | Entièrement séparable : **aucun import** du laboratoire, bibliothèque standard seule, aucune donnée, aucun secret. C'est le **seul fichier du paquet qui sort sur le réseau** ; il ne part jamais seul (lancement manuel) et n'envoie que 32 octets de hachage. **Je ne l'ai PAS exécuté** — l'interdiction d'envoi réseau est absolue. Il est donc livré **non testé en conditions réelles** par moi : c'est dit ici et dans le README. |
| `outils/anteriorite.py` | ✅ **oui**, quasi identique | Générique de bout en bout, aucune biologie, aucun réseau. Son discours « ce que le scellé ne prouve pas » (ni paternité, ni antériorité opposable, ni nouveauté, ni droit) est la pièce la plus importante du paquet sur le plan honnêteté. |
| `core/provenance.py` | ✅ **oui**, moins `GENERATION_COHORTE` | La constante listait 6 fichiers de `core/genomique/`. Retirée ; `empreinte_ciblee()` reste comme utilitaire public, avec l'explication de pourquoi l'empreinte globale ne suffit pas. |
| `outils/intervalles_affirmations.py` + `controler_intervalles` | ❌ **non** | Le contrôle d'intervalles rééchantillonne **150 patients par affirmation** via `bilan_critique.py` : inséparable du domaine et de ses données. Son absence est une **perte réelle de fonctionnalité** du paquet ouvert, et elle est signalée ici plutôt que masquée. |
| `CONTRIBUTION.md` du laboratoire | ❌ **non** | Il énonce la revendication du laboratoire et chiffre son état biologique (35 affirmations, 64 contrôles, 6 scellés, « −4,2 points »…). Ces chiffres ne sont pas recalculables dans ce paquet : les emporter serait exactement la faute que le chien de garde existe pour attraper. Les **cinq mécanismes** ont été reformulés dans le `README.md` du paquet, sans aucun chiffre du laboratoire. |
| `config.yaml` du laboratoire (15 ko) | ❌ **non** — config neuve de 1,2 ko | Il porte les réglages moteur, campagnes, anomalies, ML, démon, GPU, LLM, et un commentaire de décision interne (plafonds horaires, organisation). Rien de secret, mais rien d'utile ici. |
| `LICENSE` (`Copyright 2026 Damien Chapus`) | ✅ **oui**, copié à l'identique | C'était la consigne, et une mention de copyright est **nécessaire** à l'Apache 2.0. Alternative à trancher au §7. |
| `contact@complexity-lab.org` | ❌ **non inclus** | Autorisée, mais rien ne l'exigeait et une adresse publiée attire les robots. À ajouter si Damien veut un canal de contact (cf. §7). |
| Le dossier `data/` généré par mes essais | ❌ **supprimé du paquet** | Il contenait le registre, le journal, un certificat et **la clé HMAC locale**. Il se régénère intégralement au premier lancement, et `.gitignore` l'exclut. Le paquet livré ne contient donc **que des fichiers publiables** : 24 fichiers, 201 ko. |

---

## 7. CE QUI RESTE À DÉCIDER PAR DAMIEN

1. **Titulaire du copyright** : `Damien Chapus` à titre personnel, ou
   l'association Complexity Lab ? Attention au conflit d'intérêts déjà déclaré :
   si le paquet est publié au nom de l'association, le choix doit être tracé.
2. **Nom public du paquet et du dépôt** : il n'en a pas encore. Rien dans le
   paquet ne nomme le laboratoire d'origine autrement que par « le laboratoire
   d'origine ».
3. **Canal de contact** : ajouter `contact@complexity-lab.org` au README, ou
   n'offrir que les issues du futur dépôt ?
4. **`outils/ancrer_bitcoin.py`** : le garder dans le paquet (il est la réponse
   propre à « un scellé local ne prouve pas l'antériorité ») ou le retirer pour
   que le paquet soit **100 % hors réseau** ? Je ne l'ai pas exécuté.
5. **Mention de la biologie** : le README dit « aucune biologie, aucun domaine
   applicatif » pour expliquer ce qui manque. C'est une information publique
   (elle est sur `complexity-lab.org`), mais c'est une décision de
   communication : la phrase peut être rendue neutre (« aucun domaine
   applicatif ») en trois mots.
6. **Perte assumée** : le contrôle des intervalles publiés
   (`controler_intervalles`) n'est pas dans le paquet. Faut-il écrire une version
   générique avant publication, ou publier en le disant ?

---

## 8. PREUVES D'EXÉCUTION — sorties réelles, collées telles quelles

Environnement : Windows 11, Python 3.11.9, dossier
`export/ouverture-verification/`, `data/` supprimé juste avant la série.

### Les tests

```
$ python -m pytest tests -q --no-header
...........................                                              [100%]
27 passed in 0.58s
```

### Commande 1 — le chien de garde re-dérive tout

```
$ python outils/chien_de_garde.py
CHIEN DE GARDE — contrôle des affirmations publiées

✅ Cohérence interne            1 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Fichiers cités               7 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Commandes citées             4 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Affirmations chiffrées       7 contrôle(s), 0 écart(s), 0 non vérifiable(s)
✅ Couverture des chiffres      2 contrôle(s), 0 écart(s), 0 non vérifiable(s)

21 contrôles en 1 s · 0 écart(s) · journal : …\data\rapports\journal-verite.jsonl

Rappel : ce chien de garde attrape les chiffres faux, les fichiers absents et les
commandes cassées. Il n'attrape PAS une interprétation fausse d'un chiffre juste.
```

### ⭐ Preuve qu'il ATTRAPE vraiment — `1.854` remplacé par `9.9`, puis remis

Un contrôle qui n'affiche que du vert ne prouve rien. J'ai donc faussé une
affirmation déclarée et relancé :

```
❌ Affirmations chiffrées       7 contrôle(s), 1 écart(s), 1 non vérifiable(s)
⚠️  Couverture des chiffres     3 contrôle(s), 0 écart(s), 1 non vérifiable(s)

❌ 1 ÉCART(S) — une affirmation publiée ne correspond plus :
   [affirmation] ecart_moyen_demo
       publié : 9.9
       réel   : 1.854
       source : demo/RAPPORT-DEMO.md § le résultat
       phrase : methode_a dépasse le témoin de 1,85 point en moyenne, par sujet

⚠️ 2 chiffre(s) NON VÉRIFIÉ(S) à ce passage :
   [affirmation] tests_qui_passent — SAUTÉE par --rapide (elle relance pytest) …
   [couverture] 1,85 point — aucune recette de recalcul
```

Il attrape l'écart **et** l'effet de bord : la phrase « 1,85 point » du rapport
n'est plus couverte par aucune recette. La valeur a été remise à `1.854`
immédiatement après.

### Commande 2 — sceller une prédiction, puis la confronter

```
$ python outils/preenregistrer.py --poser demo/predictions-demo.json \
      --titre "Démonstration" --contexte "…" --sur-donnees demo/mesures-brutes.csv
⚠️ 1 grandeur(s) SANS RECETTE : grandeur_sans_recette_demo.
   Elles ne pourront pas être mesurées tant que la recette n'est pas écrite,
   et le verdict les comptera comme « non mesurées », jamais comme tenues.
Pré-enregistrement n°1 scellé dans la chaîne (4 prédictions).
Il ne peut plus être modifié sans casser le registre.

$ python outils/preenregistrer.py --verifier 1
Pré-enregistrement n°1 — « Démonstration »
  posé le 2026-11-28 14:47:49, maillon #2 (empreinte 2cc5d8ec01aed7c3)
  chaîne du registre : INTACTE
  contexte : le fabricant du jeu ajoute 2,0 point : je l'annonce avant de mesurer
  vérifié sur : « demo/mesures-brutes.csv » uniquement

  grandeur                                 prédit      ±    mesuré     IC 95 %  verdict
  -------------------------------------------------------------------------------------
  ecart_moyen_demo                           +2.0 ±  0.5    +1.854     sans IC  CONFIRMÉ
  grandeur_sans_recette_demo                 +1.0    0.1 non mesuré
  sujets_demo                               +24.0 ±  0.0   +24.000     sans IC  CONFIRMÉ
  temoin_melange_demo                        +0.0 ≤  0.8    -0.337     sans IC  CONFIRMÉ

  ⚠️ 1 grandeur(s) sur 4 n'ont PAS pu être mesurées : le verdict est partiel et
     il est scellé comme tel.
```

Trois mécanismes se voient dans ces dix lignes : la barrière à **un seul côté**
(`≤ 0.8`) tenue par un témoin à −0,337 ; le verdict **partiel** qui se déclare
partiel ; et le fait que la prédiction était dans la chaîne avant la mesure.

### Commande 3 — le kit de réfutation (extraits)

```
$ python outils/refutation.py
  produit le : 2026-11-28 14:47:49
  provenance : code sans dépôt · arbre e2d7178b3e08 · 12 fichiers · ⚠️ aucun dépôt
               propre à ce paquet — l'état du code n'est pas pincé
  ⚠️ AUCUN dépôt git propre à ce paquet : l'état du code n'est pas pincé,
     et ce dossier ne peut pas être refait à l'identique par un tiers.
     (Un dépôt englobant n'est PAS lu : sa provenance ne nous concerne pas.)

  ① Vous avez fabriqué ce nombre
     ✅ recalculé à l'instant : 1.85 (déclaré 1.85 ± 0.00) · recette « calcul:demo:ecart_moyen »
     ✅ chaîne de hachage intacte · 3 maillons
  ② Vous avez cherché jusqu'à trouver
     ✅ prédiction scellée le 2026-11-28 14:47:49 — maillon #2, 4 grandeur(s) annoncée(s) d'avance
     ✅ verdict scellé : 3/3 confirmée(s) — PARTIEL, 1 grandeur(s) jamais mesurée(s)
  ④ Ça ne se reproduit pas
     ⚠️ aucune réplication indépendante déclarée pour ce résultat.
  ⑤ Vous avez choisi le jeu de données qui marchait
     ✅ demo/mesures-brutes.csv — recette « calcul:demo:refabricable » → 1
  ⑦ Votre modèle n'est pas le réel
     ⚠️ SANS RÉPONSE. Aucun calcul ne démontre qu'un modèle représente le réel.
```

L'avertissement « aucun dépôt propre à ce paquet » **est le comportement
attendu** : le dossier n'a pas de dépôt git à lui, et l'outil refuse désormais de
lire celui qui l'englobe (défaut n°1). Il disparaîtra au premier `git init` dans
le dossier publié.

### Vérification d'intégrité

```
$ python verify_chain.py --certificat
Chaîne : INTACTE ✔ — Chaîne intacte : 3 maillons vérifiés.
Hash de tête : ca8f6e6701d8382283054773a5b1bebef914209137579741ffd0fd679f11268c
Certificat écrit : …\data\exports\certificat-20261128-144749.json
```

---

## 9. Inventaire du paquet livré — 24 fichiers, 201 ko, zéro donnée

```
.gitignore                    279   data/, *.key, .env exclus
LICENSE                    11 943   Apache 2.0, copié à l'identique
README.md                  10 333   FR + section EN, 3 commandes, ce qui n'y est pas
AUDIT-AVANT-PUBLICATION.md          ce document
config.yaml                 1 217   chemins relatifs + section « verification »
requirements.txt              174   pyyaml, pytest — rien d'autre
verify_chain.py             1 507   verdict INTACTE/CASSÉE + certificat
core/__init__.py              100
core/config.py              3 977   défauts + résolution des chemins
core/ledger.py             15 721   chaîne SHA-256, état fusionné, certificat HMAC
core/provenance.py         10 423   commit, arbre, empreinte syntaxique
outils/chien_de_garde.py   31 786   re-dérive tout, journalise dans la chaîne
outils/preenregistrer.py   24 850   poser / état / vérifier / réparer
outils/refutation.py       16 546   les sept objections, déclaratives
outils/anteriorite.py       8 810   sceller un document, et ce que ça ne prouve pas
outils/ancrer_bitcoin.py   12 705   OpenTimestamps — SEUL fichier réseau, non exécuté
recettes/demo.py            8 278   5 recettes de recalcul + fabricant du jeu
demo/affirmations.json      1 805   7 affirmations FABRIQUÉES
demo/resultats.json         1 047   1 résultat FABRIQUÉ, périmètre explicite
demo/predictions-demo.json  1 178   4 prédictions, dont 1 sans recette exprès
demo/mesures-brutes.csv     3 977   144 lignes, 24 sujets, graine 20261128
demo/RAPPORT-DEMO.md        2 631   « pourquoi ce jeu est faux exprès »
tests/test_chaine.py        3 578   7 tests : la retouche du passé se voit
tests/test_verification.py  9 402   20 tests : l'outil refuse ce qu'il doit refuser
```

Aucun fichier `.env`, aucune clé, aucun binaire, aucune archive, aucun fichier du
dossier `data\` du laboratoire. Le dossier `data/` du paquet est absent et se
régénère au premier lancement.

📏 *Un contrôle qui n'affiche que du vert n'a rien prouvé : c'est pour cela que
ce rapport contient aussi la sortie de l'échec.*

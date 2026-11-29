"""
CHIEN DE GARDE — tout ce que j'affirme est-il encore vrai ?

⭐ CE QU'IL ATTRAPE, ET CE QU'IL N'ATTRAPE PAS
Il faut être précis, sinon l'outil donne une fausse sécurité — ce qui serait
exactement le défaut qu'il est censé combattre.

  ✅ IL ATTRAPE
     - un chiffre publié qui ne correspond plus au recalcul ;
     - un chiffre publié qu'AUCUN calcul ne peut refaire (non vérifiable) ;
     - un fichier, une commande ou un chemin cité qui n'existe pas ;
     - un compte annoncé (tests, maillons, scellés) qui ne colle pas ;
     - un document daté qui ne s'annonce pas comme une archive.

  ❌ IL N'ATTRAPE PAS
     - une interprétation fausse d'un chiffre juste ;
     - un raisonnement bancal, un choix de conception discutable ;
     - une conclusion trop large tirée d'une mesure correcte.
     Pour ceux-là, il n'existe pas d'automate : il faut relire.
  📏 *Un vérificateur qui prétend tout vérifier fabrique la confiance qu'il
     devrait mesurer.*

COMMENT UNE AFFIRMATION DEVIENT VÉRIFIABLE
Elle est DÉCLARÉE dans le fichier d'affirmations (`verification.affirmations`
dans `config.yaml`), avec la recette qui la refait. Extraire les affirmations du
texte à la volée serait fragile et illusoire ; les déclarer oblige à dire, pour
chaque chiffre publié, d'où il vient. Un chiffre trouvé dans un document mais
couvert par aucune déclaration est signalé **non vérifiable** — ce n'est pas une
faute, c'est une dette.

    python outils/chien_de_garde.py              # tout contrôler
    python outils/chien_de_garde.py --journal    # l'historique des écarts
    python outils/chien_de_garde.py --rapide     # sans les tests (plus court)

Chaque passage est inscrit dans le registre chaîné : l'historique des erreurs
trouvées ET corrigées ne peut pas être réécrit après coup.

LES FAMILLES DE RECETTES LIVRÉES ICI
    chaine:ok                      la chaîne est-elle intacte ? (1 ou 0)
    compteur:<table>               COUNT(*) sur `chaine` ou `etat`
    maillons:<type>                nombre de maillons d'un type donné
    scelles:<grandeur>             comptes des pré-enregistrements (cf. `_scelles`)
    tests:pytest                   nombre de tests qui passent
    calcul:<module>:<fonction>[:x] appelle `recettes/<module>.py:<fonction>(cfg, *x)`

La dernière est la plus importante : c'est par elle qu'un chiffre se re-dérive
depuis les DONNÉES BRUTES du projet, et non depuis un résumé déjà écrit.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.config import charger_config  # noqa: E402
from core.ledger import Ledger  # noqa: E402

VERT, ROUGE, ORANGE = "✅", "❌", "⚠️ "

# ⛔ Les seules tables dont on accepte de compter les lignes. Un nom de table ne
# peut pas être passé en paramètre SQL : il est donc concaténé, et la seule
# protection honnête est une liste fermée.
# 📏 *Un nom d'objet SQL concaténé sans liste fermée est une injection qui
#    attend son tour.*
TABLES_COMPTABLES = ("chaine", "etat")


# ---------------------------------------------------------------------------
# Les recettes de recalcul
# ---------------------------------------------------------------------------
def _module_recette(cfg: dict, nom: str):
    """Charge `recettes/<nom>.py` et le rend. Lève si le fichier est absent."""
    chemin = Path(cfg["verification"]["recettes"]) / f"{nom}.py"
    if not chemin.exists():
        raise FileNotFoundError(f"recette absente : {chemin}")
    spec = importlib.util.spec_from_file_location(f"recette_{nom}", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _scelles(cfg: dict, grandeur: str) -> float | None:
    """Les comptes des pré-enregistrements, recalculés depuis le registre.

    ⭐ Les totaux publiés sur les pré-enregistrements se recalculent depuis le
    registre. Additionnés à la main dans un document, ils vieillissent mal.

    🔴 Le défaut à ne pas réintroduire : un `.get(grandeur, 0)` au lieu de
    `.get(grandeur)`. Toute recette mal orthographiée rendrait alors **0.0** au
    lieu de None — et zéro est une valeur parfaitement plausible pour un compte.
    📏 *Une valeur par défaut plausible transforme une faute de frappe en
       mesure. Le défaut d'un dictionnaire de recettes doit être None, qui se
       voit, jamais zéro, qui se publie.*
    """
    with Ledger(cfg["chemins"]["base"]) as L:
        blocs = L.etat_lire("preenregistrements", []) or []
    tenues = confrontes = rendus = 0
    for b in blocs:
        v = b.get("verifie")
        if not v:
            continue
        rendus += 1
        tenues += int(v.get("confirmees", 0))
        confrontes += int(v.get("total", 0))
    # ⚠️ `confrontes` compte les critères dont un verdict existe, PAS tous ceux
    # qui ont été scellés. `annonces` donne le compte complet. Un même mot pour
    # deux grandeurs finit toujours par flatter celui qui le publie.
    annonces = sum(len(b.get("predictions") or {}) for b in blocs)
    connues = {"tenues": tenues, "total": confrontes, "confrontes": confrontes,
               "annonces": annonces, "nombre": rendus, "poses": len(blocs),
               "dementis": confrontes - tenues, "jugees": rendus}
    v = connues.get(grandeur)
    return None if v is None else float(v)


def _tests(cfg: dict) -> float:
    """Le nombre de tests qui passent, mesuré en relançant pytest.

    ⛔ UN PYTEST TUÉ NE REND PAS `None`. Si le processus meurt, `capture_output`
    meurt avec lui : aucun résumé à lire, et une recette qui rendrait `None`
    s'afficherait « non mesuré », exactement comme une recette dont la donnée est
    absente — on ne saurait même pas qu'il y a eu un mort, ni sur quel test. La
    sortie va donc dans un FICHIER (elle survit au processus et nomme le dernier
    test atteint) et un pytest tué LÈVE, ce qui le fait sortir par la porte
    « NON VÉRIFIÉ », pas par celle de « c'est faux ».
    📏 *Un processus tué doit laisser la trace de l'endroit où il est mort.*
    """
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    journal = Path(cfg["chemins"]["rapports"]) / "pytest-dernier-passage.txt"
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("w", encoding="utf-8", errors="replace") as f:
        r = subprocess.run(
            [sys.executable, "-u", "-m", "pytest", cfg["verification"]["tests"],
             "-q", "--no-header"],
            cwd=str(RACINE), stdout=f, stderr=subprocess.STDOUT, text=True)
    sortie = journal.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"(\d+) passed", sortie)
    if m:
        return float(m.group(1))
    # Pas de résumé : pytest n'est pas allé au bout. On dit ce qu'on sait — le
    # code de sortie, et la dernière ligne qu'il a eu le temps d'écrire.
    derniere = next((x for x in reversed(sortie.splitlines()) if x.strip()), "")
    raise OSError(f"pytest n'a pas rendu de résumé (code {r.returncode}) — "
                  f"journal {journal.name}, dernière ligne : {derniere[:60]!r}")


def recalculer(recette: str, cfg: dict) -> float | None:
    """
    Refait le calcul derrière une affirmation. `recette` est de la forme
    `famille:argument:…` — volontairement lisible, pour qu'on puisse la relire
    sans ouvrir le code.

    Rend `None` quand il n'y a RIEN à mesurer (donnée absente, grandeur
    inconnue) : c'est « je n'ai pas pu vérifier », et jamais « c'est faux ».

    ⚠️ NE JAMAIS écrire ici un `import` d'un nom déjà importé en haut du
    fichier. Python marque alors le nom comme LOCAL pour TOUT le corps de la
    fonction : une branche située plus bas tombe sur un `UnboundLocalError` —
    sauf si une autre branche a tourné avant, ce qui rend la panne
    intermittente.
    📏 *Un import local réécrit la portée de tout ce qui l'entoure, y compris du
       code qu'on n'a pas lu.*
    """
    parts = recette.split(":")
    famille = parts[0]

    if famille == "chaine":
        with Ledger(cfg["chemins"]["base"]) as L:
            v = L.verifier_chaine()
        if parts[1] == "ok":
            return 1.0 if v["ok"] else 0.0
        if parts[1] == "maillons":
            return float(v["nb"])
        return None

    if famille == "compteur":
        table = parts[1]
        if table not in TABLES_COMPTABLES:
            return None
        cx = sqlite3.connect(cfg["chemins"]["base"])
        try:
            n = cx.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # noqa: S608
        finally:
            cx.close()
        return float(n)

    if famille == "maillons":
        cx = sqlite3.connect(cfg["chemins"]["base"])
        try:
            n = cx.execute("SELECT COUNT(*) FROM chaine WHERE type = ?", (parts[1],)).fetchone()[0]
        finally:
            cx.close()
        return float(n)

    if famille == "scelles":
        return _scelles(cfg, parts[1])

    if famille == "tests":
        if parts[1] != "pytest":
            return None
        return _tests(cfg)

    if famille == "calcul":
        # calcul:<module>:<fonction>[:arg1:arg2…] — la recette qui RE-DÉRIVE un
        # chiffre depuis les données brutes. C'est la seule famille extensible,
        # et c'est voulu : une recette doit être du code qu'on peut lire, pas
        # une branche de plus dans ce fichier.
        module = _module_recette(cfg, parts[1])
        fonction = getattr(module, parts[2], None)
        if fonction is None:
            return None
        valeur = fonction(cfg, *parts[3:])
        return None if valeur is None else float(valeur)

    return None


# ---------------------------------------------------------------------------
# Les contrôles
# ---------------------------------------------------------------------------
def _declarations(cfg: dict) -> list[dict]:
    chemin = Path(cfg["verification"]["affirmations"])
    if not chemin.exists():
        return []
    return json.loads(chemin.read_text(encoding="utf-8"))


def controler_affirmations(cfg: dict, sans_tests: bool) -> list[dict]:
    chemin = Path(cfg["verification"]["affirmations"])
    if not chemin.exists():
        return [{"ok": False, "famille": "affirmations", "quoi": chemin.name,
                 "dit": "fichier absent", "vrai": "—"}]
    out = []
    for a in _declarations(cfg):
        if sans_tests and a["recalcul"].startswith("tests"):
            # ⛔ UNE RECETTE SAUTÉE DOIT LE DIRE. Sans cela, un passage rapide
            # tout vert et un passage complet tout vert s'affichent à
            # l'identique, alors que le premier n'a pas regardé le compte de
            # tests.
            # 📏 *Un contrôle qu'on peut abréger doit dire ce qu'il a sauté,
            #    sinon « tout vert » veut dire deux choses différentes selon
            #    l'option.*
            out.append({"ok": None, "famille": "affirmation", "quoi": a["id"],
                        "dit": a["valeur"],
                        "vrai": "SAUTÉE par --rapide (elle relance pytest) — "
                                "relancer sans l'option pour la vérifier",
                        "source": a.get("source", "")})
            continue
        try:
            valeur = recalculer(a["recalcul"], cfg)
        except Exception as e:  # noqa: BLE001
            # ⛔ « LA RECETTE A ÉCHOUÉ » N'EST PAS « LE CHIFFRE EST FAUX ».
            # Les ranger dans la même colonne fait dire « une affirmation
            # publiée ne correspond plus » là où rien ne permet de le savoir.
            # 📏 *« Je n'ai pas pu vérifier » et « c'est faux » ne doivent jamais
            #    sortir par la même porte.*
            panne = isinstance(e, (MemoryError, OSError, TimeoutError))
            out.append({"ok": None if panne else False, "famille": "affirmation",
                        "quoi": a["id"], "dit": a["valeur"],
                        "vrai": (("NON VÉRIFIÉ — la recette n'a pas pu tourner : "
                                  if panne else "ERREUR ")
                                 + f"{type(e).__name__}: {e}")[:110],
                        "source": a.get("source", "")})
            continue
        # 🔴 ET LE NaN AUSSI. `abs(nan - attendu) <= tol` vaut False : une
        # recette qui n'a RIEN à mesurer sortirait donc par la porte « c'est
        # faux ». `isfinite` plutôt que `isnan` : un ±inf ne se compare pas
        # davantage, et `json.dumps` en fait `Infinity`, qu'un lecteur JSON
        # strict refuse.
        if valeur is None or (isinstance(valeur, float) and not math.isfinite(valeur)):
            manque = valeur is not None
            out.append({"ok": None, "famille": "affirmation", "quoi": a["id"],
                        "dit": a["valeur"],
                        "vrai": (f"NON VÉRIFIÉ — la recette n'a rien à mesurer ({valeur})"
                                 if manque else "non calculable ici"),
                        "source": a.get("source", "")})
            continue
        tol = float(a.get("tolerance", 0))
        ok = abs(valeur - float(a["valeur"])) <= tol
        out.append({"ok": ok, "famille": "affirmation", "quoi": a["id"], "dit": a["valeur"],
                    "vrai": round(valeur, 3), "tolerance": tol, "source": a.get("source", ""),
                    "texte": a.get("texte", "")})
    return out


# ⭐ Chemins qui n'existent PAS sur le disque et qui ont une bonne raison.
# Chaque exception porte sa raison : une liste d'exceptions sans motif devient
# vite l'endroit où l'on cache les échecs.
# 📏 *Une exception sans raison écrite est une erreur qu'on a rangée.*
EXCEPTIONS = {
    "data/secret.key": "créée au premier certificat, jamais versionnée",
    "data/registre.db": "créé au premier lancement",
}

_INDEX_FICHIERS: dict = {}


def _resoudre(cite: str) -> bool:
    """
    Un chemin cité est-il réel ?

    ⚠️ Une première version se contentait de `(RACINE / cite).exists()`. Elle
    signalait comme absents des fichiers qui existent — simplement cités par
    leur nom court dans une phrase, sans leur dossier. Un chien de garde qui
    aboie sur des passants ne sert plus à rien : on finit par ne plus l'écouter,
    y compris le jour où il a raison.
    📏 *Un faux positif coûte plus cher qu'un contrôle manquant : il détruit la
       confiance dans tous les autres.*
    """
    if (RACINE / cite).exists():
        return True
    if "/" in cite:
        return False
    if not _INDEX_FICHIERS:
        for p in RACINE.rglob("*"):
            if p.is_file() and not any(x in p.parts for x in ("__pycache__", ".git", "data")):
                _INDEX_FICHIERS.setdefault(p.name, []).append(p)
    return cite in _INDEX_FICHIERS


def _documents(cfg: dict) -> list[str]:
    return list(cfg["verification"]["documents_vivants"]) + \
           list(cfg["verification"]["documents_dates"])


def controler_fichiers(cfg: dict) -> list[dict]:
    """Tout chemin cité dans les documents doit exister — ou avoir une exception motivée.

    ⛔ CE CONTRÔLE COMPTE AUSSI SES RÉUSSITES. S'il n'ajoutait une ligne qu'en
    cas de problème, trente chemins vérifiés sans faute donneraient la même
    sortie que zéro chemin trouvé — et la seconde situation est un défaut
    (motif cassé, documentation renommée).
    📏 *Un contrôle qui ne compte que ses échecs ne peut pas prouver qu'il a
       travaillé.*
    """
    motif = re.compile(r"`([\w./\\-]+\.(?:py|md|json|jsonl|yaml|toml|db|tsv|csv|txt|key))`")
    out = []
    vus = set()
    for doc in _documents(cfg):
        p = RACINE / doc
        if not p.exists():
            out.append({"ok": False, "famille": "fichier", "quoi": doc, "dit": "cité",
                        "vrai": "absent"})
            continue
        for cite in motif.findall(p.read_text(encoding="utf-8")):
            cite = cite.replace("\\", "/")
            if cite in vus or cite.startswith(("http", "data/rapports/", "data/exports/")):
                continue
            vus.add(cite)
            if cite in EXCEPTIONS:
                out.append({"ok": True, "famille": "fichier", "quoi": cite,
                            "dit": f"cité dans {doc}", "vrai": f"exception : {EXCEPTIONS[cite]}"})
                continue
            trouve = _resoudre(cite)
            out.append({"ok": trouve, "famille": "fichier", "quoi": cite,
                        "dit": f"cité dans {doc}",
                        "vrai": "existe" if trouve else "n'existe nulle part dans le projet"})
    if not vus:
        out.append({"ok": False, "famille": "fichier", "quoi": "aucun chemin cité",
                    "dit": f"la documentation devrait en citer ({', '.join(_documents(cfg))})",
                    "vrai": "⛔ aucun trouvé : motif cassé ou document renommé"})
    return out


def controler_commandes(cfg: dict) -> list[dict]:
    """
    Toute commande `python outils/X.py` citée doit au moins compiler.

    ⛔ CE CONTRÔLE NE DOIT PAS AFFICHER « 0 contrôle(s) » QUAND TOUT VA BIEN.
    S'il n'ajoute une ligne qu'en cas de PROBLÈME, vingt commandes vérifiées
    sans faute donnent la même sortie que zéro commande trouvée — et la seconde
    situation, elle, est un défaut (motif cassé, liste de documents vide,
    documentation renommée). Le voyant serait vert dans les deux cas.
    📏 *Un contrôle qui ne compte que ses échecs ne peut pas prouver qu'il a
       travaillé — et « rien à signaler » devient indistinguable de « rien
       regardé ».*
    """
    motif = re.compile(r"python ((?:[\w_]+/)?[\w_]+\.py)")
    out, vus = [], set()
    for doc in _documents(cfg):
        p = RACINE / doc
        if not p.exists():
            continue
        for script in motif.findall(p.read_text(encoding="utf-8")):
            if script in vus:
                continue
            vus.add(script)
            chemin = RACINE / script
            if not chemin.exists():
                out.append({"ok": False, "famille": "commande", "quoi": script,
                            "dit": f"citée dans {doc}", "vrai": "script absent"})
                continue
            r = subprocess.run(
                [sys.executable, "-c",
                 "import ast,sys;ast.parse(open(sys.argv[1],encoding='utf-8').read())",
                 str(chemin)],
                capture_output=True, text=True)
            out.append({"ok": not r.returncode, "famille": "commande", "quoi": script,
                        "dit": f"citée dans {doc}",
                        "vrai": ("compile" if not r.returncode
                                 else "NE COMPILE PAS : " + (r.stderr or "")[:80])})
    # Aucune commande trouvée dans la documentation : ce n'est pas « tout va
    # bien », c'est un contrôle qui n'a rien regardé.
    if not vus:
        out.append({"ok": False, "famille": "commande", "quoi": "aucune commande citée",
                    "dit": f"la documentation devrait en citer ({', '.join(_documents(cfg))})",
                    "vrai": "⛔ aucune trouvée : motif cassé ou document renommé"})
    return out


# Les documents DATÉS sont des instantanés, pas des affirmations vivantes. Un
# rapport de nuit décrit ce qui était cru ce jour-là ; le recalculer aujourd'hui
# donnerait d'autres chiffres parce que le projet a changé, et le réécrire
# falsifierait le registre de ce qui a été cru, et quand.
# ⚠️ Ils ne sont pas dispensés de tout : ils DOIVENT porter un en-tête d'archive
# disant ce qui les a remplacés.
# 📏 *Un rapport daté ne se corrige pas : il se date, et on dit ce qui l'a
#    remplacé.*
MARQUE_ARCHIVE = "ARCHIVE DATÉE"


def controler_couverture(cfg: dict) -> list[dict]:
    """
    Deux questions, et il faut les distinguer.

    1. Les chiffres d'un document VIVANT sont-ils recalculables ? Un chiffre non
       déclaré est un chiffre que personne ne pourra recalculer dans six mois.
    2. Les documents DATÉS portent-ils leur en-tête d'archive ? Confondre les
       deux revient à réclamer qu'un instantané reste vrai.
    """
    decl = _declarations(cfg)
    if not decl:
        return []
    couverts = set()
    for a in decl:
        v = float(a["valeur"])
        couverts.add(f"{v:.0f}")
        couverts.add(f"{v:.1f}".replace(".", ","))
        # Deux décimales aussi : « +0,74 pt » est publié tel quel, et l'arrondi
        # à une décimale ne le reconnaîtrait pas — le contrôle réclamerait une
        # recette pour un chiffre qui en a déjà une.
        couverts.add(f"{v:.2f}".replace(".", ","))
        couverts.add(f"{v:,.0f}".replace(",", " "))
    # Les chiffres suivis d'une unité de résultat : ce sont ceux qui engagent.
    motif = re.compile(r"\*\*([+−-]?[\d  ]+(?:,\d+)?)\s*"
                       r"(points?|pts?|%|tests|maillons|affirmations|contrôles)\*\*")
    out = []
    # ---- 2. les documents datés doivent s'annoncer comme tels
    for doc in cfg["verification"]["documents_dates"]:
        p = RACINE / doc
        if not p.exists():
            continue
        tete = p.read_text(encoding="utf-8")[:2000]
        porte = MARQUE_ARCHIVE in tete
        out.append({"ok": porte, "famille": "couverture", "quoi": f"archive : {doc}",
                    "dit": "en-tête d'archive présent, avec ce qui l'a remplacé",
                    "vrai": ("daté et remplacé, c'est dit" if porte else
                             "⛔ document daté SANS en-tête d'archive : on peut le lire "
                             "comme un état actuel")})
    # ---- 1. les chiffres des documents VIVANTS
    for doc in cfg["verification"]["documents_vivants"]:
        p = RACINE / doc
        if not p.exists():
            out.append({"ok": False, "famille": "couverture", "quoi": doc,
                        "dit": "document vivant déclaré", "vrai": "absent du disque"})
            continue
        trouves = motif.findall(p.read_text(encoding="utf-8"))
        for brut, unite in trouves:
            nombre = brut.strip().lstrip("+−-")
            if nombre in couverts:
                continue
            out.append({"ok": None, "famille": "couverture", "quoi": f"{brut.strip()} {unite}",
                        "dit": f"publié dans {doc}", "vrai": "aucune recette de recalcul"})
        # ⛔ Et le compte de ce qui a été REGARDÉ. Sans cette ligne, « aucun
        # chiffre sans recette » et « aucun chiffre trouvé » s'affichent
        # pareil — or le second veut dire que le motif ne reconnaît plus rien.
        out.append({"ok": True, "famille": "couverture", "quoi": f"balayage : {doc}",
                    "dit": "les chiffres engageants y sont relevés",
                    "vrai": f"{len(trouves)} chiffre(s) à unité de résultat trouvé(s)",
                    "info": True})
    return out[:25]


def controler_coherence(cfg: dict) -> list[dict]:
    """Invariants internes : ce qui ne doit JAMAIS arriver."""
    out = []
    with Ledger(cfg["chemins"]["base"]) as L:
        v = L.verifier_chaine()
        out.append({"ok": bool(v["ok"]), "famille": "cohérence", "quoi": "registre scellé",
                    "dit": "chaîne intacte",
                    "vrai": f"{v['nb']} maillons, {'intacte' if v['ok'] else 'CASSÉE'}"})
        # ⛔ CE CONTRÔLE NE DOIT PAS EXIGER QUE TOUTE PRÉDICTION SCELLÉE SOIT
        # CONFIRMÉE : c'est l'inverse exact de ce à quoi sert un
        # pré-enregistrement. Une prédiction démentie est un RÉSULTAT, pas un
        # écart à réparer.
        #
        # ⚠️ Le danger n'est pas cosmétique. Un voyant rouge appelle une remise
        # au vert, et la remise au vert la moins coûteuse consiste à ne prédire
        # que ce qu'on sait déjà — ou à ne plus rien sceller. Le contrôle
        # pousserait donc précisément au comportement que le pré-enregistrement
        # doit empêcher.
        # 📏 *Un dispositif qui punit la prédiction démentie n'obtient pas des
        #    prédictions justes : il obtient des prédictions vides.*
        #
        # Ce qui est vérifié ici : le verdict est RENDU et COHÉRENT (scellé, au
        # moins une grandeur mesurée, comptes qui tiennent). Le taux de réussite
        # est rapporté comme information, jamais comme écart.
        for b in L.etat_lire("preenregistrements", []) or []:
            v2 = b.get("verifie")
            if not v2:
                continue
            total, conf = int(v2.get("total", 0)), int(v2.get("confirmees", 0))
            coherent = total > 0 and 0 <= conf <= total
            muettes = int(v2.get("non_mesurees", 0) or 0)
            out.append({"ok": coherent, "famille": "cohérence",
                        "quoi": f"pré-enregistrement n°{b['numero']} (verdict rendu)",
                        "dit": "verdict scellé, comptes cohérents",
                        "vrai": (f"{conf}/{total} confirmée(s)"
                                 + (f", {muettes} grandeur(s) non mesurée(s)" if muettes else "")
                                 + ("" if coherent else " — VERDICT VIDE OU INCOHÉRENT")),
                        "info": True})
    return out


# ---------------------------------------------------------------------------
# Journal
# ---------------------------------------------------------------------------
def inscrire(resultats: list[dict], ledger: Ledger, journal: Path) -> dict:
    """Journalise le passage — sur disque ET dans la chaîne (donc non réécrivable)."""
    echecs = [r for r in resultats if r["ok"] is False]
    doutes = [r for r in resultats if r["ok"] is None]
    entree = {
        "date": time.strftime("%Y-%m-%d %H:%M:%S"),
        "controles": len(resultats),
        "echecs": len(echecs),
        "non_verifiables": len(doutes),
        "detail_echecs": [{k: str(v)[:160] for k, v in r.items()} for r in echecs],
        # ⭐ LA CAUSE DES DOUTES, ÉCRITE. Compter les « non vérifiables » sans
        # dire pourquoi ne permet pas de distinguer, d'un passage à l'autre, une
        # dette de recette (il faut écrire du code) d'une panne de machine (il
        # faut relancer) — deux gestes opposés derrière le même chiffre.
        # 📏 *Compter ce qu'on n'a pas pu vérifier sans dire pourquoi, c'est
        #    fabriquer une statistique qui n'appelle aucun geste.*
        "detail_doutes": [{"quoi": str(r.get("quoi"))[:80], "cause": str(r.get("vrai"))[:160]}
                          for r in doutes],
    }
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entree, ensure_ascii=False) + "\n")
    ledger.ajouter("chien_de_garde", {"controles": len(resultats), "echecs": len(echecs),
                                      "non_verifiables": len(doutes)})
    return entree


def afficher_journal(journal: Path) -> int:
    if not journal.exists():
        print("Aucun passage enregistré.")
        return 0
    lignes = [json.loads(x) for x in journal.read_text(encoding="utf-8").splitlines() if x.strip()]
    print(f"{'date':21s} {'contrôles':>10s} {'échecs':>8s} {'non vérif.':>11s}")
    print("-" * 56)
    for e in lignes:
        print(f"{e['date']:21s} {e['controles']:10d} {e['echecs']:8d} {e['non_verifiables']:11d}")
    corriges = 0
    for i in range(1, len(lignes)):
        corriges += max(0, lignes[i - 1]["echecs"] - lignes[i]["echecs"])
    print(f"\n{len(lignes)} passages · {corriges} écart(s) corrigé(s) entre deux passages.")
    if lignes and lignes[-1].get("detail_doutes"):
        print("\nNon vérifiés au dernier passage, et pourquoi :")
        for d in lignes[-1]["detail_doutes"]:
            print(f"  ⚠️  {d.get('quoi')} — {d.get('cause')}")
    if lignes and lignes[-1]["detail_echecs"]:
        print("\nÉcarts encore ouverts au dernier passage :")
        for d in lignes[-1]["detail_echecs"]:
            print(f"  · {d.get('quoi')} — dit {d.get('dit')}, vrai {d.get('vrai')}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--journal", action="store_true", help="afficher l'historique")
    ap.add_argument("--rapide", action="store_true", help="sauter les contrôles lents (tests)")
    a = ap.parse_args()
    cfg = charger_config(a.config)
    journal = Path(cfg["verification"]["journal"])
    if a.journal:
        return afficher_journal(journal)

    ledger = Ledger(cfg["chemins"]["base"])
    t0 = time.time()
    resultats = []
    print("CHIEN DE GARDE — contrôle des affirmations publiées\n")
    for nom, fonction in (("Cohérence interne", lambda: controler_coherence(cfg)),
                          ("Fichiers cités", lambda: controler_fichiers(cfg)),
                          ("Commandes citées", lambda: controler_commandes(cfg)),
                          ("Affirmations chiffrées", lambda: controler_affirmations(cfg, a.rapide)),
                          ("Couverture des chiffres", lambda: controler_couverture(cfg))):
        r = fonction()
        resultats.extend(r)
        ech = sum(1 for x in r if x["ok"] is False)
        dout = sum(1 for x in r if x["ok"] is None)
        icone = ROUGE if ech else (ORANGE if dout else VERT)
        print(f"{icone} {nom:26s} {len(r):3d} contrôle(s), {ech} écart(s), {dout} non vérifiable(s)")

    echecs = [r for r in resultats if r["ok"] is False]
    doutes = [r for r in resultats if r["ok"] is None]
    if echecs:
        print(f"\n{ROUGE} {len(echecs)} ÉCART(S) — une affirmation publiée ne correspond plus :")
        for r in echecs:
            print(f"   [{r['famille']}] {r['quoi']}")
            print(f"       publié : {r['dit']}")
            print(f"       réel   : {r['vrai']}")
            if r.get("source"):
                print(f"       source : {r['source']}")
            if r.get("texte"):
                print(f"       phrase : {r['texte']}")
    if doutes:
        # ⚠️ TROIS CAUSES, TROIS GESTES. « publiés sans recette » serait faux
        # pour une recette sautée par `--rapide` (elle EST déclarée) comme pour
        # une recette tombée en panne (elle existe et n'a pas pu tourner).
        # 📏 *Un message d'alerte qui ne distingue pas ses causes fait réparer la
        #    mauvaise chose.*
        print(f"\n{ORANGE}{len(doutes)} chiffre(s) NON VÉRIFIÉ(S) à ce passage :")
        for r in doutes[:12]:
            print(f"   [{r['famille']}] {r['quoi']} — {r['vrai']}")
        if len(doutes) > 12:
            print(f"   … et {len(doutes) - 12} autres.")
        print("   Aucun n'est déclaré FAUX. Selon la cause : « aucune recette » = une dette, à")
        print("   déclarer dans le fichier d'affirmations ; « SAUTÉE » = relancer sans --rapide ;")
        print("   « n'a pas pu tourner » = une panne machine, à relancer telle quelle.")

    entree = inscrire(resultats, ledger, journal)
    print(f"\n{len(resultats)} contrôles en {time.time() - t0:.0f} s · "
          f"{entree['echecs']} écart(s) · journal : {journal}")
    print("\nRappel : ce chien de garde attrape les chiffres faux, les fichiers absents et les")
    print("commandes cassées. Il n'attrape PAS une interprétation fausse d'un chiffre juste.")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())

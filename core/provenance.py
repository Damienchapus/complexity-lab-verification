"""
LA PROVENANCE — quel code, exactement, a produit ce chiffre.

⭐ POURQUOI CE FICHIER EXISTE
Un dispositif peut déjà beaucoup : ses chiffres recalculables, ses mesures
scellées dans une chaîne de hachage, ses prédictions horodatées avant lecture.
Mais à la demande la plus simple d'une équipe qui examine un résultat —
« régénérez-le » — on régénère avec le code **du jour**, pas avec celui qui
avait produit la mesure. Rien ne pince cet état.

C'est le trou le plus exploitable d'un dossier, parce qu'il ouvre l'objection la
plus difficile à réfuter : *« vous avez peut-être essayé vingt versions et gardé
celle qui marchait »*. Sans état du code, cette phrase est irréfutable.

📏 *Un résultat reproductible dont on ignore avec quel code il a été produit
   n'est pas reproductible : il est seulement rejouable aujourd'hui.*

Deux empreintes, et elles ne disent pas la même chose :

- **`commit`** — l'état officiel du dépôt. Vérifiable par un tiers, qui peut
  revenir exactement à cet état (`git checkout <commit>`).
- **`arbre`** — le SHA-256 de tous les fichiers source lus sur le disque, y
  compris les modifications **non commises**. C'est lui qui dit la vérité quand
  on mesure au milieu d'une session de travail.

⚠️ Si `propre` est faux, le dépôt avait des modifications non commises au moment
de la mesure : le `commit` seul ne suffit alors pas à la refaire, et le dossier
doit le dire. Mieux vaut une provenance qui avoue son imprécision qu'une
provenance qui la cache.
"""
from __future__ import annotations

import ast
import hashlib
import subprocess
from functools import lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

# Ce qui compte comme « le code » : ce qui peut changer un résultat.
DOSSIERS = ("core", "outils", "recettes")
FICHIERS = ("verify_chain.py", "config.yaml")


def _git_brut(*args: str) -> str | None:
    """Une commande git, ou None si le dépôt est absent ou git indisponible."""
    try:
        r = subprocess.run(["git", *args], cwd=str(RACINE), capture_output=True,
                           timeout=10, check=False)
        if r.returncode != 0:
            return None
        return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return None


@lru_cache(maxsize=1)
def depot_propre_au_paquet() -> bool:
    """Le dépôt git trouvé est-il CELUI DE CE PAQUET, et pas celui qui l'englobe ?

    ⛔ LE DÉFAUT QUE CETTE FONCTION FERME (trouvé le 28/11/2026, à l'extraction
    de ce paquet). `git status --porcelain` lancé depuis un dossier **inclus
    dans un autre dépôt** répond pour le dépôt englobant. La provenance a donc
    rapporté « 114 fichiers non commis » en les NOMMANT — des fichiers du projet
    parent, qui n'ont rien à voir avec ce paquet. Ces noms sont partis dans le
    rapport de réfutation et, pire, dans la **charge scellée** d'un
    pré-enregistrement, c'est-à-dire dans un maillon qu'on ne peut plus
    réécrire.

    Deux dégâts, et le second est le grave : une provenance qui parle d'un autre
    dépôt est fausse, et un scellé immuable qui contient la liste des fichiers
    d'un projet qu'on ne publie pas est une fuite définitive.

    📏 *Un outil qui interroge son environnement doit vérifier qu'il parle bien
       de lui-même. Sinon il rapporte la vérité de quelqu'un d'autre — et un
       scellé l'emporte pour toujours.*
    """
    racine_git = _git_brut("rev-parse", "--show-toplevel")
    if not racine_git:
        return False
    try:
        return Path(racine_git).resolve() == RACINE.resolve()
    except OSError:
        return False


def _git(*args: str) -> str | None:
    """Comme `_git_brut`, mais muette si le dépôt trouvé n'est pas le nôtre."""
    if not depot_propre_au_paquet():
        return None
    return _git_brut(*args)


def fichiers_source() -> list[Path]:
    """Les fichiers dont le contenu peut changer un résultat, dans un ordre stable."""
    trouves: list[Path] = []
    for d in DOSSIERS:
        trouves += sorted((RACINE / d).rglob("*.py"))
    for f in FICHIERS:
        p = RACINE / f
        if p.exists():
            trouves.append(p)
    return [f for f in trouves if "__pycache__" not in f.parts]


def _squelette(source: bytes) -> bytes:
    """
    Le CODE d'un fichier, sans ses commentaires ni ses docstrings.

    ⚠️ POURQUOI. Une empreinte sur les octets bruts bouge dès qu'on ajoute une
    ligne de commentaire — or un commentaire ne produit rien. Mesuré dans le
    laboratoire d'origine : un jeu de données marqué « produit par un autre
    code » deux fois de suite par de simples commentaires, et sa régénération
    rendant un fichier de contenu STRICTEMENT identique.

    L'arbre syntaxique est la bonne granularité : il garde tout ce qui s'exécute
    — y compris chaque constante et chaque seuil — et laisse tomber ce qui ne
    s'exécute pas. Si l'analyse échoue (fichier illisible ou non Python), on
    retombe sur les octets bruts : prudent plutôt que muet.
    📏 *Une empreinte doit être sensible à ce qui change le résultat, et sourde
       au reste.*
    """
    try:
        arbre = ast.parse(source)
    except SyntaxError:
        return source
    for noeud in ast.walk(arbre):
        if not isinstance(noeud, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                  ast.AsyncFunctionDef)):
            continue
        corps = noeud.body
        if (corps and isinstance(corps[0], ast.Expr)
                and isinstance(corps[0].value, ast.Constant)
                and isinstance(corps[0].value.value, str)):
            # Un corps ne peut pas rester vide : on met `pass` à la place.
            noeud.body = corps[1:] or [ast.Pass()]
    return ast.dump(arbre).encode("utf-8")


def empreinte_ciblee(chemins: tuple[str, ...]) -> str:
    """
    SHA-256 des seuls fichiers qui déterminent vraiment un résultat donné,
    réduits à ce qui s'exécute (cf. `_squelette`).

    ⭐ L'EMPREINTE CIBLÉE, et pourquoi l'empreinte globale ne suffit pas.
    L'empreinte globale couvre tout le dépôt, interface comprise : retoucher une
    page d'affichage marque alors TOUS les résultats périmés, alors que le
    calcul n'a pas bougé d'une ligne. Un avertissement qui se déclenche à chaque
    modification sans rapport est un avertissement qu'on apprend à ignorer —
    puis qu'on ignore le jour où il compte.
    📏 *Une sonde qui signale toujours n'informe jamais.*

    Un fichier absent entre dans le calcul comme absent : le supprimer change
    l'empreinte, ce qui est le comportement voulu.
    """
    h = hashlib.sha256()
    for relatif in chemins:
        f = RACINE / relatif
        h.update(relatif.encode("utf-8"))
        h.update(b"\0")
        h.update(_squelette(f.read_bytes()) if f.exists() else b"<absent>")
        h.update(b"\0")
    return h.hexdigest()


def empreinte_arbre() -> str:
    """
    SHA-256 de tout le code source tel qu'il est SUR LE DISQUE.

    Le chemin relatif entre dans le calcul autant que le contenu : déplacer un
    fichier sans le modifier change le comportement, donc doit changer
    l'empreinte.
    """
    h = hashlib.sha256()
    for f in fichiers_source():
        h.update(str(f.relative_to(RACINE)).replace("\\", "/").encode("utf-8"))
        h.update(b"\0")
        h.update(f.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _signature_disque() -> tuple:
    """
    Un résumé TRÈS bon marché de l'état des sources : nombre de fichiers, date de
    modification la plus récente, taille totale. Il change dès qu'un fichier
    bouge, et se calcule sans lire un seul octet de contenu.
    """
    recent, total, nb = 0, 0, 0
    for f in fichiers_source():
        try:
            s = f.stat()
        except OSError:
            continue
        recent = max(recent, s.st_mtime_ns)
        total += s.st_size
        nb += 1
    return (nb, recent, total)


@lru_cache(maxsize=4)
def _provenance(_signature: tuple) -> dict:
    """Le calcul coûteux, mémorisé PAR ÉTAT DU DISQUE — jamais pour toujours."""
    return _calculer_provenance()


def provenance() -> dict:
    """
    D'où vient ce calcul : commit, propreté du dépôt, empreinte du code réel.

    ⚠️ ELLE SUIT LE DISQUE. Une version mémorisée sans clé (`lru_cache` sans
    argument) figerait la provenance au premier appel, pour toute la vie du
    processus : dans un serveur qui tourne des heures, l'empreinte et l'état
    « dépôt propre » dateraient du démarrage, et l'avertissement « ce résultat a
    été produit par un autre code » comparerait à une valeur périmée — donc ne
    se déclencherait jamais.
    📏 *Un cache sans clé n'est pas un cache : c'est un gel.*

    Le calcul reste mémorisé, mais **indexé sur un résumé bon marché de l'état
    des sources** (nombre, date la plus récente, taille totale). Il ne relit tout
    que lorsque quelque chose a réellement bougé.
    """
    return _provenance(_signature_disque())


def _calculer_provenance() -> dict:
    propre_au_paquet = depot_propre_au_paquet()
    commit = _git("rev-parse", "HEAD")
    etat = _git("status", "--porcelain")
    propre = etat is not None and etat.strip() == ""
    return {
        "commit": commit,
        "depot_du_paquet": propre_au_paquet,
        "propre": bool(propre),
        "modifies": [] if propre or etat is None else sorted(
            ligne[3:] for ligne in etat.splitlines() if ligne[3:]),
        "arbre": empreinte_arbre(),
        "fichiers": len(fichiers_source()),
    }


def resume() -> str:
    """Une ligne lisible, pour un rapport ou un en-tête."""
    p = provenance()
    if not p["depot_du_paquet"]:
        # On le DIT au lieu de se taire : « sans dépôt » et « un dépôt existe
        # mais ce n'est pas le mien » appellent deux gestes différents.
        etat = "⚠️ aucun dépôt propre à ce paquet — l'état du code n'est pas pincé"
        return f"code sans dépôt · arbre {p['arbre'][:12]} · {p['fichiers']} fichiers · {etat}"
    court = (p["commit"] or "sans dépôt")[:10]
    etat = "propre" if p["propre"] else f"⚠️ {len(p['modifies'])} fichier(s) non commis"
    return f"code {court} · arbre {p['arbre'][:12]} · {p['fichiers']} fichiers · {etat}"

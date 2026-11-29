"""
LES RECETTES DE RECALCUL DU JEU DE DÉMONSTRATION.

⚠️ CE JEU EST FABRIQUÉ DE TOUTES PIÈCES. Il ne décrit aucun phénomène réel, et
aucun chiffre qui en sort ne veut dire quoi que ce soit du monde. Il n'existe que
pour que les commandes de ce paquet tournent sans aucune donnée réelle — c'est
tout ce qu'il prétend être.

Une recette est une fonction `f(cfg, *args) -> float | None`. Elle est appelée
par `outils/chien_de_garde.py` via une recette déclarée
`calcul:demo:<fonction>`. Deux règles, et elles portent tout le dispositif :

  1. Une recette REFAIT le calcul depuis les données brutes. Elle ne relit
     jamais un résumé déjà écrit — sinon elle vérifie que la copie est fidèle à
     la copie.
  2. Une recette qui n'a RIEN à mesurer rend `None`, jamais zéro. Zéro est une
     valeur plausible pour un compte : une recette cassée qui rend zéro se
     publie comme une mesure.
  📏 *Une valeur par défaut plausible transforme une faute de frappe en mesure.*
"""
from __future__ import annotations

import csv
import hashlib
import io
import random
import statistics
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

# Le jeu de démonstration et la graine qui le produit. La graine est PUBLIÉE :
# c'est ce qui rend le jeu refabricable par n'importe qui, et donc ce qui répond
# à l'objection « vous avez choisi le jeu de données qui marchait ».
FICHIER = RACINE / "demo" / "mesures-brutes.csv"
GRAINE = 20261128
SUJETS = 24
REGLAGES = (1, 2, 3)
COLONNES = ("sujet", "reglage", "methode", "score")


def fabriquer(graine: int = GRAINE) -> list[dict]:
    """Le jeu de démonstration, produit par sa graine — et rien d'autre.

    Deux « méthodes » notées sur les mêmes sujets, aux mêmes réglages :
    `methode_a` et `temoin`. La première est fabriquée pour valoir environ
    2 points de plus que la seconde. Ce n'est pas une découverte : c'est une
    constante écrite trois lignes plus bas.
    """
    alea = random.Random(graine)
    lignes: list[dict] = []
    for sujet in range(1, SUJETS + 1):
        # Un décalage propre au sujet : c'est lui qui rend les lignes d'un même
        # sujet dépendantes, et donc qui interdit de les compter comme
        # indépendantes (cf. objection ③ du kit de réfutation).
        propre = alea.gauss(0, 3.0)
        for reglage in REGLAGES:
            base = 50.0 + propre + 1.5 * reglage
            lignes.append({"sujet": f"sujet-{sujet:03d}", "reglage": reglage,
                           "methode": "temoin",
                           "score": round(base + alea.gauss(0, 1.5), 3)})
            lignes.append({"sujet": f"sujet-{sujet:03d}", "reglage": reglage,
                           "methode": "methode_a",
                           "score": round(base + 2.0 + alea.gauss(0, 1.5), 3)})
    return lignes


def _en_csv(lignes: list[dict]) -> str:
    """Le CSV canonique d'un jeu : même ordre, mêmes fins de ligne, toujours."""
    tampon = io.StringIO(newline="")
    ecrivain = csv.DictWriter(tampon, fieldnames=list(COLONNES), lineterminator="\n")
    ecrivain.writeheader()
    for ligne in lignes:
        ecrivain.writerow(ligne)
    return tampon.getvalue()


def ecrire_jeu(chemin: Path | None = None, graine: int = GRAINE) -> Path:
    """(Re)fabrique le fichier de démonstration sur le disque."""
    chemin = Path(chemin or FICHIER)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(_en_csv(fabriquer(graine)), encoding="utf-8", newline="")
    return chemin


def charger() -> list[dict] | None:
    """Les données brutes, ou None si le fichier est absent."""
    if not FICHIER.exists():
        return None
    with FICHIER.open("r", encoding="utf-8", newline="") as f:
        return [{"sujet": r["sujet"], "reglage": int(r["reglage"]),
                 "methode": r["methode"], "score": float(r["score"])}
                for r in csv.DictReader(f)]


def _par_sujet(lignes: list[dict], methode: str) -> dict[str, float]:
    """La moyenne d'un sujet, pour une méthode. UN sujet = UNE valeur.

    ⚠️ C'est ici que se joue l'objection ③. Moyenner les 72 lignes d'une méthode
    au lieu des 24 sujets donnerait la même valeur centrale et une fourchette
    bien plus serrée — de la certitude fabriquée, pas de l'information.
    📏 *Un même sujet revu à trois réglages reste UN sujet.*
    """
    paquets: dict[str, list[float]] = {}
    for l in lignes:
        if l["methode"] == methode:
            paquets.setdefault(l["sujet"], []).append(l["score"])
    return {s: statistics.fmean(v) for s, v in paquets.items()}


# ---------------------------------------------------------------------------
# Les recettes proprement dites
# ---------------------------------------------------------------------------
def ecart_moyen(cfg: dict) -> float | None:
    """L'écart moyen, PAR SUJET, entre `methode_a` et `temoin`."""
    lignes = charger()
    if not lignes:
        return None
    a, t = _par_sujet(lignes, "methode_a"), _par_sujet(lignes, "temoin")
    communs = sorted(set(a) & set(t))
    if not communs:
        return None
    return statistics.fmean(a[s] - t[s] for s in communs)


def temoin_melange(cfg: dict, graine: str = "7") -> float | None:
    """LE TÉMOIN : le même calcul, étiquettes de méthode mélangées DANS chaque sujet.

    Il doit rendre à peu près zéro. S'il rend un écart franc, ce n'est pas le
    témoin qui est faux : c'est la mesure qui fabrique de l'écart à partir de
    rien, et alors l'écart « réel » ne vaut rien non plus.
    📏 *Un résultat sans témoin mesuré n'est pas un résultat : c'est une
       espérance.*

    ⚠️ Le mélange se fait À L'INTÉRIEUR de chaque sujet, pas sur toute la table.
    Mélanger globalement casse l'appariement : un sujet peut se retrouver avec
    cinq `methode_a` et une `temoin`, et l'écart mesuré ne contient alors plus
    seulement du hasard, il contient les différences ENTRE sujets. Le témoin
    mesurerait un autre défaut que celui qu'on veut écarter.
    📏 *Un témoin doit casser exactement ce qu'il teste, et rien d'autre.*
    """
    lignes = charger()
    if not lignes:
        return None
    alea = random.Random(int(graine))
    par_sujet: dict[str, list[dict]] = {}
    for l in lignes:
        par_sujet.setdefault(l["sujet"], []).append(l)
    melange: list[dict] = []
    for sujet in sorted(par_sujet):
        groupe = par_sujet[sujet]
        etiquettes = [l["methode"] for l in groupe]
        alea.shuffle(etiquettes)
        melange += [{**l, "methode": e} for l, e in zip(groupe, etiquettes)]
    a, t = _par_sujet(melange, "methode_a"), _par_sujet(melange, "temoin")
    communs = sorted(set(a) & set(t))
    if not communs:
        return None
    return statistics.fmean(a[s] - t[s] for s in communs)


def sujets(cfg: dict) -> float | None:
    """Le nombre de sujets DISTINCTS — l'unité statistique, recomptée."""
    lignes = charger()
    if not lignes:
        return None
    return float(len({l["sujet"] for l in lignes}))


def lignes_brutes(cfg: dict) -> float | None:
    """Le nombre de lignes de mesure. Ce n'est PAS l'unité statistique."""
    lignes = charger()
    if not lignes:
        return None
    return float(len(lignes))


def refabricable(cfg: dict) -> float | None:
    """OBJECTION ⑤ — le fichier sur le disque est-il l'unique produit de sa graine ?

    On refabrique le jeu depuis la graine publiée et on compare les empreintes.
    Si elles coïncident, le jeu n'a pas pu être choisi parmi plusieurs tirages.
    Rend 1 (oui), 0 (non), ou None si le fichier est absent.
    """
    if not FICHIER.exists():
        return None
    sur_disque = hashlib.sha256(FICHIER.read_bytes()).hexdigest()
    refait = hashlib.sha256(_en_csv(fabriquer()).encode("utf-8")).hexdigest()
    return 1.0 if sur_disque == refait else 0.0


if __name__ == "__main__":
    chemin = ecrire_jeu()
    print(f"Jeu de démonstration écrit : {chemin}")
    print(f"  empreinte SHA-256 : {hashlib.sha256(chemin.read_bytes()).hexdigest()}")
    for nom in ("sujets", "lignes_brutes", "ecart_moyen", "temoin_melange", "refabricable"):
        print(f"  {nom:16s} = {globals()[nom]({}):.6f}")

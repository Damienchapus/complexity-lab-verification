"""
PRÉ-ENREGISTREMENT SCELLÉ — écrire ses prédictions AVANT de voir les données.

⭐ POURQUOI
On fait tourner une analyse une demi-douzaine de fois en la réglant, on calibre
une constante, on change un poids après avoir vu les résultats. Chacune de ces
décisions est défendable ; leur somme ne l'est plus. C'est le « jardin aux
sentiers qui bifurquent » : à force de choix raisonnables pris en regardant les
données, une p-valeur ne veut plus rien dire.

Le seul remède connu est de **dire ce qu'on attend avant de regarder**. Et pour
que ce soit vérifiable, il faut que la prédiction soit horodatée et impossible à
retoucher après coup. Le registre chaîné fait exactement cela : une prédiction
inscrite dans la chaîne ne peut plus être modifiée sans casser tous les maillons
qui la suivent — et `verify_chain.py` le verrait.

    python outils/preenregistrer.py --poser demo/predictions-demo.json \
        --titre "Démonstration" --contexte "pourquoi j'attends cela" --sur-donnees demo/mesures-brutes.csv
    python outils/preenregistrer.py --etat
    python outils/preenregistrer.py --verifier 1

Le fichier de prédictions est un JSON. Chaque grandeur porte sa valeur attendue,
sa tolérance, le CÔTÉ de son critère, et la recette qui la mesurera :

    {"ecart_moyen_demo": {"attendu": 2.0, "tolerance": 0.5, "sens": "deux-cotes",
                          "recette": "calcul:demo:ecart_moyen",
                          "comment": "pourquoi ce chiffre, et pas un autre"}}

⛔ Ce script n'empêche personne de tricher : il rend la triche VISIBLE. C'est la
   seule chose qu'un outil puisse faire honnêtement.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sqlite3
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.config import charger_config  # noqa: E402
from core.ledger import Ledger  # noqa: E402
from core.provenance import provenance  # noqa: E402

CLE = "preenregistrements"


# Les deux écritures acceptées pour la valeur prédite. `attendu` est la forme
# canonique ; `valeur_attendue` est tolérée parce qu'un scellé posé avec elle
# est IMMUABLE. On ne réécrit pas un scellé pour arranger son lecteur : on
# apprend au lecteur à lire ce qui a été scellé.
# 📏 *Ce qui est scellé ne se corrige pas. C'est à l'outil de s'y plier.*
CLES_ATTENDU = ("attendu", "valeur_attendue")


def valeur_attendue(pred: dict):
    """La valeur prédite, quelle que soit celle des deux écritures employée."""
    for cle in CLES_ATTENDU:
        if cle in pred:
            return pred[cle]
    return None


# ⛔ DÉFAUT RÉEL, TROUVÉ SUR UN SCELLÉ DU LABORATOIRE D'ORIGINE.
# Un garde-fou — « le témoin à étiquettes mélangées ne doit pas GAGNER » —
# avait été écrit avec une tolérance à DEUX côtés (0,0 ± 0,12). Mesuré : −0,561.
# Le garde-fou avait parfaitement rempli son rôle, et pourtant le critère
# tombait, pour avoir échoué du BON côté. Il a fallu l'inscrire comme « mal
# écrit », ce qui est le pire des états : ni tenu, ni démenti, et une porte
# ouverte à la réinterprétation.
#
# La cause n'était pas une faute de frappe : le vérificateur ne savait comparer
# qu'en valeur absolue, donc aucune barrière à un seul côté n'était exprimable.
# Le poseur ne pouvait pas refuser ce qu'il n'avait pas de mot pour dire.
#
# 📏 *Un garde-fou n'a qu'un côté. Lui donner une tolérance symétrique, c'est
#    le faire échouer quand il réussit trop bien.*
SENS_VALIDES = {
    "deux-cotes": "la mesure doit rester à ± tolérance de la valeur attendue",
    "max": "la mesure ne doit pas DÉPASSER attendu + tolérance (barrière haute)",
    "min": "la mesure ne doit pas TOMBER SOUS attendu − tolérance (barrière basse)",
}


def tenu(pred: dict, mesure: float) -> bool:
    """Le critère est-il tenu ? Selon son `sens`, et lui seul.

    ⚠️ Un scellé posé AVANT l'existence de `sens` n'en a pas : il est jugé
    « deux-cotes », exactement comme il l'était le jour où il a été posé.
    Appliquer une nouvelle règle à d'anciens scellés reviendrait à rejuger après
    coup des prédictions immuables — c'est-à-dire à faire précisément ce contre
    quoi un pré-enregistrement existe.
    """
    attendu = float(valeur_attendue(pred))
    tol = float(pred.get("tolerance", 0))
    sens = pred.get("sens", "deux-cotes")
    if sens == "max":
        return mesure <= attendu + tol
    if sens == "min":
        return mesure >= attendu - tol
    return abs(mesure - attendu) <= tol


def ecrire_etat_sans_ecraser(ledger: Ledger, liste: list[dict], dire=print) -> list[dict]:
    """Écrit l'état en gardant les scellés qu'un AUTRE processus a ajoutés.

    ⛔ LA CAUSE RÉELLE D'UN SCELLÉ PERDU
    Plusieurs processus écrivent dans le même registre. Poser ou juger un scellé
    fait un `etat_lire` puis un `etat_ecrire` — et entre les deux, du temps
    passe : une vérification prend parfois plusieurs minutes. Un scellé posé
    pendant qu'une vérification tenait en mémoire une liste lue AVANT a été
    écrasé en réécrivant.

    Ce n'est donc pas une écriture « perdue » au sens d'une panne : c'est une
    **course entre deux lecteurs-écrivains**, et elle se reproduira tant que
    l'écriture remplacera la liste entière par une copie vieillie.

    Ici, on relit l'état juste avant d'écrire et on **fusionne par numéro** :
    ce que nous avons en main gagne pour les numéros que nous touchons, et tout
    numéro apparu entre-temps est conservé.

    📏 *Relire, modifier, réécrire la totalité : entre la lecture et l'écriture,
       quelqu'un d'autre a eu le temps d'écrire. Fusionner, jamais remplacer.*
    """
    return ledger.etat_fusionner(CLE, liste, "numero", dire=dire)


def _scelles_dans_la_chaine(ledger: Ledger) -> dict[int, dict]:
    """Les pré-enregistrements tels que LA CHAÎNE les porte, par numéro.

    ⛔ POURQUOI CETTE FONCTION EXISTE
    Poser un scellé fait deux écritures : un maillon dans la chaîne, puis une
    ligne dans l'état lisible. La seconde n'est pas dans la transaction de la
    première. Dans le laboratoire d'origine, un scellé est arrivé dans la chaîne
    et jamais dans l'état — prouvé en interne, invisible dehors, et sur le point
    de voir son numéro réattribué.

    La chaîne est la source qui ne peut rien perdre : chaque maillon contient la
    charge complète (titre, prédictions, contexte, provenance). Tout est donc
    reconstructible depuis elle, et c'est elle qui fait foi.

    📏 *Deux écritures qui doivent aller ensemble et qui ne sont pas dans la
       même transaction finiront par diverger — et c'est la seconde qu'on perd,
       jamais la première.*
    """
    out: dict[int, dict] = {}
    try:
        with sqlite3.connect(ledger.chemin) as cx:
            lignes = cx.execute(
                "SELECT id, charge FROM chaine WHERE type = 'preenregistrement' "
                "ORDER BY id").fetchall()
    except (sqlite3.Error, AttributeError):
        return out
    for chaine_id, charge in lignes:
        try:
            bloc = json.loads(charge)
        except (TypeError, ValueError):
            continue
        if isinstance(bloc.get("bloc"), dict):      # anciennes charges imbriquées
            bloc = bloc["bloc"]
        numero = bloc.get("numero")
        if isinstance(numero, int):
            bloc.setdefault("chaine_id", chaine_id)
            out[numero] = bloc
    return out


def _numeros_scelles_dans_la_chaine(ledger: Ledger) -> list[int]:
    return sorted(_scelles_dans_la_chaine(ledger))


def ecarts_chaine_etat(ledger: Ledger) -> dict:
    """Les pré-enregistrements que l'une des deux sources a et pas l'autre.

    Dans les deux sens : un scellé de la chaîne absent de l'état est invisible
    dehors ; un scellé de l'état absent de la chaîne n'aurait aucune date
    opposable — ce second cas serait beaucoup plus grave.
    """
    etat = {b["numero"] for b in (ledger.etat_lire(CLE, []) or [])
            if isinstance(b.get("numero"), int)}
    chaine = set(_scelles_dans_la_chaine(ledger))
    return {"absents_de_l_etat": sorted(chaine - etat),
            "absents_de_la_chaine": sorted(etat - chaine),
            "dans_la_chaine": len(chaine), "dans_l_etat": len(etat)}


def reparer_etat(ledger: Ledger, dire=print) -> int:
    """Reconstruit dans l'état les scellés que seule la chaîne porte.

    ⚠️ Ne touche JAMAIS à la chaîne et ne modifie aucun bloc existant : elle
    recopie la charge scellée, telle quelle, à la place qui lui manque. Un
    scellé ne se réécrit pas — mais une copie perdue se recopie.
    """
    ecarts = ecarts_chaine_etat(ledger)
    manquants = ecarts["absents_de_l_etat"]
    if ecarts["absents_de_la_chaine"]:
        raise SystemExit(
            "⛔ RIEN N'EST RÉPARÉ. Des scellés de l'état sont absents de la "
            f"chaîne : {ecarts['absents_de_la_chaine']}. Ce cas ne peut pas "
            "venir d'une écriture perdue, et une réparation automatique "
            "fabriquerait une antériorité qui n'existe pas.")
    if not manquants:
        dire("  ✅ chaîne et état d'accord : rien à réparer.")
        return 0
    depuis_chaine = _scelles_dans_la_chaine(ledger)
    liste = list(ledger.etat_lire(CLE, []) or [])
    for numero in manquants:
        bloc = dict(depuis_chaine[numero])
        bloc.setdefault("verifie", None)
        bloc["reconstruit_depuis_la_chaine"] = True
        liste.append(bloc)
        dire(f"  ⛓️ n°{numero} reconstruit depuis le maillon "
             f"{bloc.get('chaine_id')} — « {str(bloc.get('titre'))[:60]} »")
    liste.sort(key=lambda b: b.get("numero", 0))
    ecrire_etat_sans_ecraser(ledger, liste)
    return len(manquants)


def poser(ledger: Ledger, titre: str, predictions: dict, contexte: str = "",
          donnees: str = "") -> int:
    # ⛔ LE POSEUR DOIT VÉRIFIER AVANT DE SCELLER. Un scellé posé avec une clé
    # mal orthographiée part dans la chaîne sans un mot, et n'explose qu'à la
    # VÉRIFICATION, des heures plus tard — sur un scellé devenu immuable. Un
    # pré-enregistrement qu'on ne peut pas vérifier ne protège de rien ; il
    # donne seulement l'apparence de la rigueur.
    # 📏 *Le seul moment où l'on peut encore refuser une prédiction mal écrite,
    #    c'est avant de la sceller. Après, c'est trop tard pour toujours.*
    mauvaises = []
    sans_recette = []
    for nom, pred in (predictions or {}).items():
        if not isinstance(pred, dict):
            mauvaises.append(f"{nom} : ce n'est pas un objet")
            continue
        v = valeur_attendue(pred)
        if v is None:
            mauvaises.append(f"{nom} : aucune valeur attendue "
                             f"(clé « {' » ou « '.join(CLES_ATTENDU)} »)")
            continue
        try:
            float(v)
        except (TypeError, ValueError):
            mauvaises.append(f"{nom} : valeur attendue non numérique ({v!r})")
        if "tolerance" not in pred:
            mauvaises.append(f"{nom} : aucune tolérance — « confirmé » n'aurait pas de sens")
        # ⭐ `sens` EST OBLIGATOIRE (cf. SENS_VALIDES). Un défaut par défaut
        # réintroduirait le défaut : ce qui a manqué au scellé cité plus haut
        # n'est pas une valeur, c'est que personne n'ait été OBLIGÉ de se
        # demander si son critère avait un côté ou deux.
        if "sens" not in pred:
            mauvaises.append(
                f"{nom} : aucun « sens ». Un critère a-t-il un côté ou deux ? "
                f"Choisir parmi : "
                + " · ".join(f"{k} ({val})" for k, val in SENS_VALIDES.items()))
        elif pred["sens"] not in SENS_VALIDES:
            mauvaises.append(f"{nom} : sens « {pred['sens']} » inconnu "
                             f"(attendu : {', '.join(SENS_VALIDES)})")
        if not pred.get("recette"):
            sans_recette.append(nom)
    if not predictions:
        mauvaises.append("aucune prédiction : un scellé vide ne prédit rien")
    if mauvaises:
        raise SystemExit("⛔ RIEN N'A ÉTÉ SCELLÉ. Un scellé est immuable : on vérifie AVANT.\n   "
                         + "\n   ".join(mauvaises))
    if sans_recette:
        # ⚠️ Ce n'est PAS un refus, et c'est un choix assumé : on peut
        # légitimement prédire une grandeur dont le code de mesure n'est pas
        # encore écrit. Mais il faut que cela se dise à la pose, et que l'état
        # l'affiche — sinon un scellé qu'aucun code ne sait mesurer ressemble à
        # un scellé qu'on n'a pas encore eu le temps de vérifier.
        print(f"⚠️ {len(sans_recette)} grandeur(s) SANS RECETTE : {', '.join(sans_recette)}.")
        print("   Elles ne pourront pas être mesurées tant que la recette n'est pas écrite,")
        print("   et le verdict les comptera comme « non mesurées », jamais comme tenues.")
    liste = ledger.etat_lire(CLE, []) or []
    # ⛔ LE NUMÉRO VIENT DE LA CHAÎNE, PAS DE LA LONGUEUR DE L'ÉTAT. Un scellé
    # inscrit dans la chaîne sans atteindre l'état ferait redonner son numéro à
    # la prédiction suivante — deux prédictions différentes sous le même numéro,
    # et toute lecture par numéro en écrasant une. La chaîne, elle, ne perd
    # rien : c'est d'elle que le compte doit venir.
    # 📏 *Un compteur doit se lire sur la source qui ne peut pas perdre de
    #    ligne, jamais sur la copie commode.*
    numero = max([0] + _numeros_scelles_dans_la_chaine(ledger)) + 1
    bloc = {
        "numero": numero,
        "titre": titre,
        "pose_le": time.strftime("%Y-%m-%d %H:%M:%S"),
        "contexte": contexte,
        "donnees": donnees,
        "predictions": predictions,
        "verifie": None,
        # ⭐ QUEL CODE a posé cette prédiction. Sans cela, « régénérez-le »
        # régénère avec le code du jour, et l'objection « vous avez essayé vingt
        # versions » devient irréfutable.
        "provenance": provenance(),
    }
    # ⭐ D'ABORD dans la chaîne (le maillon est ce qui rend la date incontestable),
    # ensuite dans l'état lisible. Si l'ordre était inverse, on pourrait écrire
    # l'état, regarder les données, le corriger, puis sceller — et la chaîne
    # attesterait une prédiction déjà informée.
    with ledger._transaction():
        chaine_id, empreinte = ledger._ajouter_maillon("preenregistrement", bloc)
    bloc["chaine_id"] = chaine_id
    bloc["empreinte"] = empreinte
    liste.append(bloc)
    ecrire_etat_sans_ecraser(ledger, liste)
    return numero


def _chien():
    """Le chien de garde, chargé comme module : c'est lui qui sait recalculer."""
    spec = importlib.util.spec_from_file_location(
        "cdg", RACINE / "outils" / "chien_de_garde.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mesurer(predictions: dict, cfg: dict) -> dict:
    """
    Les mesures actuelles des grandeurs annoncées, par leurs recettes.

    Chaque prédiction porte SA recette (`"recette": "calcul:demo:ecart_moyen"`).
    C'est la prédiction qui dit comment elle sera jugée, et elle le dit AVANT :
    on ne peut donc pas, après avoir vu les données, choisir la mesure qui
    arrange.
    📏 *Choisir la mesure après avoir vu le résultat, c'est se donner raison.*

    Les grandeurs rendues ici n'ont pas d'intervalle de confiance : le dispositif
    ne sait pas si une recette donnée est une estimation sur un échantillon ou
    une propriété déterministe du jeu de données. On rend `ic = None` plutôt
    qu'un intervalle inventé.
    📏 *Mieux vaut avouer qu'on n'a pas de fourchette que d'en fabriquer une.*
    """
    chien = _chien()
    sortie = {}
    for nom, pred in predictions.items():
        recette = (pred or {}).get("recette")
        if not recette:
            continue
        try:
            valeur = chien.recalculer(recette, cfg)
        except Exception as e:  # noqa: BLE001 — une recette cassée se dit
            print(f"  ⚠️ « {nom} » : recette en échec ({type(e).__name__}: {e})")
            continue
        if valeur is None:
            continue
        sortie[nom] = {"mesure": round(float(valeur), 4), "ic": None, "recette": recette}
    return sortie


def verifier(ledger: Ledger, numero: int, cfg: dict) -> int:
    liste = ledger.etat_lire(CLE, []) or []
    bloc = next((b for b in liste if b["numero"] == numero), None)
    if bloc is None:
        print(f"Pré-enregistrement n°{numero} introuvable.")
        return 1
    chaine = ledger.verifier_chaine()
    print(f"Pré-enregistrement n°{numero} — « {bloc['titre']} »")
    print(f"  posé le {bloc['pose_le']}, maillon #{bloc.get('chaine_id')} "
          f"(empreinte {str(bloc.get('empreinte'))[:16]})")
    print(f"  chaîne du registre : "
          f"{'INTACTE' if chaine['ok'] else 'CASSÉE — la date n est plus garantie'}")
    if bloc.get("contexte"):
        print(f"  contexte : {bloc['contexte']}")
    if bloc.get("donnees"):
        print(f"  vérifié sur : « {bloc['donnees']} » uniquement")
    print()
    mesures = _mesurer(bloc["predictions"], cfg)
    print(f"  {'grandeur':38s} {'prédit':>8s} {'±':>6s} {'mesuré':>9s} {'IC 95 %':>18s}  verdict")
    print("  " + "-" * 98)
    ok = manques = 0
    for nom, pred in bloc["predictions"].items():
        m = mesures.get(nom)
        if m is None:
            print(f"  {nom:38s} {float(valeur_attendue(pred)):+8.1f} "
                  f"{pred.get('tolerance', 0):6.1f} {'non mesuré':>9s}")
            manques += 1
            continue
        tol = float(pred.get("tolerance", 0))
        dedans = tenu(pred, m["mesure"])
        ok += int(dedans)
        # ⚠️ Pas d'intervalle inventé : une propriété du jeu de données n'a pas de
        # fourchette d'échantillonnage, et écrire « [0,0 ; 0,0] » ferait croire à
        # une précision infinie.
        ic = (f"[{m['ic'][0]:+6.1f} ; {m['ic'][1]:+6.1f}]" if m.get("ic")
              else f"{'sans IC':>18s}")
        # Le SENS doit se lire dans le tableau : sans lui, « mesuré −0,561 pour
        # 0,0 ± 0,12 : CONFIRMÉ » ressemble à une erreur de lecture au lieu
        # d'une barrière à un seul côté qui a fait son travail.
        marque = {"max": "≤", "min": "≥"}.get(pred.get("sens", "deux-cotes"), "±")
        print(f"  {nom:38s} {float(valeur_attendue(pred)):+8.1f} {marque}{tol:5.1f} "
              f"{m['mesure']:+9.3f} {ic}  {'CONFIRMÉ' if dedans else 'DÉMENTI'}")
    total = len(bloc["predictions"]) - manques
    print()
    # ⛔ UNE ABSENCE DE MESURE N'EST PAS UN VERDICT.
    # Sceller `{"confirmees": 0, "total": 0}` quand AUCUNE grandeur n'est
    # mesurable ferait passer le scellé de « PAS ENCORE VÉRIFIÉ » — honnête — à
    # « vérifié : 0/0 », qui se lit comme un verdict rendu. C'est exactement
    # l'inverse de ce à quoi sert un pré-enregistrement.
    # 📏 *Sceller « 0 sur 0 », c'est transformer « je n'ai pas regardé » en
    #    « j'ai regardé et il n'y avait rien ».*
    if total == 0:
        print("  ⛔ AUCUNE de ces grandeurs n'est mesurable par cet outil.")
        print("     Soit la prédiction ne porte pas de recette, soit la recette ne rend rien.")
        print("     RIEN n'est scellé : un scellé sans mesure reste « PAS ENCORE VÉRIFIÉ ».")
        print("     La tentative est tout de même inscrite, pour qu'on ne puisse pas")
        print("     essayer en boucle jusqu'à obtenir un verdict favorable.")
        bloc.setdefault("tentatives", []).append(
            {"le": time.strftime("%Y-%m-%d %H:%M:%S"), "mesurables": 0,
             "grandeurs_demandees": sorted(bloc["predictions"])})
        ecrire_etat_sans_ecraser(ledger, liste)
        return 2
    bloc["verifie"] = {"le": time.strftime("%Y-%m-%d %H:%M:%S"), "confirmees": ok,
                       "total": total, "mesures": mesures}
    if manques:
        # Un verdict PARTIEL doit se présenter comme partiel, sinon « 4 sur 4 »
        # cache que deux grandeurs n'ont jamais été regardées.
        bloc["verifie"]["non_mesurees"] = manques
        print(f"  ⚠️ {manques} grandeur(s) sur {len(bloc['predictions'])} n'ont PAS pu être "
              f"mesurées : le verdict est partiel et il est scellé comme tel.")
    ecrire_etat_sans_ecraser(ledger, liste)
    ledger.ajouter("preenregistrement_verifie",
                   {"numero": numero, "confirmees": ok, "total": total, "non_mesurees": manques})
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--poser", type=str, help="fichier JSON de prédictions")
    ap.add_argument("--titre", type=str, default="")
    ap.add_argument("--contexte", type=str, default="")
    ap.add_argument("--sur-donnees", type=str, default="", dest="sur_donnees",
                    help="le jeu de données sur lequel la prédiction sera vérifiée")
    ap.add_argument("--etat", action="store_true")
    ap.add_argument("--reparer", action="store_true",
                    help="recopier dans l'état les scellés que seule la chaîne porte")
    ap.add_argument("--verifier", type=int)
    a = ap.parse_args()
    cfg = charger_config(a.config)
    ledger = Ledger(cfg["chemins"]["base"])

    if a.poser:
        predictions = json.loads(Path(a.poser).read_text(encoding="utf-8"))
        # ⚠️ UN SCELLÉ SANS DONNÉES NOMMÉES EST AMBIGU. Il faudra, plus tard,
        # RECONSTITUER sur quelles données il devait trancher — et l'ambiguïté
        # profite toujours à celui qui vérifie, qui peut essayer les jeux de
        # données jusqu'à trouver celui qui confirme.
        # 📏 *Une prédiction qui ne dit pas sur quoi elle se vérifie laisse le
        #    choix des données à celui qui vérifie.*
        if not a.sur_donnees:
            print("⚠️ AUCUN jeu de données précisé (`--sur-donnees`). Ce scellé sera AMBIGU :")
            print("   il faudra reconstituer plus tard sur quelles données il tranche,")
            print("   et cette reconstitution est un choix qu'on ne pourra plus prouver")
            print("   innocent. À ne faire que si les grandeurs ne portent sur aucun jeu")
            print("   de données (les traces du registre, par exemple).")
        if not a.contexte:
            print("⚠️ Aucun contexte : le RAISONNEMENT de la prédiction n'est pas scellé.")
            print("   Une prédiction juste sans raisonnement ne se distingue pas d'un coup")
            print("   de chance ; une prédiction fausse avec raisonnement est instructive.")
        n = poser(ledger, a.titre or Path(a.poser).stem, predictions, a.contexte, a.sur_donnees)
        print(f"Pré-enregistrement n°{n} scellé dans la chaîne ({len(predictions)} prédictions).")
        print("Il ne peut plus être modifié sans casser le registre.")
        return 0
    if a.reparer:
        return 0 if reparer_etat(ledger) >= 0 else 1
    if a.verifier:
        return verifier(ledger, a.verifier, cfg)

    liste = ledger.etat_lire(CLE, []) or []
    ecarts = ecarts_chaine_etat(ledger)
    if ecarts["absents_de_l_etat"] or ecarts["absents_de_la_chaine"]:
        print(f"⚠️ ÉCART chaîne / état : {ecarts} — voir `--reparer`.\n")
    if not liste:
        print("Aucun pré-enregistrement.")
        return 0
    for b in liste:
        v = b.get("verifie")
        if v:
            etat = f"vérifié le {v['le']} : {v['confirmees']}/{v['total']}"
            # Un verdict partiel qui se présente comme complet est un verdict faux.
            if v.get("non_mesurees"):
                etat += f" — PARTIEL, {v['non_mesurees']} grandeur(s) jamais mesurée(s)"
        else:
            etat = "PAS ENCORE VÉRIFIÉ"
        # ⭐ Les tentatives infructueuses s'affichent. Sans cela, un scellé
        # qu'aucun code ne sait mesurer ressemble à un scellé qu'on n'a pas
        # encore eu le temps de vérifier. Ce n'est pas la même chose : le
        # premier ne sera jamais vérifié tant que la mesure n'est pas écrite.
        n_tent = len(b.get("tentatives") or [])
        if n_tent and not v:
            etat += (f" — {n_tent} tentative(s) sans mesure : AUCUNE des grandeurs de ce "
                     f"scellé n'est calculée par l'outil")
        print(f"  n°{b['numero']}  {b['pose_le']}  « {b['titre']} »  "
              f"{len(b['predictions'])} prédictions — {etat}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

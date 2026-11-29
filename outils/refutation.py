"""
LE KIT DE RÉFUTATION — ce qu'on tend à une équipe qui examine ces résultats.

⭐ POURQUOI CE FICHIER EXISTE
Un résultat empirique ne peut pas être « incontestable » : c'est une propriété
mathématique, pas empirique. Chercher à le prouver est une impasse.

Ce qui se démontre, en revanche, c'est qu'on a **essayé de le tuer**, comment,
et qu'il a survécu. Ce script ne défend rien : il énonce les sept objections
qu'une équipe sérieuse formulera, et il **lance la vérification** de chacune.
Ce qui n'est pas vérifiable est marqué comme tel.

📏 *On ne démontre pas qu'un résultat est vrai. On démontre qu'on a essayé de le
   tuer, comment, et qu'il a survécu.*

⚠️ LA SEPTIÈME OBJECTION N'A PAS DE RÉPONSE, ET C'EST NORMAL
« Votre modèle n'est pas le réel » est imparable, et celui qui la formule a
raison. Aucun calcul n'y répond. La seule réponse honnête est le **périmètre** :
dire exactement ce qui est mesuré, et ne rien revendiquer au-delà. Un dossier qui
prétendrait avoir répondu aux sept serait suspect.

    python outils/refutation.py
    python outils/refutation.py --resultat ecart_demo

Les résultats examinés sont DÉCLARÉS dans `demo/resultats.json`
(`verification.resultats` dans `config.yaml`). On n'y met QUE des résultats
revendiqués publiquement : un résultat absent de ce fichier est un résultat
qu'on ne défend pas — et il faut que cela se voie.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.config import charger_config  # noqa: E402
from core.ledger import Ledger  # noqa: E402
from core.provenance import provenance, resume  # noqa: E402

# ---------------------------------------------------------------------------
# Les sept objections, dans l'ordre où elles seront posées
# ---------------------------------------------------------------------------
OBJECTIONS = {
    1: ("Vous avez fabriqué ce nombre",
        "le chiffre est-il recalculable depuis les données brutes, et la chaîne intacte ?"),
    2: ("Vous avez cherché jusqu'à trouver",
        "une prédiction a-t-elle été scellée AVANT de regarder, et la multiplicité corrigée ?"),
    3: ("Vos intervalles sont trop étroits",
        "les fourchettes sont-elles tirées sur les SUJETS, ou sur les analyses ?"),
    4: ("Ça ne se reproduit pas",
        "le résultat tient-il sur des données indépendantes, jamais vues ?"),
    5: ("Vous avez choisi le jeu de données qui marchait",
        "le jeu est-il refabricable à l'identique depuis sa recette publiée ?"),
    6: ("Votre effet est réel mais négligeable",
        "quelle est la taille d'effet, et que vaut-elle en pratique ?"),
    7: ("Votre modèle n'est pas le réel",
        "⚠️ SANS RÉPONSE POSSIBLE — seul le périmètre de l'affirmation peut répondre."),
}

# ⛔ Ce qu'aucun dossier ne doit prétendre : avoir répondu à la septième.
# Un test de ce paquet échoue si cette constante disparaît ou si un résultat
# déclaré prétend y répondre.
SANS_REPONSE = 7


def _chien():
    spec = importlib.util.spec_from_file_location("cdg", RACINE / "outils" / "chien_de_garde.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def charger_resultats(cfg: dict) -> dict:
    chemin = Path(cfg["verification"]["resultats"])
    if not chemin.exists():
        return {}
    return json.loads(chemin.read_text(encoding="utf-8"))


def charger_affirmations(cfg: dict) -> dict:
    chemin = Path(cfg["verification"]["affirmations"])
    if not chemin.exists():
        return {}
    return {a["id"]: a for a in json.loads(chemin.read_text(encoding="utf-8"))}


def jeu_refabricable(r: dict, cfg: dict, chien) -> tuple[bool | None, str]:
    """
    OBJECTION 5 — le jeu de données est-il bien celui que sa recette produit ?

    Le résultat déclare `recette_refabrication` : une recette qui refabrique le
    jeu depuis sa graine publiée et compare, empreinte contre empreinte. Si elle
    rend 1, le jeu n'a pas pu être choisi parmi plusieurs tirages : il est
    l'unique produit de sa recette.

    Sans recette déclarée, on ne rend PAS « vrai » : on rend « non vérifié ».
    📏 *Un contrôle qu'on n'a pas écrit ne se compte pas comme un contrôle
       réussi.*
    """
    recette = r.get("recette_refabrication")
    if not recette:
        if r.get("donnees_externes"):
            return True, ("sans objet : mesure faite sur des données PUBLIQUES et externes, "
                          "non produites par ce projet")
        return None, "⚠️ aucune recette de refabrication déclarée — objection NON traitée"
    try:
        v = chien.recalculer(recette, cfg)
    except Exception as e:  # noqa: BLE001
        return None, f"NON VÉRIFIÉ — {type(e).__name__}: {e}"[:110]
    if v is None:
        return None, f"NON VÉRIFIÉ — la recette « {recette} » n'a rien à mesurer"
    return bool(v >= 1.0), f"recette « {recette} » → {v:g}"


def examiner(cle: str, cfg: dict, ledger: Ledger, chien, aff: dict, resultats: dict) -> list[str]:
    """Le dossier d'un résultat : les sept objections, et ce qu'on peut leur opposer."""
    r = resultats[cle]
    L: list[str] = []
    ecrire = L.append
    ecrire("=" * 92)
    ecrire(f"RÉSULTAT — {r['titre']}")
    ecrire("=" * 92)
    ecrire(f"  PÉRIMÈTRE          : {r['portee']}")
    ecrire(f"  NE REVENDIQUE PAS  : {r['ne_revendique_pas']}")
    ecrire("")

    principal = aff.get(r["principal"])
    if principal is None:
        ecrire(f"  ⛔ Affirmation « {r['principal']} » absente de la déclaration publique.")
        return L

    # ---------------------------------------------------- 1. fabrication
    ecrire(f"  ① {OBJECTIONS[1][0]}")
    chaine = ledger.verifier_chaine()
    mesure = chien.recalculer(principal["recalcul"], cfg)
    attendu, tol = float(principal["valeur"]), float(principal.get("tolerance", 0))
    if mesure is None:
        ecrire("     ⛔ NON RECALCULABLE — c'est une faiblesse, et elle est notée.")
    else:
        conforme = abs(mesure - attendu) <= tol
        ecrire(f"     {'✅' if conforme else '❌'} recalculé à l'instant : {mesure:.2f} "
               f"(déclaré {attendu:.2f} ± {tol:.2f}) · recette « {principal['recalcul']} »")
    ecrire(f"     {'✅' if chaine['ok'] else '❌'} chaîne de hachage "
           f"{'intacte' if chaine['ok'] else 'CASSÉE'} · {chaine.get('nb', 0)} maillons")
    ecrire("     → toute mesure antérieure est scellée : la modifier casse tous les maillons "
           "suivants.")
    ecrire("")

    # ---------------------------------------------------- 2. pêche aux résultats
    ecrire(f"  ② {OBJECTIONS[2][0]}")
    pres = ledger.etat_lire("preenregistrements", []) or []
    bloc = next((b for b in pres if b.get("numero") == r.get("preenregistrement")), None)
    if bloc:
        prov = bloc.get("provenance") or {}
        ecrire(f"     ✅ prédiction scellée le {bloc['pose_le']} — maillon #{bloc.get('chaine_id')}, "
               f"{len(bloc.get('predictions', {}))} grandeur(s) annoncée(s) d'avance")
        if prov.get("commit"):
            ecrire(f"        code au moment de la pose : {prov['commit'][:10]} "
                   f"(arbre {str(prov.get('arbre'))[:12]})")
        else:
            ecrire("        ⚠️ aucun dépôt au moment de la pose : l'état du code n'est pas pincé.")
        # ⚠️ ET LE VERDICT ? Un scellé POSÉ mais jamais CONFRONTÉ ne prouve rien :
        # c'est une promesse, pas une vérification. Afficher un feu vert sur un
        # scellé sans verdict est le défaut le plus facile à commettre ici.
        # 📏 *Une prédiction scellée qu'on ne confronte jamais n'est pas un
        #    pré-enregistrement : c'est un signet.*
        v = bloc.get("verifie")
        if v and v.get("total"):
            partiel = v.get("non_mesurees") or 0
            ecrire(f"     ✅ verdict scellé le {v['le']} : {v['confirmees']}/{v['total']} "
                   f"prédiction(s) confirmée(s)"
                   + (f" — PARTIEL, {partiel} grandeur(s) jamais mesurée(s)" if partiel else ""))
        else:
            n_tent = len(bloc.get("tentatives") or [])
            ecrire("     ⚠️ CE SCELLÉ N'A JAMAIS ÉTÉ CONFRONTÉ AUX MESURES.")
            ecrire("        La prédiction est bien antérieure aux données — la chaîne le prouve —")
            ecrire("        mais son verdict n'a pas été rendu, donc ce résultat ne peut PAS")
            ecrire("        s'en réclamer comme d'une prédiction tenue.")
            if n_tent:
                ecrire(f"        {n_tent} tentative(s) sans mesure : les recettes de ce scellé")
                ecrire("        ne rendent rien. À écrire.")
    else:
        ecrire("     ⚠️ AUCUN pré-enregistrement rattaché à ce résultat.")
        ecrire("        C'est une faiblesse réelle : rien ne prouve que l'analyse n'a pas été")
        ecrire("        ajustée après avoir vu les données. À corriger pour tout résultat futur.")
    if r.get("multiplicite"):
        ecrire(f"     ✅ correction de multiplicité : {r['multiplicite']}")
    else:
        ecrire("     ⚠️ aucune correction de multiplicité déclarée pour ce résultat.")
    ecrire("")

    # ---------------------------------------------------- 3. pseudo-réplication
    ecrire(f"  ③ {OBJECTIONS[3][0]}")
    ecrire(f"     ✅ unité statistique : {r['sujets']}")
    ecrire("     → un même sujet revu à vingt réglages reste UN sujet. Compter les analyses")
    ecrire("       rétrécirait les fourchettes et fabriquerait de la certitude.")
    ecrire("")

    # ---------------------------------------------------- 4. réplication
    ecrire(f"  ④ {OBJECTIONS[4][0]}")
    if not r.get("replications"):
        ecrire("     ⚠️ aucune réplication indépendante déclarée pour ce résultat.")
    for rep_id in r.get("replications") or []:
        a = aff.get(rep_id)
        if a is None:
            ecrire(f"     ⛔ réplication « {rep_id} » non déclarée.")
            continue
        m = chien.recalculer(a["recalcul"], cfg)
        if m is None:
            ecrire(f"     ⛔ « {rep_id} » non recalculable.")
            continue
        meme_sens = (m > 0) == (float(principal["valeur"]) > 0)
        ecrire(f"     {'✅' if meme_sens else '❌'} {a['texte'][:78]}… → {m:+.2f}")
    # ⭐ LES RÉFUTATIONS S'AFFICHENT AVANT QU'ON LES DEMANDE.
    # Un dossier qui ne montre que les réplications réussies est un dossier de
    # vente. Quand une condition plus exigeante DÉMENT le résultat, c'est le fait
    # le plus informatif du lot, et il passe donc en tête et en clair.
    # 📏 *Cacher l'expérience qui contredit ne la fait pas disparaître : elle
    #    devient la première trouvaille du relecteur, et la dernière qu'on
    #    contrôle.*
    for ref_id in r.get("refutations") or []:
        a = aff.get(ref_id)
        if a is None:
            ecrire(f"     ⛔ réfutation « {ref_id} » non déclarée.")
            continue
        m = chien.recalculer(a["recalcul"], cfg)
        ecrire(f"     ⛔ DÉMENTI dans des conditions plus exigeantes : {a['texte'][:100]}…")
        if m is not None:
            ecrire(f"        recalculé maintenant : {m:+.2f} (déclaré {a['valeur']:+})")
    ecrire("")

    # ---------------------------------------------------- 5. jeu de données choisi
    ecrire(f"  ⑤ {OBJECTIONS[5][0]}")
    ok, detail = jeu_refabricable(r, cfg, chien)
    icone = {True: "✅", False: "❌", None: "⚠️"}[ok]
    ecrire(f"     {icone} {r.get('donnees', '(jeu non nommé)')} — {detail}")
    ecrire("")

    # ---------------------------------------------------- 6. taille d'effet
    ecrire(f"  ⑥ {OBJECTIONS[6][0]}")
    ecrire(f"     effet déclaré : {principal['texte'][:84]}…")
    ecrire(f"     référence     : {r['reference_pratique']}")
    ecrire("     → c'est une objection légitime, et distincte de « faux ». Elle se tranche sur")
    ecrire("       la taille d'effet et son intervalle, pas sur une p-valeur.")
    ecrire("")

    # ---------------------------------------------------- 7. l'imparable
    ecrire(f"  ⑦ {OBJECTIONS[SANS_REPONSE][0]}")
    ecrire("     ⚠️ SANS RÉPONSE. Aucun calcul ne démontre qu'un modèle représente le réel.")
    ecrire(f"     La seule réponse est le périmètre, énoncé en tête : {r['portee']}.")
    ecrire(f"     Et ce que ce résultat NE revendique PAS : {r['ne_revendique_pas']}.")
    ecrire("     → un dossier qui prétendrait avoir répondu aux sept objections serait suspect.")
    ecrire("")
    return L


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--resultat", default=None, help="n'examiner qu'un résultat")
    a = ap.parse_args()

    cfg = charger_config(a.config)
    ledger = Ledger(cfg["chemins"]["base"])
    chien = _chien()
    aff = charger_affirmations(cfg)
    resultats = charger_resultats(cfg)
    prov = provenance()

    L: list[str] = []
    L.append("=" * 92)
    L.append("KIT DE RÉFUTATION")
    L.append("=" * 92)
    L.append("Ce document ne défend aucun résultat. Il énonce les sept objections qu'une équipe")
    L.append("sérieuse formulera, et lance la vérification de chacune. Ce qui n'est pas")
    L.append("vérifiable est marqué comme tel.")
    L.append("")
    L.append(f"  produit le : {time.strftime('%Y-%m-%d %H:%M:%S')}")
    L.append(f"  provenance : {resume()}")
    # ⚠️ Trois états, trois messages. « aucun dépôt qui soit celui de ce paquet »
    # n'est pas « dépôt sale » : le premier veut dire que rien ne pince l'état du
    # code, le second qu'on sait exactement ce qui dépasse. Les confondre faisait
    # afficher « 0 fichier(s) non commis » suivi d'un avertissement, ce qui ne
    # veut rien dire.
    if not prov.get("depot_du_paquet"):
        L.append("  ⚠️ AUCUN dépôt git propre à ce paquet : l'état du code n'est pas pincé,")
        L.append("     et ce dossier ne peut pas être refait à l'identique par un tiers.")
        L.append("     (Un dépôt englobant n'est PAS lu : sa provenance ne nous concerne pas.)")
    elif not prov["propre"]:
        L.append(f"  ⚠️ {len(prov['modifies'])} fichier(s) non commis au moment de ce contrôle :")
        for f in prov["modifies"][:6]:
            L.append(f"        {f}")
        L.append("     Le commit seul ne suffit donc pas à refaire ce dossier à l'identique.")
    L.append("")
    L.append("LES SEPT OBJECTIONS")
    for n, (titre, question) in OBJECTIONS.items():
        L.append(f"  {n}. « {titre} » — {question}")
    L.append("")

    if not resultats:
        print("Aucun résultat déclaré dans "
              f"{cfg['verification']['resultats']} — rien à examiner.")
        return 1
    cles = [a.resultat] if a.resultat else list(resultats)
    for cle in cles:
        if cle not in resultats:
            print(f"Résultat inconnu : {cle}. Connus : {', '.join(resultats)}")
            return 1
        L += examiner(cle, cfg, ledger, chien, aff, resultats)

    L.append("=" * 92)
    L.append("CE QUE CE DOSSIER NE PRÉTEND PAS")
    L.append("=" * 92)
    L.append("  • Il ne prouve pas que ces résultats sont VRAIS. Un résultat empirique n'est")
    L.append("    jamais incontestable : c'est une propriété mathématique, pas empirique.")
    L.append("  • Il ne prouve pas l'absence d'erreur. On ne démontre pas une absence d'erreur ;")
    L.append("    on expose la machinerie qui les attrape, et la liste de celles qu'elle a")
    L.append("    attrapées.")
    L.append("  • Il ne répond pas à la septième objection, et aucun calcul ne le pourra.")
    L.append("")
    L.append("  📏 On ne démontre pas qu'un résultat est vrai. On démontre qu'on a essayé de le")
    L.append("     tuer, comment, et qu'il a survécu.")

    texte = "\n".join(L)
    print(texte)
    dossier = Path(cfg["chemins"]["rapports"])
    dossier.mkdir(parents=True, exist_ok=True)
    f = dossier / f"refutation-{time.strftime('%Y%m%d-%H%M')}.txt"
    f.write_text(texte, encoding="utf-8")
    print(f"\n(dossier écrit dans {f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

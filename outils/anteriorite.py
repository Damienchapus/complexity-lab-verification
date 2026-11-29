"""
SCELLER UN DOCUMENT DANS LA CHAÎNE — et dire exactement ce que ça prouve.

⭐ POURQUOI
Un document qui énonce une contribution doit pouvoir être daté sans que son
auteur puisse le réécrire après coup. Le registre le permet déjà pour les
prédictions ; il n'y avait rien pour un document.

⚠️ CE QUE CE SCELLÉ PROUVE, ET RIEN DE PLUS
Il prouve l'INTÉGRITÉ : ce contenu exact existait quand son empreinte est entrée
dans la chaîne, et modifier le maillon casserait tous les suivants. Il ne prouve
NI la paternité, NI l'antériorité opposable à un tiers, NI la nouveauté, NI un
droit quelconque — la chaîne appartient à celui qui la tient, et vaut donc CONTRE
lui (il ne peut plus réécrire son passé), jamais contre un tiers.

📏 *Un scellé local prouve l'intégrité, jamais l'antériorité. Confondre les deux
   est la première erreur qu'un adversaire exploitera.*

Pour une date opposable, il faut un ancrage extérieur — dépôt public horodaté par
la plateforme, OpenTimestamps, enveloppe Soleau INPI, horodatage qualifié eIDAS.
Cet outil n'en fait aucun : il n'a aucun accès au réseau. Pour l'ancrage public,
voir `outils/ancrer_bitcoin.py`, qui est le SEUL fichier de ce paquet à sortir
sur le réseau, et seulement quand on le lance à la main.

    python outils/anteriorite.py --document README.md
    python outils/anteriorite.py --etat
    python outils/anteriorite.py --verifier README.md
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.config import charger_config  # noqa: E402
from core.ledger import Ledger  # noqa: E402
from core.provenance import provenance  # noqa: E402

CLE = "documents_scelles"


def empreinte(chemin: Path) -> str:
    """SHA-256 des OCTETS du fichier — pas de son texte normalisé.

    ⚠️ On hache les octets bruts : normaliser (fins de ligne, espaces) rendrait
    deux fichiers différents indiscernables, et c'est précisément la distinction
    qu'un scellé doit garder.
    """
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def sceller(ledger: Ledger, chemin: Path, titre: str = "") -> dict:
    h = empreinte(chemin)
    octets = chemin.stat().st_size
    liste = ledger.etat_lire(CLE, []) or []

    # Un même contenu scellé deux fois n'ajoute rien et brouillerait la lecture :
    # on rend le scellé existant au lieu d'en créer un second.
    # ⛔ UNE VERSION DE CETTE BOUCLE LISAIT `d["empreinte"]` ALORS QUE LE CHAMP
    # S'APPELLE `empreinte_sha256`. Elle n'a pas planté au premier scellé — la
    # liste était vide — et aurait levé un KeyError au second : un défaut qui
    # attend le deuxième appel est un défaut qu'on livre.
    # 📏 *Le premier appel ne teste pas le code qui ne sert qu'au second.*
    for d in liste:
        if d.get("empreinte_sha256") == h:
            return {**d, "deja": True}

    bloc = {
        "fichier": chemin.name,
        "titre": titre or chemin.stem,
        "empreinte_sha256": h,
        "octets": octets,
        "scelle_le": time.strftime("%Y-%m-%d %H:%M:%S"),
        # Le code du moment : sans lui, on saurait QUAND le document a été scellé
        # mais pas SUR QUEL état du projet il portait.
        "provenance": provenance(),
        "ce_que_ca_prouve": "intégrité du contenu à cette date dans CETTE chaîne",
        "ce_que_ca_ne_prouve_pas": [
            "la paternité", "l'antériorité opposable à un tiers",
            "la nouveauté", "un droit de quelque nature que ce soit",
        ],
    }
    with ledger._transaction():
        chaine_id, maillon = ledger._ajouter_maillon("document_scelle", bloc)
    d = {**bloc, "chaine_id": chaine_id, "maillon": maillon, "deja": False}
    liste.append({k: v for k, v in d.items() if k != "deja"})
    # ⛔ MÊME PATRON QUE LES PRÉ-ENREGISTREMENTS : une liste relue-modifiée-
    # réécrite perd l'écriture de l'autre processus, en silence.
    #
    # Le risque réel ici : cette liste est la MÉMOIRE des documents déjà
    # scellés. C'est elle qui fait qu'un même contenu scellé deux fois rend le
    # scellé existant au lieu d'en créer un second (voir la boucle ci-dessus).
    # Si elle perd une entrée, on re-scelle un document déjà scellé : deux
    # maillons pour un même contenu, et la trace du premier devient introuvable
    # par ce chemin.
    # 📏 *Un correctif juste justifié par un mécanisme faux se fera retirer par
    #    le prochain qui vérifie.*
    # La fusion se fait sur l'empreinte : c'est elle qui identifie un document,
    # pas sa place dans la liste.
    ledger.etat_fusionner(CLE, liste, "empreinte_sha256")
    return d


def verifier(ledger: Ledger, chemin: Path) -> int:
    """Le fichier sur le disque est-il celui qui a été scellé ?"""
    h = empreinte(chemin)
    liste = ledger.etat_lire(CLE, []) or []
    scelles = [d for d in liste if d["fichier"] == chemin.name]
    if not scelles:
        print(f"⚠️ « {chemin.name} » n'a jamais été scellé.")
        return 1
    chaine = ledger.verifier_chaine()
    print(f"  chaîne du registre : {'INTACTE' if chaine['ok'] else 'CASSÉE'} "
          f"({chaine['nb']} maillons)")
    correspond = [d for d in scelles if d["empreinte_sha256"] == h]
    if correspond:
        d = correspond[-1]
        print(f"✅ Le fichier est EXACTEMENT celui scellé le {d['scelle_le']} "
              f"(maillon #{d['chaine_id']}).")
        return 0
    print("⛔ Le fichier a CHANGÉ depuis son scellé.")
    print(f"   empreinte actuelle : {h}")
    for d in scelles:
        print(f"   scellé le {d['scelle_le']} : {d['empreinte_sha256']}")
    print("   Ce n'est pas une anomalie en soi : il faut re-sceller la nouvelle version,")
    print("   et les deux resteront lisibles dans la chaîne.")
    return 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--document", help="fichier à sceller")
    ap.add_argument("--titre", default="")
    ap.add_argument("--verifier", help="fichier à confronter à son scellé")
    ap.add_argument("--etat", action="store_true")
    a = ap.parse_args()

    ledger = Ledger(charger_config(a.config)["chemins"]["base"])

    if a.etat:
        liste = ledger.etat_lire(CLE, []) or []
        if not liste:
            print("Aucun document scellé.")
            return 0
        for d in liste:
            print(f"  {d['scelle_le']}  maillon #{d['chaine_id']:<7} "
                  f"{d['empreinte_sha256'][:16]}…  {d['fichier']}  « {d['titre']} »")
        return 0

    if a.verifier:
        return verifier(ledger, Path(a.verifier))

    if not a.document:
        ap.print_help()
        return 1

    chemin = Path(a.document)
    if not chemin.exists():
        print(f"Fichier introuvable : {chemin}")
        return 1

    d = sceller(ledger, chemin, a.titre)
    print("=" * 78)
    if d.get("deja"):
        print("CE CONTENU ÉTAIT DÉJÀ SCELLÉ — rien n'a été ajouté")
    else:
        print("DOCUMENT SCELLÉ DANS LA CHAÎNE")
    print("=" * 78)
    print(f"  fichier    : {d['fichier']}  ({d['octets']} octets)")
    print(f"  titre      : {d['titre']}")
    print(f"  SHA-256    : {d['empreinte_sha256']}")
    print(f"  maillon    : #{d['chaine_id']}")
    print(f"  scellé le  : {d['scelle_le']}")
    prov = d.get("provenance") or {}
    print(f"  code       : commit {str(prov.get('commit'))[:10]} "
          f"({'propre' if prov.get('propre') else '⚠️ DÉPÔT SALE'})")
    chaine = ledger.verifier_chaine()
    print(f"  chaîne     : {'INTACTE' if chaine['ok'] else '⛔ CASSÉE'} "
          f"({chaine['nb']} maillons)")
    print()
    print("  ⚠️ CE QUE CELA PROUVE : l'intégrité de ce contenu à cette date, dans")
    print("     cette chaîne. Modifier le maillon casserait tous les suivants.")
    print("  ⛔ CE QUE CELA NE PROUVE PAS : la paternité, l'antériorité opposable")
    print("     à un tiers, la nouveauté, ni aucun droit. La chaîne est la vôtre :")
    print("     elle vaut CONTRE vous, pas contre un tiers.")
    print()
    print("  Pour une date opposable, il faut un ancrage EXTÉRIEUR — aucun n'a été")
    print("  fait ici, cet outil n'ayant aucun accès au réseau :")
    print("     • un dépôt public dont l'horodatage vient de la plateforme ;")
    print("     • un ancrage public gratuit (OpenTimestamps, cf. outils/ancrer_bitcoin.py) ;")
    print("     • une enveloppe Soleau (INPI) ;")
    print("     • un horodatage qualifié eIDAS, ou un dépôt chez un officier ministériel.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
Ancre une empreinte dans la blockchain Bitcoin, via OpenTimestamps.

Pourquoi un outil maison plutôt que `ots stamp`
-----------------------------------------------
Le client officiel importe `python-bitcoinlib`, qui charge `libsecp256k1` par
`ctypes.util.find_library()`. Sur Windows cette fonction rend `None` et le
client meurt avant d'avoir rien fait. On parle aux calendriers directement :
c'est le même protocole, sans la dépendance native.

Ce qui sort de la machine
-------------------------
⚠️ **Uniquement une empreinte de 32 octets.** Jamais le fichier, jamais son
contenu. Un calendrier OpenTimestamps ne peut pas savoir ce qu'il horodate —
c'est tout l'intérêt : on peut dater un secret sans le révéler.

Ce que ça prouve
----------------
Les calendriers agrègent les empreintes reçues dans un arbre de Merkle dont la
racine finit dans une transaction Bitcoin. Une fois le bloc miné, l'attestation
dit : *cette empreinte existait avant ce bloc*. Falsifier cette date
demanderait de réécrire la chaîne Bitcoin.

⏳ L'attestation complète n'est pas immédiate : les calendriers regroupent les
demandes et attendent une confirmation Bitcoin. Compter quelques heures. Le
reçu est délivré tout de suite, la preuve Bitcoin se récolte ensuite
(`--upgrade`).

    python outils/ancrer_bitcoin.py <fichier>
    python outils/ancrer_bitcoin.py <fichier> --upgrade
"""
from __future__ import annotations

import argparse
import hashlib
import json
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# Calendriers publics. Plusieurs, exprès : si l'un disparaît, la preuve tient
# encore par les autres.
CALENDRIERS = (
    "https://a.pool.opentimestamps.org",
    "https://b.pool.opentimestamps.org",
    "https://a.pool.eternitywall.com",
    "https://ots.btc.catallaxy.com",
)
# ⚠️ En-tête NEUTRE, et c'est voulu. Cet en-tête part chez un tiers : y mettre le
# nom d'un projet, d'une machine ou d'une personne revient à dire à un service
# extérieur qui date quoi, alors que tout l'intérêt d'OpenTimestamps est de
# pouvoir dater un contenu sans rien en révéler.
# 📏 *Ce qui sort de la machine ne doit rien dire de celui qui l'envoie.*
AGENT = "ots-anteriorite/1.0"

# Les deux magies d'attestation du format OpenTimestamps.
MAGIE_EN_ATTENTE = bytes.fromhex("83dfe30d2ef90c8e")   # « demande enregistrée »
MAGIE_BITCOIN = bytes.fromhex("0588960d73d71901")      # « dans le bloc n »


def _varint(b: bytes, i: int) -> tuple[int, int]:
    n, decalage = 0, 0
    while True:
        if i >= len(b):
            raise ValueError("entier variable tronqué dans le reçu")
        x = b[i]
        i += 1
        n |= (x & 0x7F) << decalage
        if not x & 0x80:
            return n, i
        decalage += 7


def _branche(recu: bytes, i: int, msg: bytes, trouvees: list) -> int:
    """Applique les opérations d'une branche jusqu'à son attestation.

    ⛔ POURQUOI CE PARSEUR EXISTE (13/10/2026)
    `recolter` demandait `/timestamp/<le reçu entier en hexadécimal>`. Le
    protocole attend `/timestamp/<commitment>` : le digest **après** application
    des opérations du reçu. Et l'hôte à interroger n'est pas le *pool* mais le
    calendrier **nommé dans l'attestation en attente** (`a.pool…` renvoie vers
    `alice.btc.calendar…`). Les deux erreurs cumulées donnaient un **404 sur les
    quatre calendriers**, que l'outil traduisait par « pas encore mûre ».

    Mesuré le 13/10 : l'attestation Bitcoin était **mûre depuis le départ** sur
    les quatre. Deux jours d'attente pour une requête mal formée.

    📏 *Un 404 ne dit pas « plus tard », il dit « pas là ». Confondre les deux
       fait attendre pour toujours un événement déjà arrivé.*
    """
    while i < len(recu):
        op = recu[i]
        i += 1
        if op == 0x00:                                   # attestation : fin de branche
            magie = recu[i:i + 8]
            i += 8
            n, i = _varint(recu, i)
            trouvees.append((msg, magie, recu[i:i + n]))
            return i + n
        if op == 0xFF:                                   # embranchement
            i = _branche(recu, i, msg, trouvees)
            continue
        if op == 0xF0:                                   # ajouter à la fin
            n, i = _varint(recu, i)
            msg, i = msg + recu[i:i + n], i + n
        elif op == 0xF1:                                 # ajouter au début
            n, i = _varint(recu, i)
            msg, i = recu[i:i + n] + msg, i + n
        elif op == 0x08:
            msg = hashlib.sha256(msg).digest()
        elif op == 0x02:
            msg = hashlib.sha1(msg).digest()             # noqa: S324 (format imposé)
        elif op == 0x03:
            msg = hashlib.new("ripemd160", msg).digest()
        elif op == 0xF2:
            msg = msg[::-1]
        elif op == 0xF3:
            msg = msg.hex().encode()
        else:
            # ⚠️ On refuse plutôt que de deviner : une opération mal interprétée
            # donnerait un commitment faux, donc un 404 — et on remettrait ça
            # sur le compte de la patience.
            raise ValueError(f"opération OpenTimestamps inconnue 0x{op:02x} "
                             f"à l'octet {i - 1}")
    return i


def attestations(recu: bytes, digest: bytes) -> list[tuple[bytes, bytes, bytes]]:
    """Les attestations d'un reçu : (commitment, magie, charge utile)."""
    trouvees: list = []
    _branche(recu, 0, digest, trouvees)
    return trouvees


def _hauteur_de_bloc(charge: bytes) -> int | None:
    try:
        return _varint(charge, 0)[0]
    except ValueError:
        return None


def _contexte_tls() -> ssl.SSLContext:
    """Vérifier les certificats avec le trousseau de `certifi`, pas celui de Windows.

    Mesuré le 12/10/2026 : deux calendriers sur quatre
    (`a.pool.opentimestamps.org`, `a.pool.eternitywall.com`) étaient refusés en
    « certificate has expired » — et ce n'était PAS leur certificat, valide
    jusqu'en novembre 2026 et janvier 2027. C'est une **racine périmée du
    magasin Windows** qui faisait échouer la chaîne. Le trousseau de `certifi`
    accepte les quatre.

    La preuve d'antériorité ne doit pas reposer sur deux calendriers quand on
    en a demandé quatre : un magasin de certificats mal tenu réduisait la
    redondance en silence.

    Repli sur le contexte système si `certifi` n'est pas installé : mieux vaut
    deux calendriers que zéro.
    """
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


_TLS = _contexte_tls()


def empreinte(chemin: Path) -> bytes:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        while bloc := f.read(1 << 20):
            h.update(bloc)
    return h.digest()


def _demander(url: str, corps: bytes | None = None, accept: str = "application/vnd.opentimestamps.v1") -> bytes:
    req = urllib.request.Request(url, data=corps, headers={
        "Accept": accept, "User-Agent": AGENT,
        "Content-Type": "application/x-www-form-urlencoded",
    })
    with urllib.request.urlopen(req, timeout=30, context=_TLS) as r:
        return r.read()


def ancrer(chemin: Path) -> dict:
    emp = empreinte(chemin)
    recus, echecs = {}, {}
    for base in CALENDRIERS:
        try:
            rep = _demander(f"{base}/digest", emp)
            recus[base] = rep.hex()
            print(f"  ✅ {base}  ({len(rep)} octets de reçu)")
        except (urllib.error.URLError, OSError, TimeoutError) as e:
            echecs[base] = str(e)[:120]
            print(f"  ⛔ {base}  {str(e)[:80]}")

    fiche = {
        "fichier": chemin.name,
        "sha256": emp.hex(),
        "demande_le_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "calendriers_ok": sorted(recus),
        "calendriers_en_echec": echecs,
        "recus": recus,
        "etat": "en attente de confirmation Bitcoin" if recus else "aucun calendrier joignable",
        "comment_verifier": (
            "L'empreinte sha256 ci-dessus a été soumise à ces calendriers OpenTimestamps. "
            "Chacun l'agrège dans un arbre de Merkle dont la racine est publiée dans une "
            "transaction Bitcoin. Relancer avec --upgrade pour récolter l'attestation une "
            "fois le bloc miné."
        ),
        "note": "Seule l'empreinte a quitté la machine. Jamais le fichier.",
    }
    sortie = chemin.with_suffix(chemin.suffix + ".bitcoin.json")
    sortie.write_text(json.dumps(fiche, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n  → {sortie}")
    return fiche


def recolter(chemin: Path) -> dict:
    """Va chercher l'attestation Bitcoin, une fois le bloc miné."""
    fiche_p = chemin.with_suffix(chemin.suffix + ".bitcoin.json")
    if not fiche_p.exists():
        raise SystemExit(f"⛔ Pas de demande trouvée : {fiche_p}")
    fiche = json.loads(fiche_p.read_text(encoding="utf-8"))

    digest = bytes.fromhex(fiche["sha256"])
    mures, blocs = {}, {}
    for base, recu_hex in fiche.get("recus", {}).items():
        try:
            trouvees = attestations(bytes.fromhex(recu_hex), digest)
        except ValueError as e:
            print(f"  ⛔ {base} : reçu illisible — {e}")
            continue
        for msg, magie, charge in trouvees:
            if magie == MAGIE_BITCOIN:
                h = _hauteur_de_bloc(charge)
                blocs[base] = h
                print(f"  ⛓️  {base} : déjà ancré, bloc {h}")
                continue
            if magie != MAGIE_EN_ATTENTE:
                print(f"  ·  {base} : attestation inconnue {magie.hex()}, ignorée")
                continue
            # La charge utile est l'URL du calendrier RÉEL, précédée de sa
            # longueur : c'est lui qu'il faut interroger, pas le pool d'entrée.
            url = charge[1:].decode("utf8", "replace")
            # 📏 Le commitment et l'hôte sont imprimés : un 404 doit être
            #    lisible, pas rassurant.
            print(f"  → {base} : calendrier {url}")
            print(f"      commitment {msg.hex()}")
            try:
                rep = _demander(f"{url}/timestamp/{msg.hex()}")
            except urllib.error.HTTPError as e:
                print(f"      ⏳ pas encore mûre (HTTP {e.code})")
                continue
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                print(f"      ⛔ {str(e)[:70]}")
                continue
            mures[base] = rep.hex()
            h = None
            for _m, magie2, charge2 in attestations(rep, msg):
                if magie2 == MAGIE_BITCOIN:
                    h = _hauteur_de_bloc(charge2)
            blocs[base] = h
            print(f"      ✅ attestation de {len(rep)} octets"
                  + (f" · bloc Bitcoin {h}" if h is not None else
                     " · ⚠️ sans attestation Bitcoin dedans"))

    if mures:
        fiche["attestations"] = mures
        fiche["blocs_bitcoin"] = blocs
        fiche["etat"] = "ancré dans Bitcoin"
        fiche["recolte_le_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # ⚠️ Jamais open(…,"w") suivi d'un calcul : on écrit à côté, on remplace.
        prov = fiche_p.with_suffix(fiche_p.suffix + ".part")
        prov.write_text(json.dumps(fiche, ensure_ascii=False, indent=2), encoding="utf-8")
        prov.replace(fiche_p)
        fermes = [h for h in blocs.values() if h is not None]
        print(f"\n  ⛓️  ANCRÉ DANS BITCOIN sur {len(mures)} calendrier(s)"
              + (f", bloc {min(fermes)}" if fermes else "")
              + f". → {fiche_p}")
    else:
        print("\n  ⏳ Rien de mûr pour l'instant. Les calendriers attendent une "
              "confirmation Bitcoin — réessayer dans quelques heures.")
    return fiche


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fichier")
    ap.add_argument("--upgrade", action="store_true",
                    help="récolter l'attestation Bitcoin d'une demande déjà faite")
    args = ap.parse_args()

    chemin = Path(args.fichier)
    if not chemin.exists():
        raise SystemExit(f"⛔ Introuvable : {chemin}")

    if args.upgrade:
        recolter(chemin)
        return

    print(f"\n  Fichier   : {chemin.name}")
    print(f"  Empreinte : {empreinte(chemin).hex()}")
    print("  ⚠️  Seule cette empreinte sort de la machine.\n")
    ancrer(chemin)


if __name__ == "__main__":
    main()

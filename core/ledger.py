"""
Registre SQLite + chaîne de hachage SHA-256 (couche traçabilité).

Principe : chaque écriture importante produit un enregistrement dans la table
`chaine`. Chaque enregistrement contient le hash du précédent ; le hash d'un
enregistrement couvre son horodatage, son type, sa charge utile (JSON canonique)
et le hash précédent. Modifier un enregistrement passé casse tous les hashs
suivants : `verifier_chaine()` le détecte.

La table `etat` porte les objets lisibles (pré-enregistrements, documents
scellés) : la chaîne fait foi, l'état n'est qu'une copie commode.

Concurrence : plusieurs processus peuvent écrire. Le mode WAL + une transaction
`BEGIN IMMEDIATE` par ajout garantissent que la lecture du dernier hash et
l'insertion sont atomiques.

⚠️ Ce fichier est la version OUVERTE du registre : il ne contient que la couche
de traçabilité. Les tables « métier » du projet d'origine n'y sont pas — elles
n'ont rien à voir avec la vérifiabilité, et elles traîneraient avec elles tout
le domaine applicatif.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

HASH_GENESE = "0" * 64  # hash « précédent » du tout premier enregistrement


def horodatage() -> str:
    """Horodatage ISO 8601 en UTC, à la microseconde."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def json_canonique(objet: Any) -> str:
    """JSON déterministe (clés triées, pas d'espaces) pour le hachage."""
    return json.dumps(objet, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def calculer_hash(hash_precedent: str, ts: str, type_: str, charge_json: str) -> str:
    """Hash SHA-256 d'un maillon de la chaîne."""
    h = hashlib.sha256()
    for morceau in (hash_precedent, ts, type_, charge_json):
        h.update(morceau.encode("utf-8"))
        h.update(b"|")
    return h.hexdigest()


SCHEMA = """
CREATE TABLE IF NOT EXISTS chaine (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    type TEXT NOT NULL,
    charge TEXT NOT NULL,
    hash_precedent TEXT NOT NULL,
    hash TEXT NOT NULL UNIQUE
);
CREATE INDEX IF NOT EXISTS idx_chaine_type ON chaine(type);
CREATE TABLE IF NOT EXISTS etat (
    cle TEXT PRIMARY KEY,
    valeur TEXT NOT NULL
);
"""


class Ledger:
    """Accès au registre. Une instance par processus (thread-safe via verrou)."""

    def __init__(self, chemin: str | os.PathLike, lecture_seule: bool = False):
        """Ouvre le registre.

        `lecture_seule` : du code qui ne fait que LIRE le registre ne doit pas
        pouvoir y écrire par accident. En lecture seule, SQLite refuse
        l'écriture au niveau du pilote, et le schéma n'est pas rejoué.
        📏 *Un droit d'écriture dont on ne se sert jamais finit par servir une
           fois.*
        """
        self.chemin = str(chemin)
        self.lecture_seule = bool(lecture_seule)
        self._verrou = threading.RLock()
        if lecture_seule:
            import urllib.parse
            uri = "file:" + urllib.parse.quote(str(Path(self.chemin).as_posix())) + "?mode=ro"
            self._conn = sqlite3.connect(uri, uri=True, timeout=60, isolation_level=None,
                                         check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA busy_timeout=60000")
            return
        Path(self.chemin).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.chemin, timeout=60, isolation_level=None,
                                     check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA busy_timeout=60000")
        self._conn.executescript(SCHEMA)

    # ------------------------------------------------------------------ base
    def fermer(self) -> None:
        with self._verrou:
            self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.fermer()

    def _executer(self, sql: str, params: Iterable = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, tuple(params))

    def _transaction(self):
        """Contexte : BEGIN IMMEDIATE (verrou d'écriture) … COMMIT/ROLLBACK."""
        return _Transaction(self)

    # ---------------------------------------------------------------- chaîne
    def dernier_hash(self) -> str:
        ligne = self._executer("SELECT hash FROM chaine ORDER BY id DESC LIMIT 1").fetchone()
        return ligne["hash"] if ligne else HASH_GENESE

    def _ajouter_maillon(self, type_: str, charge: dict) -> tuple[int, str]:
        """À appeler DANS une transaction. Retourne (id, hash)."""
        ts = horodatage()
        charge_json = json_canonique(charge)
        precedent = self.dernier_hash()
        h = calculer_hash(precedent, ts, type_, charge_json)
        cur = self._executer(
            "INSERT INTO chaine (ts, type, charge, hash_precedent, hash) VALUES (?,?,?,?,?)",
            (ts, type_, charge_json, precedent, h))
        return int(cur.lastrowid), h

    def ajouter(self, type_: str, charge: dict) -> tuple[int, str]:
        """Ajoute un maillon libre (ex. événement, passage de contrôle)."""
        with self._transaction():
            return self._ajouter_maillon(type_, charge)

    def maillons(self, type_: str | None = None) -> list[dict]:
        """Les maillons, du plus ancien au plus récent, charge déjà décodée."""
        sql = "SELECT id, ts, type, charge, hash FROM chaine"
        params: tuple = ()
        if type_:
            sql += " WHERE type = ?"
            params = (type_,)
        sql += " ORDER BY id"
        out = []
        for ligne in self._executer(sql, params).fetchall():
            try:
                charge = json.loads(ligne["charge"])
            except (TypeError, ValueError):
                charge = None
            out.append({"id": ligne["id"], "ts": ligne["ts"], "type": ligne["type"],
                        "hash": ligne["hash"], "charge": charge})
        return out

    def verifier_chaine(self) -> dict:
        """
        Recalcule tous les hashs. Retourne un dictionnaire :
        {ok, nb, premier_defaut (id ou None), message, hash_tete}
        """
        # Lecture par lots de 5 000 (pagination par id) : chaque curseur est
        # épuisé puis fermé avant le lot suivant, pour ne pas retenir le WAL
        # pendant toute la vérification.
        precedent = HASH_GENESE
        nb = 0
        dernier_id = 0
        taille_lot = 5000
        while True:
            with self._verrou:
                lot = self._executer(
                    "SELECT id, ts, type, charge, hash_precedent, hash FROM chaine "
                    "WHERE id > ? ORDER BY id LIMIT ?", (dernier_id, taille_lot)).fetchall()
            if not lot:
                break
            for ligne in lot:
                nb += 1
                if ligne["hash_precedent"] != precedent:
                    return {"ok": False, "nb": nb, "premier_defaut": ligne["id"],
                            "message": f"Le maillon {ligne['id']} ne pointe pas vers le bon prédécesseur.",
                            "hash_tete": precedent}
                attendu = calculer_hash(precedent, ligne["ts"], ligne["type"], ligne["charge"])
                if attendu != ligne["hash"]:
                    return {"ok": False, "nb": nb, "premier_defaut": ligne["id"],
                            "message": f"Le contenu du maillon {ligne['id']} a été modifié (hash différent).",
                            "hash_tete": precedent}
                precedent = ligne["hash"]
            dernier_id = lot[-1]["id"]
        return {"ok": True, "nb": nb, "premier_defaut": None,
                "message": f"Chaîne intacte : {nb} maillons vérifiés.", "hash_tete": precedent}

    def certificat(self, chemin_cle: str | os.PathLike) -> dict:
        """
        Certificat d'intégrité : hash de tête + nombre de maillons + horodatage,
        signé (HMAC-SHA256) avec une clé locale générée au premier appel.
        Le champ `empreinte_sha256` est le SHA-256 du corps : vérifiable par
        n'importe qui sans la clé. La signature HMAC prouve que le certificat a
        été émis par CETTE installation (celle qui détient la clé).

        ⛔ La clé est un SECRET LOCAL : elle ne se publie pas, ne se versionne
        pas, et ne prouve pas l'antériorité (cf. README, « ce que ça ne prouve
        pas »).
        """
        chemin_cle = Path(chemin_cle)
        if not chemin_cle.exists():
            chemin_cle.parent.mkdir(parents=True, exist_ok=True)
            chemin_cle.write_text(secrets.token_hex(32), encoding="utf-8")
        cle = chemin_cle.read_text(encoding="utf-8").strip().encode("utf-8")
        verif = self.verifier_chaine()
        corps = {
            "logiciel": "couche-de-verification",
            "horodatage_utc": horodatage(),
            "nb_maillons": verif["nb"],
            "hash_tete": verif["hash_tete"],
            "chaine_intacte": verif["ok"],
        }
        corps_json = json_canonique(corps)
        return {
            **corps,
            "empreinte_sha256": hashlib.sha256(corps_json.encode("utf-8")).hexdigest(),
            "signature_hmac_sha256": hmac.new(cle, corps_json.encode("utf-8"), hashlib.sha256).hexdigest(),
            "note": "L'empreinte se recalcule sans la clé ; la signature ne se recalcule "
                    "qu'avec la clé locale. Un scellé local prouve l'INTÉGRITÉ, jamais "
                    "l'antériorité : pour une date opposable, il faut un ancrage extérieur.",
        }

    # ------------------------------------------------------------------ état
    def etat_lire(self, cle: str, defaut: Any = None) -> Any:
        ligne = self._executer("SELECT valeur FROM etat WHERE cle=?", (cle,)).fetchone()
        return json.loads(ligne["valeur"]) if ligne else defaut

    def etat_ecrire(self, cle: str, valeur: Any) -> None:
        with self._transaction():
            self._executer("INSERT OR REPLACE INTO etat (cle, valeur) VALUES (?,?)",
                           (cle, json_canonique(valeur)))

    def etat_fusionner(self, cle: str, liste: list[dict], identite: str,
                       dire=None) -> list[dict]:
        """Écrit une LISTE d'état sans perdre ce qu'un autre processus y a mis.

        ⛔ LE DÉFAUT QUE CETTE MÉTHODE EXISTE POUR FERMER
        Plusieurs processus écrivent dans le même registre. Le patron habituel —
        `etat_lire`, modifier, `etat_ecrire` la liste entière — est un
        *read-modify-write* sans verrou : entre la lecture et l'écriture, l'autre
        a eu le temps d'écrire, et sa ligne disparaît. Mesuré dans le
        laboratoire d'origine : un pré-enregistrement entré dans la chaîne à
        12:17:27 UTC, effacé de l'état à 12:17:30 par un processus qui inscrivait
        un verdict depuis une liste lue avant. Fenêtre de trois secondes,
        **aucun message**.

        Pourquoi pas un verrou sur tout le cycle : ce qu'il y a entre la lecture
        et l'écriture dure parfois plusieurs minutes. Tenir un verrou tout ce
        temps bloquerait les autres — on échangerait une perte silencieuse
        contre un blocage bruyant. On relit donc juste avant d'écrire, et on
        **fusionne** : nos entrées gagnent pour les clés que nous touchons, les
        clés apparues entre-temps sont conservées, et l'écrasement évité est
        **dit**.

        📏 *Un état partagé qu'on relit, modifie et réécrit en entier perd
           l'écriture de l'autre, en silence et sans trace. Fusionner, jamais
           remplacer.*

        `identite` est le champ qui distingue deux entrées (un numéro de scellé,
        une empreinte de document). Une entrée sans ce champ est conservée
        telle quelle : on ne jette pas ce qu'on ne sait pas identifier.
        """
        def cles(entrees):
            return {e[identite]: e for e in entrees
                    if isinstance(e, dict) and e.get(identite) is not None}

        with self._transaction():
            ligne = self._executer("SELECT valeur FROM etat WHERE cle=?",
                                   (cle,)).fetchone()
            frais = json.loads(ligne["valeur"]) if ligne else []
            frais = frais if isinstance(frais, list) else []
            a_nous = cles(liste)
            apparus = [k for k in cles(frais) if k not in a_nous]
            if apparus and dire:
                dire(f"  ⚠️ {len(apparus)} entrée(s) ajoutée(s) par un autre "
                     f"processus pendant notre travail : {apparus} — conservée(s).")
            fusion = {**cles(frais), **a_nous}
            # Les entrées sans champ d'identité ne sont pas fusionnables : on
            # garde celles qui viennent de nous, pour ne pas les dupliquer.
            orphelines = [e for e in liste
                          if not (isinstance(e, dict) and e.get(identite) is not None)]
            # ⛔ LE TRI DOIT RESPECTER LE TYPE DE LA CLÉ. Avec `key=str`, les
            # numéros se rangent dans l'ordre LEXICOGRAPHIQUE (1, 10, 11, … 2,
            # 20, … 37, 4, 5), et tout code qui lit `liste[-1]` comme « le
            # dernier posé » reçoit le n°9.
            # 📏 *Trier avec `key=str` pour « accepter tout » range les nombres
            #    dans l'ordre du dictionnaire. Une clé universelle n'est pas une
            #    clé d'ordre.*
            cles_triees = (sorted(fusion) if all(isinstance(k, (int, float))
                                                 for k in fusion)
                           else sorted(fusion, key=str))
            sortie = [fusion[k] for k in cles_triees] + orphelines
            self._executer("INSERT OR REPLACE INTO etat (cle, valeur) VALUES (?,?)",
                           (cle, json_canonique(sortie)))
        return sortie

    # ------------------------------------------------------------ statistiques
    def compteurs(self) -> dict:
        c = {}
        for table in ("chaine", "etat"):
            c[table] = int(self._executer(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"])
        return c

    @property
    def connexion(self) -> sqlite3.Connection:
        return self._conn


class _Transaction:
    """Transaction sérialisée (verrou Python + BEGIN IMMEDIATE SQLite), avec reprise si base occupée."""

    def __init__(self, ledger: Ledger):
        self.l = ledger

    def __enter__(self):
        self.l._verrou.acquire()
        for tentative in range(30):
            try:
                self.l._conn.execute("BEGIN IMMEDIATE")
                return self
            except sqlite3.OperationalError as e:  # base verrouillée par un autre processus
                if "locked" in str(e).lower() or "busy" in str(e).lower():
                    time.sleep(0.2 + 0.1 * tentative)
                    continue
                self.l._verrou.release()
                raise
        self.l._verrou.release()
        raise sqlite3.OperationalError("Base verrouillée trop longtemps.")

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.l._conn.execute("COMMIT")
            else:
                self.l._conn.execute("ROLLBACK")
        finally:
            self.l._verrou.release()
        return False

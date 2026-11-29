"""La chaîne : elle doit détecter toute retouche du passé, pas seulement exister."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.ledger import Ledger, calculer_hash, json_canonique  # noqa: E402


def test_chaine_vide_est_intacte(tmp_path):
    with Ledger(tmp_path / "r.db") as L:
        v = L.verifier_chaine()
    assert v["ok"] is True
    assert v["nb"] == 0


def test_maillons_chaines_et_verdict(tmp_path):
    with Ledger(tmp_path / "r.db") as L:
        L.ajouter("essai", {"n": 1})
        L.ajouter("essai", {"n": 2})
        v = L.verifier_chaine()
        assert v["ok"] is True and v["nb"] == 2
        assert len(L.maillons("essai")) == 2


def test_une_retouche_casse_la_chaine(tmp_path):
    """⭐ LE TEST QUI COMPTE. Sans lui, « la chaîne est intacte » n'est qu'un mot :
    rien ne prouverait qu'une retouche du passé se voit."""
    chemin = tmp_path / "r.db"
    with Ledger(chemin) as L:
        L.ajouter("essai", {"n": 1})
        L.ajouter("essai", {"n": 2})
        L.ajouter("essai", {"n": 3})
    cx = sqlite3.connect(chemin)
    cx.execute("UPDATE chaine SET charge = ? WHERE id = 2", (json_canonique({"n": 99}),))
    cx.commit()
    cx.close()
    with Ledger(chemin) as L:
        v = L.verifier_chaine()
    assert v["ok"] is False
    assert v["premier_defaut"] == 2


def test_un_maillon_recalcule_a_la_main(tmp_path):
    """Le hash doit être reproductible par un tiers, sans ce code."""
    with Ledger(tmp_path / "r.db") as L:
        L.ajouter("essai", {"a": 1})
        m = L.maillons()[0]
        ligne = L._executer("SELECT ts, type, charge, hash_precedent, hash "
                            "FROM chaine WHERE id=?", (m["id"],)).fetchone()
    attendu = calculer_hash(ligne["hash_precedent"], ligne["ts"], ligne["type"],
                            ligne["charge"])
    assert attendu == ligne["hash"]


def test_certificat_signe_et_verifiable(tmp_path):
    cle = tmp_path / "secret.key"
    with Ledger(tmp_path / "r.db") as L:
        L.ajouter("essai", {"a": 1})
        c = L.certificat(cle)
    assert c["chaine_intacte"] is True
    assert c["nb_maillons"] == 1
    assert len(c["empreinte_sha256"]) == 64
    assert len(c["signature_hmac_sha256"]) == 64
    # La clé est un secret local : elle doit exister sur le disque, et nulle
    # part dans le certificat.
    assert cle.exists()
    assert cle.read_text(encoding="utf-8").strip() not in json_canonique(c)


def test_etat_fusionne_au_lieu_d_ecraser(tmp_path):
    """⛔ Le défaut que `etat_fusionner` existe pour fermer : une liste relue,
    modifiée et réécrite en entier perd l'écriture de l'autre processus."""
    with Ledger(tmp_path / "r.db") as L:
        L.etat_ecrire("liste", [{"numero": 1}])
        vieille_copie = [{"numero": 1}, {"numero": 2}]   # ce que « nous » avons en main
        L.etat_ecrire("liste", [{"numero": 1}, {"numero": 3}])  # l'autre a écrit entre-temps
        sortie = L.etat_fusionner("liste", vieille_copie, "numero")
    assert [b["numero"] for b in sortie] == [1, 2, 3]


def test_le_tri_de_l_etat_est_numerique(tmp_path):
    """⛔ `key=str` rangeait 1, 10, 11, 2… et `liste[-1]` rendait le n°9."""
    with Ledger(tmp_path / "r.db") as L:
        sortie = L.etat_fusionner("liste", [{"numero": n} for n in (10, 2, 1, 37, 9)],
                                  "numero")
    assert [b["numero"] for b in sortie] == [1, 2, 9, 10, 37]
    assert sortie[-1]["numero"] == 37

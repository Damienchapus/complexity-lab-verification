"""
Les garde-fous de la couche de vérification elle-même.

⭐ Ces tests ne vérifient pas que l'outil « marche ». Ils vérifient qu'il refuse
ce qu'il doit refuser — c'est là que sont tous les défauts trouvés jusqu'ici.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from core.config import charger_config  # noqa: E402
from core.ledger import Ledger  # noqa: E402


def _module(nom: str, chemin: Path):
    spec = importlib.util.spec_from_file_location(nom, chemin)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


CDG = _module("cdg_test", RACINE / "outils" / "chien_de_garde.py")
PRE = _module("pre_test", RACINE / "outils" / "preenregistrer.py")
REF = _module("ref_test", RACINE / "outils" / "refutation.py")
DEMO = _module("demo_test", RACINE / "recettes" / "demo.py")


# --------------------------------------------------------------- les recettes
def test_recette_inconnue_rend_none():
    """🔴 Le défaut à ne jamais réintroduire : une recette inconnue qui rend 0.
    Zéro est une valeur plausible pour un compte — elle se publierait comme une
    mesure."""
    cfg = charger_config()
    assert CDG.recalculer("famille_qui_n_existe_pas:truc", cfg) is None
    assert CDG.recalculer("scelles:orthographe_fausse", cfg) is None
    assert CDG.recalculer("compteur:table_inexistante", cfg) is None


def test_compteur_refuse_une_table_hors_liste():
    """Le nom de table est concaténé dans le SQL : la liste fermée est la seule
    protection honnête."""
    cfg = charger_config()
    assert "chaine" in CDG.TABLES_COMPTABLES
    assert CDG.recalculer("compteur:sqlite_master", cfg) is None


def test_recette_absente_leve_au_lieu_de_mentir():
    cfg = charger_config()
    with pytest.raises(FileNotFoundError):
        CDG.recalculer("calcul:module_absent:fonction", cfg)


def test_le_jeu_de_demonstration_est_refabricable():
    """OBJECTION ⑤, mesurée : le fichier est l'unique produit de sa graine."""
    assert DEMO.refabricable({}) == 1.0


def test_le_temoin_ne_gagne_pas():
    """Le témoin à étiquettes mélangées doit rester sous le garde-fou : s'il
    gagnait, la mesure fabriquerait de l'écart à partir de rien."""
    assert DEMO.temoin_melange({}) <= 0.8


def test_une_recette_sans_donnees_rend_none(monkeypatch):
    monkeypatch.setattr(DEMO, "FICHIER", RACINE / "demo" / "fichier-absent.csv")
    assert DEMO.ecart_moyen({}) is None
    assert DEMO.sujets({}) is None
    assert DEMO.refabricable({}) is None


# ------------------------------------------------------ le pré-enregistrement
def test_poser_refuse_un_scelle_vide(tmp_path):
    with Ledger(tmp_path / "r.db") as L:
        with pytest.raises(SystemExit):
            PRE.poser(L, "vide", {})


def test_poser_refuse_une_prediction_sans_sens(tmp_path):
    """⭐ `sens` est OBLIGATOIRE : ce qui a manqué au scellé d'origine n'était
    pas une valeur, c'est que personne n'ait été OBLIGÉ de se demander si son
    critère avait un côté ou deux."""
    with Ledger(tmp_path / "r.db") as L:
        with pytest.raises(SystemExit) as e:
            PRE.poser(L, "t", {"x": {"attendu": 1.0, "tolerance": 0.1}})
    assert "sens" in str(e.value)


def test_poser_refuse_une_prediction_sans_tolerance(tmp_path):
    with Ledger(tmp_path / "r.db") as L:
        with pytest.raises(SystemExit) as e:
            PRE.poser(L, "t", {"x": {"attendu": 1.0, "sens": "deux-cotes"}})
    assert "tolérance" in str(e.value)


def test_un_garde_fou_a_un_seul_cote():
    """⛔ Le défaut réel : une barrière haute à laquelle on donne une tolérance
    symétrique échoue quand elle réussit trop bien."""
    barriere = {"attendu": 0.0, "tolerance": 0.12, "sens": "max"}
    assert PRE.tenu(barriere, -0.561) is True          # a échoué du BON côté
    assert PRE.tenu(barriere, 0.5) is False
    deux_cotes = {"attendu": 0.0, "tolerance": 0.12, "sens": "deux-cotes"}
    assert PRE.tenu(deux_cotes, -0.561) is False       # le défaut historique


def test_le_numero_vient_de_la_chaine_pas_de_l_etat(tmp_path):
    """⛔ Deux prédictions sous le même numéro : le compteur doit se lire sur la
    source qui ne peut pas perdre de ligne."""
    chemin = tmp_path / "r.db"
    pred = {"x": {"attendu": 1.0, "tolerance": 0.1, "sens": "deux-cotes"}}
    with Ledger(chemin) as L:
        assert PRE.poser(L, "un", pred) == 1
        assert PRE.poser(L, "deux", pred) == 2
        # On simule la perte de la SECONDE écriture : l'état est vidé, la chaîne
        # garde tout. Le numéro suivant doit être 3, jamais 1.
        L.etat_ecrire(PRE.CLE, [])
        assert PRE.poser(L, "trois", pred) == 3


def test_ecarts_chaine_etat_se_voient(tmp_path):
    chemin = tmp_path / "r.db"
    pred = {"x": {"attendu": 1.0, "tolerance": 0.1, "sens": "deux-cotes"}}
    with Ledger(chemin) as L:
        PRE.poser(L, "un", pred)
        L.etat_ecrire(PRE.CLE, [])
        ecarts = PRE.ecarts_chaine_etat(L)
        assert ecarts["absents_de_l_etat"] == [1]
        PRE.reparer_etat(L, dire=lambda *a, **k: None)
        assert PRE.ecarts_chaine_etat(L)["absents_de_l_etat"] == []


def test_reparer_refuse_de_fabriquer_une_anteriorite(tmp_path):
    """Un scellé présent dans l'état et absent de la chaîne n'a aucune date
    opposable : le réparer automatiquement inventerait une antériorité."""
    with Ledger(tmp_path / "r.db") as L:
        L.etat_ecrire(PRE.CLE, [{"numero": 7, "titre": "venu de nulle part"}])
        with pytest.raises(SystemExit):
            PRE.reparer_etat(L, dire=lambda *a, **k: None)


def test_un_verdict_vide_ne_se_scelle_pas(tmp_path):
    """⛔ Sceller « 0 sur 0 » transforme « je n'ai pas regardé » en « j'ai
    regardé et il n'y avait rien »."""
    cfg = charger_config()
    cfg = {**cfg, "chemins": {**cfg["chemins"], "base": str(tmp_path / "r.db")}}
    with Ledger(cfg["chemins"]["base"]) as L:
        numero = PRE.poser(L, "sans recette",
                           {"x": {"attendu": 1.0, "tolerance": 0.1, "sens": "min"}})
        code = PRE.verifier(L, numero, cfg)
        assert code == 2
        bloc = (L.etat_lire(PRE.CLE, []) or [])[0]
        assert bloc["verifie"] is None
        assert len(bloc["tentatives"]) == 1


# ----------------------------------------------------------- la réfutation
def test_la_septieme_objection_reste_sans_reponse():
    """⭐ Un test échoue si le dossier prétend répondre aux sept objections."""
    assert REF.SANS_REPONSE == 7
    titre, question = REF.OBJECTIONS[7]
    assert "SANS RÉPONSE" in question.upper()
    assert len(REF.OBJECTIONS) == 7


def test_les_resultats_declares_nomment_leur_perimetre():
    cfg = charger_config()
    resultats = REF.charger_resultats(cfg)
    assert resultats, "aucun résultat déclaré : le kit n'aurait rien à examiner"
    for cle, r in resultats.items():
        for champ in ("titre", "portee", "ne_revendique_pas", "principal",
                      "sujets", "reference_pratique"):
            assert r.get(champ), f"{cle} : champ « {champ} » manquant"


def test_une_objection_non_traitee_ne_compte_pas_pour_reussie():
    """📏 Un contrôle qu'on n'a pas écrit ne se compte pas comme un contrôle
    réussi."""
    cfg = charger_config()
    ok, detail = REF.jeu_refabricable({"donnees_externes": False}, cfg, CDG)
    assert ok is None
    assert "NON traitée" in detail


# ------------------------------------------------------------- la provenance
def test_la_provenance_ne_parle_jamais_d_un_autre_depot():
    """⛔ LE DÉFAUT TROUVÉ À L'EXTRACTION DE CE PAQUET. `git status` lancé depuis
    un dossier inclus dans un AUTRE dépôt répond pour le dépôt englobant : la
    provenance a nommé 114 fichiers d'un projet parent, et ces noms sont partis
    dans la charge scellée d'un pré-enregistrement — un maillon immuable.
    📏 *Un outil qui interroge son environnement doit vérifier qu'il parle bien
       de lui-même.*"""
    from core import provenance as prov_mod

    p = prov_mod.provenance()
    assert "depot_du_paquet" in p
    if not p["depot_du_paquet"]:
        assert p["commit"] is None, "un commit d'un dépôt qui n'est pas le nôtre"
        assert p["modifies"] == [], "des noms de fichiers venus d'un autre dépôt"
    assert len(p["arbre"]) == 64
    assert p["fichiers"] > 0


def test_le_resume_dit_qu_il_n_a_pas_de_depot():
    from core import provenance as prov_mod

    r = prov_mod.resume()
    if not prov_mod.provenance()["depot_du_paquet"]:
        assert "aucun dépôt propre à ce paquet" in r


# ------------------------------------------------------ les déclarations
def test_toute_affirmation_declaree_a_une_recette():
    cfg = charger_config()
    decl = json.loads(Path(cfg["verification"]["affirmations"]).read_text(encoding="utf-8"))
    assert decl
    for a in decl:
        for champ in ("id", "texte", "valeur", "recalcul", "source"):
            assert champ in a, f"{a.get('id')} : champ « {champ} » manquant"
        assert "tolerance" in a, f"{a['id']} : sans tolérance, « conforme » n'a pas de sens"
    ids = [a["id"] for a in decl]
    assert len(ids) == len(set(ids)), "deux affirmations sous le même identifiant"

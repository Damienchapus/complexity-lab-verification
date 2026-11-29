"""
Chargement de la configuration (config.yaml) avec valeurs par défaut.

Un seul point d'entrée : `charger_config(chemin=None)`. Les chemins relatifs
sont résolus par rapport au dossier du projet (celui qui contient config.yaml),
ce qui permet de lancer les scripts depuis n'importe quel répertoire.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import yaml

# Dossier racine du projet = parent du dossier `core`
RACINE = Path(__file__).resolve().parent.parent

# Valeurs par défaut : le programme fonctionne même avec un config.yaml partiel.
DEFAUTS: dict[str, Any] = {
    "chemins": {
        "data": "data",
        "base": "data/registre.db",
        "exports": "data/exports",
        # Clé HMAC locale, créée au premier certificat. Elle NE DOIT JAMAIS être
        # publiée : elle n'authentifie rien d'autre que « ce certificat vient de
        # cette installation ».
        "cle_secrete": "data/secret.key",
        "rapports": "data/rapports",
    },
    "verification": {
        # Le fichier déclaratif des affirmations recalculables.
        "affirmations": "demo/affirmations.json",
        # Les résultats soumis au kit de réfutation.
        "resultats": "demo/resultats.json",
        # Le journal des passages du chien de garde.
        "journal": "data/rapports/journal-verite.jsonl",
        # Les documents VIVANTS : leurs chiffres doivent rester recalculables.
        "documents_vivants": ["README.md", "demo/RAPPORT-DEMO.md"],
        # Les documents DATÉS : des instantanés. Ils doivent porter un en-tête
        # d'archive, pas des recettes de recalcul.
        "documents_dates": [],
        # Le dossier des recettes de recalcul écrites en Python (famille
        # `calcul:<module>:<fonction>`).
        "recettes": "recettes",
        # Le dossier de tests, pour la recette `tests:pytest`.
        "tests": "tests",
    },
}


def _fusionner(base: dict, surcouche: dict) -> dict:
    """Fusion récursive : les clés de `surcouche` écrasent celles de `base`."""
    resultat = copy.deepcopy(base)
    for cle, valeur in (surcouche or {}).items():
        if isinstance(valeur, dict) and isinstance(resultat.get(cle), dict):
            resultat[cle] = _fusionner(resultat[cle], valeur)
        else:
            resultat[cle] = valeur
    return resultat


def charger_config(chemin: str | os.PathLike | None = None) -> dict:
    """
    Lit config.yaml (ou le fichier indiqué / la variable d'environnement
    VERIF_CONFIG), fusionne avec les défauts, résout les chemins et crée les
    dossiers de données. Retourne un dictionnaire.
    """
    if chemin is None:
        chemin = os.environ.get("VERIF_CONFIG", RACINE / "config.yaml")
    chemin = Path(chemin)
    contenu: dict = {}
    if chemin.exists():
        with open(chemin, "r", encoding="utf-8") as f:
            contenu = yaml.safe_load(f) or {}
    cfg = _fusionner(DEFAUTS, contenu)

    # Résolution des chemins relatifs par rapport au dossier du fichier de config
    # (ou à la racine du projet si le fichier n'existe pas).
    base_dir = chemin.parent if chemin.exists() else RACINE
    for cle, val in cfg["chemins"].items():
        p = Path(val)
        if not p.is_absolute():
            p = base_dir / p
        cfg["chemins"][cle] = str(p)
    for cle in ("data", "exports", "rapports"):
        Path(cfg["chemins"][cle]).mkdir(parents=True, exist_ok=True)

    # Les chemins de la couche de vérification suivent la même règle, SAUF les
    # listes de documents, qui restent relatives à la racine (c'est ainsi
    # qu'elles s'affichent dans les rapports).
    for cle in ("affirmations", "resultats", "journal", "recettes", "tests"):
        p = Path(cfg["verification"][cle])
        if not p.is_absolute():
            p = base_dir / p
        cfg["verification"][cle] = str(p)
    cfg["_racine"] = str(base_dir)
    cfg["_fichier"] = str(chemin)
    return cfg

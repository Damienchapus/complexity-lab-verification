"""
Vérifie l'intégrité de la chaîne de hachage du registre, en ligne de commande.

    python verify_chain.py                 # verdict + hash de tête
    python verify_chain.py --certificat    # écrit aussi un certificat JSON dans data/exports

Code de sortie : 0 si la chaîne est intacte, 1 sinon.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent
sys.path.insert(0, str(RACINE))

from core.config import charger_config  # noqa: E402
from core.ledger import Ledger  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--certificat", action="store_true")
    a = ap.parse_args(argv)
    cfg = charger_config(a.config)
    with Ledger(cfg["chemins"]["base"]) as L:
        v = L.verifier_chaine()
        etat = "INTACTE ✔" if v["ok"] else "CASSÉE ✘"
        print(f"Chaîne : {etat} — {v['message']}")
        print(f"Hash de tête : {v['hash_tete']}")
        if a.certificat:
            c = L.certificat(cfg["chemins"]["cle_secrete"])
            chemin = Path(cfg["chemins"]["exports"]) / f"certificat-{time.strftime('%Y%m%d-%H%M%S')}.json"
            chemin.write_text(json.dumps(c, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Certificat écrit : {chemin}")
    return 0 if v["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

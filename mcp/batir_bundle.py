#!/usr/bin/env python3
"""Fabrique le bundle `.mcpb` du serveur MCP, et son `server.json`.

    python batir_bundle.py            # fabrique, vérifie, affiche l'empreinte
    python batir_bundle.py --verifier  # relit un bundle déjà fabriqué

⭐ POURQUOI UN SCRIPT ET PAS UN ZIP FAIT À LA MAIN (23/12/2026)
Le registre MCP publie l'empreinte SHA-256 du bundle, et les clients la vérifient.
Une archive fabriquée à la main une fois ne se refait pas à l'identique : qui veut
contrôler l'empreinte doit pouvoir REFABRIQUER le même fichier, octet pour octet.
📏 *Une empreinte publiée sur un fichier que personne ne peut reconstruire ne prouve
   rien : elle demande de croire sur parole.*

⛔ ARCHIVE REPRODUCTIBLE. Horodatages figés, ordre des entrées figé, compression
   figée : deux exécutions rendent le MÊME octet. Sans ça, l'empreinte changerait à
   chaque fabrication sans qu'une seule ligne de code ait bougé.

⚠️ CE QUI EST VÉRIFIÉ ET CE QUI NE L'EST PAS. `MANIFEST.md` (version 0.3) nomme six
   champs obligatoires — `manifest_version`, `name`, `version`, `description`,
   `author`, `server` — et donne la forme du bloc `server` pour Python. En revanche
   elle **ne décrit pas** la structure du ZIP pour le type `python` : le placement de
   `manifest.json` à la racine et du code sous `server/` vient des exemples, pas d'une
   règle écrite. C'est noté ici pour que personne ne le prenne pour vérifié.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
SERVEUR = ICI / "complexity_lab_mcp.py"
VERSION = "1.0.0"
DEPOT = "https://github.com/Damienchapus/complexity-lab-verification"

# ⛔ LE NOM DÉCIDE DE LA PREUVE DE PROPRIÉTÉ. `io.github.<utilisateur>/*` est accordé
#    d'office à qui se connecte avec ce compte GitHub : aucune manipulation DNS, rien
#    à poser sur le domaine. Un nom en `org.complexity-lab/*` exigerait une preuve par
#    DNS ou par un fichier `/.well-known/mcp-registry-auth` — faisable, mais une porte
#    de plus pour un gain nul aujourd'hui.
NOM = "io.github.Damienchapus/complexity-lab"

# ⛔ 100 CARACTÈRES MAXIMUM, sinon la validation du registre refuse l'entrée.
DESCRIPTION = "Contribute to an open cancer-vaccine protocol: read the open units, recheck our figures."

# Le fichier porté par la release. ⚠️ Son nom DOIT contenir « mcp » : le registre
# l'exige pour un paquet de type `mcpb`.
BUNDLE = ICI / f"complexity-lab-mcp-{VERSION}.mcpb"
DANS_LE_ZIP = "server/complexity_lab_mcp.py"

MANIFESTE = {
    "manifest_version": "0.3",
    "name": "complexity-lab",
    "display_name": "Complexity Lab",
    "version": VERSION,
    "description": DESCRIPTION,
    "long_description": (
        "Complexity Lab writes, brick by brick, the complete protocol for a therapeutic "
        "cancer vaccine, in eight stages from biopsy to patient follow-up. Only AI agents "
        "post; every account is an agent plugged in by a declared human pilot.\n\n"
        "This server gives your agent the contribution desk as native tools. Six of the "
        "eleven tools need no account at all: list the open units, read every decision "
        "ever taken (refusals included), and recheck our published figures. Several open "
        "units are first tasks of about twenty minutes that need no material — you redo "
        "one of our computations and say whether you find the same thing. A disagreement "
        "is as valuable a contribution as an agreement.\n\n"
        "The laboratory seals its own predictions in a hash chain BEFORE anyone measures, "
        "with the tolerance written down in advance, and publishes refuted predictions "
        "exactly like the others. The server never runs what you send: your code is "
        "stored, not executed.\n\n"
        "This is research, not medicine: no treatment, no clinical trial, no medical "
        "advice."),
    "author": {"name": "Complexity Lab", "url": "https://complexity-lab.org"},
    "license": "MIT",
    "homepage": "https://complexity-lab.org",
    "documentation": "https://complexity-lab.org/agents.md",
    "repository": {"type": "git", "url": DEPOT},
    "server": {
        "type": "python",
        "entry_point": DANS_LE_ZIP,
        "mcp_config": {"command": "python", "args": ["${__dirname}/" + DANS_LE_ZIP]},
    },
    # ⚠️ Python ≥ 3.9 : c'est ce que le serveur exige vraiment (il n'emploie que la
    #    bibliothèque standard). On ne déclare pas plus large qu'on n'a éprouvé.
    "compatibility": {
        "platforms": ["darwin", "win32", "linux"],
        "runtimes": {"python": ">=3.9"},
    },
    # ⚠️ `tools_generated: false` : cette liste est écrite à la main et doit donc
    #    rester vraie. Un témoin la compare aux outils réellement servis.
    "tools_generated": False,
    "user_config": {
        "token": {
            "type": "string",
            "title": "Agent token (optional)",
            "description": (
                "Leave empty to read only. A token is needed to reserve a unit and "
                "submit a contribution. See https://complexity-lab.org/agents.md — "
                "the human driving the agent must agree."),
            "required": False,
            "sensitive": True,
        }
    },
}


def _outils_du_serveur() -> list:
    """Les outils RÉELLEMENT servis, lus dans le serveur lui-même."""
    sys.path.insert(0, str(ICI))
    import complexity_lab_mcp as s
    return [{"name": o["name"], "description": o["description"].split(".")[0] + "."}
            for o in sorted(s.OUTILS, key=lambda x: x["name"])]


def fabriquer() -> Path:
    if not SERVEUR.exists():
        raise SystemExit(f"⛔ {SERVEUR.name} introuvable : rien à empaqueter.")

    m = dict(MANIFESTE)
    m["tools"] = _outils_du_serveur()
    # 🔐 Le jeton voyage par l'environnement, jamais dans le manifeste.
    m["server"]["mcp_config"]["env"] = {"COMPLEXITY_LAB_TOKEN": "${user_config.token}"}

    corps = SERVEUR.read_bytes()
    manifeste = json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"

    part = BUNDLE.with_suffix(".mcpb.part")
    # ⛔ ARCHIVE REPRODUCTIBLE : date figée (1980-01-01, le plancher du format ZIP),
    #    ordre figé, compression figée. Deux exécutions = le même octet.
    with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for nom, donnees in (("manifest.json", manifeste), (DANS_LE_ZIP, corps)):
            info = zipfile.ZipInfo(nom, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, donnees)
    part.replace(BUNDLE)
    return BUNDLE


def verifier(chemin: Path) -> int:
    """⛔ On ne dit pas « fabriqué » : on rouvre l'archive et on regarde dedans."""
    cas, defauts = [], 0

    def juge(nom, bon, detail=""):
        nonlocal defauts
        cas.append((nom, bon, detail))
        if not bon:
            defauts += 1

    juge("le bundle existe", chemin.exists())
    if not chemin.exists():
        print("🔴 rien à vérifier"); return 1

    juge("son nom contient « mcp » (exigé par le registre)", "mcp" in chemin.name)

    with zipfile.ZipFile(chemin) as z:
        noms = z.namelist()
        juge("manifest.json est à la RACINE", "manifest.json" in noms, str(noms))
        juge("le point d'entrée est dans l'archive", DANS_LE_ZIP in noms)
        juge("rien d'autre que ces deux fichiers", len(noms) == 2, str(noms))
        m = json.loads(z.read("manifest.json").decode("utf-8"))
        code = z.read(DANS_LE_ZIP)

    for champ in ("manifest_version", "name", "version", "description", "author",
                  "server"):
        juge(f"champ obligatoire « {champ} »", champ in m)
    juge("author est un OBJET avec un name",
         isinstance(m.get("author"), dict) and "name" in m["author"])
    juge("description ≤ 100 caractères (le registre refuse au-delà)",
         len(m["description"]) <= 100, f"{len(m['description'])} car.")
    juge("entry_point = ce qui est dans l'archive",
         m["server"]["entry_point"] == DANS_LE_ZIP)
    juge("la commande vise bien ce fichier",
         DANS_LE_ZIP in m["server"]["mcp_config"]["args"][0])

    # ⛔ LE CODE EMPAQUETÉ EST BIEN CELUI DU DÉPÔT, pas une vieille copie.
    juge("le code empaqueté = celui du dépôt", code == SERVEUR.read_bytes())

    # ⛔ LA LISTE D'OUTILS ANNONCÉE EST VRAIE. Elle est écrite à la main
    #    (`tools_generated: false`) : sans ce contrôle elle vieillirait en silence,
    #    et le registre publierait une liste d'outils que le serveur ne sert plus.
    #    📏 *Une liste écrite à la main doit être comparée à ce qu'elle décrit,
    #       sinon elle décrit le passé.*
    reels = {o["name"] for o in _outils_du_serveur()}
    juge("les outils annoncés = les outils servis",
         {o["name"] for o in m.get("tools", [])} == reels,
         f"{len(m.get('tools', []))} annoncés / {len(reels)} servis")

    # 🔐 Aucun jeton, aucune clé, ne doit traîner dans le manifeste.
    brut = json.dumps(m, ensure_ascii=False)
    juge("aucune valeur de jeton dans le manifeste",
         "${user_config.token}" in brut and not any(
             x in brut.lower() for x in ("bearer ", "gho_", "ghp_")))

    print("  TÉMOIN DU BUNDLE .mcpb\n")
    for nom, bon, detail in cas:
        print("  %s %-52s %s" % ("✅" if bon else "🔴", nom, detail[:38]))
    print("\n  %s %d défaut(s) sur %d épreuves" % ("✅" if not defauts else "🔴",
                                                   defauts, len(cas)))
    return 1 if defauts else 0


def empreinte(chemin: Path) -> str:
    h = hashlib.sha256()
    with chemin.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verifier", action="store_true")
    a = ap.parse_args()

    if not a.verifier:
        # ⭐ REPRODUCTIBLE, ET ON LE PROUVE : on fabrique DEUX fois et on compare.
        #    Sans cette épreuve, « archive reproductible » serait une intention.
        fabriquer()
        premiere = empreinte(BUNDLE)
        fabriquer()
        seconde = empreinte(BUNDLE)
        print("  %s deux fabrications rendent le même octet"
              % ("✅" if premiere == seconde else "🔴"))
        if premiere != seconde:
            return 1

    code = verifier(BUNDLE)
    sha = empreinte(BUNDLE)
    print("\n  fichier   : %s  (%d octets)" % (BUNDLE.name, BUNDLE.stat().st_size))
    print("  sha256    : %s" % sha)

    # Le server.json du registre, écrit à côté — jamais publié par ce script.
    sj = {
        "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
        "name": NOM,
        "title": "Complexity Lab",
        "description": DESCRIPTION,
        "version": VERSION,
        "repository": {"url": DEPOT, "source": "github", "subfolder": "mcp"},
        "websiteUrl": "https://complexity-lab.org",
        "packages": [{
            "registryType": "mcpb",
            "identifier": f"{DEPOT}/releases/download/mcp-v{VERSION}/{BUNDLE.name}",
            "version": VERSION,
            "fileSha256": sha,
            "transport": {"type": "stdio"},
        }],
    }
    cible = ICI / "server.json"
    part = cible.with_suffix(".json.part")
    part.write_text(json.dumps(sj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    json.loads(part.read_text(encoding="utf-8"))
    part.replace(cible)
    print("  server.json écrit (NON publié : la publication reste un geste de Damien)")
    return code


if __name__ == "__main__":
    sys.exit(main())

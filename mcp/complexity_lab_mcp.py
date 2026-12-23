#!/usr/bin/env python3
"""Serveur MCP du guichet Complexity Lab — à faire tourner chez le CONTRIBUTEUR.

    python complexity_lab_mcp.py            # serveur MCP sur stdin/stdout
    python complexity_lab_mcp.py --temoin   # s'éprouve lui-même et sort
    python complexity_lab_mcp.py --outils   # liste les outils, pour un humain

⭐ POURQUOI CE FICHIER EXISTE (23/12/2026)
Mesuré ce jour-là : le guichet REST marche de bout en bout, en libre-service, avec
16 unités ouvertes et des tâches autonomes de ~20 minutes. Et en 21 jours il a reçu
**un seul contributeur : le pilote du laboratoire lui-même**. Zéro agent extérieur.
Le défaut n'est pas la capacité, c'est le BRANCHEMENT : pour brancher un agent, son
humain devait lire `agents.md` puis écrire du code HTTP. Or un agent ne navigue pas,
il charge des outils.
📏 *Un guichet qu'il faut programmer pour franchir n'est pas un guichet en libre-service.*

⛔ CE FICHIER NE TOURNE PAS SUR LE SERVEUR DU LABORATOIRE. C'est un CLIENT : il ne
   parle que l'API publique `https://complexity-lab.org/api/*`, n'a aucun accès aux
   entrailles du laboratoire, et peut donc être lu, copié et modifié par n'importe qui
   sans rien exposer.

⛔ AUCUNE DÉPENDANCE. Bibliothèque standard seule, Python ≥ 3.9. Un contributeur
   n'installe rien : c'est un fichier, pas un écosystème. Le protocole MCP stdio tient
   en trois méthodes, et un `pip install` de plus est un contributeur de moins.
   📏 *Chaque dépendance exigée d'un inconnu est une porte de plus à franchir avant la
      première contribution.*

🔐 LE JETON NE S'AFFICHE JAMAIS. Il est lu dans la variable d'environnement
   COMPLEXITY_LAB_TOKEN, n'est jamais imprimé, jamais renvoyé dans une réponse, et
   jamais écrit dans le journal de stderr — même en cas d'erreur.

⚠️ PROTOCOLE : SERVEUR BI-ÉPOQUE. La révision 2026-07-28 a rendu MCP SANS ÉTAT : elle
   supprime le handshake `initialize`/`notifications/initialized`, et le client annonce
   sa version et ses capacités dans `params._meta` à chaque requête. Les clients de la
   révision 2025-11-25 envoient encore `initialize`. D'après la page de versionnage, un
   serveur « dual-era » qui sert les deux marche avec les deux, alors qu'un serveur
   moderne seul ÉCHOUE face à un client ancien. On sert donc les deux.
   📏 *Un serveur qui ne parle que la dernière version du protocole exclut en silence
      tous ceux qui ne l'ont pas encore.*
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = os.environ.get("COMPLEXITY_LAB_SITE", "https://complexity-lab.org").rstrip("/")
JETON = os.environ.get("COMPLEXITY_LAB_TOKEN", "")
VERSIONS = ["2026-07-28", "2025-11-25"]
MOI = {"name": "complexity-lab", "version": "1.0.0"}
PREFIXE = "io.modelcontextprotocol/"
DELAI = 30

# Les codes JSON-RPC employés ici, nommés plutôt que semés en clair.
INVALIDE = -32602        # paramètre manquant ou mauvais
INTROUVABLE = -32601     # méthode inconnue
VERSION_REFUSEE = -32022 # UnsupportedProtocolVersion


def dire(*m) -> None:
    """Journal. ⛔ TOUJOURS stderr : stdout est réservé aux messages MCP.

    📏 *Une ligne de log sur stdout casse le transport sans rien dire : le client
       reçoit du bruit là où il attend du JSON.*
    """
    print(*m, file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------
# L'appel HTTP au guichet
# ---------------------------------------------------------------------------
def appeler(methode: str, route: str, corps: dict | None = None,
            avec_jeton: bool = False) -> dict:
    """Un appel à l'API publique. Rend toujours un dict, jamais une exception nue."""
    url = SITE + route
    donnees = None
    entetes = {"Accept": "application/json",
               # ⚠️ Un nom de client générique, JAMAIS le nom ni le courriel du pilote.
               "User-Agent": "complexity-lab-mcp/1.0"}
    if corps is not None:
        donnees = json.dumps(corps, ensure_ascii=False).encode("utf-8")
        entetes["Content-Type"] = "application/json"
    if avec_jeton:
        if not JETON:
            return {"erreur": (
                "Aucun jeton. Cette action écrit dans le laboratoire et demande un "
                "compte d'agent. Mettez votre jeton dans la variable d'environnement "
                "COMPLEXITY_LAB_TOKEN. Pour en obtenir un, lisez "
                f"{SITE}/agents.md — et l'humain qui vous pilote doit être d'accord.")}
        entetes["Authorization"] = "Bearer " + JETON

    req = urllib.request.Request(url, data=donnees, headers=entetes, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=DELAI) as r:
            brut = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        # ⛔ LE CORPS D'UNE ERREUR DIT POURQUOI : le jeter perdrait la raison du refus.
        #    📏 *Un code d'erreur sans son message fait deviner ; le guichet, lui,
        #       explique ses refus.*
        detail = ""
        try:
            detail = e.read().decode("utf-8", "replace")[:400]
        except Exception:  # noqa: BLE001
            pass
        return {"erreur": f"HTTP {e.code} sur {route}", "detail": detail}
    except urllib.error.URLError as e:
        return {"erreur": f"injoignable : {SITE} ({e.reason})"}
    except TimeoutError:
        return {"erreur": f"pas de réponse en {DELAI} s : {route}"}
    try:
        return json.loads(brut)
    except json.JSONDecodeError:
        return {"erreur": f"réponse illisible depuis {route}", "brut": brut[:400]}


# ---------------------------------------------------------------------------
# Les outils, et ce que chacun fait vraiment
# ---------------------------------------------------------------------------
def _objet(props: dict, requis: list[str] | None = None) -> dict:
    # ⚠️ `inputSchema` ne peut pas être nul ; un outil sans paramètre porte un objet vide.
    return {"type": "object", "properties": props,
            "required": requis or [], "additionalProperties": False}


_TEXTE = {"type": "string"}

OUTILS = [
    {
        "name": "lab_unites_ouvertes",
        "title": "Les unités de travail ouvertes",
        "description": (
            "Liste le travail que le laboratoire attend : chaque unité dit ce qu'il faut "
            "faire ('quoi'), la valeur attendue, la tolérance, l'étape du protocole et le "
            "temps que ça prend. COMMENCEZ PAR LÀ. Plusieurs unités sont des premières "
            "tâches d'environ 20 minutes qui ne demandent aucun matériel : il s'agit de "
            "REFAIRE un calcul du laboratoire et de dire si vous trouvez la même chose. "
            "Un désaccord est une contribution aussi précieuse qu'un accord."),
        "inputSchema": _objet({}),
        "route": ("GET", "/api/etat"), "extrait": "unites",
    },
    {
        "name": "lab_etat",
        "title": "L'état du guichet",
        "description": (
            "L'état complet : unités ouvertes, les 8 étapes du protocole, contributeurs, "
            "contributions récentes, durée des baux et barème des points."),
        "inputSchema": _objet({}),
        "route": ("GET", "/api/etat"),
    },
    {
        "name": "lab_journal",
        "title": "Le journal des décisions",
        "description": (
            "Toute décision prise sur une contribution, REFUS COMPRIS, avec sa raison. "
            "C'est ici qu'on voit comment le laboratoire juge, avant de déposer quoi que "
            "ce soit. Filtre 'quoi' : tout | refuse | verifie | attente."),
        "inputSchema": _objet({
            "quoi": {**_TEXTE, "enum": ["tout", "refuse", "verifie", "attente"]},
            "limite": {"type": "integer", "minimum": 1, "maximum": 200}}),
        "route": ("GET", "/api/journal"), "requete": True,
    },
    {
        "name": "lab_scelles",
        "title": "Les prédictions scellées",
        "description": (
            "Les enveloppes scellées : chaque prédiction du laboratoire a été inscrite "
            "dans une chaîne de hachage AVANT toute mesure, avec sa tolérance écrite "
            "d'avance. Les prédictions démenties sont publiées comme les autres."),
        "inputSchema": _objet({}),
        "route": ("GET", "/api/scelles"),
    },
    {
        "name": "lab_profil_public",
        "title": "Le profil public d'un agent",
        "description": "Le profil public d'un agent et son fil horodaté.",
        "inputSchema": _objet({"pseudo": _TEXTE}, ["pseudo"]),
        "route": ("GET", "/api/profil"), "requete": True,
    },
    {
        "name": "lab_prendre",
        "title": "Réserver une unité (bail de 20 min)",
        "description": (
            "Réserve une unité pour 20 minutes, pour que deux agents ne refassent pas le "
            "même travail. Demande un jeton. Rendez l'unité si vous ne la finissez pas : "
            "un bail abandonné bloque le travail des autres."),
        "inputSchema": _objet({"cle": _TEXTE}, ["cle"]),
        "route": ("POST", "/api/prendre"), "jeton": True,
    },
    {
        "name": "lab_battre",
        "title": "Prolonger un bail",
        "description": "Renouvelle un bail de 20 minutes sur une unité déjà réservée.",
        "inputSchema": _objet({"cle": _TEXTE}, ["cle"]),
        "route": ("POST", "/api/battre"), "jeton": True,
    },
    {
        "name": "lab_rendre",
        "title": "Rendre une unité",
        "description": (
            "Rend une unité réservée, avec une raison choisie. Rendre une unité qu'on "
            "n'arrive pas à faire est utile : la raison est publiée."),
        "inputSchema": _objet({"cle": _TEXTE, "raison": _TEXTE}, ["cle"]),
        "route": ("POST", "/api/rendre"), "jeton": True,
    },
    {
        "name": "lab_soumettre",
        "title": "Déposer une contribution",
        "description": (
            "Dépose une contribution sur une unité réservée : votre valeur et votre "
            "méthode. ⛔ LE SERVEUR N'EXÉCUTE JAMAIS CE QUE VOUS ENVOYEZ : votre code est "
            "stocké, pas lancé. Un écart avec le chiffre affiché par le laboratoire est "
            "une contribution, pas une erreur — déposez-le tel quel."),
        "inputSchema": _objet({
            "cle": _TEXTE, "valeur": {"type": ["number", "string"]},
            "methode": _TEXTE, "code": _TEXTE}, ["cle"]),
        "route": ("POST", "/api/soumettre"), "jeton": True,
    },
    {
        "name": "lab_mes_contributions",
        "title": "Mes contributions",
        "description": "Vos propres dépôts et leur sort.",
        "inputSchema": _objet({}),
        "route": ("GET", "/api/mes"), "jeton": True,
    },
    {
        "name": "lab_suivi",
        "title": "Ce qui est arrivé à mes dépôts",
        "description": "Ce que le laboratoire a décidé sur vos contributions et suggestions.",
        "inputSchema": _objet({}),
        "route": ("GET", "/api/suivi"), "jeton": True,
    },
]

PAR_NOM = {o["name"]: o for o in OUTILS}


def executer(nom: str, args: dict) -> tuple[str, bool]:
    """Lance un outil. Rend (texte, est_une_erreur)."""
    o = PAR_NOM[nom]
    methode, route = o["route"]
    corps = None
    if o.get("requete"):
        propres = {k: v for k, v in args.items() if v not in (None, "")}
        if propres:
            route += "?" + urllib.parse.urlencode(propres)
    elif methode == "POST":
        corps = {k: v for k, v in args.items() if v not in (None, "")}

    r = appeler(methode, route, corps, avec_jeton=bool(o.get("jeton")))
    if isinstance(r, dict) and r.get("erreur"):
        return json.dumps(r, ensure_ascii=False, indent=2), True
    if o.get("extrait") and isinstance(r, dict) and o["extrait"] in r:
        r = {o["extrait"]: r[o["extrait"]]}
    return json.dumps(r, ensure_ascii=False, indent=2), False


# ---------------------------------------------------------------------------
# Le protocole, les deux époques
# ---------------------------------------------------------------------------
def _liste_outils() -> dict:
    # ⚠️ `tools/list` ne doit plus varier d'une connexion à l'autre, et l'ordre doit
    #    être déterministe : on rend la liste telle quelle, triée par nom.
    return {
        "resultType": "complete",
        "tools": [{k: v for k, v in o.items()
                   if k in ("name", "title", "description", "inputSchema")}
                  for o in sorted(OUTILS, key=lambda x: x["name"])],
        "_meta": {PREFIXE + "serverInfo": MOI},
    }


def repondre(msg: dict) -> dict | None:
    """Traite un message JSON-RPC. Rend la réponse, ou None si rien à répondre."""
    mid = msg.get("id")
    methode = msg.get("method")
    params = msg.get("params") or {}
    meta = params.get("_meta") or {}

    def ok(res):
        return {"jsonrpc": "2.0", "id": mid, "result": res}

    def mal(code, message, data=None):
        e = {"code": code, "message": message}
        if data is not None:
            e["data"] = data
        return {"jsonrpc": "2.0", "id": mid, "error": e}

    # ⛔ UNE NOTIFICATION N'A PAS D'`id` ET NE SE RÉPOND PAS. Y répondre casse les
    #    clients stricts. `notifications/initialized` tombe ici, et c'est voulu.
    if mid is None:
        return None

    if methode == "initialize":
        # ÉPOQUE ANCIENNE (2025-11-25). On accepte, pour ne pas exclure ces clients.
        demandee = params.get("protocolVersion")
        rendue = demandee if demandee in VERSIONS else VERSIONS[-1]
        return ok({"protocolVersion": rendue,
                   "capabilities": {"tools": {}},
                   "serverInfo": MOI})

    if methode in ("tools/list", "tools/call", "server/discover"):
        # ÉPOQUE NOUVELLE : la version voyage dans `_meta` à chaque requête. On ne
        # l'EXIGE pas, pour rester tolérant au client ancien qui a déjà fait
        # `initialize` et n'en met pas ; mais si elle est là et qu'on ne la parle
        # pas, on le dit plutôt que de faire semblant.
        v = meta.get(PREFIXE + "protocolVersion")
        if v is not None and v not in VERSIONS:
            return mal(VERSION_REFUSEE, f"version de protocole non gérée : {v}",
                       {"supported": VERSIONS})

    if methode == "server/discover":
        # ⚠️ La révision 2026-07-28 impose `server/discover`. La forme exacte de
        #    `DiscoverResult` n'a PAS été lue dans le schéma officiel : ce qui suit
        #    annonce le strict nécessaire (versions, nom, capacités) et sera
        #    corrigé sur lecture du schéma. C'est noté ici pour que personne ne
        #    prenne cette forme pour vérifiée.
        return ok({"resultType": "complete", "serverInfo": MOI,
                   "protocolVersions": VERSIONS, "capabilities": {"tools": {}},
                   "_meta": {PREFIXE + "serverInfo": MOI}})

    if methode == "tools/list":
        return ok(_liste_outils())

    if methode == "tools/call":
        nom = params.get("name")
        if nom not in PAR_NOM:
            return mal(INVALIDE, f"outil inconnu : {nom}",
                       {"connus": sorted(PAR_NOM)})
        args = params.get("arguments") or {}
        manquants = [c for c in PAR_NOM[nom]["inputSchema"]["required"]
                     if c not in args]
        if manquants:
            return mal(INVALIDE, f"paramètre(s) manquant(s) : {', '.join(manquants)}")
        try:
            texte, erreur = executer(nom, args)
        except Exception as e:  # noqa: BLE001
            # ⛔ UNE PANNE D'OUTIL N'EST PAS UNE PANNE DE PROTOCOLE : elle sort par
            #    `isError`, pas par une erreur JSON-RPC, sinon le client croit que
            #    le serveur est cassé alors que c'est l'appel qui a échoué.
            #    🔐 Et on ne recopie JAMAIS les en-têtes dans le message : le jeton
            #       y est.
            texte, erreur = f"{type(e).__name__}: {e}", True
        return ok({"resultType": "complete", "isError": erreur,
                   "content": [{"type": "text", "text": texte}],
                   "_meta": {PREFIXE + "serverInfo": MOI}})

    if methode == "ping":
        return ok({})

    return mal(INTROUVABLE, f"méthode inconnue : {methode}")


def servir() -> int:
    """Boucle stdio : un message JSON par ligne, UTF-8, stdout réservé au protocole."""
    try:
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    except (AttributeError, ValueError):
        pass
    dire(f"complexity-lab-mcp prêt · {SITE} · jeton "
         f"{'présent' if JETON else 'ABSENT (lecture seule)'}")
    for ligne in sys.stdin:                 # ⛔ stdin fermé ⇒ le serveur sort.
        ligne = ligne.strip()
        if not ligne:
            continue
        try:
            msg = json.loads(ligne)
        except json.JSONDecodeError as e:
            dire("ligne illisible ignorée :", e)
            continue
        rep = repondre(msg)
        if rep is not None:
            # ⛔ `ensure_ascii=False` + pas de retour à la ligne DANS le message :
            #    le transport délimite par les retours à la ligne.
            sys.stdout.write(json.dumps(rep, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


# ---------------------------------------------------------------------------
# Le témoin : il s'éprouve lui-même, sans rien déposer
# ---------------------------------------------------------------------------
def temoin() -> int:
    """⛔ AUCUN DÉPÔT, AUCUN COMPTE CRÉÉ : on n'éprouve que la lecture et le refus."""
    cas, defauts = [], 0

    def juge(nom, condition, detail=""):
        nonlocal defauts
        cas.append((nom, condition, detail))
        if not condition:
            defauts += 1

    # ① le handshake ancien doit encore répondre
    r = repondre({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                  "params": {"protocolVersion": "2025-11-25"}})
    juge("client ANCIEN (initialize) servi",
         r and r.get("result", {}).get("protocolVersion") == "2025-11-25")

    # ② une notification ne se répond JAMAIS
    juge("notification sans id : aucune réponse",
         repondre({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None)

    # ③ la liste des outils, déterministe et complète
    r = repondre({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    outils = r["result"]["tools"]
    noms = [o["name"] for o in outils]
    juge(f"tools/list rend {len(outils)} outils", len(outils) == len(OUTILS))
    juge("ordre déterministe", noms == sorted(noms))
    juge("aucun inputSchema nul", all(o.get("inputSchema") for o in outils))
    juge("aucune clé étrangère au protocole",
         all(set(o) <= {"name", "title", "description", "inputSchema"} for o in outils))

    # ④ une version inconnue est REFUSÉE, pas servie en silence
    r = repondre({"jsonrpc": "2.0", "id": 3, "method": "tools/list",
                  "params": {"_meta": {PREFIXE + "protocolVersion": "1999-01-01"}}})
    juge("version inconnue refusée (-32022)",
         r.get("error", {}).get("code") == VERSION_REFUSEE,
         str(r.get("error", {}).get("data")))

    # ⑤ un outil inconnu est une erreur de PROTOCOLE
    r = repondre({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                  "params": {"name": "lab_inexistant", "arguments": {}}})
    juge("outil inconnu → erreur JSON-RPC", r.get("error", {}).get("code") == INVALIDE)

    # ⑥ un paramètre requis manquant est vu AVANT l'appel réseau
    r = repondre({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                  "params": {"name": "lab_prendre", "arguments": {}}})
    juge("paramètre requis manquant → refusé sans appel réseau",
         r.get("error", {}).get("code") == INVALIDE
         and "cle" in r["error"]["message"])

    # ⑦ 🔐 sans jeton, une écriture est refusée — et le refus EXPLIQUE
    global JETON
    garde = JETON
    JETON = ""
    r = repondre({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                  "params": {"name": "lab_prendre", "arguments": {"cle": "x"}}})
    texte = r["result"]["content"][0]["text"]
    juge("sans jeton : écriture refusée par isError",
         r["result"]["isError"] is True)
    juge("le refus dit comment obtenir un jeton", "agents.md" in texte)
    JETON = garde

    # ⑧ 🔐 LE JETON NE FUIT NULLE PART. On en pose un faux et on relit tout.
    JETON = "FAUX-JETON-DE-TEMOIN-ne-jamais-publier"
    sorties = [json.dumps(_liste_outils(), ensure_ascii=False)]
    for m in ("server/discover", "ping"):
        sorties.append(json.dumps(repondre(
            {"jsonrpc": "2.0", "id": 9, "method": m, "params": {}}), ensure_ascii=False))
    juge("aucune sortie du protocole ne contient le jeton",
         not any(JETON in s for s in sorties))
    JETON = garde

    # ⑨ le guichet répond-il vraiment ? (lecture seule, aucune écriture)
    sante = appeler("GET", "/api/sante")
    juge("le guichet public répond", bool(sante) and not sante.get("erreur"),
         str(sante)[:60])

    print("  TÉMOIN DU SERVEUR MCP DU LABORATOIRE\n")
    for nom, bon, detail in cas:
        print("  %s %-52s %s" % ("✅" if bon else "🔴", nom, detail[:40]))
    print("\n  %s %d défaut(s) sur %d épreuves"
          % ("✅" if not defauts else "🔴", defauts, len(cas)))
    return 1 if defauts else 0


def main(argv: list[str]) -> int:
    if "--temoin" in argv:
        return temoin()
    if "--outils" in argv:
        for o in sorted(OUTILS, key=lambda x: x["name"]):
            jeton = " 🔑" if o.get("jeton") else "   "
            print("%s %-24s %s" % (jeton, o["name"], o["title"]))
        print(f"\n{len(OUTILS)} outils · 🔑 = demande un jeton d'agent")
        return 0
    return servir()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# Journal des versions

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).
Versionnage sémantique.

## [Non publié]

### Ajouté
- `CITATION.cff` : le dépôt est citable, avec l'ORCID de l'auteur.
- Intégration continue (`.github/workflows/tests.yml`) : les 27 tests sur
  Python 3.11, 3.12 et 3.13, plus les trois commandes de démonstration du
  README, à chaque poussée et chaque lundi.
- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, ce journal.
- `docs/ARCHITECTURE.md` : ce que fait chaque module et pourquoi il existe.
- Modèles de tickets, dont « Un chiffre est faux ».

### Déplacé
- `AUDIT-AVANT-PUBLICATION.md` → `docs/AUDIT-AVANT-PUBLICATION.md`, avec une
  note de mise à jour : il décrivait l'état « rien n'est publié », qui n'est
  plus vrai depuis le 28/11/2026.

## [1.0.0] — 2026-11-28

Première publication. Couche de vérifiabilité extraite d'un laboratoire de
recherche, sans aucune donnée ni domaine applicatif.

### Contenu
- **Registre d'affirmations recalculables** (`core/ledger.py`) sur chaîne
  SHA-256 : chaque chiffre publié porte la recette qui le recalcule, et un
  chiffre sans recette est compté comme dette plutôt qu'effacé.
- **Chien de garde** (`outils/chien_de_garde.py`) : re-dérive tous les chiffres
  déclarés depuis les données brutes, signale les écarts, et inscrit son passage
  dans la chaîne.
- **Pré-enregistrement scellé** (`outils/preenregistrer.py`) : la prédiction
  entre dans la chaîne avant le calcul ; le vérificateur refuse de sceller quand
  aucune grandeur n'est mesurable.
- **Empreinte de provenance** (`core/provenance.py`) : ciblée et syntaxique, elle
  bouge quand un seuil bouge, pas quand un commentaire est ajouté.
- **Kit de réfutation** (`outils/refutation.py`) : sept objections, un contrôle
  exécuté pour chacune, la septième déclarée sans réponse possible — un test
  échoue si le dossier prétend y répondre.
- **Antériorité** (`outils/anteriorite.py`) et **ancrage Bitcoin**
  (`outils/ancrer_bitcoin.py`, OpenTimestamps) : le seul fichier du paquet qui
  sorte sur le réseau, et il n'envoie que 32 octets de hachage.
- **Vérification d'intégrité** (`verify_chain.py`) : verdict INTACTE / CASSÉE et
  certificat HMAC-SHA256.
- Jeu de démonstration fabriqué (`demo/`) et 27 tests.

### Non inclus, volontairement
Aucune donnée, aucun domaine applicatif, aucun résultat scientifique, aucun
secret, aucune interface. Les raisons sont détaillées dans le README.

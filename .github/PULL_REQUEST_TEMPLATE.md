## Ce que cette demande change

<!-- Une phrase. Le détail vient après. -->

## Pourquoi

<!-- Le défaut constaté, ou le manque. Si c'est un démenti d'un chiffre publié,
     dites lequel et joignez la commande qui le montre. -->

## Contrôles

- [ ] `python -m pytest tests -q` — les 27 tests passent
- [ ] `python outils/chien_de_garde.py` — aucun écart signalé
- [ ] Aucune dépendance ajoutée (ou : la raison est expliquée ci-dessus)
- [ ] Aucun secret, aucune clé, aucun jeton, aucun chemin absolu personnel
- [ ] Les règles de `CONTRIBUTING.md` sont respectées — en particulier :
      une recette recalcule depuis les données brutes, et rend `None` plutôt
      que zéro quand il n'y a rien à mesurer

## Ce que cela ne fait pas

<!-- Ce que la demande laisse ouvert, pour que personne ne le découvre plus tard. -->

# Contribuer

*Contributing — an English summary follows the French text.*

Merci de l'intérêt. Ce dépôt est petit et volontairement austère : il sert à
rendre un travail de recherche vérifiable par un tiers. Les contributions les
plus utiles ne sont donc pas les fonctionnalités, mais les **démentis**.

## La contribution la plus précieuse : montrer qu'un chiffre est faux

Si vous faites tourner le chien de garde et qu'il laisse passer un écart, ou si
vous trouvez une recette qui relit un résumé au lieu de refaire le calcul,
ouvrez un ticket **« Un chiffre est faux »**. C'est le cœur du dispositif : un
vérificateur qui n'est jamais pris en défaut n'a jamais été éprouvé.

Dites ce que vous avez lancé, ce que vous attendiez, ce que vous avez obtenu, et
votre version de Python. Un exemple reproductible vaut mieux qu'une description.

## Avant d'ouvrir une demande de fusion

```bash
pip install -r requirements.txt
python -m pytest tests -q        # 27 tests doivent passer
python outils/chien_de_garde.py  # aucun écart signalé
```

L'intégration continue relance ces deux commandes sur Python 3.11, 3.12 et 3.13,
plus les trois commandes de démonstration du README.

## Les règles qui portent le dispositif

Elles ne sont pas des préférences de style : chacune vient d'un défaut qui a
réellement été commis, et les tests les font respecter.

1. **Une recette refait le calcul depuis les données brutes.** Elle ne relit
   jamais un résumé déjà écrit, sinon elle vérifie que la copie est fidèle à la
   copie.
2. **Une recette qui n'a rien à mesurer rend `None`, jamais zéro.** Zéro est une
   valeur plausible pour un compte : une recette cassée qui rend zéro se publie
   comme une mesure.
3. **Un verdict ne s'écrit pas avant la mesure.** Le pré-enregistrement entre
   dans la chaîne d'abord ; le vérificateur refuse de sceller un verdict vide.
4. **Aucun chiffre sans sa recette.** Un chiffre sans recette est compté comme
   dette et affiché comme tel, jamais effacé.
5. **Écriture atomique.** On écrit à côté, puis on remplace (`os.replace`). On
   n'ouvre jamais un fichier en écriture avant un calcul qui peut échouer.
6. **Aucun secret, jamais.** Pas de clé d'API, pas de jeton, pas de `.env`. La
   seule clé du dispositif est générée localement et exclue par `.gitignore`.
   Si vous en découvrez une dans l'historique, voir [SECURITY.md](SECURITY.md).

## Ce qui sera refusé

- Une dépendance supplémentaire, sauf argument décisif. Le paquet tient sur la
  bibliothèque standard, `pyyaml` et `pytest` : c'est ce qui le rend auditable.
- Un serveur, une interface web, une base de données externe. Cette couche se
  lit en ligne de commande, et c'est ce qui la rend vérifiable par un tiers.
- Un appel réseau. `outils/ancrer_bitcoin.py` est le seul fichier qui sort, il
  n'envoie que 32 octets de hachage, et il ne part jamais seul.
- Une affirmation que le paquet ne peut pas tenir. Le README dit explicitement
  ce que le dispositif ne prouve pas ; cette liste ne doit pas rétrécir sans
  preuve.

## Langue

Le code et la documentation sont en français, avec un résumé anglais dans le
README. Un ticket ou une demande de fusion en anglais est parfaitement
bienvenu — répondez simplement dans la langue qui vous est naturelle.

## Licence

En contribuant, vous acceptez que votre contribution soit publiée sous la
licence Apache 2.0 du dépôt.

---

## In English

This repository is small on purpose: it exists to make a research result
checkable by someone who does not trust its author. The most valuable
contribution is therefore **a refutation**, not a feature.

If the watchdog misses a discrepancy, or a recipe re-reads a summary instead of
recomputing from raw data, open an issue of type **"A figure is wrong"**. State
what you ran, what you expected, what you got, and your Python version.

Before a pull request: `python -m pytest tests -q` (27 tests) and
`python outils/chien_de_garde.py` (no discrepancy). CI runs both on Python 3.11,
3.12 and 3.13, plus the three demonstration commands from the README.

The six rules listed above are enforced by tests, not by preference. New
dependencies, servers, web interfaces and network calls will be declined.
Issues and pull requests in English are welcome.
